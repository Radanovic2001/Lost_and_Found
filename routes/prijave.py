import re
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from baza import normalizuj
from models import Korisnik, Podudarnost, Prijava, db
from routes.autentifikacija import proveri_pristup, zapocni_promenu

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


# Isti obrazac u Pythonu i SQLite. Proveravamo i brojeve razdvojene znacima.
KONTAKT = r"@|https?://|www[.]|(\d\D*){6}|[+][0-9]|[a-z0-9-]+[.](rs|com|org|net)([^a-z]|$)"


def procitaj_obrazac():
    podaci = {}
    greske = {}
    for polje, minimum, maksimum in (("naziv_predmeta", 3, 150), ("opis_predmeta", 10, 2000),
                                    ("mesto_dogadjaja", 2, 200)):
        tekst = request.form.get(polje, "").replace("\r\n", "\n").strip()
        podaci[polje] = tekst
        if not minimum <= len(tekst) <= maksimum:
            greske[polje] = f"Unesite od {minimum} do {maksimum} znakova."

    for polje in ("naziv_predmeta", "mesto_dogadjaja"):
        if re.search(KONTAKT, podaci[polje], re.I) or re.search(KONTAKT, normalizuj(podaci[polje])):
            greske[polje] = "Izostavite kontakt podatke, linkove i dugačke brojeve."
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
            zapocni_promenu("KORISNIK")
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
    upit = db.select(Prijava).where(
        Prijava.korisnik_id == g.korisnik.korisnik_id
    ).order_by(Prijava.datum_prijave.desc(), Prijava.prijava_id.desc())
    stranice = podeli(upit, 12)
    brojevi = [p.prijava_id for p in stranice.items]
    povezane = db.session.scalars(db.select(Prijava.prijava_id).where(
        Prijava.prijava_id.in_(brojevi), podudarnosti(Prijava.prijava_id).exists()))
    return render_template("prijave/lista.html", redovi=stranice.items, admin=False,
                           povezane=set(povezane), stranice=stranice, filteri={})


def pozitivan_broj(tekst):
    if re.fullmatch(r"[0-9]{1,10}", tekst) and 0 < int(tekst) <= 2147483647:
        return int(tekst)


def podeli(upit, velicina):
    broj = pozitivan_broj(request.args.get("strana", "1"))
    if broj is None:
        abort(400)
    return db.paginate(upit, page=broj, per_page=velicina)


def javni_tekst(kolona):
    # NULL se ne može pogoditi pretragom dela skrivenog naziva ili mesta.
    tekst = db.func.normalizuj(kolona)
    ime = db.func.normalizuj(Korisnik.ime + " " + Korisnik.prezime)
    prezime = db.func.normalizuj(Korisnik.prezime + " " + Korisnik.ime)
    potpis = db.select(Korisnik.korisnik_id).where(
        Korisnik.korisnik_id == Prijava.korisnik_id,
        db.or_(db.func.instr(tekst, ime) > 0, db.func.instr(tekst, prezime) > 0)
    ).exists()
    skriveno = db.or_(tekst.regexp_match(KONTAKT), kolona.regexp_match(KONTAKT), potpis)
    return db.case((skriveno, None), else_=kolona)


def javna_kategorija():
    return db.case((Prijava.vrsta_predmeta.in_(KATEGORIJE), Prijava.vrsta_predmeta),
                   else_="Ostalo")


def javne_prijave(brojevi):
    upit = db.select(
        Prijava.prijava_id, Prijava.tip_prijave, Prijava.datum_dogadjaja,
        javna_kategorija().label("vrsta_predmeta"),
        javni_tekst(Prijava.naziv_predmeta).label("naziv_predmeta"),
        javni_tekst(Prijava.mesto_dogadjaja).label("mesto_dogadjaja"),
    ).where(Prijava.prijava_id.in_(brojevi))
    return {p.prijava_id: p for p in db.session.execute(upit)}


