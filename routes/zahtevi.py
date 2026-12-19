"""Podnošenje i obrada zahteva za preuzimanje."""

from datetime import datetime

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError

from baza import normalizuj
from models import Dokaz, Podudarnost, Prijava, Primopredaja, Saglasnost, Spor, Zahtev, db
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
STATUSI_AKTIVNI = ("NA_CEKANJU", "U_OBRADI", "U_SPORU")


def ucitaj_zahtev(broj):
    zahtev = db.session.get(Zahtev, broj, populate_existing=True)
    if zahtev is None:
        db.session.rollback()
        abort(404)
    podudarnost = db.session.get(Podudarnost, zahtev.podudarnost_id, populate_existing=True)
    gubitak = db.session.get(Prijava, podudarnost.izgubljena_prijava_id, populate_existing=True)
    pronalazak = db.session.get(Prijava, podudarnost.pronadjena_prijava_id, populate_existing=True)
    return zahtev, podudarnost, gubitak, pronalazak


def ucitaj_dokaze_i_sporove(zahtev):
    dokazi = db.session.scalars(db.select(Dokaz).where(
        Dokaz.zahtev_id == zahtev.zahtev_id).order_by(Dokaz.dokaz_id)).all()
    sporovi = db.session.scalars(db.select(Spor).where(
        Spor.zahtev_id == zahtev.zahtev_id).order_by(Spor.spor_id)).all()
    return dokazi, sporovi


def povezani_zahtevi(podudarnost, gubitak, pronalazak):
    """Vrati zahteve koji dele prijavu gubitka ili pronalaska sa ovim parom."""
    podudarnosti = db.select(Podudarnost.podudarnost_id).where(
        db.or_(Podudarnost.izgubljena_prijava_id == gubitak.prijava_id,
               Podudarnost.pronadjena_prijava_id == pronalazak.prijava_id))
    return db.session.scalars(db.select(Zahtev).where(
        Zahtev.podudarnost_id.in_(podudarnosti)
    ).order_by(Zahtev.datum_zahteva, Zahtev.zahtev_id).execution_options(populate_existing=True)).all()


STATUSI_PRIMOPREDAJE = {"U_DOGOVORU": "U dogovoru", "DOGOVORENA": "Dogovorena",
           "CEKA_POTVRDU": "Čeka potvrdu", "ZAVRSENA": "Završena"}


def stanje_primopredaje(zahtev_id, vlasnik_id, pronalazac_id):
    odluke = {}
    for broj in (vlasnik_id, pronalazac_id):
        zapis = db.session.get(Saglasnost, (zahtev_id, broj))
        odluke[broj] = zapis.saglasnost_za_kontakt if zapis else None
    predaja = db.session.scalar(db.select(Primopredaja).where(
        Primopredaja.zahtev_id == zahtev_id))
    return odluke, predaja


def admin_detalj(zahtev, greska=None, status=200):
    zahtev, podudarnost, gubitak, pronalazak = ucitaj_zahtev(zahtev.zahtev_id)
    odluke, predaja = stanje_primopredaje(zahtev.zahtev_id, gubitak.korisnik_id, pronalazak.korisnik_id)
    dokazi, sporovi = ucitaj_dokaze_i_sporove(zahtev)
    return render_template("zahtevi/admin_detalji.html", zahtev=zahtev,
                           saglasnosti=odluke.values(),
                           predaja_status=STATUSI_PRIMOPREDAJE[predaja.status_primopredaje] if predaja else "Nije započeta",
                           dokazi=dokazi, sporovi=sporovi,
                           podudarnost=podudarnost, gubitak=gubitak,
                           pronalazak=pronalazak, statusi=STATUSI_ZAHTEVA,
                           greska=greska or {}), status


@zahtevi.get("/administrator/zahtevi")
def administratorski_zahtevi():
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    status = request.args.get("status", "").strip()
    if status and status not in STATUSI_ZAHTEVA:
        abort(400, description="Izaberite ispravan status zahteva.")
    upit = db.select(Zahtev).order_by(Zahtev.datum_zahteva.desc(), Zahtev.zahtev_id.desc())
    if status:
        upit = upit.where(Zahtev.status_zahteva == status)
    zahtevi_admina = db.session.scalars(upit).all()
    return render_template("zahtevi/admin_lista.html", zahtevi=zahtevi_admina,
                           statusi=STATUSI_ZAHTEVA, izabrani_status=status)


@zahtevi.get("/administrator/zahtevi/<int:zahtev_id>")
def administratorski_detalji(zahtev_id):
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    zahtev, podudarnost, gubitak, pronalazak = ucitaj_zahtev(zahtev_id)
    return admin_detalj(zahtev)


