"""Podnošenje i privatni pregled zahteva za preuzimanje."""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError

from baza import normalizuj
from models import Dokaz, Podudarnost, Prijava, Zahtev, db
from routes.autentifikacija import proveri_pristup, zapocni_promenu
from routes.prijave import javne_prijave

zahtevi = Blueprint("zahtevi", __name__)

STATUSI_ZAHTEVA = {
    "NA_CEKANJU": "Na čekanju",
    "U_OBRADI": "U obradi",
    "U_SPORU": "U sporu",
    "ODOBREN": "Odobren",
    "ODBIJEN": "Odbijen",
}
STATUSI_ZAHTEVA_BLOKIRAJU = ("NA_CEKANJU", "U_OBRADI", "U_SPORU", "ODOBREN")


def konflikt(poruka):
    db.session.rollback()
    abort(409, description=poruka)


def ucitaj_podudarnost(podudarnost_id):
    """Ponovo učitaj par i proveri podnosioca i uslove za novi zahtev."""
    veza = db.session.get(Podudarnost, podudarnost_id, populate_existing=True)
    if veza is None:
        db.session.rollback()
        abort(404)

    gubitak = db.session.get(Prijava, veza.izgubljena_prijava_id, populate_existing=True)
    pronalazak = db.session.get(Prijava, veza.pronadjena_prijava_id, populate_existing=True)
    if gubitak is None or pronalazak is None:
        db.session.rollback()
        abort(404)
    if gubitak.korisnik_id != g.korisnik.korisnik_id:
        # Ne otkrivamo podatke niti postojanje tuđe podudarnosti.
        db.session.rollback()
        abort(404)
    if (veza.status_podudarnosti != "POTENCIJALNA"
            or gubitak.status_prijave != "AKTIVNA"
            or pronalazak.status_prijave != "AKTIVNA"):
        konflikt("Zahtev je moguć samo za potencijalnu podudarnost aktivnih prijava.")

    postojeci = db.session.scalar(db.select(Zahtev.status_zahteva).where(
        Zahtev.podudarnost_id == podudarnost_id,
        Zahtev.status_zahteva.in_(STATUSI_ZAHTEVA_BLOKIRAJU),
    ).order_by(Zahtev.datum_zahteva.desc(), Zahtev.zahtev_id.desc()).limit(1))
    if postojeci in ("NA_CEKANJU", "U_OBRADI", "U_SPORU"):
        konflikt("Za ovu podudarnost već imate aktivan zahtev.")
    if postojeci == "ODOBREN":
        konflikt("Vaš zahtev je odobren. Predmet je u procesu preuzimanja.")
    return veza, gubitak, pronalazak


def procitaj_obrazac():
    """Vrati čiste vrednosti i greške bez upisa u bazu."""
    sirovi_podaci = {
        "opis_zahteva": request.form.get("opis_zahteva", ""),
        "vrsta_dokaza": request.form.get("vrsta_dokaza", ""),
        "opis_dokaza": request.form.get("opis_dokaza", ""),
    }
    podaci = {
        polje: vrednost.strip() for polje, vrednost in sirovi_podaci.items()
    }
    greske = {}

    for polje, vrednost in sirovi_podaci.items():
        if "\x00" in vrednost:
            greske[polje] = "Polje ne sme da sadrži nulti znak. Uklonite ga i pokušajte ponovo."
    if not 10 <= len(podaci["opis_zahteva"]) <= 2000:
        greske.setdefault("opis_zahteva", "Obrazloženje mora imati od 10 do 2.000 znakova.")
    if not 1 <= len(podaci["vrsta_dokaza"]) <= 100:
        greske.setdefault("vrsta_dokaza", "Unesite vrstu dokaza, od 1 do 100 znakova.")
    if not 10 <= len(podaci["opis_dokaza"]) <= 2000:
        greske.setdefault("opis_dokaza", "Opis dokaza mora imati od 10 do 2.000 znakova.")
    return podaci, greske


