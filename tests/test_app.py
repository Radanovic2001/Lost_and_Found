import os
import secrets
import unittest
from unittest.mock import patch

from app import create_app


class TestAplikacije(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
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
            self.assertIsNone(create_app().secret_key)
            kljuc = secrets.token_hex(32)
            os.environ["SECRET_KEY"] = kljuc
            self.assertEqual(create_app().secret_key, kljuc)
