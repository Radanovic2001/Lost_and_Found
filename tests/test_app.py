import os
import secrets
import unittest
from unittest.mock import patch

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
        with patch.dict(os.environ):
            os.environ.pop("SECRET_KEY", None)
            self.assertIsNone(create_app(testiranje=True).secret_key)
            kljuc = secrets.token_hex(32)
            os.environ["SECRET_KEY"] = kljuc
            self.assertEqual(create_app(testiranje=True).secret_key, kljuc)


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
