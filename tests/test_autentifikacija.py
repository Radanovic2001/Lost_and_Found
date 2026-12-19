import os
import sqlite3
import re
import secrets
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy.exc import IntegrityError, OperationalError
from werkzeug.security import check_password_hash

from app import create_app
from baza import TESTNA, kreiraj_tabele, proveri_vezu
from models import Korisnik, db
from routes.autentifikacija import (PROBNI_HES, ZAUZET_EMAIL, pronadji_korisnika,
                                    proveri_pristup, validiraj_registraciju)


def podaci(duzina=10):
    lozinka = secrets.token_hex(16)[:duzina]
    return dict(ime="Đorđe", prezime="Čolić-Petrović", email=f"{uuid4().hex}@example.org",
                telefon="+381 64-1234567", lozinka=lozinka, potvrda=lozinka)


def token(klijent, putanja):
    html = klijent.get(putanja).get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


class TestBezBaze(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, clear=True):
            self.app = create_app(testiranje=True)
            self.app.secret_key = None
        self.klijent = self.app.test_client()

    def test_bez_kljuca(self):
        for putanja in ["/registracija", "/prijavljivanje", "/odjavljivanje", "/administrator"]:
            with self.subTest(putanja=putanja):
                odgovor = self.klijent.post(putanja) if putanja == "/odjavljivanje" else self.klijent.get(putanja)
                self.assertEqual(odgovor.status_code, 503)
                self.assertNotIn(b"csrf_token", odgovor.data)
        self.assertEqual(self.klijent.post("/registracija").status_code, 503)
        self.assertEqual(self.klijent.get("/").status_code, 200)

    def test_bez_podesavanja_baze(self):
        with patch.dict(os.environ, {"SECRET_KEY": secrets.token_hex(32)}, clear=True):
            with patch("baza.proveri_putanju", side_effect=ValueError("Neispravna putanja")):
                klijent = create_app().test_client()
            self.assertEqual(klijent.get("/prijavljivanje").status_code, 503)
            self.assertEqual(klijent.get("/").status_code, 200)

    def test_nedostupna_baza(self):
        self.app.secret_key = secrets.token_hex(32)
        kvar = OperationalError(None, None, Exception("Privatni detalji"))
        with patch.object(db.session, "connection", side_effect=kvar):
            odgovor = self.klijent.get("/registracija")
            self.assertEqual(odgovor.status_code, 503)
            self.assertNotIn(b"Privatni", odgovor.data)
            self.assertNotIn(b"csrf_token", odgovor.data)

    def test_validacija(self):
        for polje, vrednosti in {
            "ime": ["", " ", "1", "Petar!", "a"*51], "prezime": ["", "-", "b"*51],
            "telefon": ["", "1234567", "0"*16, "abc12345678", "++381641234567", "123--45678"],
            "email": ["", "@example.org", "a@b", "a..b@example.org", "a b@example.org",
                      "a@-primer.org", "a@" + "b"*60 + "." + "c"*60 + "." + "d"*28],
            "potvrda": ["", uuid4().hex]
        }.items():
            for vrednost in vrednosti:
                with self.subTest(polje=polje, duzina=len(vrednost)):
                    unos = podaci()
                    unos[polje] = vrednost
                    self.assertIn(polje, validiraj_registraciju(unos, unos["lozinka"], unos["potvrda"]))

    def test_granice(self):
        for n in (9, 10, 30, 31):
            with self.subTest(duzina=n):
                unos = podaci()
                unos.update(ime="Č"*50, prezime="O'Nil", telefon="0"*15)
                greske = validiraj_registraciju(unos, "a"*n, "a"*n)
                self.assertEqual(set(greske), {"lozinka"} if n in (9, 31) else set())

    def test_izolacija(self):
        with patch("baza.proveri_putanju", side_effect=ValueError("Pogrešna putanja")):
            with self.assertRaises(ValueError):
                create_app(testiranje=True)