@zahtevi.post("/administrator/zahtevi/<int:zahtev_id>/obrada")
def preuzmi_zahtev(zahtev_id):
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    zapocni_promenu("ADMINISTRATOR")
    zahtev, podudarnost, gubitak, pronalazak = ucitaj_zahtev(zahtev_id)
    if zahtev.status_zahteva != "NA_CEKANJU":
        konflikt("Samo zahtev na čekanju može biti preuzet u obradu.")
    if (podudarnost.status_podudarnosti != "POTENCIJALNA"
            or gubitak.status_prijave != "AKTIVNA" or pronalazak.status_prijave != "AKTIVNA"):
        konflikt("Prijave ili podudarnost su u međuvremenu promenjene.")
    zahtev.status_zahteva = "U_OBRADI"
    zahtev.korisnik_id = g.korisnik.korisnik_id
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
    flash("Zahtev je preuzet u obradu.", "uspeh")
    return redirect(url_for("zahtevi.administratorski_detalji", zahtev_id=zahtev_id), code=303)


def procitaj_odluku():
    odluka = request.form.get("odluka", "").strip()
    opis = request.form.get("opis_odluke", "").strip()
    greske = {}
    if odluka not in ("ODOBREN", "ODBIJEN"):
        greske["odluka"] = "Izaberite da li zahtev odobravate ili odbijate."
    if not 10 <= len(opis) <= 2000 or "\x00" in opis:
        greske["opis_odluke"] = "Obrazloženje mora imati od 10 do 2.000 znakova."
    return odluka, opis, greske


@zahtevi.post("/administrator/zahtevi/<int:zahtev_id>/odluka")
def odluci_o_zahtevu(zahtev_id):
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    odluka, opis, greske = procitaj_odluku()
    if greske:
        zahtev = db.session.get(Zahtev, zahtev_id)
        if zahtev is None:
            abort(404)
        return admin_detalj(zahtev, greska=greske, status=422)
    zapocni_promenu("ADMINISTRATOR")
    zahtev, podudarnost, gubitak, pronalazak = ucitaj_zahtev(zahtev_id)
    if zahtev.status_zahteva != "U_OBRADI":
        konflikt("Odluku možete doneti samo za zahtev koji je u obradi.")
    if zahtev.korisnik_id != g.korisnik.korisnik_id:
        konflikt("Zahtev obrađuje drugi administrator.")
    if odluka == "ODOBREN":
        if (podudarnost.status_podudarnosti != "POTENCIJALNA"
                or gubitak.status_prijave != "AKTIVNA" or pronalazak.status_prijave != "AKTIVNA"):
            konflikt("Prijave ili podudarnost nisu dostupne za odobrenje.")
        povezani = povezani_zahtevi(podudarnost, gubitak, pronalazak)
        brojevi = [z.zahtev_id for z in povezani]
        otvoren_spor = db.session.scalar(db.select(Spor.spor_id).where(
            Spor.zahtev_id.in_(brojevi), Spor.status_spora == "OTVOREN").limit(1))
        if otvoren_spor is not None:
            konflikt("Pre odobrenja rešite sve sporove koji se odnose na ove prijave.")
        konkurenti = [z for z in povezani if z.zahtev_id != zahtev.zahtev_id
                      and z.status_zahteva in STATUSI_AKTIVNI]
        if konkurenti:
            konflikt("Pre odobrenja pojedinačno odbijte sve aktivne konkurentske zahteve.")
        odobren = db.session.scalar(db.select(Zahtev.zahtev_id).join(
            Podudarnost, Zahtev.podudarnost_id == Podudarnost.podudarnost_id
        ).where(Zahtev.status_zahteva == "ODOBREN", db.or_(
            Podudarnost.izgubljena_prijava_id == gubitak.prijava_id,
            Podudarnost.pronadjena_prijava_id == pronalazak.prijava_id)).limit(1))
        if odobren is not None:
            konflikt("Za jednu od povezanih prijava već postoji odobren zahtev.")
        zahtev.status_zahteva = "ODOBREN"
        zahtev.datum_odluke = datetime.now()
        zahtev.opis_odluke = opis
        podudarnost.status_podudarnosti = "POTVRDJENA"
        gubitak.status_prijave = pronalazak.status_prijave = "U_PROCESU_PREUZIMANJA"
        druge_veze = db.session.scalars(db.select(Podudarnost).where(
            Podudarnost.podudarnost_id != podudarnost.podudarnost_id,
            Podudarnost.status_podudarnosti == "POTENCIJALNA",
            db.or_(Podudarnost.izgubljena_prijava_id == gubitak.prijava_id,
                   Podudarnost.pronadjena_prijava_id == pronalazak.prijava_id)
        ).execution_options(populate_existing=True)).all()
        for veza in druge_veze:
            veza.status_podudarnosti = "ODBIJENA"
    else:
        zahtev.status_zahteva = "ODBIJEN"
        zahtev.datum_odluke = datetime.now()
        zahtev.opis_odluke = opis
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
    flash("Odluka o zahtevu je sačuvana.", "uspeh")
    return redirect(url_for("zahtevi.administratorski_detalji", zahtev_id=zahtev_id), code=303)


def procitaj_tekst(polje, najvise=2000):
    vrednost = request.form.get(polje, "").strip()
    return vrednost if 10 <= len(vrednost) <= najvise and "\x00" not in vrednost else None


