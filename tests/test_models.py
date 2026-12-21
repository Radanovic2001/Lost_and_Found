import os
import sqlite3
import re
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.dialects import sqlite
from sqlalchemy.exc import DBAPIError, IntegrityError
from sqlalchemy.orm import configure_mappers
from sqlalchemy.schema import CreateTable
from werkzeug.security import generate_password_hash

from app import create_app
from routes.autentifikacija import METOD_HESIRANJA, validiraj_registraciju
from baza import RAZVOJNA, TESTNA, proveri_putanju, kreiraj_tabele, proveri_vezu
from models import (db, Korisnik, Prijava, Podudarnost, Zahtev, Dokaz, Spor,
                    Saglasnost, Primopredaja)


class TestModelaBezServera(unittest.TestCase):
    def test_relacioni_model(self):
        # Poređenje kolona sa odobrenim tabelama u dokumentaciji.
        putanja = Path(__file__).resolve().parents[1] / "docs" / "dokumentacija_projekta.md"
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
                self.assertEqual(str(kolona.type).split(" COLLATE")[0], tip.replace("STRING", "VARCHAR"))
                self.assertEqual(kolona.primary_key, "PK" in pravila)
                self.assertEqual(kolona.nullable, "PK" not in pravila and "NOT NULL" not in pravila)
                self.assertEqual(bool(kolona.unique), "UNIQUE" in pravila)
                self.assertEqual(bool(kolona.foreign_keys), "FK" in pravila)
                for fk in kolona.foreign_keys:
                    self.assertIn(f"{naziv} → {fk.target_fullname}", odeljak)
                    self.assertIsNone(fk.ondelete)

    def test_sqlite_sql(self):
        configure_mappers()
        sql = "\n".join(str(CreateTable(t).compile(dialect=sqlite.dialect()))
                        for t in db.metadata.sorted_tables)
        # Sedam statusa/uloga i tri logička polja imaju eksplicitne CHECK uslove.
        self.assertEqual(sql.count("CHECK ("), 10)
        self.assertEqual(sql.count("BINARY "), 7)
        self.assertEqual(sql.count("AUTOINCREMENT"), 7)
        self.assertEqual(sql.count("CREATE TABLE"), 8)
        self.assertIn("UNIQUE (izgubljena_prijava_id, pronadjena_prijava_id)", sql)
        self.assertIn("PRIMARY KEY (zahtev_id, korisnik_id)", sql)

    def test_izolacija(self):
        app = create_app(testiranje=True)
        with app.app_context():
            self.assertEqual(Path(db.engine.url.database), proveri_putanju(app.instance_path, TESTNA))
            self.assertNotEqual(Path(db.engine.url.database), proveri_putanju(app.instance_path, RAZVOJNA))
            for naziv in ("", "druga.db", "../" + RAZVOJNA):
                with self.assertRaises(ValueError):
                    proveri_putanju(app.instance_path, naziv)

    def test_bez_konfiguracije(self):
        with patch.dict(os.environ, clear=True):
            app = create_app(testiranje=True)
            self.assertEqual(app.test_client().get("/").status_code, 200)
            rezultat = app.test_cli_runner().invoke(args=["init-db"])
            self.assertEqual(rezultat.exit_code, 0, rezultat.output)
            self.assertIn(TESTNA, rezultat.output)

    def test_nedostupna_putanja(self):
        with patch("baza.proveri_putanju", side_effect=OSError("Zabranjeno")):
            app = create_app()
            self.assertEqual(app.test_client().get("/").status_code, 200)
            rezultat = app.test_cli_runner().invoke(args=["init-db"])
            self.assertNotEqual(rezultat.exit_code, 0)
            self.assertIn("putanju", rezultat.output)
            with self.assertRaises(OSError):
                create_app(testiranje=True)

    def test_zastita_pre_kreiranja(self):
        with create_app(testiranje=True).app_context(), db.engine.connect() as veza:
            proveri_vezu(veza, TESTNA)
            with self.assertRaises(ValueError):
                proveri_vezu(veza, RAZVOJNA)
            veza.rollback()
            veza.connection.driver_connection.execute("PRAGMA foreign_keys=OFF")
            with self.assertRaises(ValueError):
                proveri_vezu(veza, TESTNA)

    def test_stroga_ogranicenja(self):
        with create_app(testiranje=True).app_context(), db.engine.connect() as veza:
            proveri_vezu(veza, TESTNA)
            veza.exec_driver_sql("PRAGMA ignore_check_constraints=ON")
            with self.assertRaises(ValueError):
                proveri_vezu(veza, TESTNA)

    def test_pogresna_ciljna_baza(self):
        with create_app(testiranje=True).app_context(), patch.object(db.metadata, "create_all") as kreiranje:
            with self.assertRaises(ValueError):
                kreiraj_tabele(RAZVOJNA)
            kreiranje.assert_not_called()


def korisnik(uloga="KORISNIK"):
    return Korisnik(ime="Đorđe", prezime="Čolić", email=f"{uuid4().hex}@example.org",
                    telefon="000", lozinka_hash=generate_password_hash(uuid4().hex, method=METOD_HESIRANJA),
                    uloga=uloga)


def prijava(osoba, tip):
    return Prijava(korisnik=osoba, tip_prijave=tip, vrsta_predmeta="Torba",
                   naziv_predmeta="Ranac", opis_predmeta="Plav 🎒",
                   mesto_dogadjaja="Čitaonica", datum_dogadjaja=date.today())


class TestSQLiteModeli(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = create_app(testiranje=True)
        kontekst = app.app_context()
        kontekst.push()
        cls.addClassCleanup(kontekst.pop)
        kreiraj_tabele(TESTNA)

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
        for polje, vrednost, kod in [
            ("ime", None, sqlite3.SQLITE_CONSTRAINT_NOTNULL),
            ("uloga", "korisnik", sqlite3.SQLITE_CONSTRAINT_CHECK),
            ("uloga", "KORISNIK ", sqlite3.SQLITE_CONSTRAINT_CHECK),
            ("uloga", "GOST", sqlite3.SQLITE_CONSTRAINT_CHECK)
        ]:
            with self.subTest(polje=polje, vrednost=vrednost):
                osoba = korisnik()
                setattr(osoba, polje, vrednost)
                with self.assertRaises(DBAPIError) as greska:
                    with db.session.begin_nested():
                        db.session.add(osoba)
                        db.session.flush()
                self.assertEqual(greska.exception.orig.sqlite_errorcode, kod)

        podaci = {
            "ime": "A" * 51,
            "prezime": "Petrovic",
            "email": "ana@example.com",
            "telefon": "0601234567",
        }
        lozinka = "ProbnaLozinka123"

        self.assertIn("ime", validiraj_registraciju(podaci, lozinka, lozinka))

        podaci["ime"] = "A" * 50
        self.assertNotIn("ime", validiraj_registraciju(podaci, lozinka, lozinka))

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

        # Direktan SQL proverava SQLite čak i kada bi ORM ranije odbio vrednost.
        with self.assertRaises(IntegrityError) as greska:
            with db.session.begin_nested():
                db.session.execute(text("INSERT INTO SAGLASNOST SELECT * FROM SAGLASNOST WHERE zahtev_id=:id"),
                                   {"id": zahtev.zahtev_id})
        self.assertEqual(greska.exception.orig.sqlite_errorcode, sqlite3.SQLITE_CONSTRAINT_PRIMARYKEY)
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
                self.assertEqual(greska.exception.orig.sqlite_errorcode, sqlite3.SQLITE_CONSTRAINT_CHECK)
