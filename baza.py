"""SQLite konekcije, provera strukture i kratke transakcije upisa."""

import sqlite3
import stat
import unicodedata
from pathlib import Path

from flask import current_app
from sqlalchemy import URL, event
from sqlalchemy.pool import NullPool
from sqlalchemy.schema import CreateTable

from models import db

RAZVOJNA = "lost_and_found.db"
TESTNA = "lost_and_found_test.db"


def normalizuj(tekst):
    if tekst is None:
        return None
    slova = unicodedata.normalize("NFKD", tekst).casefold().replace("đ", "dj")
    return "".join(c for c in slova if not unicodedata.combining(c) and unicodedata.category(c) != "Cf")


def proveri_putanju(folder, naziv):
    folder = Path(folder)
    if naziv not in (RAZVOJNA, TESTNA) or folder.is_symlink() or folder.is_junction():
        raise ValueError("Neispravna lokacija SQLite baze.")
    putanja_baze = folder / naziv
    # Proveravamo i pomoćne fajlove pre nego što SQLite može da ih otvori.
    for naziv_baze in (RAZVOJNA, TESTNA):
        for nastavak in ("", "-journal", "-wal", "-shm"):
            pomocni_fajl = folder / (naziv_baze + nastavak)
            if pomocni_fajl.is_symlink() or pomocni_fajl.is_junction():
                raise ValueError("Veze ka drugim fajlovima nisu dozvoljene.")
            try:
                stanje = pomocni_fajl.stat()
            except FileNotFoundError:
                continue
            if not stat.S_ISREG(stanje.st_mode) or stanje.st_nlink != 1:
                raise ValueError("Baza mora biti zaseban lokalni fajl.")
    return putanja_baze.resolve()


def podesi_bazu(app, testiranje):
    naziv_baze = TESTNA if testiranje else RAZVOJNA
    folder_instance = Path(app.instance_path)
    putanja_baze = proveri_putanju(folder_instance, naziv_baze)
    folder_instance.mkdir(exist_ok=True)
    app.config["SQLALCHEMY_DATABASE_URI"] = URL.create("sqlite", database=str(putanja_baze))
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "poolclass": NullPool,
        "connect_args": {"timeout": 5, "isolation_level": None,
                         "autocommit": sqlite3.LEGACY_TRANSACTION_CONTROL},
    }
    db.init_app(app)
    with app.app_context():
        motor = db.engine

    @event.listens_for(motor, "do_connect")
    def proveri_pre_otvaranja(dijalekt, zapis, argumenti, opcije):
        if (app.testing != testiranje or app.config["SQLALCHEMY_DATABASE_URI"] != motor.url
                or Path(argumenti[0]) != putanja_baze
                or proveri_putanju(folder_instance, naziv_baze) != putanja_baze):
            raise ValueError("Pogrešna putanja ili režim baze.")

    @event.listens_for(motor, "connect")
    def ukljuci_provere(veza, zapis):
        veza.execute("PRAGMA foreign_keys = ON")
        strani_kljucevi_ukljuceni = veza.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        check_ogranicenja_iskljucena = veza.execute("PRAGMA ignore_check_constraints").fetchone()[0] != 0
        if not strani_kljucevi_ukljuceni:
            raise ValueError("Provera stranih ključeva nije uključena.")
        if check_ogranicenja_iskljucena:
            raise ValueError("Provera CHECK ograničenja nije uključena.")
        veza.create_function("normalizuj", 1, normalizuj, deterministic=True)

    @event.listens_for(motor, "begin")
    def zapocni_transakciju(veza):
        # sqlite3 ne izdaje sopstveni BEGIN. SQLAlchemy bira tačno jedan početak.
        upis_je_zapocet = veza.get_execution_options().get("upis", False)
        naredba = "BEGIN IMMEDIATE" if upis_je_zapocet else "BEGIN"
        veza.exec_driver_sql(naredba)


def zapocni_upis():
    # Poziva se samo pre prve izmene, nakon čitanja u before_request.
    if db.session.new or db.session.dirty or db.session.deleted:
        raise RuntimeError("Transakcija mora početi pre izmene podataka.")
    db.session.remove()  # Zatvara sesiju čitanja i odbacuje stare ORM objekte.
    db.session.connection(execution_options={"upis": True})


def proveri_vezu(veza, ocekivana):
    naziv_baze = TESTNA if current_app.testing else RAZVOJNA
    putanja_baze = proveri_putanju(current_app.instance_path, naziv_baze)
    prikacene_baze = veza.exec_driver_sql("PRAGMA database_list").all()
    glavna_baza = [(baza.name, Path(baza.file)) for baza in prikacene_baze if baza.name != "temp"]
    if (naziv_baze != ocekivana or veza.engine.url.database != str(putanja_baze)
            or glavna_baza != [("main", putanja_baze)]):
        raise ValueError("Pogrešna SQLite baza.")
    strani_kljucevi_ukljuceni = veza.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
    check_ogranicenja_iskljucena = veza.exec_driver_sql("PRAGMA ignore_check_constraints").scalar() != 0
    if not strani_kljucevi_ukljuceni or check_ogranicenja_iskljucena:
        raise ValueError("Proverite FK i CHECK ograničenja.")


def proveri_tabele(veza, kompletna=False):
    # Šemu kreira samo naš ORM. Poređenje uključuje i sadržaj CHECK uslova.
    tabele_u_bazi = dict(veza.exec_driver_sql(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'"
    ).all())
    if tabele_u_bazi.keys() - db.metadata.tables.keys():
        raise ValueError("Nepoznata tabela u SQLite bazi.")
    for tabela_modela in db.metadata.sorted_tables:
        if tabela_modela.name not in tabele_u_bazi and not kompletna:
            continue
        sql_modela = str(CreateTable(tabela_modela).compile(dialect=veza.dialect))
        sql_u_bazi = tabele_u_bazi.get(tabela_modela.name, "")
        if sql_u_bazi.split() != sql_modela.split():
            raise ValueError(f"Proverite strukturu tabele {tabela_modela.name}.")
    if veza.exec_driver_sql("PRAGMA foreign_key_check").first():
        raise ValueError("Postoje neispravne veze između zapisa.")
    if veza.exec_driver_sql("PRAGMA integrity_check").scalar() != "ok":
        raise ValueError("Provera integriteta nije uspela.")


def kreiraj_tabele(ocekivana):
    naziv_baze = TESTNA if current_app.testing else RAZVOJNA
    putanja_baze = proveri_putanju(current_app.instance_path, naziv_baze)
    if ocekivana != naziv_baze or db.engine.url.database != str(putanja_baze):
        raise ValueError("Pogrešna ciljna baza.")
    with db.engine.connect() as veza:
        # Ova konekcija dobija BEGIN IMMEDIATE pri ulasku u transakciju.
        veza.execution_options(upis=True)
        with veza.begin():
            proveri_vezu(veza, naziv_baze)
            proveri_tabele(veza)
            db.metadata.create_all(veza)
            proveri_tabele(veza, kompletna=True)
