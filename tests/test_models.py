import os
import re
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import Mock, patch
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.dialects import mysql
from sqlalchemy.exc import DBAPIError, IntegrityError, OperationalError
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateTable
from werkzeug.security import generate_password_hash

from app import create_app
from routes.autentifikacija import METOD_HESIRANJA
from baza import TESTNA, adresa_baze, kreiraj_tabele, proveri_vezu
from models import (db, Korisnik, Prijava, Podudarnost, Zahtev, Dokaz, Spor,
                    Saglasnost, Primopredaja)


class TestModelaBezServera(unittest.TestCase):
    def test_relacioni_model(self):
        # Poređenje kolona sa odobrenim tabelama u dokumentaciji.
        putanja = Path(__file__).resolve().parents[1] / "docs" / "relacioni-model.md"
        dokument = putanja.read_text(encoding="utf-8")
        tabele = db.metadata.tables
        self.assertEqual(len(tabele), 8)
        self.assertEqual(sum(len(t.columns) for t in tabele.values()), 53)
        self.assertEqual(sum(len(t.foreign_keys) for t in tabele.values()), 13)
        for ime, tabela in tabele.items():
            odeljak = dokument.split("Tabela " + ime + "\n")[1].split("\n## ")[0]
            redovi = re.findall(r"^\| (\w+) \| (\S+) \| (.+?) \|$", odeljak, re.M)
            self.assertEqual([r[0] for r in redovi[1:]], list(tabela.columns.keys()))
            for naziv, tip, pravila in redovi[1:]:
                kolona = tabela.c[naziv]
                self.assertEqual(str(kolona.type), tip.replace("STRING", "VARCHAR"))
                self.assertEqual(kolona.primary_key, "PK" in pravila)
                self.assertEqual(kolona.nullable, "PK" not in pravila and "NOT NULL" not in pravila)
                self.assertEqual(bool(kolona.unique), "UNIQUE" in pravila)
                self.assertEqual(bool(kolona.foreign_keys), "FK" in pravila)
                for fk in kolona.foreign_keys:
                    self.assertIn(f"{naziv} → {fk.target_fullname}", odeljak)
                    self.assertIsNone(fk.ondelete)

    def test_mariadb_sql(self):
        configure_mappers()
        sql = "\n".join(str(CreateTable(t).compile(dialect=mysql.dialect()))
                        for t in db.metadata.sorted_tables)
        self.assertEqual(sql.count("CHECK ("), 10)
        self.assertEqual(sql.count("BINARY "), 7)
        self.assertEqual(sql.count("ENGINE=InnoDB"), 8)
        self.assertIn("UNIQUE (izgubljena_prijava_id, pronadjena_prijava_id)", sql)
        self.assertIn("PRIMARY KEY (zahtev_id, korisnik_id)", sql)

    def test_izolacija(self):
        with patch.dict(os.environ, {"DB_USER": "proba", "DB_PASSWORD": uuid4().hex,
                                    "DB_NAME": "lost_and_found"}, clear=True):
            for naziv in ("", "lost_and_found", "druga"):
                os.environ["DB_TEST_NAME"] = naziv
                with self.assertRaises(ValueError):
                    adresa_baze(True)
            os.environ["DB_TEST_NAME"] = TESTNA
            self.assertEqual(adresa_baze(True).database, TESTNA)
            self.assertNotEqual(adresa_baze(False).database, TESTNA)

    def test_bez_konfiguracije(self):
        with patch.dict(os.environ, clear=True):
            app = create_app()
            self.assertEqual(app.test_client().get("/").status_code, 200)
            rezultat = app.test_cli_runner().invoke(args=["init-db"])
            self.assertNotEqual(rezultat.exit_code, 0)
            self.assertIn("Podesite", rezultat.output)

    def test_nepotpuna_cmd_konfiguracija(self):
        with patch.dict(os.environ, {"DB_USER": "proba", "DB_NAME": "lost_and_found"}, clear=True):
            app = create_app()
            self.assertEqual(app.test_client().get("/").status_code, 200)
            rezultat = app.test_cli_runner().invoke(args=["init-db"])
            self.assertNotEqual(rezultat.exit_code, 0)
            self.assertIn("DB_PASSWORD", rezultat.output)
            os.environ["DB_ALLOW_EMPTY_PASSWORD"] = "1"
            self.assertEqual(adresa_baze(False).password, "")

    def test_zastita_pre_kreiranja(self):
        veza = Mock()
        veza.engine.url.port = 3306
        red = [TESTNA, "10.4.32-MariaDB", 3306, "utf8mb4", "utf8mb4_unicode_ci",
               "utf8mb4", 1, 1, "STRICT_TRANS_TABLES"]
        veza.execute.return_value.one.return_value = red
        proveri_vezu(veza, TESTNA)
        for indeks, pogresno in enumerate(["lost_and_found", "MySQL", 3307, "latin1",
                                           "utf8mb4_general_ci", "latin1", 0, 0, ""]):
            odgovor = red.copy()
            odgovor[indeks] = pogresno
            veza.execute.return_value.one.return_value = odgovor
            with self.subTest(indeks=indeks), self.assertRaises(ValueError):
                proveri_vezu(veza, TESTNA)

    def test_strogi_sql_rezim(self):
        veza = Mock()
        veza.engine.url.port = 3306
        podaci = [TESTNA, "10.4.32-MariaDB", 3306, "utf8mb4", "utf8mb4_unicode_ci",
                  "utf8mb4", 1, 1]
        for rezimi in ("STRICT_ALL_TABLES", "NO_ZERO_DATE, STRICT_TRANS_TABLES,ANSI_QUOTES"):
            with self.subTest(rezimi=rezimi):
                veza.execute.return_value.one.return_value = podaci + [rezimi]
                proveri_vezu(veza, TESTNA)
        for rezimi in ("NO_ZERO_DATE", "STRICT_", "STRICT_ALL_TABLES_X", "XSTRICT_TRANS_TABLES"):
            with self.subTest(rezimi=rezimi), self.assertRaisesRegex(ValueError, "STRICT_TRANS_TABLES"):
                veza.execute.return_value.one.return_value = podaci + [rezimi]
                proveri_vezu(veza, TESTNA)

    def test_pogresna_ciljna_baza(self):
        with patch.dict(os.environ, {"DB_USER": "proba", "DB_PASSWORD": uuid4().hex,
                                    "DB_NAME": "lost_and_found"}, clear=True):
            with create_app().app_context(), patch.object(db, "create_all") as kreiranje:
                with self.assertRaises(ValueError):
                    kreiraj_tabele(TESTNA)
                kreiranje.assert_not_called()


