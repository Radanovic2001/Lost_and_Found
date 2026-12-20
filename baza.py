"""SQLite konekcije, provera strukture i kratke transakcije upisa."""

import sqlite3
import unicodedata
from pathlib import Path

from flask import current_app
from sqlalchemy import URL, event
from sqlalchemy.pool import NullPool

from models import db

RAZVOJNA = "lost_and_found.db"
TESTNA = "lost_and_found_test.db"


def normalizuj(tekst):
    if tekst is None:
        return None
    slova = unicodedata.normalize("NFKD", tekst).casefold().replace("đ", "dj")
    return "".join(c for c in slova if not unicodedata.combining(c) and unicodedata.category(c) != "Cf")


def proveri_izolaciju(folder):
    """Spreči da testna baza ili njen journal budu isti fajl kao razvojni."""
    sufiksi = ("", "-journal", "-wal", "-shm")
    testni_fajlovi = [folder / (TESTNA + sufiks) for sufiks in sufiksi]
    razvojni_fajlovi = [folder / (RAZVOJNA + sufiks) for sufiks in sufiksi]

    for testni in testni_fajlovi:
        for razvojni in razvojni_fajlovi:
            if testni.exists() and razvojni.exists() and testni.samefile(razvojni):
                raise ValueError("Testna i razvojna SQLite baza moraju biti odvojeni fajlovi.")


def proveri_putanju(folder, naziv):
    if naziv not in (RAZVOJNA, TESTNA):
        raise ValueError("Neispravna lokacija SQLite baze.")
    folder = Path(folder).resolve()
    proveri_izolaciju(folder)
    # Ne razrešavamo ime baze: do_connect može da otkrije ako je ono symlink.
    return folder / naziv


def podesi_bazu(app, testiranje):
    naziv_baze = TESTNA if testiranje else RAZVOJNA
    folder = Path(app.instance_path)
    putanja = proveri_putanju(folder, naziv_baze)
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
                or Path(argumenti[0]).resolve() != putanja
                or proveri_putanju(folder, naziv_baze) != putanja):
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
    naziv_baze = TESTNA if current_app.testing else RAZVOJNA
    putanja_baze = proveri_putanju(current_app.instance_path, naziv_baze)
    baze = veza.exec_driver_sql("PRAGMA database_list").all()
    putanje_prikacenih_baza = [(b.name, Path(b.file).resolve()) for b in baze if b.name != "temp"]
    if (naziv_baze != ocekivana or veza.engine.url.database != str(putanja_baze)
            or putanje_prikacenih_baza != [("main", putanja_baze)]):
        raise ValueError("Pogrešna SQLite baza.")
    if (veza.exec_driver_sql("PRAGMA foreign_keys").scalar() != 1
            or veza.exec_driver_sql("PRAGMA ignore_check_constraints").scalar() != 0):
        raise ValueError("Proverite FK i CHECK ograničenja.")


def proveri_integritet(veza):
    # SQLite proverava veze između redova i fizičko stanje baze.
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
        veza.execution_options(upis=True)
        with veza.begin():
            proveri_vezu(veza, naziv_baze)
            proveri_integritet(veza)
            db.metadata.create_all(veza)
            proveri_integritet(veza)
