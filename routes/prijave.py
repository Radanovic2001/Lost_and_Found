from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from models import Podudarnost, Prijava, db
from routes.autentifikacija import proveri_pristup

prijave = Blueprint("prijave", __name__)

KATEGORIJE = (
    "Dokumenta", "Novčanici", "Ključevi", "Mobilni telefoni", "Računari i tableti",
    "Elektronska oprema", "Torbe i rančevi", "Odeća i obuća", "Nakit i satovi",
    "Naočare", "Knjige i školski pribor", "Sportska oprema", "Ostalo",
)
TIPOVI = {"GUBITAK": "Izgubljen predmet", "PRONALAZAK": "Pronađen predmet"}
STATUSI = {"AKTIVNA": "Aktivna", "U_PROCESU_PREUZIMANJA": "U procesu preuzimanja",
           "ZATVORENA": "Zatvorena"}


@prijave.context_processor
def oznake():
    return dict(tipovi=TIPOVI, statusi=STATUSI)


def procitaj_obrazac():
    podaci = {}
    greske = {}
    for polje, minimum, maksimum in (("naziv_predmeta", 3, 150), ("opis_predmeta", 10, 2000),
                                    ("mesto_dogadjaja", 2, 200)):
        tekst = request.form.get(polje, "").replace("\r\n", "\n").strip()
        podaci[polje] = tekst
        if not minimum <= len(tekst) <= maksimum:
            greske[polje] = f"Unesite od {minimum} do {maksimum} znakova."

    podaci["vrsta_predmeta"] = request.form.get("vrsta_predmeta", "").strip()
    if podaci["vrsta_predmeta"] not in KATEGORIJE:
        greske["vrsta_predmeta"] = "Izaberite kategoriju sa liste."

    datum = request.form.get("datum_dogadjaja", "").strip()
    podaci["datum_dogadjaja"] = datum
    try:
        dan = date.fromisoformat(datum)
        if datum != dan.isoformat() or not date(1000, 1, 1) <= dan <= date.today():
            raise ValueError
        podaci["datum_dogadjaja"] = dan
    except ValueError:
        greske["datum_dogadjaja"] = "Izaberite ispravan datum od 01.01.1000. do danas."
    return podaci, greske


@prijave.route("/prijave/gubitak", methods=["GET", "POST"])
def prijavi_gubitak():
    return kreiraj_prijavu("GUBITAK")


@prijave.route("/prijave/pronalazak", methods=["GET", "POST"])
def prijavi_pronalazak():
    return kreiraj_prijavu("PRONALAZAK")


def kreiraj_prijavu(tip):
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    podaci = {"datum_dogadjaja": date.today()}
    greske = {}
    if request.method == "POST":
        podaci, greske = procitaj_obrazac()
        if not greske:
            nova = Prijava(korisnik_id=g.korisnik.korisnik_id, tip_prijave=tip, **podaci)
            db.session.add(nova)
            db.session.commit()
            flash("Prijava je evidentirana.", "uspeh")
            return redirect(url_for("prijave.detalji_prijave", prijava_id=nova.prijava_id), code=303)
    return render_template("prijave/obrazac.html", tip=tip, p=None, podaci=podaci,
                           kategorije=KATEGORIJE, danas=date.today(), greske=greske), 422 if greske else 200


def podudarnosti(broj):
    return db.select(Podudarnost.podudarnost_id).where(db.or_(
        Podudarnost.izgubljena_prijava_id == broj,
        Podudarnost.pronadjena_prijava_id == broj,
    ))


@prijave.get("/prijave/moje")
def moje_prijave():
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    # Za svaku karticu dobijamo i podatak da li postoji veza, u istom upitu.
    upit = db.select(Prijava, podudarnosti(Prijava.prijava_id).exists()).where(
        Prijava.korisnik_id == g.korisnik.korisnik_id
    ).order_by(Prijava.datum_prijave.desc(), Prijava.prijava_id.desc())
    return render_template("prijave/lista.html", redovi=db.session.execute(upit).all(), admin=False)


@prijave.get("/administrator/prijave")
def sve_prijave():
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    upit = db.select(Prijava).options(db.joinedload(Prijava.korisnik)).order_by(
        Prijava.datum_prijave.desc(), Prijava.prijava_id.desc())
    return render_template("prijave/lista.html", redovi=db.session.scalars(upit).all(), admin=True)


def ucitaj_prijavu(broj, zakljucaj=False):
    upit = db.select(Prijava).where(Prijava.prijava_id == broj)
    veze = podudarnosti(broj).limit(1)
    if zakljucaj:
        # Obe provere čitaju trenutno stanje, čak i kad je sesija ranije čitala korisnika.
        upit = upit.with_for_update()
        veze = veze.with_for_update()
    p = db.session.scalar(upit)
    if p is None:
        abort(404)
    if g.korisnik.uloga != "ADMINISTRATOR" and p.korisnik_id != g.korisnik.korisnik_id:
        abort(403)
    dozvoljeno = (g.korisnik.uloga == "KORISNIK" and p.status_prijave == "AKTIVNA"
                  and db.session.scalar(veze) is None)
    return p, dozvoljeno


@prijave.get("/prijave/<int:prijava_id>")
def detalji_prijave(prijava_id):
    if not g.korisnik or g.korisnik.uloga != "ADMINISTRATOR":
        odgovor = proveri_pristup("KORISNIK")
        if odgovor:
            return odgovor
    p, dozvoljeno = ucitaj_prijavu(prijava_id)
    return render_template("prijave/detalji.html", p=p, dozvoljeno=dozvoljeno)


@prijave.route("/prijave/<int:prijava_id>/izmena", methods=["GET", "POST"])
def izmeni_prijavu(prijava_id):
    return promeni_prijavu(prijava_id, brisanje=False)


@prijave.route("/prijave/<int:prijava_id>/brisanje", methods=["GET", "POST"])
def obrisi_prijavu(prijava_id):
    return promeni_prijavu(prijava_id, brisanje=True)


def promeni_prijavu(prijava_id, brisanje):
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    upis = request.method == "POST"
    p, dozvoljeno = ucitaj_prijavu(prijava_id, zakljucaj=upis)
    if not dozvoljeno:
        db.session.rollback()
        return render_template("prijave/detalji.html", p=p, dozvoljeno=False), 409

    if brisanje:
        if upis and request.form.get("potvrda") == "da":
            db.session.delete(p)
            db.session.commit()
            flash("Prijava je trajno obrisana.", "uspeh")
            return redirect(url_for("prijave.moje_prijave"), code=303)
        if upis:
            db.session.rollback()
        return render_template("prijave/potvrda_brisanja.html", p=p, greska=upis), 422 if upis else 200

    podaci = p
    greske = {}
    if upis:
        podaci, greske = procitaj_obrazac()
        if not greske:
            p.vrsta_predmeta = podaci["vrsta_predmeta"]
            p.naziv_predmeta = podaci["naziv_predmeta"]
            p.opis_predmeta = podaci["opis_predmeta"]
            p.mesto_dogadjaja = podaci["mesto_dogadjaja"]
            p.datum_dogadjaja = podaci["datum_dogadjaja"]
            db.session.commit()
            flash("Izmene su sačuvane.", "uspeh")
            return redirect(url_for("prijave.detalji_prijave", prijava_id=prijava_id), code=303)
        db.session.rollback()
    return render_template("prijave/obrazac.html", tip=p.tip_prijave, p=p, podaci=podaci,
                           kategorije=KATEGORIJE, danas=date.today(), greske=greske), 422 if greske else 200