class TestAktivnosti(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, dict(SECRET_KEY=secrets.token_hex(32)), clear=True):
            app = create_app(testiranje=True)

        # Probna ruta postoji samo u ovoj testnoj aplikaciji i ne upisuje podatke.
        @app.post("/proba")
        def proba():
            odgovor = proveri_pristup("KORISNIK")
            if odgovor:
                return odgovor
            return "", 204

        self.osoba = Korisnik(korisnik_id=1, ime="Ana", uloga="KORISNIK")
        citanje = patch.object(db.session, "get", return_value=self.osoba)
        citanje.start()
        self.addCleanup(citanje.stop)
        # Testovi trajanja sesije ostaju nezavisni od baze.
        brojac = patch("routes.paneli.broj_potencijalnih", return_value=0)
        brojac.start()
        self.addCleanup(brojac.stop)
        self.klijent = app.test_client()
        with self.klijent.session_transaction() as sesija:
            sesija.permanent = True
            sesija.update(korisnik_id=1, aktivnost=int(time.time()))
        self.csrf = token(self.klijent, "/korisnik")
        self.pocetak = self.aktivnost()

    def aktivnost(self):
        with self.klijent.session_transaction() as sesija:
            return sesija.get("aktivnost")

    def test_uspesan_get_i_post(self):
        with patch("time.time", return_value=self.pocetak + 60):
            self.assertEqual(self.klijent.get("/korisnik").status_code, 200)
            self.assertEqual(self.aktivnost(), self.pocetak + 60)
        with patch("time.time", return_value=self.pocetak + 120):
            odgovor = self.klijent.post("/proba", data={"csrf_token": self.csrf})
            self.assertEqual(odgovor.status_code, 204)
            self.assertEqual(self.aktivnost(), self.pocetak + 120)
        with patch("time.time", return_value=self.pocetak + 180):
            odgovor = self.klijent.post("/registracija", data={"csrf_token": self.csrf})
            self.assertEqual(odgovor.status_code, 303)
            self.assertEqual(self.aktivnost(), self.pocetak + 180)

    def test_odbijeni_post_ne_produzava_sesiju(self):
        with patch("time.time", return_value=self.pocetak + 120):
            for podaci_tokena in ({}, {"csrf_token": self.csrf + "x"}):
                self.assertEqual(self.klijent.post("/proba", data=podaci_tokena).status_code, 400)
                self.assertEqual(self.aktivnost(), self.pocetak)
            self.osoba.uloga = "ADMINISTRATOR"
            odgovor = self.klijent.post("/proba", data={"csrf_token": self.csrf})
            self.assertEqual(odgovor.status_code, 403)
            self.assertEqual(self.aktivnost(), self.pocetak)

    def test_zabrana_greske_i_statika_ne_odlazu_istek(self):
        with patch("time.time", return_value=self.pocetak + 3599):
            for putanja, status in [("/administrator", 403), ("/ne-postoji", 404),
                                    ("/odjavljivanje", 405), ("/static/css/style.css", 200)]:
                with self.subTest(putanja=putanja):
                    with self.klijent.get(putanja) as odgovor:
                        self.assertEqual(odgovor.status_code, status)
                    self.assertEqual(self.aktivnost(), self.pocetak)
        with patch("time.time", return_value=self.pocetak + 3600):
            self.assertEqual(self.klijent.get("/korisnik").location, "/prijavljivanje")
            self.assertIsNone(self.aktivnost())


