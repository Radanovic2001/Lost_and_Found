"""Podešavanje veze i provera strukture lokalne MariaDB baze."""

import os

from sqlalchemy import URL, inspect, text

from models import db


RAZVOJNA = "lost_and_found"
TESTNA = "lost_and_found_test"


def adresa_baze(testiranje):
    promenljiva = "DB_TEST_NAME" if testiranje else "DB_NAME"
    naziv = os.getenv(promenljiva, None if testiranje else RAZVOJNA)
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    korisnik = os.getenv("DB_USER")
    lozinka = os.getenv("DB_PASSWORD")

    if naziv != (TESTNA if testiranje else RAZVOJNA):
        raise ValueError(f"Proverite {promenljiva}.")
    if host not in ("localhost", "127.0.0.1") or not port.isdecimal() or not 1 <= int(port) <= 65535:
        raise ValueError("Proverite lokalnu adresu i broj porta DB_PORT.")
    if not korisnik:
        raise ValueError("Podesite DB_USER u trenutnom terminalu.")
    if not lozinka and os.getenv("DB_ALLOW_EMPTY_PASSWORD") != "1":
        raise ValueError("Nedostaje DB_PASSWORD. Pogledajte CMD uputstvo u README.md.")

    return URL.create("mysql+pymysql", username=korisnik, password=lozinka or "",
                      host=host, port=int(port), database=naziv, query={"charset": "utf8mb4"})


def proveri_vezu(veza, ocekivana):
    red = veza.execute(text("""
        SELECT DATABASE(), VERSION(), @@port, @@character_set_database,
               @@collation_database, @@character_set_connection,
               @@foreign_key_checks, @@check_constraint_checks, @@sql_mode
    """)).one()
    baza, verzija, port, kodiranje, kolacija, konekcija, fk, provere, sql_mode = red
    if baza != ocekivana or "MariaDB" not in verzija or port != veza.engine.url.port:
        raise ValueError("Pogrešna baza, server ili port.")
    if (kodiranje, kolacija, konekcija) != ("utf8mb4", "utf8mb4_unicode_ci", "utf8mb4"):
        raise ValueError(f"Baza {ocekivana}: kodiranje {kodiranje}, kolacija {kolacija}, "
                         f"veza {konekcija}. Očekuju se utf8mb4 i utf8mb4_unicode_ci.")
    if not fk or not provere:
        raise ValueError("Uključite proveru FK i CHECK ograničenja u MariaDB.")

    rezimi = {naziv.strip().upper() for naziv in sql_mode.split(",")}
    if "STRICT_TRANS_TABLES" not in rezimi and "STRICT_ALL_TABLES" not in rezimi:
        raise ValueError("Uključite STRICT_TRANS_TABLES ili STRICT_ALL_TABLES prema README.md.")


def proveri_tabele(veza, kompletna=False):
    pregled = inspect(veza)
    tabele = {ime.upper(): ime for ime in pregled.get_table_names()}
    opcije = veza.execute(text("""
        SELECT TABLE_NAME, ENGINE, TABLE_COLLATION FROM information_schema.TABLES
        WHERE TABLE_SCHEMA = DATABASE()
    """))
    for ime, mehanizam, kolacija in opcije:
        if ime.upper() in db.metadata.tables and (mehanizam != "InnoDB" or kolacija != "utf8mb4_unicode_ci"):
            raise ValueError(f"Proverite mehanizam i kolaciju za {ime}.")

    for model in db.metadata.sorted_tables:
        # XAMPP na Windows-u može sačuvati nazive tabela malim slovima.
        ime = tabele.get(model.name)
        if not ime and not kompletna:
            continue
        if not ime or not pregled.has_table(model.name):
            raise ValueError(f"Nedostupna tabela {model.name}.")
        kolone = pregled.get_columns(ime)
        if [k["name"] for k in kolone] != list(model.columns.keys()):
            raise ValueError(f"Neusklađene kolone u {ime}.")
        for kolona, stvarna in zip(model.columns, kolone):
            tip = str(stvarna["type"]).split("(")[0]
            ocekivan = "TINYINT" if isinstance(kolona.type, db.Boolean) else str(kolona.type).split("(")[0]
            if (tip != ocekivan or stvarna["nullable"] != kolona.nullable
                    or getattr(stvarna["type"], "length", None) != getattr(kolona.type, "length", None)):
                raise ValueError(f"Neusklađena kolona {ime}.{kolona.name}.")
            if kolona.server_default is not None:
                if str(stvarna["default"]).strip("'") != kolona.server_default.arg:
                    raise ValueError(f"Proverite početnu vrednost {ime}.{kolona.name}.")
            if kolona.primary_key and len(model.primary_key.columns) == 1 and not stvarna.get("autoincrement"):
                raise ValueError(f"Nedostaje AUTO_INCREMENT u {ime}.")
        if pregled.get_pk_constraint(ime)["constrained_columns"] != list(model.primary_key.columns.keys()):
            raise ValueError(f"Neusklađen primarni ključ u {ime}.")
        strani = pregled.get_foreign_keys(ime)
        veze = {(fk["constrained_columns"][0], fk["referred_table"].upper(), fk["referred_columns"][0])
                for fk in strani}
        trazene = {(fk.parent.name, fk.column.table.name, fk.column.name) for fk in model.foreign_keys}
        if veze != trazene or len(strani) != len(trazene):
            raise ValueError(f"Neusklađeni strani ključevi u {ime}.")
        for fk in strani:
            if (len(fk["constrained_columns"]) != 1 or fk.get("referred_schema") not in (None, veza.engine.url.database)
                    or fk["options"].get("ondelete", "RESTRICT") not in ("RESTRICT", "NO ACTION")):
                raise ValueError(f"Proverite cilj i pravila brisanja u {ime}.")
        jedinstveni = {tuple(u["column_names"]) for u in pregled.get_unique_constraints(ime)}
        trazeni = {tuple(u.columns.keys()) for u in model.constraints if isinstance(u, db.UniqueConstraint)}
        if jedinstveni != trazeni:
            raise ValueError(f"Neusklađena jedinstvenost u {ime}.")
        provere = {c["name"] for c in pregled.get_check_constraints(ime)}
        if provere != {c.name for c in model.constraints if isinstance(c, db.CheckConstraint)}:
            raise ValueError(f"Neusklađena CHECK ograničenja u {ime}.")


def kreiraj_tabele(ocekivana):
    if ocekivana not in (RAZVOJNA, TESTNA) or db.engine.url.database != ocekivana:
        raise ValueError("Naziv baze nije bezbedan za ovu operaciju.")
    with db.engine.connect() as veza:
        proveri_vezu(veza, ocekivana)
        proveri_tabele(veza)
    db.create_all()
    with db.engine.connect() as veza:
        proveri_vezu(veza, ocekivana)
        proveri_tabele(veza, kompletna=True)
