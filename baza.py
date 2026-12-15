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
    putanja = folder / naziv
    # Proveravamo i pomoćne fajlove pre nego što SQLite može da ih otvori.
    for ime in (RAZVOJNA, TESTNA):
        for nastavak in ("", "-journal", "-wal", "-shm"):
            fajl = folder / (ime + nastavak)
            if fajl.is_symlink() or fajl.is_junction():
                raise ValueError("Veze ka drugim fajlovima nisu dozvoljene.")
            try:
                stanje = fajl.stat()
            except FileNotFoundError:
                continue
            if not stat.S_ISREG(stanje.st_mode) or stanje.st_nlink != 1:
                raise ValueError("Baza mora biti zaseban lokalni fajl.")
    return putanja.resolve()


def podesi_bazu(app, testiranje):
    naziv = TESTNA if testiranje else RAZVOJNA
    folder = Path(app.instance_path)
    putanja = proveri_putanju(folder, naziv)
    folder.mkdir(exist_ok=True)
    app.config["SQLALCHEMY_DATABASE_URI"] = URL.create("sqlite", database=str(putanja))
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
        "poolclass": NullPool,
        "connect_args": {"timeout": 5, "isolation_level": None,
                         "autocommit": sqlite3.LEGACY_TRANSACTION_CONTROL},
    }
    db.init_app(app)
    with app.app_context():
        motor = db.engine

    @event.listens_for(motor, "do_connect")
    def pre_otvaranja(dijalekt, zapis, argumenti, opcije):
        if (app.testing != testiranje or app.config["SQLALCHEMY_DATABASE_URI"] != motor.url
                or Path(argumenti[0]) != putanja
                or proveri_putanju(folder, naziv) != putanja):
            raise ValueError("Pogrešna putanja ili režim baze.")

    @event.listens_for(motor, "connect")
    def pripremi_vezu(veza, zapis):
        veza.execute("PRAGMA foreign_keys = ON")
        if veza.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
            raise ValueError("Provera stranih ključeva nije uključena.")
        if veza.execute("PRAGMA ignore_check_constraints").fetchone() != (0,):
            raise ValueError("Provera CHECK ograničenja nije uključena.")
        veza.create_function("normalizuj", 1, normalizuj, deterministic=True)

    @event.listens_for(motor, "begin")
    def pocetak(veza):
        # sqlite3 ne izdaje sopstveni BEGIN. SQLAlchemy bira tačno jedan početak.
        upis = veza.get_execution_options().get("upis", False)
        veza.exec_driver_sql("BEGIN IMMEDIATE" if upis else "BEGIN")


def zapocni_upis():
    # Poziva se samo pre prve izmene, nakon čitanja u before_request.
    if db.session.new or db.session.dirty or db.session.deleted:
        raise RuntimeError("Transakcija mora početi pre izmene podataka.")
    db.session.remove()  # Zatvara sesiju čitanja i odbacuje stare ORM objekte.
    db.session.connection(execution_options={"upis": True})


def proveri_vezu(veza, ocekivana):
    naziv = TESTNA if current_app.testing else RAZVOJNA
    putanja = proveri_putanju(current_app.instance_path, naziv)
    baze = veza.exec_driver_sql("PRAGMA database_list").all()
    if (naziv != ocekivana or veza.engine.url.database != str(putanja)
            or [(b.name, Path(b.file)) for b in baze if b.name != "temp"] != [("main", putanja)]):
        raise ValueError("Pogrešna SQLite baza.")
    if (veza.exec_driver_sql("PRAGMA foreign_keys").scalar() != 1
            or veza.exec_driver_sql("PRAGMA ignore_check_constraints").scalar() != 0):
        raise ValueError("Proverite FK i CHECK ograničenja.")


def proveri_tabele(veza, kompletna=False):
    # Šemu kreira samo naš ORM. Poređenje uključuje i sadržaj CHECK uslova.
    tabele = dict(veza.exec_driver_sql(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'"
    ).all())
    if tabele.keys() - db.metadata.tables.keys():
        raise ValueError("Nepoznata tabela u SQLite bazi.")
    for tabela in db.metadata.sorted_tables:
        if tabela.name not in tabele and not kompletna:
            continue
        sql = str(CreateTable(tabela).compile(dialect=veza.dialect))
        if tabele.get(tabela.name, "").split() != sql.split():
            raise ValueError(f"Proverite strukturu tabele {tabela.name}.")
    if veza.exec_driver_sql("PRAGMA foreign_key_check").first():
        raise ValueError("Postoje neispravne veze između zapisa.")
    if veza.exec_driver_sql("PRAGMA integrity_check").scalar() != "ok":
        raise ValueError("Provera integriteta nije uspela.")


def kreiraj_tabele(ocekivana):
    naziv = TESTNA if current_app.testing else RAZVOJNA
    if ocekivana != naziv or db.engine.url.database != str(proveri_putanju(current_app.instance_path, naziv)):
        raise ValueError("Pogrešna ciljna baza.")
    with db.engine.connect() as veza:
        veza.execution_options(upis=True)
        with veza.begin():
            proveri_vezu(veza, naziv)
            proveri_tabele(veza)
            db.metadata.create_all(veza)
            proveri_tabele(veza, kompletna=True)
