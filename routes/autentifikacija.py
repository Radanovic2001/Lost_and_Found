"""Pristup nalogu i zajedničke provere za oba tipa korisnika."""

import hmac
import math
import re
import secrets
import sqlite3
import time

from flask import (Blueprint, abort, current_app, flash, g, redirect,
                   render_template, request, session, url_for)
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from baza import zapocni_upis
from models import Korisnik, db

autentifikacija = Blueprint("autentifikacija", __name__)
ZAUZET_EMAIL = "Nalog nije moguće kreirati sa ovom adresom e-pošte. Proverite podatke ili se prijavite."
# I za nepoznatu adresu izvršavamo proveru približno istog trajanja.
METOD_HESIRANJA = "pbkdf2:sha256:600000"
PROBNI_HES = generate_password_hash(secrets.token_hex(32), method=METOD_HESIRANJA)


def ispravan_email(email):
    lokalni, _, domen = email.partition("@")
    if len(email) > 150 or not 1 <= len(lokalni) <= 64:
        return False
    if lokalni.startswith(".") or lokalni.endswith(".") or ".." in lokalni:
        return False
    if not re.fullmatch(r"[a-z0-9.!#$%&'*+/=?^_{}|~-]+", lokalni):
        return False
    return bool(re.fullmatch(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}", domen))


def ispravan_telefon(telefon):
    if len(telefon) > 30 or not re.fullmatch(r"\+?[0-9]+(?:[ -][0-9]+)*", telefon):
        return False
    cifre = re.sub(r"[^0-9]", "", telefon)
    return 8 <= len(cifre) <= 15


def validiraj_registraciju(podaci, lozinka, potvrda):
    greske = {}
    for polje in ("ime", "prezime"):
        vrednost = podaci[polje]
        if not 1 <= len(vrednost) <= 50 or not re.fullmatch(r"[^\W\d_]+(?:[ '’-][^\W\d_]+)*", vrednost):
            greske[polje] = "Unesite od 1 do 50 znakova. Koristite slova, razmak, crticu ili apostrof."
    if not ispravan_email(podaci["email"]):
        greske["email"] = "Unesite ispravnu adresu e-pošte do 150 znakova."
    if not ispravan_telefon(podaci["telefon"]):
        greske["telefon"] = "Unesite 8–15 cifara, po želji sa početnim +, razmacima ili crticama."
    if not lozinka.strip() or not 10 <= len(lozinka) <= 30:
        greske["lozinka"] = "Lozinka mora imati od 10 do 30 znakova i ne može sadržati samo razmake."
    if not potvrda or lozinka != potvrda:
        greske["potvrda"] = "Ponovite istu lozinku."
    return greske


def pronadji_korisnika(email):
    return db.session.scalar(db.select(Korisnik).where(Korisnik.email == email))


def sacuvaj_nalog(podaci, lozinka, uloga, samo_prvi_admin=False):
    """Vraća False samo za zauzetu adresu. Ostale greške obrađuje pozivalac."""

    korisnik = Korisnik(ime=podaci["ime"], prezime=podaci["prezime"], email=podaci["email"],
                        telefon=re.sub(r"[ -]", "", podaci["telefon"]),
                        lozinka_hash=generate_password_hash(lozinka, method=METOD_HESIRANJA),
                        uloga=uloga)
    zapocni_upis()
    if samo_prvi_admin and uloga == "ADMINISTRATOR":
        upit = db.select(Korisnik.korisnik_id).where(Korisnik.uloga == "ADMINISTRATOR")
        if db.session.scalar(upit) is not None:
            db.session.rollback()
            raise ValueError("Administrator već postoji.")
    if pronadji_korisnika(podaci["email"]) is not None:
        db.session.rollback()
        return False
    db.session.add(korisnik)
    try:
        db.session.commit()
    except IntegrityError as greska:
        db.session.rollback()
        # Druga registracija je mogla da zauzme adresu između provere i upisa.
        if (getattr(greska.orig, "sqlite_errorcode", None) == sqlite3.SQLITE_CONSTRAINT_UNIQUE
                and pronadji_korisnika(podaci["email"]) is not None):
            return False
        raise
    return True


def ucitaj_korisnika():
    g.korisnik = None
    if request.endpoint == "static":
        return
    if not (current_app.secret_key or "").strip() or "sqlalchemy" not in current_app.extensions:
        if request.blueprint in ("autentifikacija", "paneli", "prijave", "podudarnosti", "zahtevi"):
            abort(503)
        return
    sifra = session.get("korisnik_id")
    if request.endpoint == "autentifikacija.odjavljivanje":
        return
    if sifra is None:
        if request.blueprint == "autentifikacija" and request.method == "GET":
            db.session.connection()
        return
    sada = int(time.time())
    if sada - session.get("aktivnost", 0) >= 3600:
        session.clear()
        return
    g.korisnik = db.session.get(Korisnik, sifra)
    if g.korisnik is None:
        session.clear()


def preusmeri_na_panel():
    if g.korisnik.uloga == "ADMINISTRATOR":
        return redirect(url_for("paneli.administratorski_panel"), code=303)
    if g.korisnik.uloga == "KORISNIK":
        return redirect(url_for("paneli.korisnicki_panel"), code=303)
    abort(403)


def zapocni_promenu(uloga):
    broj = g.korisnik.korisnik_id
    zapocni_upis()
    g.korisnik = db.session.get(Korisnik, broj, populate_existing=True)
    if g.korisnik is None or g.korisnik.uloga != uloga:
        g.korisnik = None
        db.session.rollback()
        abort(403)


def proveri_pristup(uloga):
    if g.korisnik is None:
        flash("Prijavite se da biste pristupili ovoj stranici.", "obavestenje")
        return redirect(url_for("autentifikacija.prijavljivanje"), code=303)
    if g.korisnik.uloga != uloga:
        abort(403)


MAKSIMALNO_POKUSAJA = 5
PERIOD_POKUSAJA = 900
TRAJANJE_BLOKADE = 900


def administratorska_registracija_dostupna():
    kod = current_app.config.get("ADMIN_REGISTRATION_CODE")
    return (isinstance(kod, str) and len(kod) >= 16 and kod.isprintable()
            and kod == kod.strip() and kod != current_app.secret_key)


def proveri_administratorski_kod(kodovi):
    """Vraća poruku o grešci i broj sekundi do isteka blokade."""
    if not administratorska_registracija_dostupna():
        return "Registracija administratora trenutno nije dostupna.", 0

    adresa = request.remote_addr
    evidencija = current_app.extensions["pokusaji_registracije"]
    tajna = current_app.config["ADMIN_REGISTRATION_CODE"]
    blokada = "Previše neuspešnih pokušaja. Pokušajte ponovo kasnije."
    # Čitanje, poređenje i izmena brojača moraju biti nedeljivi za paralelne zahteve.
    with current_app.extensions["brava_registracije"]:
        sada = time.monotonic()
        for ip, vremena in list(evidencija.items()):
            if len(vremena) == MAKSIMALNO_POKUSAJA:
                if sada >= vremena[-1] + TRAJANJE_BLOKADE:
                    del evidencija[ip]
            else:
                while vremena and sada - vremena[0] >= PERIOD_POKUSAJA:
                    vremena.pop(0)
                if not vremena:
                    del evidencija[ip]

        pokusaji = evidencija.get(adresa, [])
        if len(pokusaji) == MAKSIMALNO_POKUSAJA:
            return blokada, math.ceil(pokusaji[-1] + TRAJANJE_BLOKADE - sada)

        kod = kodovi[0] if len(kodovi) == 1 else ""
        if len(kod) == len(tajna) and hmac.compare_digest(kod.encode(), tajna.encode()):
            evidencija.pop(adresa, None)
            return None, 0

        pokusaji.append(sada)
        evidencija[adresa] = pokusaji
        if len(pokusaji) == MAKSIMALNO_POKUSAJA:
            return blokada, TRAJANJE_BLOKADE
        if not kod:
            return "Unesite jedan administratorski kod.", 0
        return "Administratorski kod nije ispravan.", 0


@autentifikacija.route("/registracija", methods=["GET", "POST"])
def registracija():
    if g.korisnik:
        return preusmeri_na_panel()
    podaci = {}
    greske = {}
    cekanje = 0
    uloga = "KORISNIK"
    if request.method == "POST":
        for polje in ("ime", "prezime", "email", "telefon"):
            podaci[polje] = request.form.get(polje, "").strip()
        podaci["email"] = podaci["email"].lower()
        lozinka = request.form.get("lozinka", "")
        greske = validiraj_registraciju(podaci, lozinka, request.form.get("potvrda", ""))
        uloge = request.form.getlist("uloga")
        kodovi = request.form.getlist("administratorski_kod")
        if uloge and uloge not in (["KORISNIK"], ["ADMINISTRATOR"]):
            greske["uloga"] = "Izaberite ispravnu vrstu naloga."
        elif uloge == ["ADMINISTRATOR"]:
            uloga = "ADMINISTRATOR"
            poruka, cekanje = proveri_administratorski_kod(kodovi)
            if poruka:
                greske["kod"] = poruka
        elif len(kodovi) > 1:
            greske["uloga"] = "Proverite podatke obrasca."
        if not greske:
            if sacuvaj_nalog(podaci, lozinka, uloga):
                flash("Nalog je uspešno kreiran. Sada možete da se prijavite.", "uspeh")
                return redirect(url_for("autentifikacija.prijavljivanje"), code=303)
            greske["email"] = ZAUZET_EMAIL
    html = render_template("autentifikacija/registracija.html", podaci=podaci, greske=greske,
                           uloga=uloga, dostupno=administratorska_registracija_dostupna())
    if cekanje:
        return html, 429, {"Retry-After": str(cekanje)}
    return html


@autentifikacija.route("/prijavljivanje", methods=["GET", "POST"])
def prijavljivanje():
    if g.korisnik:
        return preusmeri_na_panel()
    email = ""
    greska = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        lozinka = request.form.get("lozinka", "")
        if ispravan_email(email) and 10 <= len(lozinka) <= 30:
            korisnik = pronadji_korisnika(email)
            hes = korisnik.lozinka_hash if korisnik else PROBNI_HES
            if check_password_hash(hes, lozinka) and korisnik:
                session.clear()
                session.permanent = True
                session["korisnik_id"] = korisnik.korisnik_id
                g.korisnik = korisnik
                return preusmeri_na_panel()
        greska = "Adresa e-pošte ili lozinka nije ispravna."
    return render_template("autentifikacija/prijavljivanje.html", email=email, greska=greska)


@autentifikacija.post("/odjavljivanje")
def odjavljivanje():
    session.clear()
    flash("Uspešno ste se odjavili.", "uspeh")
    return redirect(url_for("main.pocetna"), code=303)
