from datetime import datetime

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

SQLITE_OPCIJE_TABELA = {"sqlite_autoincrement": True}


def ogranicenje_vrednosti(kolona, vrednosti):
    # BINARY razlikuje velika i mala slova i završne razmake u tehničkim oznakama.
    vrednosti_sql = ", ".join(f"'{vrednost}'" for vrednost in vrednosti)
    uslov = f"{kolona} COLLATE BINARY IN ({vrednosti_sql})"
    return db.CheckConstraint(uslov, name=f"ck_{kolona}")


class Korisnik(db.Model):
    __tablename__ = "KORISNIK"
    __table_args__ = (ogranicenje_vrednosti("uloga", ["KORISNIK", "ADMINISTRATOR"]), SQLITE_OPCIJE_TABELA)

    korisnik_id = db.Column(db.Integer, primary_key=True)
    ime = db.Column(db.String(50), nullable=False)
    prezime = db.Column(db.String(50), nullable=False)
    email = db.Column(db.String(150, collation="NOCASE"), nullable=False, unique=True)
    telefon = db.Column(db.String(30), nullable=False)
    lozinka_hash = db.Column(db.String(255), nullable=False)
    uloga = db.Column(db.String(20), nullable=False, server_default="KORISNIK")


class Prijava(db.Model):
    __tablename__ = "PRIJAVA"
    __table_args__ = (
        ogranicenje_vrednosti("tip_prijave", ["GUBITAK", "PRONALAZAK"]),
        ogranicenje_vrednosti("status_prijave", ["AKTIVNA", "U_PROCESU_PREUZIMANJA", "ZATVORENA"]),
        SQLITE_OPCIJE_TABELA,
    )

    prijava_id = db.Column(db.Integer, primary_key=True)
    korisnik_id = db.Column(db.Integer, db.ForeignKey("KORISNIK.korisnik_id"), nullable=False)
    tip_prijave = db.Column(db.String(20), nullable=False)
    vrsta_predmeta = db.Column(db.String(100), nullable=False)
    naziv_predmeta = db.Column(db.String(150), nullable=False)
    opis_predmeta = db.Column(db.Text, nullable=False)
    mesto_dogadjaja = db.Column(db.String(200), nullable=False)
    datum_dogadjaja = db.Column(db.Date, nullable=False)
    datum_prijave = db.Column(db.DateTime, nullable=False, default=datetime.now)
    status_prijave = db.Column(db.String(30), nullable=False, server_default="AKTIVNA")

    korisnik = db.relationship("Korisnik")


class Podudarnost(db.Model):
    __tablename__ = "PODUDARNOST"
    __table_args__ = (
        db.UniqueConstraint("izgubljena_prijava_id", "pronadjena_prijava_id", name="uq_par"),
        ogranicenje_vrednosti("status_podudarnosti", ["POTENCIJALNA", "POTVRDJENA", "ODBIJENA"]),
        SQLITE_OPCIJE_TABELA,
    )

    podudarnost_id = db.Column(db.Integer, primary_key=True)
    izgubljena_prijava_id = db.Column(db.Integer, db.ForeignKey("PRIJAVA.prijava_id"), nullable=False)
    pronadjena_prijava_id = db.Column(db.Integer, db.ForeignKey("PRIJAVA.prijava_id"), nullable=False)
    korisnik_id = db.Column(db.Integer, db.ForeignKey("KORISNIK.korisnik_id"), nullable=False)
    status_podudarnosti = db.Column(db.String(30), nullable=False, server_default="POTENCIJALNA")

    izgubljena_prijava = db.relationship("Prijava", foreign_keys=[izgubljena_prijava_id])
    pronadjena_prijava = db.relationship("Prijava", foreign_keys=[pronadjena_prijava_id])
    administrator = db.relationship("Korisnik")


class Zahtev(db.Model):
    __tablename__ = "ZAHTEV"
    __table_args__ = (
        ogranicenje_vrednosti("status_zahteva", ["NA_CEKANJU", "U_OBRADI", "U_SPORU", "ODOBREN", "ODBIJEN"]),
        SQLITE_OPCIJE_TABELA,
    )

    zahtev_id = db.Column(db.Integer, primary_key=True)
    podudarnost_id = db.Column(db.Integer, db.ForeignKey("PODUDARNOST.podudarnost_id"), nullable=False)
    # Administrator se dodeljuje tek pri preuzimanju zahteva na obradu.
    korisnik_id = db.Column(db.Integer, db.ForeignKey("KORISNIK.korisnik_id"))
    datum_zahteva = db.Column(db.DateTime, nullable=False, default=datetime.now)
    opis_zahteva = db.Column(db.Text, nullable=False)
    status_zahteva = db.Column(db.String(30), nullable=False, server_default="NA_CEKANJU")
    datum_odluke = db.Column(db.DateTime)
    opis_odluke = db.Column(db.Text)

    podudarnost = db.relationship("Podudarnost")
    administrator = db.relationship("Korisnik")