class TestAutentifikacije(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(testiranje=True)
        cls.app.secret_key = secrets.token_hex(32)
        with cls.app.app_context():
            kreiraj_tabele(TESTNA)

    def setUp(self):
        self.kod = "a" + secrets.token_hex(32)[1:]
        self.app.config["ADMIN_REGISTRATION_CODE"] = self.kod
        self.app.extensions["pokusaji_registracije"].clear()
        self.klijent = self.app.test_client()
        self.unos = podaci()
        self.adrese = [self.unos["email"]]
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            self.assertIsNone(pronadji_korisnika(self.unos["email"]))
        self.addCleanup(self.ukloni_probne)

    def ukloni_probne(self):
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            for email in self.adrese:
                osoba = pronadji_korisnika(email)
                if osoba:
                    db.session.delete(osoba)
            db.session.commit()

    def posalji(self, putanja, unos):
        return self.klijent.post(putanja, data={**unos, "csrf_token": token(self.klijent, putanja)})

    def registruj(self):
        odgovor = self.posalji("/registracija", self.unos)
        self.assertEqual(odgovor.status_code, 303)
        self.assertEqual(odgovor.location, "/prijavljivanje")

    def prijavi(self, cilj="/korisnik"):
        odgovor = self.posalji("/prijavljivanje", self.unos)
        self.assertEqual(odgovor.status_code, 303)
        self.assertEqual(odgovor.location, cilj)

    def komanda(self):
        tekst = "\n".join(self.unos[k] for k in ("ime", "prezime", "email", "telefon", "lozinka", "potvrda"))
        return self.app.test_cli_runner().invoke(args=["kreiraj-administratora"], input=tekst + "\n")

    def test_obrasci(self):
        for putanja in ("/registracija", "/prijavljivanje"):
            odgovor = self.klijent.get(putanja)
            self.assertEqual(odgovor.status_code, 200)
            self.assertIn(b'minlength="10"', odgovor.data)
            self.assertIn(b'maxlength="30"', odgovor.data)
            if putanja == "/registracija":
                self.assertEqual(odgovor.text.count('name="uloga"'), 2)
                self.assertRegex(odgovor.text, r'value="KORISNIK"\s+checked')
                self.assertNotIn(self.kod, odgovor.text)
            else:
                self.assertNotIn(b'name="uloga"', odgovor.data)

    def test_registracija_i_podmetanje_uloge(self):
        self.assertTrue(PROBNI_HES.startswith("pbkdf2:sha256:600000$"))
        self.unos.update(uloga="ADMINISTRATOR", korisnik_id="-1")
        self.assertIn("Unesite jedan administratorski kod", self.posalji("/registracija", self.unos).text)
        self.unos["uloga"] = "KORISNIK"
        self.registruj()
        with self.app.app_context():
            osoba = pronadji_korisnika(self.unos["email"])
            self.assertEqual(osoba.uloga, "KORISNIK")
            self.assertGreater(osoba.korisnik_id, 0)
            self.assertEqual(osoba.ime, "Đorđe")
            self.assertEqual(osoba.telefon, "+381641234567")
            self.assertNotEqual(osoba.lozinka_hash, self.unos["lozinka"])
            self.assertTrue(osoba.lozinka_hash.startswith("pbkdf2:sha256:600000$"))
            self.assertLessEqual(len(osoba.lozinka_hash), 255)
            self.assertTrue(check_password_hash(osoba.lozinka_hash, self.unos["lozinka"]))

    def admin_unos(self, **izmene):
        unos = dict(self.unos, uloga="ADMINISTRATOR", administratorski_kod=self.kod)
        unos.update(izmene)
        return unos

    def test_novi_administrator(self):
        self.app.config["ADMIN_REGISTRATION_CODE"] = self.kod = secrets.token_hex(8)
        odgovor = self.posalji("/registracija", self.admin_unos(korisnik_id="-1"))
        self.assertEqual((odgovor.status_code, odgovor.location), (303, "/prijavljivanje"))
        with self.app.app_context():
            osoba = pronadji_korisnika(self.unos["email"])
            self.assertEqual(osoba.uloga, "ADMINISTRATOR")
            self.assertGreater(osoba.korisnik_id, 0)
            self.assertTrue(check_password_hash(osoba.lozinka_hash, self.unos["lozinka"]))
        self.app.config.pop("ADMIN_REGISTRATION_CODE")
        self.prijavi("/administrator")
        self.assertEqual(self.klijent.get("/administrator").status_code, 200)
        self.assertEqual(self.klijent.get("/registracija").location, "/administrator")
        odgovor = self.klijent.post(
            "/odjavljivanje", data={"csrf_token": token(self.klijent, "/administrator")})
        self.assertEqual(odgovor.status_code, 303)

    def test_nedostupna_registracija(self):
        for vrednost in (None, "", " " * 16, self.kod[:15], self.app.secret_key, self.kod + "\n"):
            with self.subTest(duzina=len(vrednost or "")):
                if vrednost is None:
                    self.app.config.pop("ADMIN_REGISTRATION_CODE")
                else:
                    self.app.config["ADMIN_REGISTRATION_CODE"] = vrednost
                html = self.klijent.get("/registracija").text
                self.assertRegex(html, r'value="ADMINISTRATOR"\s+disabled')
                odgovor = self.posalji("/registracija", self.admin_unos(administratorski_kod=vrednost or ""))
                self.assertIn("trenutno nije dostupna", odgovor.text)
                with self.app.app_context():
                    self.assertIsNone(pronadji_korisnika(self.unos["email"]))
                obican = podaci()
                self.adrese.append(obican["email"])
                self.assertEqual(self.posalji("/registracija", obican).status_code, 303)
        self.assertFalse(self.app.extensions["pokusaji_registracije"])

    def test_obican_sa_kodom_i_pokusaj_promene(self):
        self.unos.update(uloga="KORISNIK", administratorski_kod=self.kod)
        self.registruj()
        self.assertIn(ZAUZET_EMAIL, self.posalji("/registracija", self.admin_unos()).text)
        with self.app.app_context():
            self.assertEqual(pronadji_korisnika(self.unos["email"]).uloga, "KORISNIK")

    def test_nedozvoljene_uloge_i_visestruka_polja(self):
        for uloga in ("", "ADMIN", "administrator", ["KORISNIK", "ADMINISTRATOR"], ["ADMINISTRATOR"] * 2):
            odgovor = self.posalji("/registracija", self.admin_unos(uloga=uloga))
            self.assertIn("ispravnu vrstu", odgovor.text)
        for uloga in ("KORISNIK", "ADMINISTRATOR"):
            odgovor = self.posalji("/registracija", self.admin_unos(uloga=uloga, administratorski_kod=[self.kod]*2))
            self.assertEqual(odgovor.status_code, 200)
        with self.app.app_context():
            self.assertIsNone(pronadji_korisnika(self.unos["email"]))

    def test_poverljivost_koda(self):
        pogresan = secrets.token_hex(32)
        with self.assertNoLogs(self.app.logger, level="DEBUG"):
            for kod in (pogresan, self.kod.upper(), "Đ" * 64, "", self.kod):
                odgovor = self.posalji("/registracija", self.admin_unos(administratorski_kod=kod, potvrda=""))
                self.assertEqual(odgovor.status_code, 200)
                self.assertNotIn(self.kod, odgovor.text)
                self.assertNotIn(pogresan, odgovor.text)
                if kod:
                    self.assertNotIn(kod, odgovor.text)
                self.assertIn("Ponovite istu lozinku", odgovor.text)
                if kod != self.kod:
                    self.assertIn("administratorski kod" if not kod else "kod nije ispravan", odgovor.text)
        with self.klijent.session_transaction() as sesija:
            for tajna in (pogresan, self.kod):
                self.assertNotIn(tajna, str(dict(sesija)))
                self.assertNotIn(tajna, str(self.app.extensions["pokusaji_registracije"]))
        self.assertFalse(self.app.extensions["pokusaji_registracije"])
        self.assertIn("Lozinka mora", self.posalji("/registracija", self.admin_unos(lozinka="")).text)
        with self.app.app_context():
            self.assertIsNone(pronadji_korisnika(self.unos["email"]))

    def test_admin_csrf(self):
        for dodatak in ({}, {"csrf_token": "pogresan"}):
            odgovor = self.klijent.post("/registracija", data=self.admin_unos(**dodatak))
            self.assertEqual(odgovor.status_code, 400)
        self.assertFalse(self.app.extensions["pokusaji_registracije"])
        with self.app.app_context():
            self.assertIsNone(pronadji_korisnika(self.unos["email"]))

    def test_blokada_i_istek(self):
        with patch("routes.autentifikacija.time.monotonic", return_value=100) as sat:
            for broj in range(5):
                sat.return_value = 100 + broj
                odgovor = self.posalji("/registracija", self.admin_unos(administratorski_kod=""))
                self.assertEqual(odgovor.status_code, 200 if broj < 4 else 429)
            self.assertEqual(odgovor.headers["Retry-After"], "900")
            sat.return_value = 1003.5
            self.klijent.delete_cookie("session")
            self.klijent = self.app.test_client()
            drugi = podaci()
            self.adrese.append(drugi["email"])
            odgovor = self.posalji("/registracija", self.admin_unos(**drugi))
            self.assertEqual(odgovor.status_code, 429)
            self.assertEqual(odgovor.headers["Retry-After"], "1")
            self.assertEqual(self.posalji("/registracija", drugi).status_code, 303)
            druga_ip = self.klijent.post("/registracija", data=self.admin_unos(
                administratorski_kod="", csrf_token=token(self.klijent, "/registracija")),
                environ_base={"REMOTE_ADDR": "192.0.2.2"})
            self.assertIn("Unesite jedan", druga_ip.text)
            sat.return_value = 1004
            self.assertEqual(self.posalji("/registracija", self.admin_unos()).status_code, 303)

    def test_protekli_pokusaji(self):
        with patch("routes.autentifikacija.time.monotonic", return_value=10) as sat:
            for _ in range(4):
                self.posalji("/registracija", self.admin_unos(administratorski_kod=""))
            sat.return_value = 910
            odgovor = self.posalji("/registracija", self.admin_unos(administratorski_kod=""))
            self.assertEqual(odgovor.status_code, 200)
            self.assertEqual(self.app.extensions["pokusaji_registracije"]["127.0.0.1"], [910])

    def paralelne_registracije(self, unosi):
        spremni = Barrier(len(unosi), timeout=10)

        def posalji(unos):
            klijent = self.app.test_client()
            csrf = token(klijent, "/registracija")
            spremni.wait()
            return klijent.post("/registracija", data=dict(unos, csrf_token=csrf))

        with ThreadPoolExecutor(max_workers=len(unosi)) as niti:
            return list(niti.map(posalji, unosi))

    def test_istovremeno_pogadjanje(self):
        unosi = [self.admin_unos(administratorski_kod=secrets.token_hex(32)) for _ in range(10)]
        odgovori = self.paralelne_registracije(unosi)
        self.assertCountEqual([o.status_code for o in odgovori], [200]*4 + [429]*6)
        for odgovor in odgovori:
            if odgovor.status_code == 429:
                self.assertGreater(int(odgovor.headers["Retry-After"]), 0)
        self.assertEqual(len(self.app.extensions["pokusaji_registracije"]["127.0.0.1"]), 5)
        self.assertEqual(self.posalji("/registracija", self.admin_unos()).status_code, 429)

    def test_vise_administratora(self):
        drugi = podaci()
        self.adrese.append(drugi["email"])
        odgovori = self.paralelne_registracije([self.admin_unos(), self.admin_unos(**drugi)])
        self.assertEqual([o.status_code for o in odgovori], [303, 303])
        self.assertIn(ZAUZET_EMAIL, self.posalji("/registracija", self.admin_unos(**drugi)).text)
        with self.app.app_context():
            for unos in (self.unos, drugi):
                osoba = pronadji_korisnika(unos["email"])
                self.assertEqual(osoba.uloga, "ADMINISTRATOR")
                self.assertTrue(check_password_hash(osoba.lozinka_hash, unos["lozinka"]))

    def test_paralelni_duplikati(self):
        for uloga in ("KORISNIK", "ADMINISTRATOR"):
            unos = podaci()
            self.adrese.append(unos["email"])
            odgovori = self.paralelne_registracije([self.admin_unos(**unos), dict(unos, uloga=uloga,
                                                      administratorski_kod=self.kod)])
            self.assertCountEqual([o.status_code for o in odgovori], [303, 200])
            self.assertTrue(any(ZAUZET_EMAIL in o.text for o in odgovori))

    def test_admin_rollback(self):
        with patch.object(db.session, "commit", side_effect=OperationalError("", {}, Exception())):
            odgovor = self.posalji("/registracija", self.admin_unos())
        self.assertEqual(odgovor.status_code, 503)
        self.assertNotIn(self.kod, odgovor.text)
        with self.app.app_context():
            self.assertIsNone(pronadji_korisnika(self.unos["email"]))
        self.assertEqual(self.posalji("/registracija", self.admin_unos()).status_code, 303)

    def test_duplikati(self):
        self.registruj()
        for email in (self.unos["email"], " " + self.unos["email"].upper() + " "):
            odgovor = self.posalji("/registracija", dict(self.unos, email=email))
            self.assertIn(ZAUZET_EMAIL, odgovor.get_data(as_text=True))

    def test_neispravni_podaci(self):
        for izmene in ({"ime": ""}, {"prezime": "9"}, {"email": "neispravno"},
                       {"telefon": "123"}, {"potvrda": uuid4().hex}):
            odgovor = self.posalji("/registracija", dict(self.unos, **izmene))
            self.assertIn(b'aria-invalid="true"', odgovor.data)
            self.assertNotIn(self.unos["lozinka"].encode(), odgovor.data)
        with self.app.app_context():
            self.assertIsNone(pronadji_korisnika(self.unos["email"]))

    def test_granice_registracije(self):
        for n in (9, 31, 10, 30):
            with self.subTest(duzina=n):
                self.unos = podaci(n)
                self.adrese.append(self.unos["email"])
                if n in (9, 31):
                    odgovor = self.posalji("/registracija", self.unos)
                    self.assertIn(b"10 do 30", odgovor.data)
                    with self.app.app_context():
                        self.assertIsNone(pronadji_korisnika(self.unos["email"]))
                else:
                    self.registruj()
                    self.prijavi()
                    self.klijent = self.app.test_client()

    def test_rollback_i_druga_greska(self):
        for kod in (sqlite3.SQLITE_CONSTRAINT_NOTNULL, sqlite3.SQLITE_CONSTRAINT_UNIQUE):
            uzrok = sqlite3.IntegrityError()
            uzrok.sqlite_errorcode = kod
            greska = IntegrityError(None, None, uzrok)
            with patch.object(db.session, "commit", side_effect=greska):
                odgovor = self.posalji("/registracija", self.unos)
                self.assertEqual(odgovor.status_code, 503)
                self.assertNotIn(ZAUZET_EMAIL, odgovor.get_data(as_text=True))
        self.registruj()

    def test_istovremeni_duplikat(self):
        self.registruj()
        with patch("routes.autentifikacija.pronadji_korisnika", side_effect=[None, True]):
            odgovor = self.posalji("/registracija", self.unos)
            self.assertIn(ZAUZET_EMAIL, odgovor.get_data(as_text=True))

    def test_neuspesna_prijava(self):
        self.registruj()
        for unos in ({}, podaci(), dict(self.unos, lozinka=secrets.token_hex(10))):
            odgovor = self.posalji("/prijavljivanje", unos)
            self.assertIn("Adresa e-pošte ili lozinka nije ispravna.", odgovor.text)
            with self.klijent.session_transaction() as sesija:
                self.assertNotIn("korisnik_id", sesija)

    def test_sesija_i_meni(self):
        self.registruj()
        with self.klijent.session_transaction() as sesija:
            sesija["prethodno"] = True
        self.unos.update(uloga="ADMINISTRATOR", korisnik_id="-1")
        self.prijavi()
        with self.klijent.session_transaction() as sesija:
            self.assertGreater(sesija["korisnik_id"], 0)
            self.assertFalse(set(sesija) & {"prethodno", "email", "telefon", "lozinka", "uloga", "lozinka_hash"})
        odgovor = self.klijent.get("/korisnik")
        self.assertEqual(odgovor.status_code, 200)
        self.assertIn(b"Moja tabla", odgovor.data)
        self.assertNotIn(b'href="/administrator"', odgovor.data)
        self.assertIn(b'href="/zahtevi/moji"', odgovor.data)
        self.assertIn("no-store", odgovor.headers["Cache-Control"])
        self.assertEqual(self.klijent.get("/administrator?uloga=ADMINISTRATOR").status_code, 403)
        for putanja in ("/registracija", "/prijavljivanje"):
            self.assertEqual(self.klijent.get(putanja).location, "/korisnik")

    def test_gost(self):
        for putanja in ("/korisnik", "/administrator"):
            self.assertEqual(self.klijent.get(putanja).location, "/prijavljivanje")

    def test_nepostojeci_korisnik(self):
        with self.klijent.session_transaction() as sesija:
            sesija.update(korisnik_id=-1, aktivnost=int(time.time()))
        self.assertEqual(self.klijent.get("/korisnik").location, "/prijavljivanje")
        with self.klijent.session_transaction() as sesija:
            self.assertNotIn("korisnik_id", sesija)

    def test_promena_uloge(self):
        self.registruj()
        self.prijavi()
        with self.app.app_context():
            pronadji_korisnika(self.unos["email"]).uloga = "ADMINISTRATOR"
            db.session.commit()
        self.assertEqual(self.klijent.get("/korisnik").status_code, 403)
        self.assertEqual(self.klijent.get("/administrator").status_code, 200)

    def test_istek_i_obnova(self):
        self.registruj()
        self.prijavi()
        with self.klijent.session_transaction() as sesija:
            pocetak = sesija["aktivnost"]
        with patch("time.time", return_value=pocetak + 3599):
            self.assertEqual(self.klijent.get("/korisnik").status_code, 200)
        with patch("time.time", return_value=pocetak + 3601):
            self.assertEqual(self.klijent.get("/korisnik").status_code, 200)
        with patch("time.time", return_value=pocetak + 7200):
            self.klijent.get("/static/css/style.css").close()
        with patch("time.time", return_value=pocetak + 7201):
            self.assertEqual(self.klijent.get("/korisnik").location, "/prijavljivanje")

    def test_odjava(self):
        self.registruj()
        self.prijavi()
        self.assertEqual(self.klijent.get("/odjavljivanje").status_code, 405)
        odgovor = self.klijent.post("/odjavljivanje", data={"csrf_token": token(self.klijent, "/korisnik")})
        self.assertEqual(odgovor.status_code, 303)
        self.assertEqual(odgovor.location, "/")
        self.assertEqual(self.klijent.get("/korisnik").location, "/prijavljivanje")

    def test_csrf(self):
        tudji = token(self.app.test_client(), "/registracija")
        for putanja in ("/registracija", "/prijavljivanje", "/odjavljivanje"):
            if putanja == "/odjavljivanje":
                self.registruj()
                self.prijavi()
            vazeci = token(self.klijent, "/korisnik" if putanja == "/odjavljivanje" else putanja)
            for podaci_tokena in ({}, {"csrf_token": vazeci+"x"}, {"csrf_token": tudji}):
                self.assertEqual(self.klijent.post(putanja, data=podaci_tokena).status_code, 400)
        self.assertEqual(self.klijent.get("/korisnik").status_code, 200)

    def test_administrator(self):
        for n in (9, 31, 10, 30):
            self.unos = podaci(n)
            self.adrese.append(self.unos["email"])
            rezultat = self.komanda()
            self.assertNotIn(self.unos["lozinka"], rezultat.output)
            if n in (9, 31):
                self.assertNotEqual(rezultat.exit_code, 0)
                self.assertIn("10 do 30", rezultat.output)
                continue
            self.assertEqual(rezultat.exit_code, 0, rezultat.output)
            self.assertNotEqual(self.komanda().exit_code, 0)
            self.prijavi("/administrator")
            odgovor = self.klijent.get("/administrator")
            self.assertEqual(odgovor.status_code, 200)
            self.assertIn(b"Administracija", odgovor.data)
            self.assertEqual(self.klijent.get("/korisnik").status_code, 403)
            self.klijent = self.app.test_client()
            with self.app.app_context():
                osoba = pronadji_korisnika(self.unos["email"])
                self.assertEqual(osoba.uloga, "ADMINISTRATOR")
                self.assertTrue(osoba.lozinka_hash.startswith("pbkdf2:sha256:600000$"))
                self.assertTrue(check_password_hash(osoba.lozinka_hash, self.unos["lozinka"]))
                db.session.delete(osoba)
                db.session.commit()

    def test_komanda_zauzet_email(self):
        self.registruj()
        self.assertNotEqual(self.komanda().exit_code, 0)
        with self.app.app_context():
            self.assertEqual(pronadji_korisnika(self.unos["email"]).uloga, "KORISNIK")