def proveri_novinu(podudarnost_id, podaci):
    """Novi pokušaj mora dodati obrazloženje i dokaz koji ranije nisu odbijeni."""
    odbijeni = db.session.scalars(db.select(Zahtev).where(
        Zahtev.podudarnost_id == podudarnost_id,
        Zahtev.status_zahteva == "ODBIJEN",
    )).all()
    if not odbijeni:
        return {}

    greske = {}
    prethodna_obrazlozenja = {normalizuj(z.opis_zahteva.strip()) for z in odbijeni}
    if normalizuj(podaci["opis_zahteva"]) in prethodna_obrazlozenja:
        greske["opis_zahteva"] = "Novi zahtev mora sadržati novo obrazloženje."

    prethodni_brojevi = [z.zahtev_id for z in odbijeni]
    prethodni_dokazi = db.session.execute(db.select(
        Dokaz.vrsta_dokaza, Dokaz.opis_dokaza
    ).where(Dokaz.zahtev_id.in_(prethodni_brojevi))).all()
    novi_dokaz = (normalizuj(podaci["vrsta_dokaza"]), normalizuj(podaci["opis_dokaza"]))
    if novi_dokaz in {
        (normalizuj(vrsta.strip()), normalizuj(opis.strip()))
        for vrsta, opis in prethodni_dokazi
    }:
        greske["opis_dokaza"] = "Novi zahtev mora sadržati najmanje jedan nov dokaz."
    return greske


def obrazac(podudarnost, gubitak, pronalazak, podaci, greske, status=200):
    javni_pronalazak = javne_prijave([pronalazak.prijava_id]).get(pronalazak.prijava_id)
    return render_template(
        "zahtevi/obrazac.html", podudarnost=podudarnost, gubitak=gubitak,
        pronalazak_javni=javni_pronalazak, podaci=podaci, greske=greske,
    ), status


@zahtevi.route("/zahtevi/novi/<int:podudarnost_id>", methods=["GET", "POST"])
def podneti_zahtev(podudarnost_id):
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor

    if request.method == "GET":
        veza, gubitak, pronalazak = ucitaj_podudarnost(podudarnost_id)
        podaci = {"opis_zahteva": "", "vrsta_dokaza": "", "opis_dokaza": ""}
        return obrazac(veza, gubitak, pronalazak, podaci, {})

    # Proveri pristup pre obrade unosa, pa validiraj pre zauzimanja prava upisa.
    veza, gubitak, pronalazak = ucitaj_podudarnost(podudarnost_id)
    podaci, greske = procitaj_obrazac()
    if greske:
        return obrazac(veza, gubitak, pronalazak, podaci, greske, 422)

    zapocni_promenu("KORISNIK")
    # Sve relevantne zapise ponovo učitavamo posle BEGIN IMMEDIATE.
    veza, gubitak, pronalazak = ucitaj_podudarnost(podudarnost_id)
    greske = proveri_novinu(podudarnost_id, podaci)
    if greske:
        db.session.rollback()
        return obrazac(veza, gubitak, pronalazak, podaci, greske, 422)

    zahtev = Zahtev(
        podudarnost_id=veza.podudarnost_id,
        korisnik_id=None,
        opis_zahteva=podaci["opis_zahteva"],
        status_zahteva="NA_CEKANJU",
    )
    db.session.add(zahtev)
    try:
        db.session.flush()
        db.session.add(Dokaz(
            zahtev_id=zahtev.zahtev_id,
            vrsta_dokaza=podaci["vrsta_dokaza"],
            opis_dokaza=podaci["opis_dokaza"],
        ))
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise

    flash("Zahtev i dokaz su sačuvani.", "uspeh")
    return redirect(url_for("zahtevi.moje_zahteve"), code=303)


@zahtevi.get("/zahtevi/moji")
def moje_zahteve():
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor

    upit = (db.select(Zahtev)
            .join(Podudarnost, Zahtev.podudarnost_id == Podudarnost.podudarnost_id)
            .join(Prijava, Podudarnost.izgubljena_prijava_id == Prijava.prijava_id)
            .where(Prijava.korisnik_id == g.korisnik.korisnik_id)
            .order_by(Zahtev.datum_zahteva.desc(), Zahtev.zahtev_id.desc()))
    zahtevi_korisnika = db.session.scalars(upit).all()
    brojevi = [z.zahtev_id for z in zahtevi_korisnika]
    pronalasci = javne_prijave([
        z.podudarnost.pronadjena_prijava_id for z in zahtevi_korisnika
    ])
    dokazi_po_zahtevu = {broj: [] for broj in brojevi}
    if brojevi:
        dokazi = db.session.scalars(db.select(Dokaz).where(
            Dokaz.zahtev_id.in_(brojevi)
        ).order_by(Dokaz.dokaz_id)).all()
        for dokaz in dokazi:
            dokazi_po_zahtevu[dokaz.zahtev_id].append(dokaz)

    return render_template(
        "zahtevi/lista.html", zahtevi=zahtevi_korisnika,
        dokazi_po_zahtevu=dokazi_po_zahtevu, statusi=STATUSI_ZAHTEVA,
        javni_pronalasci=pronalasci,
    )
