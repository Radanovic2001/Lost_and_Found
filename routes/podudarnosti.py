import hmac
import json
import sqlite3

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template,
                   request, url_for)
from sqlalchemy.exc import IntegrityError

from models import Podudarnost, Prijava, Zahtev, db
from routes.autentifikacija import proveri_pristup, zapocni_promenu
from routes.prijave import (KATEGORIJE, TIPOVI, javne_prijave, podeli, pozitivan_broj,
                            primeni_filtere, procitaj_filtere)

podudarnosti = Blueprint("podudarnosti", __name__)
OZNAKE = {"POTENCIJALNA": "Potencijalna", "POTVRDJENA": "Potvrđena", "ODBIJENA": "Odbijena"}


@podudarnosti.context_processor
def oznake():
    return dict(tipovi=TIPOVI, oznake=OZNAKE, kategorije=KATEGORIJE)


def moje_veze(korisnik_id):
    moje = db.select(Prijava.prijava_id).where(Prijava.korisnik_id == korisnik_id)
    return db.or_(Podudarnost.izgubljena_prijava_id.in_(moje),
                  Podudarnost.pronadjena_prijava_id.in_(moje))


def broj_potencijalnih(korisnik_id):
    upit = db.select(db.func.count(Podudarnost.podudarnost_id)).where(
        moje_veze(korisnik_id), Podudarnost.status_podudarnosti == "POTENCIJALNA")
    return db.session.scalar(upit)


def konflikt(poruka):
    db.session.rollback()
    abort(409, description=poruka)


def par(gubitak, pronalazak):
    return db.select(Podudarnost.podudarnost_id).where(
        Podudarnost.izgubljena_prijava_id == gubitak,
        Podudarnost.pronadjena_prijava_id == pronalazak)


@podudarnosti.get("/administrator/prijave/<int:prijava_id>/kandidati")
def kandidati(prijava_id):
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    p = db.get_or_404(Prijava, prijava_id)
    if p.status_prijave != "AKTIVNA":
        konflikt("Kandidate možete tražiti samo za aktivnu prijavu.")
    f, greske = procitaj_filtere(kandidat=True)
    if "kategorija" not in request.args and p.vrsta_predmeta in KATEGORIJE:
        f["kategorija"] = p.vrsta_predmeta
    if p.tip_prijave == "GUBITAK":
        postoji = par(p.prijava_id, Prijava.prijava_id)
    else:
        postoji = par(Prijava.prijava_id, p.prijava_id)
    upit = db.select(Prijava).where(
        Prijava.status_prijave == "AKTIVNA", Prijava.tip_prijave != p.tip_prijave,
        Prijava.korisnik_id != p.korisnik_id, ~postoji.exists())
    stranice = None if greske else podeli(primeni_filtere(upit, f), 12)
    return render_template("podudarnosti/kandidati.html", prijava=p, filteri=f,
                           greske=greske, stranice=stranice), 422 if greske else 200


def ucitaj_par(a, b):
    prva = db.session.get(Prijava, a, populate_existing=True)
    druga = db.session.get(Prijava, b, populate_existing=True)
    if prva is None or druga is None:
        db.session.rollback()
        abort(404)
    return prva, druga


def proveri_par(unos, upis=False):
    a = pozitivan_broj(unos.get("prva", ""))
    b = pozitivan_broj(unos.get("druga", ""))
    if not a or not b or a == b:
        abort(400)
    if upis:
        zapocni_promenu("ADMINISTRATOR")
        prva, druga = ucitaj_par(a, b)
    else:
        prva = db.get_or_404(Prijava, a)
        druga = db.get_or_404(Prijava, b)
    if prva.status_prijave != "AKTIVNA" or druga.status_prijave != "AKTIVNA":
        konflikt("Obe prijave moraju biti aktivne.")
    if prva.tip_prijave == druga.tip_prijave or prva.korisnik_id == druga.korisnik_id:
        konflikt("Izaberite gubitak i pronalazak različitih korisnika.")
    if prva.tip_prijave == "PRONALAZAK":
        prva, druga = druga, prva
    upit = par(prva.prijava_id, druga.prijava_id)
    if db.session.scalar(upit) is not None:
        konflikt("Ova podudarnost je već evidentirana.")
    return prva, druga


def potpis_poredjenja(gubitak, pronalazak):
    podaci = []
    for p in (gubitak, pronalazak):
        podaci.append([p.prijava_id, p.korisnik_id, p.tip_prijave, p.status_prijave,
                       p.vrsta_predmeta, p.naziv_predmeta, p.opis_predmeta, p.mesto_dogadjaja,
                       p.datum_dogadjaja.isoformat(), p.datum_prijave.isoformat()])
    poruka = json.dumps(["poredjenje", g.korisnik.korisnik_id, podaci]).encode()
    kljuc = current_app.secret_key
    if isinstance(kljuc, str):
        kljuc = kljuc.encode()
    return hmac.new(kljuc, poruka, "sha256").hexdigest()


@podudarnosti.get("/administrator/podudarnosti/poredjenje")
def poredjenje_prijava():
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    a, b = proveri_par(request.args)
    return render_template("podudarnosti/poredjenje.html", a=a, b=b, potpis=potpis_poredjenja(a, b))