class Dokaz(db.Model):
    __tablename__ = "DOKAZ"
    __table_args__ = SQLITE_OPCIJE_TABELA

    dokaz_id = db.Column(db.Integer, primary_key=True)
    zahtev_id = db.Column(db.Integer, db.ForeignKey("ZAHTEV.zahtev_id"), nullable=False)
    vrsta_dokaza = db.Column(db.String(100), nullable=False)
    opis_dokaza = db.Column(db.Text, nullable=False)

    zahtev = db.relationship("Zahtev")


class Spor(db.Model):
    __tablename__ = "SPOR"
    __table_args__ = (ogranicenje_vrednosti("status_spora", ["OTVOREN", "RESEN"]), SQLITE_OPCIJE_TABELA)

    spor_id = db.Column(db.Integer, primary_key=True)
    zahtev_id = db.Column(db.Integer, db.ForeignKey("ZAHTEV.zahtev_id"), nullable=False)
    korisnik_id = db.Column(db.Integer, db.ForeignKey("KORISNIK.korisnik_id"), nullable=False)
    razlog_spora = db.Column(db.Text, nullable=False)
    status_spora = db.Column(db.String(20), nullable=False, server_default="OTVOREN")
    resenje_spora = db.Column(db.Text)

    zahtev = db.relationship("Zahtev")
    administrator = db.relationship("Korisnik")


class Saglasnost(db.Model):
    __tablename__ = "SAGLASNOST"
    __table_args__ = (
        db.CheckConstraint("saglasnost_za_kontakt IN (0, 1)", name="ck_saglasnost"),
    )

    zahtev_id = db.Column(db.Integer, db.ForeignKey("ZAHTEV.zahtev_id"), primary_key=True)
    korisnik_id = db.Column(db.Integer, db.ForeignKey("KORISNIK.korisnik_id"), primary_key=True)
    saglasnost_za_kontakt = db.Column(db.Boolean, nullable=False)
    datum_saglasnosti = db.Column(db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)

    zahtev = db.relationship("Zahtev")
    korisnik = db.relationship("Korisnik")


class Primopredaja(db.Model):
    __tablename__ = "PRIMOPREDAJA"
    __table_args__ = (
        db.CheckConstraint("potvrda_vlasnika IN (0, 1)", name="ck_vlasnik"),
        db.CheckConstraint("potvrda_pronalazaca IN (0, 1)", name="ck_pronalazac"),
        ogranicenje_vrednosti("status_primopredaje", ["U_DOGOVORU", "DOGOVORENA", "CEKA_POTVRDU", "ZAVRSENA"]),
        SQLITE_OPCIJE_TABELA,
    )

    primopredaja_id = db.Column(db.Integer, primary_key=True)
    zahtev_id = db.Column(db.Integer, db.ForeignKey("ZAHTEV.zahtev_id"), nullable=False, unique=True)
    korisnik_id = db.Column(db.Integer, db.ForeignKey("KORISNIK.korisnik_id"), nullable=False)
    mesto_predaje = db.Column(db.String(200))
    termin_predaje = db.Column(db.DateTime)
    potvrda_vlasnika = db.Column(db.Boolean, nullable=False, server_default="0")
    potvrda_pronalazaca = db.Column(db.Boolean, nullable=False, server_default="0")
    status_primopredaje = db.Column(db.String(30), nullable=False, server_default="U_DOGOVORU")
    datum_zatvaranja = db.Column(db.DateTime)

    zahtev = db.relationship("Zahtev")
    administrator = db.relationship("Korisnik")


# SQLite ne sprovodi dužinu VARCHAR kolona, pa je dodajemo u CHECK uslove.
for tabela in db.metadata.tables.values():
    for kolona in tabela.columns:
        ime = kolona.name
        tip = kolona.type

        if isinstance(tip, db.String):
            uslov = f"typeof({ime}) = 'text' AND instr({ime}, char(0)) = 0"
            if tip.length:
                uslov += f" AND length({ime}) <= {tip.length}"
        elif isinstance(tip, db.DateTime):
            dan = f"substr({ime}, 1, 10)"
            uslov = (f"{dan} >= '1000-01-01' AND date({dan}, '+0 days') IS {dan}"
                     f" AND length({ime}) IN (19, 26)"
                     f" AND datetime(substr({ime}, 1, 19), '+0 seconds') IS substr({ime}, 1, 19)"
                     f" AND (length({ime}) = 19 OR substr({ime}, 20) GLOB '.[0-9][0-9][0-9][0-9][0-9][0-9]')")
        elif isinstance(tip, db.Date):
            dan = f"substr({ime}, 1, 10)"
            uslov = f"{dan} >= '1000-01-01' AND date({dan}, '+0 days') IS {dan} AND length({ime}) = 10"
        else:
            continue

        if kolona.nullable:
            uslov = f"{ime} IS NULL OR ({uslov})"
        tabela.append_constraint(db.CheckConstraint(uslov, name=f"ck_{tabela.name}_{ime}"))