@zahtevi.post("/administrator/zahtevi/<int:zahtev_id>/sporovi")
def pokreni_spor(zahtev_id):
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    razlog = procitaj_tekst("razlog_spora")
    if razlog is None:
        zahtev = db.session.get(Zahtev, zahtev_id)
        if zahtev is None:
            abort(404)
        return admin_detalj(zahtev, greska={"razlog_spora": "Razlog spora mora imati od 10 do 2.000 znakova."}, status=422)
    zapocni_promenu("ADMINISTRATOR")
    zahtev = db.session.get(Zahtev, zahtev_id, populate_existing=True)
    if zahtev is None:
        abort(404)
    if zahtev.status_zahteva != "U_OBRADI":
        konflikt("Spor možete pokrenuti samo za zahtev u obradi.")
    if zahtev.korisnik_id != g.korisnik.korisnik_id:
        konflikt("Zahtev obrađuje drugi administrator.")
    otvoren = db.session.scalar(db.select(Spor.spor_id).where(
        Spor.zahtev_id == zahtev_id, Spor.status_spora == "OTVOREN").limit(1))
    if otvoren is not None:
        konflikt("Za ovaj zahtev već postoji otvoren spor.")
    db.session.add(Spor(zahtev_id=zahtev_id, korisnik_id=g.korisnik.korisnik_id,
                        razlog_spora=razlog, status_spora="OTVOREN"))
    zahtev.status_zahteva = "U_SPORU"
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
    flash("Spor je pokrenut.", "uspeh")
    return redirect(url_for("zahtevi.administratorski_detalji", zahtev_id=zahtev_id), code=303)


@zahtevi.post("/administrator/sporovi/<int:spor_id>/resenje")
def resi_spor(spor_id):
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    resenje = procitaj_tekst("resenje_spora")
    if resenje is None:
        spor = db.session.get(Spor, spor_id)
        if spor is None:
            abort(404)
        return admin_detalj(db.session.get(Zahtev, spor.zahtev_id),
                            greska={"resenje_spora": "Rešenje mora imati od 10 do 2.000 znakova."}, status=422)
    zapocni_promenu("ADMINISTRATOR")
    spor = db.session.get(Spor, spor_id, populate_existing=True)
    if spor is None:
        abort(404)
    zahtev = db.session.get(Zahtev, spor.zahtev_id, populate_existing=True)
    if spor.status_spora != "OTVOREN" or zahtev.status_zahteva != "U_SPORU":
        konflikt("Možete rešiti samo otvoren spor.")
    spor.status_spora = "RESEN"
    spor.resenje_spora = resenje
    zahtev.status_zahteva = "U_OBRADI"
    zahtev.korisnik_id = g.korisnik.korisnik_id
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
    flash("Spor je rešen, a zahtev je vraćen u obradu.", "uspeh")
    return redirect(url_for("zahtevi.administratorski_detalji", zahtev_id=zahtev.zahtev_id), code=303)


@zahtevi.post("/zahtevi/<int:zahtev_id>/dokazi")
def dodaj_dokaz(zahtev_id):
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    vrsta = request.form.get("vrsta_dokaza", "").strip()
    opis = request.form.get("opis_dokaza", "").strip()
    if not 1 <= len(vrsta) <= 100 or not 10 <= len(opis) <= 2000 or "\x00" in vrsta + opis:
        abort(400, description="Unesite ispravnu vrstu i opis dokaza.")
    zapocni_promenu("KORISNIK")
    zahtev, podudarnost, gubitak, pronalazak = ucitaj_zahtev(zahtev_id)
    if gubitak.korisnik_id != g.korisnik.korisnik_id:
        db.session.rollback()
        abort(404)
    if zahtev.status_zahteva not in ("U_OBRADI", "U_SPORU"):
        konflikt("Dodatne dokaze možete dostaviti samo tokom obrade ili spora.")
    db.session.add(Dokaz(zahtev_id=zahtev_id, vrsta_dokaza=vrsta, opis_dokaza=opis))
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
    flash("Dodatni dokaz je sačuvan.", "uspeh")
    return redirect(url_for("zahtevi.moje_zahteve"), code=303)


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
    sporovi_po_zahtevu = {broj: [] for broj in brojevi}
    if brojevi:
        dokazi = db.session.scalars(db.select(Dokaz).where(
            Dokaz.zahtev_id.in_(brojevi)
        ).order_by(Dokaz.dokaz_id)).all()
        for dokaz in dokazi:
            dokazi_po_zahtevu[dokaz.zahtev_id].append(dokaz)
        sporovi = db.session.scalars(db.select(Spor).where(
            Spor.zahtev_id.in_(brojevi)).order_by(Spor.spor_id)).all()
        for spor in sporovi:
            sporovi_po_zahtevu[spor.zahtev_id].append(spor)

    return render_template(
        "zahtevi/lista.html", zahtevi=zahtevi_korisnika,
        dokazi_po_zahtevu=dokazi_po_zahtevu, statusi=STATUSI_ZAHTEVA,
        javni_pronalasci=pronalasci, sporovi_po_zahtevu=sporovi_po_zahtevu,
    )