def korisnik(uloga="KORISNIK"):
    return Korisnik(ime="Đorđe", prezime="Čolić", email=f"{uuid4().hex}@example.org",
                    telefon="000", lozinka_hash=generate_password_hash(uuid4().hex, method=METOD_HESIRANJA),
                    uloga=uloga)


def prijava(osoba, tip):
    return Prijava(korisnik=osoba, tip_prijave=tip, vrsta_predmeta="Torba",
                   naziv_predmeta="Ranac", opis_predmeta="Plav 🎒",
                   mesto_dogadjaja="Čitaonica", datum_dogadjaja=date.today())


class TestMariaDB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not os.getenv("DB_TEST_NAME"):
            raise unittest.SkipTest("Za MariaDB podesite DB_TEST_NAME=lost_and_found_test prema README.md.")
        app = create_app(testiranje=True)
        kontekst = app.app_context()
        kontekst.push()
        cls.addClassCleanup(kontekst.pop)
        try:
            kreiraj_tabele(TESTNA)
        except OperationalError as greska:
            raise RuntimeError(f"Proverite testnu bazu i dozvole. MariaDB kod {greska.orig.args[0]}") from None

    def setUp(self):
        self.addCleanup(db.session.remove)
        proveri_vezu(db.session.connection(), TESTNA)

    def test_ponovna_inicijalizacija(self):
        kreiraj_tabele(TESTNA)

    def test_commit_citanje_i_brisanje(self):
        osoba = korisnik()
        osoba.uloga = None
        osoba.ime = "Č" * 50
        zapis = prijava(osoba, "GUBITAK")
        db.session.add(zapis)
        db.session.flush()
        sifra, email = zapis.prijava_id, osoba.email
        db.session.commit()
        db.session.remove()
        proveri_vezu(db.session.connection(), TESTNA)
        procitana = db.session.get(Prijava, sifra)
        self.assertEqual(procitana.korisnik.email, email)
        try:
            self.assertEqual(procitana.opis_predmeta, "Plav 🎒")
            self.assertEqual(procitana.korisnik.ime, "Č" * 50)
            self.assertEqual(procitana.korisnik.uloga, "KORISNIK")
            self.assertEqual(procitana.status_prijave, "AKTIVNA")
            self.assertIsNotNone(procitana.datum_prijave)
        finally:
            autor = procitana.korisnik
            db.session.delete(procitana)
            db.session.flush()
            db.session.delete(autor)
            db.session.commit()

    def test_rollback(self):
        prvi, drugi = korisnik(), korisnik()
        drugi.email = prvi.email
        email = prvi.email
        db.session.add(prvi)
        db.session.flush()
        db.session.add(drugi)
        with self.assertRaises(IntegrityError):
            db.session.flush()
        db.session.rollback()
        proveri_vezu(db.session.connection(), TESTNA)
        upit = db.select(Korisnik).where(Korisnik.email == email)
        self.assertIsNone(db.session.scalar(upit))
        db.session.add(prvi)
        db.session.flush()
        self.assertIs(db.session.scalar(upit), prvi)

    def test_neispravni_unosi(self):
        # Proveravamo kod servera jer PyMySQL prijavljuje CHECK kao OperationalError.
        for polje, vrednost, kod in [
            ("ime", None, 1048), ("ime", "A" * 51, 1406),
            ("uloga", "korisnik", 4025), ("uloga", "KORISNIK ", 4025),
            ("uloga", "GOST", 4025)
        ]:
            with self.subTest(polje=polje, vrednost=vrednost):
                osoba = korisnik()
                setattr(osoba, polje, vrednost)
                with self.assertRaises(DBAPIError) as greska:
                    with db.session.begin_nested():
                        db.session.add(osoba)
                        db.session.flush()
                self.assertEqual(greska.exception.orig.args[0], kod)

        for zapis in [Dokaz(zahtev_id=-1, vrsta_dokaza="Opis", opis_dokaza="Džep"),
                      Prijava(korisnik_id=-1, tip_prijave="GUBITAK", vrsta_predmeta="Torba",
                              naziv_predmeta="Ranac", opis_predmeta="Plav",
                              mesto_dogadjaja="Park", datum_dogadjaja=date.today())]:
            with self.assertRaises(IntegrityError):
                with db.session.begin_nested():
                    db.session.add(zapis)
                    db.session.flush()

    def test_istorija_i_vise_parova(self):
        vlasnik, admin = korisnik(), korisnik("ADMINISTRATOR")
        gubitak = prijava(vlasnik, "GUBITAK")
        for _ in range(2):
            par = Podudarnost(izgubljena_prijava=gubitak, administrator=admin,
                               pronadjena_prijava=prijava(korisnik(), "PRONALAZAK"))
            for broj in range(2):
                zahtev = Zahtev(podudarnost=par, opis_zahteva=f"Opis {broj}",
                                administrator=admin, status_zahteva="ODBIJEN",
                                datum_odluke=datetime.now(), opis_odluke="Nedovoljno dokaza")
                db.session.add(Dokaz(zahtev=zahtev, vrsta_dokaza="Opis", opis_dokaza=f"Detalj {broj}"))
        db.session.flush()
        upit = db.select(Podudarnost).where(Podudarnost.izgubljena_prijava_id == gubitak.prijava_id)
        parovi = db.session.scalars(upit).all()
        self.assertEqual(len(parovi), 2)
        for par in parovi:
            zahtevi = db.select(Zahtev).where(Zahtev.podudarnost_id == par.podudarnost_id)
            self.assertEqual(len(db.session.scalars(zahtevi).all()), 2)

    def test_povezani_zapisi(self):
        vlasnik, pronalazac, admin = korisnik(), korisnik(), korisnik("ADMINISTRATOR")
        gubitak = prijava(vlasnik, "GUBITAK")
        nalaz = prijava(pronalazac, "PRONALAZAK")
        par = Podudarnost(izgubljena_prijava=gubitak, pronadjena_prijava=nalaz, administrator=admin)
        zahtev = Zahtev(podudarnost=par, opis_zahteva="Moj ranac")
        dokaz = Dokaz(zahtev=zahtev, vrsta_dokaza="Opis", opis_dokaza="Unutrašnji džep")
        db.session.add(dokaz)
        db.session.flush()
        self.assertIsNone(zahtev.korisnik_id)
        self.assertIsNone(zahtev.datum_odluke)
        self.assertIsNone(zahtev.opis_odluke)
        self.assertEqual(zahtev.status_zahteva, "NA_CEKANJU")
        self.assertEqual(par.status_podudarnosti, "POTENCIJALNA")
        self.assertIsNotNone(zahtev.datum_zahteva)
        zahtev.administrator = admin
        zahtev.status_zahteva = "U_SPORU"
        spor = Spor(zahtev=zahtev, administrator=admin, razlog_spora="Provera")
        db.session.add(spor)
        db.session.add(Dokaz(zahtev=zahtev, vrsta_dokaza="Oznaka", opis_dokaza="ABC"))
        db.session.flush()
        self.assertEqual(spor.status_spora, "OTVOREN")
        self.assertIsNone(spor.resenje_spora)
        spor.status_spora, spor.resenje_spora = "RESEN", "Oznaka proverena"
        zahtev.status_zahteva = "ODOBREN"
        zahtev.datum_odluke, zahtev.opis_odluke = datetime.now(), "Dokazi provereni"
        par.status_podudarnosti = "POTVRDJENA"
        gubitak.status_prijave = nalaz.status_prijave = "U_PROCESU_PREUZIMANJA"
        for osoba in (vlasnik, pronalazac):
            db.session.add(Saglasnost(zahtev=zahtev, korisnik=osoba, saglasnost_za_kontakt=True))
        predaja = Primopredaja(zahtev=zahtev, administrator=zahtev.administrator)
        db.session.add(predaja)
        db.session.flush()
        db.session.expire_all()
        self.assertIs(predaja.zahtev.podudarnost.izgubljena_prijava.korisnik, vlasnik)
        self.assertIs(par.pronadjena_prijava.korisnik, pronalazac)
        self.assertIs(predaja.administrator, admin)
        self.assertIs(spor.zahtev, dokaz.zahtev)
        dokazi = db.select(Dokaz).where(Dokaz.zahtev_id == zahtev.zahtev_id)
        self.assertEqual(len(db.session.scalars(dokazi).all()), 2)
        self.assertIsNone(predaja.mesto_predaje)
        self.assertIsNone(predaja.termin_predaje)
        self.assertIsNone(predaja.datum_zatvaranja)
        self.assertFalse(predaja.potvrda_vlasnika)
        self.assertFalse(predaja.potvrda_pronalazaca)
        self.assertEqual(predaja.status_primopredaje, "U_DOGOVORU")
        saglasnost = db.session.get(Saglasnost, (zahtev.zahtev_id, vlasnik.korisnik_id))
        saglasnost.saglasnost_za_kontakt = False
        db.session.flush()
        db.session.refresh(saglasnost)
        self.assertFalse(saglasnost.saglasnost_za_kontakt)

        duplikati = [
            Podudarnost(izgubljena_prijava_id=gubitak.prijava_id,
                         pronadjena_prijava_id=nalaz.prijava_id, korisnik_id=admin.korisnik_id),
            Primopredaja(zahtev_id=zahtev.zahtev_id, korisnik_id=admin.korisnik_id),
        ]
        for zapis in duplikati:
            with self.assertRaises(IntegrityError):
                with db.session.begin_nested():
                    db.session.add(zapis)
                    db.session.flush()

        with self.assertRaises(IntegrityError):
            with db.session.begin_nested():
                db.session.delete(gubitak)
                db.session.flush()

        # Direktan SQL proverava MariaDB čak i kada bi ORM ranije odbio vrednost.
        with self.assertRaises(IntegrityError) as greska:
            with db.session.begin_nested():
                db.session.execute(text("INSERT INTO SAGLASNOST SELECT * FROM SAGLASNOST WHERE zahtev_id=:id"),
                                   {"id": zahtev.zahtev_id})
        self.assertEqual(greska.exception.orig.args[0], 1062)
        for naredba in [
            "UPDATE SAGLASNOST SET saglasnost_za_kontakt=2 WHERE zahtev_id=:id",
            "UPDATE PRIMOPREDAJA SET potvrda_vlasnika=-1 WHERE zahtev_id=:id",
            "UPDATE PRIMOPREDAJA SET potvrda_pronalazaca=2 WHERE zahtev_id=:id",
            "UPDATE ZAHTEV SET status_zahteva='odobren' WHERE zahtev_id=:id",
            "UPDATE SPOR SET status_spora='GRESKA' WHERE zahtev_id=:id",
            "UPDATE PRIMOPREDAJA SET status_primopredaje='GRESKA' WHERE zahtev_id=:id",
            "UPDATE PRIJAVA SET tip_prijave='GRESKA' WHERE prijava_id=:prijava",
            "UPDATE PRIJAVA SET status_prijave='aktivna' WHERE prijava_id=:prijava",
            "UPDATE PODUDARNOST SET status_podudarnosti='GRESKA' WHERE podudarnost_id=:par",
        ]:
            with self.subTest(sql=naredba):
                with self.assertRaises(DBAPIError) as greska:
                    with db.session.begin_nested():
                        db.session.execute(text(naredba), {"id": zahtev.zahtev_id,
                                           "prijava": gubitak.prijava_id, "par": par.podudarnost_id})
                self.assertEqual(greska.exception.orig.args[0], 4025)
