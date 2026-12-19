"""Provera celog toka kroz Flask obrasce u privremenoj testnoj bazi."""

import re
import secrets
import tempfile
import unittest
from datetime import date
from unittest.mock import patch

from flask import Flask

from app import create_app
from baza import TESTNA, kreiraj_tabele, proveri_vezu
from models import Prijava, Primopredaja, db


class TestIntegracija(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        putanja = patch.object(Flask, "auto_find_instance_path", return_value=folder.name)
        with putanja:
            self.app = create_app(testiranje=True)
        with self.app.app_context():
            self.addCleanup(db.engine.dispose)
            kreiraj_tabele(TESTNA)
            proveri_vezu(db.session.connection(), TESTNA)

    def posalji(self, klijent, stranica, cilj=None, **podaci):
        odgovor = klijent.get(stranica)
        self.assertEqual(odgovor.status_code, 200, stranica)
        if cilj:
            self.assertIn(f'action="{cilj}"', odgovor.text)
        token = re.search(r'name="csrf_token" value="([^"]+)"', odgovor.text)
        self.assertIsNotNone(token)
        odgovor = klijent.post(cilj or stranica, data=dict(csrf_token=token[1], **podaci))
        self.assertEqual(odgovor.status_code, 303, cilj or stranica)
        return odgovor.location

    def nalog(self, ime, admin=False):
        klijent = self.app.test_client()
        email = ime.lower() + "@example.org"
        lozinka = secrets.token_hex(10)
        dodatno = {}
        if admin:
            dodatno = dict(uloga="ADMINISTRATOR",
                           administratorski_kod=self.app.config["ADMIN_REGISTRATION_CODE"])
        self.posalji(klijent, "/registracija", ime=ime, prezime="Primer", email=email,
                     telefon="0600000000", lozinka=lozinka, potvrda=lozinka, **dodatno)
        self.posalji(klijent, "/prijavljivanje", email=email, lozinka=lozinka)
        return klijent

    def test_od_registracije_do_zatvaranja(self):
        ana = self.nalog("Ana")
        iva = self.nalog("Iva")
        admin = self.nalog("Una", admin=True)
        podaci = dict(vrsta_predmeta="Ključevi", naziv_predmeta="Plavi ključevi",
                      opis_predmeta="Dva metalna ključa", mesto_dogadjaja="Čitaonica",
                      datum_dogadjaja=date.today().isoformat())
        a = self.posalji(ana, "/prijave/gubitak", **podaci).split("/")[-1]
        b = self.posalji(iva, "/prijave/pronalazak", **podaci).split("/")[-1]
        kandidati = f"/administrator/prijave/{a}/kandidati"
        self.assertIn(kandidati, admin.get(f"/prijave/{a}").text)
        osnova = "/administrator/podudarnosti"
        par = f"{osnova}/poredjenje?prva={a}&druga={b}"
        self.assertIn(par.replace("&", "&amp;"), admin.get(kandidati).text)
        potpis = re.search(r'name="potpis" value="([^"]+)"', admin.get(par).text)[1]
        veza = self.posalji(admin, par, osnova + "/kreiranje", prva=a, druga=b, potpis=potpis)
        detalji = veza.removeprefix("/administrator")
        self.assertIn(detalji, ana.get("/podudarnosti/moje").text)
        novi = "/zahtevi/novi/" + veza.split("/")[-1]
        self.assertIn(novi, ana.get(detalji).text)
        self.posalji(ana, novi, opis_zahteva="Prepoznajem oznaku na ključu.",
                     vrsta_dokaza="Gravura", opis_dokaza="Ugravirana je mala zvezda.")
        ruta = re.search(r'href="(/administrator/zahtevi/\d+)"',
                         admin.get("/administrator/zahtevi").text)[1]
        self.posalji(admin, ruta, ruta + "/obrada")
        self.posalji(admin, ruta, ruta + "/odluka", odluka="ODOBREN",
                     opis_odluke="Gravura potvrđuje vlasništvo.")
        predaja = "/primopredaje/" + ruta.split("/")[-1]
        for osoba in (ana, iva):
            self.assertIn(predaja, osoba.get("/primopredaje").text)
            self.assertNotIn("@example.org", osoba.get(predaja).text)
            self.posalji(osoba, predaja, radnja="saglasnost", odluka="da")
        self.assertIn("iva@example.org", ana.get(predaja).text)
        self.posalji(iva, predaja, radnja="dogovor", mesto="Hol", termin="2020-01-01T10:00")
        for osoba in (ana, iva):
            self.assertIn('value="potvrda"', osoba.get(predaja).text)
            self.posalji(osoba, predaja, radnja="potvrda")
        self.assertIn("Završena", admin.get(ruta).text)
        with self.app.app_context():
            self.assertEqual(db.session.scalars(db.select(Prijava.status_prijave)).all(),
                             ["ZATVORENA", "ZATVORENA"])
            self.assertIsNotNone(db.session.scalars(db.select(Primopredaja)).one().datum_zatvaranja)

    def test_csrf_svih_post_ruta(self):
        klijent = self.app.test_client()
        for pravilo in self.app.url_map.iter_rules():
            if "POST" in pravilo.methods:
                putanja = re.sub(r"<int:\w+>", "1", pravilo.rule)
                with self.subTest(putanja=putanja):
                    self.assertEqual(klijent.post(putanja).status_code, 400)