def procitaj_filtere(admin=False, kandidat=False):
    polja = ["broj", "naziv", "mesto", "kategorija", "od", "do"]
    if not kandidat:
        polja.append("tip")
    if admin and not kandidat:
        polja.append("status")
    f = {ime: request.args.get(ime, "").strip() for ime in polja}
    greske = []
    if f["broj"] and not pozitivan_broj(f["broj"].removeprefix("#")):
        greske.append("Unesite pozitivan broj prijave.")
    if len(f["naziv"]) > 150 or len(f["mesto"]) > 200:
        greske.append("Naziv može imati do 150 znakova, a mesto do 200.")
    for ime, izbor in (("tip", TIPOVI), ("kategorija", KATEGORIJE), ("status", STATUSI)):
        if f.get(ime) and f[ime] not in izbor:
            greske.append("Izaberite ponuđenu vrednost za polje " + ime + ".")
    for ime in ("od", "do"):
        if f[ime]:
            try:
                dan = date.fromisoformat(f[ime])
                if dan.isoformat() != f[ime] or not date(1000, 1, 1) <= dan <= date.today():
                    raise ValueError
            except ValueError:
                greske.append("Datum mora biti ispravan i najkasnije današnji.")
    if f["od"] and f["do"] and f["od"] > f["do"]:
        greske.append("Početak perioda mora biti pre kraja ili istog dana.")
    return f, greske


def primeni_filtere(upit, f, javno=False):
    if f["broj"]:
        upit = upit.where(Prijava.prijava_id == int(f["broj"].removeprefix("#")))
    for ime, kolona in (("naziv", Prijava.naziv_predmeta), ("mesto", Prijava.mesto_dogadjaja)):
        if f[ime]:
            if javno:
                kolona = javni_tekst(kolona)
            upit = upit.where(db.func.instr(db.func.normalizuj(kolona), normalizuj(f[ime])) > 0)
    if f.get("tip"):
        upit = upit.where(Prijava.tip_prijave == f["tip"])
    if f.get("status"):
        upit = upit.where(Prijava.status_prijave == f["status"])
    if f["kategorija"]:
        kategorija = javna_kategorija() if javno else Prijava.vrsta_predmeta
        upit = upit.where(kategorija == f["kategorija"])
    if f["od"]:
        upit = upit.where(Prijava.datum_dogadjaja >= date.fromisoformat(f["od"]))
    if f["do"]:
        upit = upit.where(Prijava.datum_dogadjaja <= date.fromisoformat(f["do"]))
    return upit.order_by(Prijava.datum_prijave.desc(), Prijava.prijava_id.desc())


@prijave.get("/prijave/pretraga")
def pretraga_prijava():
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    f, greske = procitaj_filtere()
    stranice = None
    redovi = []
    if not greske:
        upit = db.select(Prijava.prijava_id).where(Prijava.status_prijave == "AKTIVNA")
        stranice = podeli(primeni_filtere(upit, f, javno=True), 12)
        javne = javne_prijave(stranice.items)
        redovi = [javne[broj] for broj in stranice.items if broj in javne]
    return render_template("prijave/pretraga.html", filteri=f, greske=greske, kategorije=KATEGORIJE,
                           stranice=stranice, redovi=redovi), 422 if greske else 200


@prijave.get("/administrator/prijave")
def sve_prijave():
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    f, greske = procitaj_filtere(admin=True)
    upit = db.select(Prijava).options(db.joinedload(Prijava.korisnik))
    stranice = None if greske else podeli(primeni_filtere(upit, f), 15)
    return render_template("prijave/lista.html", redovi=stranice.items if stranice else [],
                           admin=True, filteri=f, greske=greske, kategorije=KATEGORIJE,
                           stranice=stranice), 422 if greske else 200


def ucitaj_prijavu(broj, osvezi=False):
    upit = db.select(Prijava).where(Prijava.prijava_id == broj)
    veze = podudarnosti(broj).limit(1)
    if osvezi:
        upit = upit.execution_options(populate_existing=True)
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
    if upis:
        zapocni_promenu("KORISNIK")
    p, dozvoljeno = ucitaj_prijavu(prijava_id, osvezi=upis)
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
