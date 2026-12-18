import os
import secrets
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

from click import ClickException
from flask import redirect, url_for
from flask_wtf.csrf import generate_csrf

from app import create_app


class TestAplikacije(unittest.TestCase):
    def setUp(self):
        self.app = create_app(testiranje=True)
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def test_kreiranje(self):
        self.assertIn("main", self.app.blueprints)
        self.assertFalse(self.app.debug)

    def test_pocetna(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_sadrzaj(self):
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn("Lost &amp; Found", html)
        self.assertIn('id="koraci"', html)

    def test_css(self):
        odgovor = self.client.get("/static/css/style.css")
        self.addCleanup(odgovor.close)
        self.assertEqual(odgovor.status_code, 200)
        self.assertEqual(odgovor.mimetype, "text/css")

    def test_nepoznata_adresa(self):
        self.assertEqual(self.client.get("/ne-postoji").status_code, 404)

    def test_poruka_404(self):
        html = self.client.get("/ne-postoji").get_data(as_text=True)
        self.assertIn("Stranica nije pronađena", html)

    def test_greska_500(self):
        # Samo u testu simuliramo kvar i prepuštamo obradu greške Flask-u.
        self.app.config["PROPAGATE_EXCEPTIONS"] = False

        @self.app.get("/kvar")
        def kvar():
            raise RuntimeError("Interni detalji")

        with self.assertLogs(self.app.logger, level="ERROR"):
            odgovor = self.client.get("/kvar")
        self.assertEqual(odgovor.status_code, 500)
        html = odgovor.get_data(as_text=True)
        self.assertIn("Došlo je do greške na serveru", html)
        self.assertNotIn("Interni detalji", html)

    def test_nedozvoljena_metoda(self):
        self.assertEqual(self.client.post("/").status_code, 405)

    def test_tajni_kljuc(self):
        with (TemporaryDirectory() as folder,
              patch("flask.Flask.auto_find_instance_path", return_value=folder),
              patch.dict(os.environ, clear=True)):
            self.assertTrue(create_app().secret_key)
            kljuc = secrets.token_hex(32)
            os.environ["SECRET_KEY"] = kljuc
            self.assertTrue(create_app().secret_key == kljuc)


class TestKonfiguracije(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.fajl = Path(folder) / "konfiguracija.json"
        self.enterContext(patch("flask.Flask.auto_find_instance_path", return_value=folder))
        self.enterContext(patch.dict(os.environ, clear=True))

    def test_prvo_pokretanje_i_trajnost(self):
        app = create_app()
        kod = app.config["ADMIN_REGISTRATION_CODE"]
        self.assertTrue(len(kod) == 16 and kod.isascii() and kod.isalnum())
        self.assertTrue(len(app.secret_key) == 64 and kod != app.secret_key)
        zapis = self.fajl.read_bytes()
        with patch("konfiguracija.nove_vrednosti", side_effect=AssertionError):
            druga = create_app()
        self.assertTrue(app.secret_key == druga.secret_key)
        self.assertTrue(kod == druga.config["ADMIN_REGISTRATION_CODE"])
        self.assertTrue(zapis == self.fajl.read_bytes())
        html = druga.test_client().get("/registracija").text
        self.assertTrue(kod not in html and app.secret_key not in html)

    def test_prioritet_i_iskljucivanje(self):
        os.environ.update(SECRET_KEY=secrets.token_hex(32), ADMIN_REGISTRATION_CODE=secrets.token_hex(8))
        app = create_app()
        for ime in ("SECRET_KEY", "ADMIN_REGISTRATION_CODE"):
            self.assertTrue(app.config[ime] == os.environ[ime])
            self.assertTrue(app.config[ime] not in self.fajl.read_text())
        os.environ["ADMIN_REGISTRATION_ENABLED"] = "0"
        self.assertFalse(create_app().config["ADMIN_REGISTRATION_CODE"])
        os.environ.clear()
        self.assertTrue(create_app().config["ADMIN_REGISTRATION_CODE"])

    def test_izolacija(self):
        proba = create_app(testiranje=True)
        self.assertFalse(self.fajl.exists())
        razvoj = create_app()
        for ime in ("SECRET_KEY", "ADMIN_REGISTRATION_CODE"):
            os.environ[ime] = razvoj.config[ime]
        druga = create_app(testiranje=True)
        for ime in ("SECRET_KEY", "ADMIN_REGISTRATION_CODE"):
            self.assertTrue(len({a.config[ime] for a in (razvoj, proba, druga)}) == 3)

    def test_ostecenje(self):
        for tekst in ("", "{", "[]", "{}", '{"SECRET_KEY": 1}', '{"SECRET_KEY":"x","ADMIN_REGISTRATION_CODE":null}'):
            self.fajl.write_text(tekst)
            with self.assertRaises(ClickException):
                create_app()
            self.assertEqual(self.fajl.read_text(), tekst)

    def test_necitljiv_fajl(self):
        create_app()
        zapis = self.fajl.read_bytes()
        with patch.object(Path, "read_text", side_effect=PermissionError), self.assertRaises(ClickException):
            create_app()
        self.assertTrue(zapis == self.fajl.read_bytes())

    def test_istovremeno_pokretanje(self):
        from konfiguracija import nove_vrednosti
        spremni = Barrier(4, timeout=10)

        def generisi():
            spremni.wait()
            return nove_vrednosti()

        with patch("konfiguracija.nove_vrednosti", side_effect=generisi), ThreadPoolExecutor(4) as niti:
            zadaci = [niti.submit(create_app) for _ in range(4)]
            aplikacije = [zadatak.result() for zadatak in zadaci]
        for ime in ("SECRET_KEY", "ADMIN_REGISTRATION_CODE"):
            self.assertEqual(len({a.config[ime] for a in aplikacije}), 1)
        self.assertEqual(list(self.fajl.parent.iterdir()), [self.fajl])


class TestCSRF(unittest.TestCase):
    def setUp(self):
        app = create_app(testiranje=True)
        app.config.update(TESTING=True, SECRET_KEY=secrets.token_hex(32))
        self.client = app.test_client()

        # Ove rute postoje samo u testu dok aplikacija još nema obrasce.
        @app.get("/token")
        def token():
            return generate_csrf()

        @app.post("/obrazac")
        def obrazac():
            return redirect(url_for("main.pocetna"), code=303)

    def test_bez_tokena(self):
        odgovor = self.client.post("/obrazac")
        self.assertEqual(odgovor.status_code, 400)
        self.assertIn("Slanje obrasca nije uspelo", odgovor.get_data(as_text=True))

    def test_izmenjen_token(self):
        token = self.client.get("/token").get_data(as_text=True)
        odgovor = self.client.post("/obrazac", data={"csrf_token": token + "x"})
        self.assertEqual(odgovor.status_code, 400)

    def test_ispravan_token(self):
        token = self.client.get("/token").get_data(as_text=True)
        odgovor = self.client.post("/obrazac", data={"csrf_token": token})
        self.assertEqual(odgovor.status_code, 303)
        self.assertEqual(odgovor.location, "/")