@podudarnosti.post("/administrator/podudarnosti/kreiranje")
def evidentiraj_podudarnost():
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    a, b = proveri_par(request.form, upis=True)
    potpis = request.form.get("potpis", "")
    if not potpis.isascii() or not hmac.compare_digest(potpis, potpis_poredjenja(a, b)):
        konflikt("Poređenje više ne važi. Ponovo pregledajte obe prijave.")
    veza = Podudarnost(izgubljena_prijava_id=a.prijava_id, pronadjena_prijava_id=b.prijava_id,
                       korisnik_id=g.korisnik.korisnik_id)
    db.session.add(veza)
    try:
        db.session.commit()
    except IntegrityError as greska:
        if getattr(greska.orig, "sqlite_errorcode", None) == sqlite3.SQLITE_CONSTRAINT_UNIQUE:
            konflikt("Ova podudarnost je već evidentirana.")
        raise
    flash("Potencijalna podudarnost je evidentirana.", "uspeh")
    return redirect(url_for("podudarnosti.admin_detalji", broj=veza.podudarnost_id), code=303)


def pregled(admin, broj=None):
    odgovor = proveri_pristup("ADMINISTRATOR" if admin else "KORISNIK")
    if odgovor:
        return odgovor
    upit = db.select(Podudarnost)
    if admin:
        upit = upit.options(db.joinedload(Podudarnost.izgubljena_prijava),
                            db.joinedload(Podudarnost.pronadjena_prijava))
    else:
        upit = upit.where(moje_veze(g.korisnik.korisnik_id))
    if broj is None:
        upit = upit.order_by(Podudarnost.podudarnost_id.desc())
        stranice = podeli(upit, 15 if admin else 12)
        veze = stranice.items
        sablon = "podudarnosti/lista.html"
    else:
        veza = db.session.scalar(upit.where(Podudarnost.podudarnost_id == broj))
        if veza is None:
            abort(404)
        stranice = None
        veze = [veza]
        sablon = "podudarnosti/detalji.html"
    javne = {}
    moje = set()
    status_zahteva = None
    if not admin:
        brojevi = set()
        for v in veze:
            brojevi.update((v.izgubljena_prijava_id, v.pronadjena_prijava_id))
        javne = javne_prijave(brojevi)
        moje = set(db.session.scalars(db.select(Prijava.prijava_id).where(
            Prijava.prijava_id.in_(brojevi), Prijava.korisnik_id == g.korisnik.korisnik_id)))
        if broj is not None and veza.izgubljena_prijava_id in moje:
            statusi_zahteva = db.session.scalars(db.select(Zahtev.status_zahteva).where(
                Zahtev.podudarnost_id == veza.podudarnost_id,
            ).order_by(Zahtev.datum_zahteva.desc(), Zahtev.zahtev_id.desc())).all()
            status_zahteva = next((status for status in statusi_zahteva
                                   if status in ("NA_CEKANJU", "U_OBRADI", "U_SPORU")), None)
            if status_zahteva is None and "ODOBREN" in statusi_zahteva:
                status_zahteva = "ODOBREN"
            elif status_zahteva is None and statusi_zahteva:
                status_zahteva = statusi_zahteva[0]
    return render_template(sablon, admin=admin, veze=veze, javne=javne, moje=moje,
                           stranice=stranice, filteri={}, status_zahteva=status_zahteva)


@podudarnosti.get("/administrator/podudarnosti")
def sve_podudarnosti():
    return pregled(True)


@podudarnosti.get("/podudarnosti/moje")
def moje_podudarnosti():
    return pregled(False)


@podudarnosti.get("/administrator/podudarnosti/<int:broj>")
def admin_detalji(broj):
    return pregled(True, broj)


@podudarnosti.get("/podudarnosti/<int:broj>")
def detalji_podudarnosti(broj):
    return pregled(False, broj)


@podudarnosti.route("/administrator/podudarnosti/<int:broj>/odbijanje", methods=["GET", "POST"])
def odbij_podudarnost(broj):
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    if request.method == "POST":
        if request.form.get("potvrda") != "da":
            abort(400)
        zapocni_promenu("ADMINISTRATOR")
    veza = db.get_or_404(Podudarnost, broj, populate_existing=True)
    if veza.status_podudarnosti != "POTENCIJALNA":
        konflikt("Možete odbiti samo potencijalnu podudarnost.")
    zahtevi = db.select(Zahtev.zahtev_id).where(
        Zahtev.podudarnost_id == broj, Zahtev.status_zahteva != "ODBIJEN").limit(1)
    if db.session.scalar(zahtevi) is not None:
        konflikt("Aktivan ili odobren zahtev sprečava odbijanje podudarnosti.")
    if request.method == "GET":
        return render_template("podudarnosti/potvrda_odbijanja.html", v=veza)
    veza.status_podudarnosti = "ODBIJENA"
    db.session.commit()
    flash("Podudarnost je odbijena.", "uspeh")
    return redirect(url_for("podudarnosti.admin_detalji", broj=broj), code=303)
