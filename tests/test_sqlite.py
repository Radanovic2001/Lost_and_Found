"""Dodatne SQLite provere. Sve baze i kontrolni fajlovi su privremeni."""

import secrets
import time
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, local
from unittest.mock import patch

from click import ClickException
from flask import Flask
from sqlalchemy import event, inspect
from sqlalchemy.exc import IntegrityError

from app import create_app
from baza import (RAZVOJNA, TESTNA, kreiraj_tabele, normalizuj, proveri_putanju,
                  proveri_vezu, zapocni_upis)
from models import Korisnik, Prijava, db
from routes.autentifikacija import ZAUZET_EMAIL
from test_autentifikacija import podaci, token


class TestSQLite(unittest.TestCase):
    def setUp(self):
        privremeni = TemporaryDirectory()
        self.addCleanup(privremeni.cleanup)
        self.folder = Path(privremeni.name) / "instance"
        putanja = patch.object(Flask, "auto_find_instance_path", return_value=str(self.folder))
        putanja.start()
        self.addCleanup(putanja.stop)
        self.app = create_app(testiranje=True)
        self.app.secret_key = secrets.token_hex(32)
        self.radna = self.folder / RAZVOJNA
        self.testna = self.folder / TESTNA

    def pripremi(self):
        with self.app.app_context():
            kreiraj_tabele(TESTNA)
            proveri_vezu(db.session.connection(), TESTNA)

    def test_novi_folder(self):
        self.assertTrue(self.folder.is_dir())
        self.assertFalse(self.testna.exists())
        self.pripremi()
        self.assertTrue(self.testna.is_file())
        self.assertFalse(self.radna.exists())

    def test_kontrolni_fajl(self):
        self.radna.write_bytes(secrets.token_bytes(120))
        sadrzaj = self.radna.read_bytes()
        self.pripremi()
        with self.app.app_context():
            self.dodaj()
            db.session.commit()
            with self.assertRaises(ValueError):
                kreiraj_tabele(RAZVOJNA)
        self.assertEqual(self.radna.read_bytes(), sadrzaj)

    def test_cvrsta_veza(self):
        self.radna.write_bytes(b"kontrola")
        self.testna.hardlink_to(self.radna)
        self.assertTrue(self.radna.samefile(self.testna))
        with self.assertRaises(ValueError):
            self.pripremi()
        self.assertEqual(self.radna.read_bytes(), b"kontrola")

    def test_simbolicka_veza(self):
        self.radna.write_bytes(b"kontrola")
        try:
            self.testna.symlink_to(self.radna)
        except OSError as greska:
            if getattr(greska, "winerror", None) != 1314:
                raise
            self.skipTest("Windows ne dozvoljava symlink bez dodatne privilegije.")
        else:
            with self.assertRaises(ValueError):
                self.pripremi()
        self.assertEqual(self.radna.read_bytes(), b"kontrola")

    def test_promena_posle_pokretanja(self):
        self.pripremi()
        self.radna.write_bytes(b"kontrola")
        self.testna.rename(self.folder / "prethodna.db")
        self.testna.hardlink_to(self.radna)
        with self.app.app_context(), self.assertRaises(ValueError):
            db.engine.connect()
        self.assertEqual(self.radna.read_bytes(), b"kontrola")

    def test_veza_dnevnika(self):
        self.radna.write_bytes(b"kontrola")
        (self.folder / (TESTNA + "-journal")).hardlink_to(self.radna)
        with self.assertRaises(ValueError):
            proveri_putanju(self.folder, TESTNA)

    def test_pogresan_rezim(self):
        self.app.testing = False
        with self.app.app_context(), self.assertRaises(ValueError):
            db.engine.connect()
        self.assertFalse(self.radna.exists())

    def test_pogresna_adresa_pre_otvaranja(self):
        self.radna.write_bytes(b"kontrola")
        with self.app.app_context():
            # Simulacija pogrešnog URL-a u konfiguraciji pre poziva drajvera.
            self.app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + str(self.radna)
            with self.assertRaises(ValueError):
                db.engine.connect()
        self.assertFalse(self.testna.exists())
        self.assertEqual(self.radna.read_bytes(), b"kontrola")

    def test_dve_konekcije(self):
        self.pripremi()
        with self.app.app_context(), db.engine.connect() as a, db.engine.connect() as b:
            self.assertIsNot(a.connection.driver_connection, b.connection.driver_connection)
            for veza in (a, b):
                proveri_vezu(veza, TESTNA)
                self.assertEqual(veza.exec_driver_sql("PRAGMA busy_timeout").scalar(), 5000)
                self.assertEqual(veza.exec_driver_sql("PRAGMA integrity_check").scalar(), "ok")
                self.assertEqual(veza.exec_driver_sql("PRAGMA foreign_key_check").all(), [])
                self.assertEqual(veza.exec_driver_sql("SELECT normalizuj('ĐAČKA')").scalar(), "djacka")

    def test_odbij_konekciju_bez_check_ogranicenja(self):
        with self.app.app_context():
            @event.listens_for(db.engine, "do_connect")
            def iskljuci_proveru(dijalekt, zapis, argumenti, opcije):
                veza = sqlite3.connect(*argumenti, **opcije)
                self.addCleanup(veza.close)
                veza.execute("PRAGMA ignore_check_constraints = ON")
                return veza

            with self.assertRaisesRegex(ValueError, "CHECK"):
                db.engine.connect()

    def test_fizicka_sema(self):
        self.pripremi()
        with self.app.app_context():
            pregled = inspect(db.engine)
            imena = pregled.get_table_names()
            self.assertEqual(set(imena), set(db.metadata.tables))
            self.assertEqual(sum(len(pregled.get_columns(t)) for t in imena), 53)
            self.assertEqual(sum(len(pregled.get_foreign_keys(t)) for t in imena), 13)
            self.assertEqual(sum(len(pregled.get_unique_constraints(t)) for t in imena), 3)
            for t in imena:
                self.assertEqual(pregled.get_pk_constraint(t)["constrained_columns"],
                                 list(db.metadata.tables[t].primary_key.columns.keys()))
            self.assertEqual(sum(t.dialect_options["sqlite"]["autoincrement"]
                                 for t in db.metadata.tables.values()), 7)

    def test_init_db_ne_migrira_postojecu_tabelu(self):
        with self.app.app_context(), db.engine.begin() as veza:
            proveri_vezu(veza, TESTNA)
            # Dodatna kolona je validno odstupanje koje init-db ne menja.
            db.metadata.create_all(veza)
            veza.exec_driver_sql("ALTER TABLE KORISNIK ADD COLUMN dodatna TEXT")
        self.pripremi()
        with self.app.app_context():
            self.assertIn("dodatna", {c["name"] for c in inspect(db.engine).get_columns("KORISNIK")})
            self.assertEqual(set(inspect(db.engine).get_table_names()), set(db.metadata.tables))

    def test_direct_sql_prolazi_formsku_validaciju(self):
        self.pripremi()
        with self.app.app_context():
            self.dodaj()
            veza = db.session.connection()
            # Forme proveravaju dužinu i datum; SQLite model ih više ne proverava.
            veza.exec_driver_sql("UPDATE PRIJAVA SET naziv_predmeta=?", ("a" * 151,))
            veza.exec_driver_sql("UPDATE PRIJAVA SET datum_dogadjaja=?", ("2023-02-29",))
            zapis = veza.exec_driver_sql(
                "SELECT naziv_predmeta, datum_dogadjaja FROM PRIJAVA").one()
            self.assertEqual(len(zapis.naziv_predmeta), 151)
            self.assertEqual(zapis.datum_dogadjaja, "2023-02-29")
            with self.assertRaises(IntegrityError):
                veza.exec_driver_sql("UPDATE PRIJAVA SET status_prijave='NEPOSTOJECI'")
            db.session.rollback()

    def dodaj(self):
        osoba = Korisnik(ime="Ana", prezime="Probno", telefon="0601111111",
                         email="proba@example.org", lozinka_hash="nevažeći")
        p = Prijava(korisnik=osoba, tip_prijave="GUBITAK", naziv_predmeta="Đačka knjižica",
                    mesto_dogadjaja="Škola", vrsta_predmeta="Dokumenta",
                    opis_predmeta="Privatni detalji", datum_dogadjaja=date.today())
        db.session.add(p)
        db.session.flush()
        return osoba, p

    def test_trajnost_i_ponovno_kreiranje(self):
        self.pripremi()
        with self.app.app_context():
            osoba, p = self.dodaj()
            broj = p.prijava_id
            db.session.commit()
        with create_app(testiranje=True).app_context():
            kreiraj_tabele(TESTNA)
            self.assertEqual(db.session.get(Prijava, broj).naziv_predmeta, "Đačka knjižica")

    def test_stara_sesija_i_broj_prijave(self):
        self.pripremi()
        klijent = self.app.test_client()
        with self.app.app_context():
            osoba, prijava = self.dodaj()
            stari, broj = osoba.korisnik_id, prijava.prijava_id
            db.session.commit()
            db.session.delete(prijava)
            db.session.flush()
            db.session.delete(osoba)
            db.session.commit()
            nova, zapis = self.dodaj()
            self.assertGreater(nova.korisnik_id, stari)
            self.assertGreater(zapis.prijava_id, broj)
            db.session.commit()
        with klijent.session_transaction() as sesija:
            sesija.update(korisnik_id=stari, aktivnost=int(time.time()))
        self.assertEqual(klijent.get("/korisnik").location, "/prijavljivanje")

    def test_email_velicina_slova(self):
        self.pripremi()
        with self.app.app_context():
            self.dodaj()
            with self.assertRaises(IntegrityError) as greska:
                db.session.connection().exec_driver_sql(
                    "INSERT INTO KORISNIK (ime,prezime,telefon,email,lozinka_hash) "
                    "SELECT ime,prezime,telefon,upper(email),lozinka_hash FROM KORISNIK")
            self.assertEqual(greska.exception.orig.sqlite_errorcode, sqlite3.SQLITE_CONSTRAINT_UNIQUE)

    def test_normalizacija(self):
        for unos in ("Đačka", "ĐAČKA", "Djacka", "Djac\u030cka"):
            self.assertEqual(normalizuj(unos), "djacka")
        self.assertEqual(normalizuj("ŠŽĆČ"), "szcc")
        self.assertIsNone(normalizuj(None))

    def test_unicode_pretraga(self):
        self.pripremi()
        with self.app.app_context():
            osoba, p = self.dodaj()
            broj = osoba.korisnik_id
            db.session.commit()
        klijent = self.app.test_client()
        with klijent.session_transaction() as sesija:
            sesija.update(korisnik_id=broj, aktivnost=int(time.time()))
        for naziv in ("đAČKa", "DJACKA", "djac\u030cka"):
            html = klijent.get("/prijave/pretraga", query_string=dict(naziv=naziv, mesto="skola")).text
            self.assertIn("Ukupno rezultata · 1", html)

    def test_privatnost_normalizacije(self):
        self.pripremi()
        with self.app.app_context():
            osoba, p = self.dodaj()
            p.naziv_predmeta = "Šifra ＡＮＡ Pro\u200bbno"
            p.mesto_dogadjaja = "Tajno ０６０１２３４５"
            broj = osoba.korisnik_id
            db.session.commit()
        klijent = self.app.test_client()
        with klijent.session_transaction() as sesija:
            sesija.update(korisnik_id=broj, aktivnost=int(time.time()))
        for polje, tekst in (("naziv", "sifra"), ("naziv", "ŠI"), ("mesto", "tajno"), ("mesto", "060")):
            odgovor = klijent.get("/prijave/pretraga", query_string={polje: tekst})
            self.assertIn("Ukupno rezultata · 0", odgovor.text)
            self.assertNotIn("Sledeća", odgovor.text)

    def test_citanje_tokom_upisa(self):
        self.pripremi()
        with self.app.app_context():
            zapocni_upis()
            self.dodaj()
            with db.engine.connect() as veza:
                self.assertEqual(veza.exec_driver_sql("SELECT count(*) FROM KORISNIK").scalar(), 0)
            db.session.rollback()

    def test_ponovna_provera_uloge(self):
        self.pripremi()
        with self.app.app_context():
            osoba, p = self.dodaj()
            broj = osoba.korisnik_id
            db.session.commit()
        klijent = self.app.test_client()
        with klijent.session_transaction() as sesija:
            sesija.update(korisnik_id=broj, aktivnost=int(time.time()))
        csrf = token(klijent, "/korisnik")

        def promena_uloge():
            db.session.remove()
            with self.app.app_context():
                proveri_vezu(db.session.connection(), TESTNA)
                db.session.get(Korisnik, broj).uloga = "ADMINISTRATOR"
                db.session.commit()
            zapocni_upis()

        with patch("routes.autentifikacija.zapocni_upis", side_effect=promena_uloge):
            odgovor = klijent.post("/prijave/gubitak", data=dict(
                csrf_token=csrf, vrsta_predmeta="Ostalo", naziv_predmeta="Ključ",
                mesto_dogadjaja="Park", opis_predmeta="Probni opis predmeta",
                datum_dogadjaja=str(date.today())))
            self.assertEqual(odgovor.status_code, 403)
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Prijava.prijava_id))), 1)

    def test_nepotvrdjene_izmene(self):
        self.pripremi()
        with self.app.app_context():
            db.session.add(Korisnik(ime="Proba"))
            with self.assertRaises(RuntimeError):
                zapocni_upis()

    def istovremeno(self, radnja):
        self.pripremi()
        susret = Barrier(2, timeout=10)
        konekcije = []
        with self.app.app_context():
            motor = db.engine

        def pre_sql(veza, kursor, sql, parametri, kontekst, vise):
            if sql == "BEGIN IMMEDIATE":
                konekcije.append(veza.connection.driver_connection)
                susret.wait()

        event.listen(motor, "before_cursor_execute", pre_sql)
        try:
            with ThreadPoolExecutor(max_workers=2) as niti:
                rezultati = list(niti.map(radnja, (1, 2)))
        finally:
            event.remove(motor, "before_cursor_execute", pre_sql)
        self.assertEqual(len(konekcije), 2)
        self.assertIsNot(konekcije[0], konekcije[1])
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Korisnik.korisnik_id))), 1)
        return rezultati

    def test_paralelna_registracija(self):
        unos = podaci()

        def registruj(broj):
            klijent = self.app.test_client()
            odgovor = klijent.post("/registracija", data=dict(unos, csrf_token=token(klijent, "/registracija")))
            if odgovor.status_code == 200:
                self.assertIn(ZAUZET_EMAIL, odgovor.text)
            return odgovor.status_code

        self.assertCountEqual(self.istovremeno(registruj), [303, 200])

    def test_paralelni_administratori(self):
        # Click-ov testni terminal deli standardni ulaz. Svaka nit dobija svoj niz odgovora.
        ulaz = local()

        def administrator(broj):
            ulaz.odgovori = iter(podaci().values())
            with self.app.app_context():
                try:
                    komanda = self.app.cli.commands["kreiraj-administratora"]
                    komanda.main(args=[], standalone_mode=False)
                except ClickException as greska:
                    return str(greska)
                return "uspeh"

        with patch("app.prompt", side_effect=lambda *a, **k: next(ulaz.odgovori)):
            self.assertCountEqual(self.istovremeno(administrator), ["uspeh", "Administrator već postoji."])
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(Korisnik.uloga)), "ADMINISTRATOR")
