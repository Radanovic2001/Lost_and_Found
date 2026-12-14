import os
import re
import secrets
import time
import unittest
from datetime import date, timedelta
from unittest.mock import patch

from sqlalchemy.exc import SQLAlchemyError

from app import create_app
from baza import TESTNA, kreiraj_tabele, proveri_vezu
from models import Korisnik, Podudarnost, Prijava, db
from routes.prijave import KATEGORIJE


class TestPrijava(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.getenv("DB_TEST_NAME"):
            raise unittest.SkipTest("Potrebna je lost_and_found_test.")
        cls.app = create_app(testiranje=True)
        cls.app.secret_key = secrets.token_hex(32)
        with cls.app.app_context():
            kreiraj_tabele(TESTNA)

    def setUp(self):
        self.unos = dict(vrsta_predmeta="Ključevi", naziv_predmeta="Plavi ključevi",
                         opis_predmeta="Dva metalna ključa", mesto_dogadjaja="Čitaonica",
                         datum_dogadjaja=date.today().isoformat())
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            osobe = []
            for ime, uloga in (("Ana", "KORISNIK"), ("Iva", "KORISNIK"), ("Una", "ADMINISTRATOR")):
                osoba = Korisnik(ime=ime, prezime="Primer", uloga=uloga, telefon="0600000000",
                                 email=secrets.token_hex(12) + "@example.org", lozinka_hash="nevažeći")
                db.session.add(osoba)
                osobe.append(osoba)
            db.session.flush()
            self.ids = [o.korisnik_id for o in osobe]
            db.session.commit()
        self.addCleanup(self.ocisti)
        self.ana, self.iva, self.admin = self.ids
        self.pristup(self.ana)

    def ocisti(self):
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            db.session.execute(db.delete(Podudarnost).where(Podudarnost.korisnik_id == self.admin))
            db.session.execute(db.delete(Prijava).where(Prijava.korisnik_id.in_(self.ids)))
            db.session.execute(db.delete(Korisnik).where(Korisnik.korisnik_id.in_(self.ids)))
            db.session.commit()

    def pristup(self, broj):
        self.klijent = self.app.test_client()
        with self.klijent.session_transaction() as sesija:
            sesija.update(korisnik_id=broj, aktivnost=int(time.time()))
        html = self.klijent.get("/administrator" if broj == self.admin else "/korisnik").text
        self.token = re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)

    def posalji(self, putanja, **izmene):
        return self.klijent.post(putanja, data={**self.unos, **izmene, "csrf_token": self.token})

    def nova(self, tip="gubitak", **izmene):
        odgovor = self.posalji("/prijave/" + tip, **izmene)
        self.assertEqual(odgovor.status_code, 303)
        return int(odgovor.location.split("/")[-1])

    def procitaj(self, broj):
        with self.app.app_context():
            return db.session.get(Prijava, broj)

    def test_tipovi_i_zasticena_polja(self):
        for tip in ("gubitak", "pronalazak"):
            broj = self.nova(tip, korisnik_id=self.iva, prijava_id=-9, tip_prijave="POGRESNO",
                             datum_prijave="2000-01-01", status_prijave="ZATVORENA")
            p = self.procitaj(broj)
            self.assertEqual((p.korisnik_id, p.tip_prijave, p.status_prijave, p.datum_prijave.date()),
                             (self.ana, tip.upper(), "AKTIVNA", date.today()))
            self.assertGreater(broj, 0)
            self.assertEqual(p.datum_dogadjaja, date.today())

    def test_datumi(self):
        for tip in ("gubitak", "pronalazak"):
            html = self.klijent.get("/prijave/" + tip).text
            self.assertIn(f'value="{date.today()}"', html)
        for dan in ("1000-01-01", "2024-02-29", str(date.today() - timedelta(days=1))):
            self.assertEqual(str(self.procitaj(self.nova(datum_dogadjaja=dan)).datum_dogadjaja), dan)
        for dan in ("", "0999-12-31", "2023-02-29", "20240101", "tekst", str(date.today() + timedelta(days=1))):
            self.assertEqual(self.posalji("/prijave/gubitak", datum_dogadjaja=dan).status_code, 422)

    def test_granice_i_razmaci(self):
        for polje, minimum, maksimum in (("naziv_predmeta", 3, 150), ("opis_predmeta", 10, 2000),
                                        ("mesto_dogadjaja", 2, 200)):
            for n in (minimum, maksimum):
                broj = self.nova(**{polje: "  " + "č" * n + " "})
                self.assertEqual(getattr(self.procitaj(broj), polje), "č" * n)
            for n in (minimum - 1, maksimum + 1):
                self.assertEqual(self.posalji("/prijave/pronalazak", **{polje: "a"*n}).status_code, 422)

    def test_neispravna_polja(self):
        for polje in self.unos:
            unos = self.unos.copy()
            del unos[polje]
            unos["csrf_token"] = self.token
            self.assertEqual(self.klijent.post("/prijave/gubitak", data=unos).status_code, 422)
            self.assertEqual(self.posalji("/prijave/gubitak", **{polje: "   "}).status_code, 422)
        odgovor = self.posalji("/prijave/gubitak", vrsta_predmeta="Nepoznata")
        self.assertEqual(odgovor.status_code, 422)
        self.assertIn("Plavi ključevi", odgovor.text)
        self.assertIn("Još nemate prijava", self.klijent.get("/prijave/moje").text)
        self.assertTrue(all(len(k) <= 100 for k in KATEGORIJE))

    def test_lista_i_detalji(self):
        a = self.nova(naziv_predmeta="<script>test</script>")
        b = self.nova("pronalazak")
        html = self.klijent.get("/prijave/moje").text
        self.assertLess(html.index(f"#{b}"), html.index(f"#{a}"))
        self.assertIn("Pronađen predmet", html)
        for prikaz in (html, self.klijent.get(f"/prijave/{a}").text):
            self.assertIn(f"#{a}", prikaz)
            self.assertIn("&lt;script&gt;", prikaz)
            self.assertNotIn("GUBITAK", prikaz)
        self.pristup(self.iva)
        self.assertNotIn("Plavi ključevi", self.klijent.get("/prijave/moje").text)
        self.pristup(self.admin)
        for putanja in ("/administrator/prijave", f"/prijave/{a}"):
            prikaz = self.klijent.get(putanja).text
            self.assertIn(f"#{a}", prikaz)
            self.assertIn("Ana Primer", prikaz)
            self.assertNotIn("@example.org", prikaz)
            self.assertNotIn("0600000000", prikaz)
            self.assertNotIn("/brisanje", prikaz)

    def test_izmena(self):
        broj = self.nova()
        putanja = f"/prijave/{broj}/izmena"
        pre = self.procitaj(broj)
        self.assertIn(pre.naziv_predmeta, self.klijent.get(putanja).text)
        self.assertEqual(self.posalji(putanja, naziv_predmeta="x").status_code, 422)
        self.assertEqual(self.procitaj(broj).naziv_predmeta, pre.naziv_predmeta)
        odgovor = self.posalji(putanja, naziv_predmeta="Novčanik", vrsta_predmeta="Novčanici",
                               opis_predmeta="Crna koža sa šarom", mesto_dogadjaja="Park",
                               datum_dogadjaja="2020-01-01", tip_prijave="PRONALAZAK",
                               korisnik_id=self.iva, prijava_id=-1, status_prijave="ZATVORENA",
                               datum_prijave="2001-02-03")
        self.assertEqual(odgovor.status_code, 303)
        posle = self.procitaj(broj)
        for polje in ("tip_prijave", "korisnik_id", "prijava_id", "status_prijave", "datum_prijave"):
            self.assertEqual(getattr(pre, polje), getattr(posle, polje))
        for polje in self.unos:
            self.assertNotEqual(getattr(pre, polje), getattr(posle, polje))

    def test_brisanje(self):
        broj = self.nova()
        drugi = self.nova()
        putanja = f"/prijave/{broj}/brisanje"
        self.assertIn("Odustani", self.klijent.get(putanja).text)
        self.assertEqual(self.posalji(putanja).status_code, 422)
        self.assertEqual(self.posalji(putanja, potvrda="ne").status_code, 422)
        self.assertIsNotNone(self.procitaj(broj))
        self.assertEqual(self.posalji(putanja, potvrda="da").status_code, 303)
        self.assertIsNone(self.procitaj(broj))
        self.assertIsNotNone(self.procitaj(drugi))
        self.assertEqual(self.posalji(putanja, potvrda="da").status_code, 404)
        self.assertEqual(self.klijent.get(f"/prijave/{broj}").status_code, 404)

    def test_ovlascenja(self):
        broj = self.nova()
        detalji = f"/prijave/{broj}"
        self.assertEqual(self.klijent.get("/administrator/prijave").status_code, 403)
        self.pristup(self.iva)
        self.assertEqual(self.klijent.get(detalji).status_code, 403)
        for osoba in (self.iva, self.admin):
            self.pristup(osoba)
            for radnja in ("/izmena", "/brisanje"):
                self.assertEqual(self.klijent.get(detalji+radnja).status_code, 403)
                self.assertEqual(self.posalji(detalji+radnja, potvrda="da").status_code, 403)
        for putanja in ("/prijave/gubitak", "/prijave/pronalazak"):
            self.assertEqual(self.posalji(putanja).status_code, 403)
        self.assertEqual(self.klijent.get("/prijave/moje").status_code, 403)
        self.assertIsNotNone(self.procitaj(broj))

    def test_gost_i_istek(self):
        gost = self.app.test_client()
        for putanja in ("/prijave/moje", "/administrator/prijave", "/prijave/1", "/prijave/1/izmena",
                        "/prijave/1/brisanje", "/prijave/gubitak", "/prijave/pronalazak"):
            self.assertEqual(gost.get(putanja).location, "/prijavljivanje")
        with self.klijent.session_transaction() as sesija:
            sesija["aktivnost"] -= 3600
        self.assertEqual(self.klijent.get("/prijave/moje").location, "/prijavljivanje")

    def test_csrf(self):
        broj = self.nova()
        tudji = self.token
        self.pristup(self.ana)
        for putanja in ("/prijave/gubitak", "/prijave/pronalazak",
                        f"/prijave/{broj}/izmena", f"/prijave/{broj}/brisanje"):
            for podaci in ({}, {"csrf_token": "x"}, {"csrf_token": tudji}):
                odgovor = self.klijent.post(putanja, data={**self.unos, **podaci, "potvrda": "da"})
                self.assertEqual(odgovor.status_code, 400)
        self.assertIsNotNone(self.procitaj(broj))

    def proveri_zabranu(self, broj):
        for radnja in ("izmena", "brisanje"):
            putanja = f"/prijave/{broj}/{radnja}"
            self.assertEqual(self.posalji(putanja, potvrda="da", naziv_predmeta="Novo").status_code, 409)
            self.assertEqual(self.klijent.get(putanja).status_code, 409)
            self.assertNotIn(putanja, self.klijent.get("/prijave/moje").text)
        self.assertEqual(self.procitaj(broj).naziv_predmeta, self.unos["naziv_predmeta"])

    def test_neaktivne(self):
        broj = self.nova()
        for status in ("ZATVORENA", "U_PROCESU_PREUZIMANJA"):
            with self.app.app_context():
                proveri_vezu(db.session.connection(), TESTNA)
                db.session.get(Prijava, broj).status_prijave = status
                db.session.commit()
            self.proveri_zabranu(broj)

    def test_oba_kljuca_i_naknadna_podudarnost(self):
        a = self.nova()
        self.assertEqual(self.klijent.get(f"/prijave/{a}/izmena").status_code, 200)
        self.pristup(self.iva)
        b = self.nova("pronalazak")
        self.assertEqual(self.klijent.get(f"/prijave/{b}/brisanje").status_code, 200)
        for status in ("POTENCIJALNA", "ODBIJENA", "POTVRDJENA"):
            with self.app.app_context():
                proveri_vezu(db.session.connection(), TESTNA)
                par = db.session.scalar(db.select(Podudarnost).where(Podudarnost.izgubljena_prijava_id == a))
                if par is None:
                    par = Podudarnost(izgubljena_prijava_id=a, pronadjena_prijava_id=b, korisnik_id=self.admin)
                    db.session.add(par)
                par.status_podudarnosti = status
                db.session.commit()
            self.pristup(self.ana)
            self.proveri_zabranu(a)
            self.pristup(self.iva)
            self.proveri_zabranu(b)

    def test_rollback(self):
        broj = self.nova()
        for putanja in ("/prijave/gubitak", f"/prijave/{broj}/izmena", f"/prijave/{broj}/brisanje"):
            with patch.object(db.session, "commit", side_effect=SQLAlchemyError()), \
                    patch.object(db.session, "rollback", wraps=db.session.rollback) as ponisti:
                odgovor = self.posalji(putanja, potvrda="da", naziv_predmeta="Novo")
                self.assertEqual(odgovor.status_code, 503)
                ponisti.assert_called_once()
            self.assertEqual(self.procitaj(broj).naziv_predmeta, self.unos["naziv_predmeta"])
        self.assertNotIn("Novo", self.klijent.get("/prijave/moje").text)
