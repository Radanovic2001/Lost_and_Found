import os
import re
import secrets
import time
import unittest
from datetime import date, timedelta

from app import create_app
from baza import TESTNA, kreiraj_tabele, proveri_vezu
from models import Korisnik, Podudarnost, Prijava, Zahtev, db

PRETRAGA = "/prijave/pretraga"


class ProbniPodaci(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.getenv("DB_TEST_NAME"):
            raise unittest.SkipTest("Potrebna je lost_and_found_test.")
        cls.app = create_app(testiranje=True)
        cls.app.secret_key = secrets.token_hex(32)
        with cls.app.app_context():
            kreiraj_tabele(TESTNA)

    def setUp(self):
        self.oznaka = "Proba" + secrets.token_hex(5).translate(str.maketrans("0123456789", "ghijklmnop"))
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            osobe = []
            for ime in ("Ana", "Iva", "Mila", "Admin", "Drugi"):
                osoba = Korisnik(ime=ime, prezime="Probno", telefon="0601119988",
                                 email=secrets.token_hex(12) + "@example.org", lozinka_hash="nevažeći",
                                 uloga="KORISNIK" if len(osobe) < 3 else "ADMINISTRATOR")
                db.session.add(osoba)
                osobe.append(osoba)
            db.session.flush()
            self.ids = [o.korisnik_id for o in osobe]
            db.session.commit()
        self.ana, self.iva, self.mila, self.admin, self.drugi = self.ids
        self.addCleanup(self.ocisti)
        self.a = self.nova(self.ana)
        self.b = self.nova(self.iva, "PRONALAZAK")
        self.korisnik, self.token = self.pristup(self.ana)
        self.upravnik, self.csrf = self.pristup(self.admin)

    def nova(self, vlasnik, tip="GUBITAK", **izmene):
        podaci = dict(korisnik_id=vlasnik, tip_prijave=tip, naziv_predmeta=self.oznaka + " Časovnik",
                      vrsta_predmeta="Nakit i satovi", mesto_dogadjaja="Čitaonica",
                      datum_dogadjaja=date(2024, 2, 29), opis_predmeta="Skriveni detalj na poleđini")
        podaci.update(izmene)
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            p = Prijava(**podaci)
            db.session.add(p)
            db.session.commit()
            return p.prijava_id

    def pristup(self, broj):
        klijent = self.app.test_client()
        with klijent.session_transaction() as sesija:
            sesija.update(korisnik_id=broj, aktivnost=int(time.time()))
        html = klijent.get("/administrator" if broj in (self.admin, self.drugi) else "/korisnik").text
        return klijent, re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)

    def ocisti(self):
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            admini = [self.admin, self.drugi]
            parovi = db.select(Podudarnost.podudarnost_id).where(Podudarnost.korisnik_id.in_(admini))
            db.session.execute(db.delete(Zahtev).where(Zahtev.podudarnost_id.in_(parovi)))
            db.session.execute(db.delete(Podudarnost).where(Podudarnost.korisnik_id.in_(admini)))
            db.session.execute(db.delete(Prijava).where(Prijava.korisnik_id.in_(self.ids)))
            db.session.execute(db.delete(Korisnik).where(Korisnik.korisnik_id.in_(self.ids)))
            db.session.commit()


class TestPretrage(ProbniPodaci):
    def trazi(self, **parametri):
        odgovor = self.korisnik.get(PRETRAGA, query_string=parametri)
        self.assertEqual(odgovor.status_code, 200)
        return odgovor.text

    def test_bez_filtera(self):
        self.assertIn("Aktivne prijave", self.trazi())

    def test_broj(self):
        for broj in (str(self.b), f"#{self.b}"):
            html = self.trazi(broj=broj)
            self.assertIn(f"Prijava #{self.b}<", html)
            self.assertNotIn(f"Prijava #{self.a}<", html)

    def test_prazno(self):
        self.assertIn("Nema aktivnih", self.trazi(broj="2147483647", naziv=self.oznaka))

    def test_tekst(self):
        html = self.trazi(naziv=self.oznaka.lower() + " čas", mesto="ITAON")
        self.assertIn(f"Prijava #{self.a}<", html)
        self.assertIn(f"Prijava #{self.b}<", html)

    def test_literali(self):
        for znak in ("%","_","/"):
            broj = self.nova(self.ana, naziv_predmeta=self.oznaka + znak + " Sat")
            html = self.trazi(naziv=self.oznaka + znak)
            self.assertIn(f"Prijava #{broj}<", html)
            self.assertNotIn(f"Prijava #{self.a}<", html)

    def test_kombinacija(self):
        html = self.trazi(naziv=self.oznaka, tip="PRONALAZAK", kategorija="Nakit i satovi",
                          mesto="Čita", od="2024-02-29", do="2024-02-29")
        self.assertIn(f"Prijava #{self.b}<", html)
        self.assertNotIn(f"Prijava #{self.a}<", html)
        for kriterijum in (dict(od="2024-03-01"), dict(do="2024-02-28"), dict(kategorija="Ostalo")):
            self.assertIn("Nema aktivnih", self.trazi(naziv=self.oznaka, **kriterijum))

    def test_granice(self):
        self.trazi(naziv="č"*150, mesto="ž"*200, od="1000-01-01", do=str(date.today()))
        for f in (dict(broj="0"), dict(broj="-1"), dict(broj="2147483648"), dict(broj="x"),
                  dict(tip="sve"), dict(kategorija="x"), dict(naziv="a"*151), dict(mesto="b"*201),
                  dict(od="2025-02-29"), dict(do=str(date.today()+timedelta(days=1))),
                  dict(od="2020-05-01", do="2019-10-01")):
            with self.subTest(f=f):
                self.assertEqual(self.korisnik.get(PRETRAGA, query_string=f).status_code, 422)

    def test_statusi(self):
        for status in ("ZATVORENA", "U_PROCESU_PREUZIMANJA"):
            broj = self.nova(self.iva, status_prijave=status)
            self.assertIn("Nema aktivnih", self.trazi(broj=broj, status=status))
            html = self.upravnik.get("/administrator/prijave", query_string=dict(broj=broj, status=status)).text
            self.assertIn(f"#{broj}<", html)
        self.assertEqual(self.upravnik.get("/administrator/prijave?status=X").status_code, 422)

    def test_privatnost(self):
        html = self.trazi(broj=self.b)
        for podatak in ("Iva Probno", "0601119988", "@example.org", "Skriveni detalj", "korisnik_id"):
            self.assertNotIn(podatak, html)
        self.assertEqual(self.korisnik.get(f"/prijave/{self.b}").status_code, 403)

    def test_skriveni_unos(self):
        for tekst in ("tajno@example.org", "tajno 060 12-34-56", "tajno Iva Probno", "tajno www.proba.rs"):
            broj = self.nova(self.iva, naziv_predmeta=tekst, mesto_dogadjaja=tekst)
            html = self.trazi(broj=broj)
            self.assertNotIn("tajno", html)
            self.assertIn("Naziv je skriven", html)
            self.assertIn("Mesto je skriveno", html)
            for polje in ("naziv", "mesto"):
                self.assertIn("Ukupno rezultata · 0", self.trazi(broj=broj, **{polje:"tajno"}))

    def test_stara_kategorija(self):
        broj = self.nova(self.iva, vrsta_predmeta="Neprikazana kategorija")
        html = self.trazi(broj=broj, kategorija="Ostalo")
        self.assertIn(f"Prijava #{broj}<", html)
        self.assertNotIn("Neprikazana kategorija", html)

    def test_kontakt_u_obrascu(self):
        for polje in ("naziv_predmeta", "mesto_dogadjaja"):
            odgovor = self.korisnik.post("/prijave/gubitak", data={polje:"Sat 061/333-444", "csrf_token":self.token})
            self.assertEqual(odgovor.status_code, 422)
            self.assertIn("Izostavite kontakt podatke", odgovor.text)

    def test_stranice(self):
        for n in ("0","-1","x"):
            self.assertEqual(self.korisnik.get(PRETRAGA+"?strana="+n).status_code, 400)
        self.assertEqual(self.korisnik.get(PRETRAGA+"?strana=2&naziv="+self.oznaka).status_code, 404)
        for _ in range(15):
            self.nova(self.ana)
        prva = self.trazi(naziv=self.oznaka)
        druga = self.trazi(naziv=self.oznaka, strana=2)
        self.assertIn("naziv="+self.oznaka, prva)
        self.assertEqual(prva.count("Prijava #"), 12)
        self.assertEqual(druga.count("Prijava #"), 5)
        self.assertIn(f"Prijava #{self.a}<", druga)
        self.assertEqual(self.korisnik.get("/prijave/moje?strana=2").status_code, 200)
        self.assertEqual(self.upravnik.get("/administrator/prijave?strana=2").status_code, 200)

    def test_pristup(self):
        self.assertEqual(self.app.test_client().get(PRETRAGA).location, "/prijavljivanje")
        self.assertEqual(self.korisnik.get("/administrator/prijave").status_code, 403)
        self.assertEqual(self.upravnik.get(PRETRAGA).status_code, 403)
