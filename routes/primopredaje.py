"""Saglasnosti i primopredaja između učesnika odobrenog zahteva."""

from datetime import datetime

from flask import Blueprint, abort, flash, g, make_response, redirect, render_template, request, url_for
from sqlalchemy.exc import SQLAlchemyError

from models import Podudarnost, Prijava, Primopredaja, Saglasnost, Spor, Zahtev, db
from routes.autentifikacija import proveri_pristup, zapocni_promenu
from routes.zahtevi import (STATUSI_PRIMOPREDAJE, konflikt, povezani_zahtevi,
                            stanje_primopredaje, ucitaj_zahtev)

primopredaje = Blueprint("primopredaje", __name__)


@primopredaje.get("/primopredaje")
def lista():
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    moje = db.select(Prijava.prijava_id).where(Prijava.korisnik_id == g.korisnik.korisnik_id)
    zahtevi = db.session.scalars(db.select(Zahtev).join(Zahtev.podudarnost).where(
        Zahtev.status_zahteva == "ODOBREN",
        db.or_(Podudarnost.izgubljena_prijava_id.in_(moje),
               Podudarnost.pronadjena_prijava_id.in_(moje))
    ).order_by(Zahtev.zahtev_id.desc())).all()
    return render_template("primopredaje/lista.html", zahtevi=zahtevi)


def proveri_proces(zahtev, veza, gubitak, nalaz, zavrsena):
    status = "ZATVORENA" if zavrsena else "U_PROCESU_PREUZIMANJA"
    if (zahtev.status_zahteva != "ODOBREN" or not zahtev.korisnik_id
            or veza.status_podudarnosti != "POTVRDJENA"
            or gubitak.status_prijave != status or nalaz.status_prijave != status
            or gubitak.korisnik_id == nalaz.korisnik_id):
        konflikt("Primopredaja nije dostupna za ovaj zahtev.")
    povezani = povezani_zahtevi(veza, gubitak, nalaz)
    if any(z.zahtev_id != zahtev.zahtev_id and z.status_zahteva != "ODBIJEN" for z in povezani):
        konflikt("Postoji konkurentski zahtev.")
    if db.session.scalar(db.select(Spor.spor_id).where(
            Spor.zahtev_id.in_([z.zahtev_id for z in povezani]),
            Spor.status_spora == "OTVOREN").limit(1)) is not None:
        konflikt("Primopredaja čeka rešavanje spora.")


def saglasnost(zahtev, odluke, predaja):
    izbor = request.form.get("odluka")
    if izbor not in ("da", "ne"):
        db.session.rollback()
        abort(400)
    broj = g.korisnik.korisnik_id
    vrednost = izbor == "da"
    zapis = db.session.get(Saglasnost, (zahtev.zahtev_id, broj))
    if zapis is None:
        zapis = Saglasnost(zahtev_id=zahtev.zahtev_id, korisnik_id=broj)
        db.session.add(zapis)
    zapis.saglasnost_za_kontakt = vrednost
    odluke[broj] = vrednost
    if all(odluke.values()) and predaja is None:
        db.session.add(Primopredaja(zahtev_id=zahtev.zahtev_id, korisnik_id=zahtev.korisnik_id))
    return "Odluka o saglasnosti je sačuvana."


def potvrdi(predaja, gubitak, nalaz):
    sada = datetime.now()
    if (not predaja.mesto_predaje or not predaja.termin_predaje
            or sada < predaja.termin_predaje):
        konflikt("Potvrda je moguća tek od dogovorenog termina.")
    if g.korisnik.korisnik_id == gubitak.korisnik_id:
        if predaja.potvrda_vlasnika:
            konflikt("Već ste potvrdili primopredaju.")
        predaja.potvrda_vlasnika = True
    else:
        if predaja.potvrda_pronalazaca:
            konflikt("Već ste potvrdili primopredaju.")
        predaja.potvrda_pronalazaca = True
    if predaja.potvrda_vlasnika and predaja.potvrda_pronalazaca:
        predaja.status_primopredaje = "ZAVRSENA"
        predaja.datum_zatvaranja = sada
        gubitak.status_prijave = nalaz.status_prijave = "ZATVORENA"
        return "Primopredaja je završena. Obe prijave su zatvorene."
    predaja.status_primopredaje = "CEKA_POTVRDU"
    return "Vaša potvrda je sačuvana."


@primopredaje.route("/primopredaje/<int:zahtev_id>", methods=["GET", "POST"])
def detalji(zahtev_id):
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    upis = request.method == "POST"
    if upis:
        zapocni_promenu("KORISNIK")
    try:
        zahtev, veza, gubitak, nalaz = ucitaj_zahtev(zahtev_id)
        broj = g.korisnik.korisnik_id
        if broj not in (gubitak.korisnik_id, nalaz.korisnik_id):
            db.session.rollback()
            abort(403)
        odluke, predaja = stanje_primopredaje(zahtev_id, gubitak.korisnik_id, nalaz.korisnik_id)
        kraj = predaja is not None and predaja.status_primopredaje == "ZAVRSENA"
        proveri_proces(zahtev, veza, gubitak, nalaz, kraj)
        obe = all(odluke.values())
        if not upis:
            druga = nalaz if broj == gubitak.korisnik_id else gubitak
            odgovor = make_response(render_template(
                "primopredaje/detalji.html", zahtev_id=zahtev_id, predaja=predaja,
                statusi=STATUSI_PRIMOPREDAJE, kraj=kraj, moja=odluke[broj], obe=obe,
                vlasnik=broj == gubitak.korisnik_id,
                kontakt=druga.korisnik if obe else None, sada=datetime.now()))
            odgovor.headers["Cache-Control"] = "no-store"
            return odgovor
        if kraj:
            konflikt("Primopredaja je završena.")
        radnja = request.form.get("radnja")
        if radnja == "saglasnost":
            poruka = saglasnost(zahtev, odluke, predaja)
        elif not obe or not predaja:
            konflikt("Potrebna je obostrana saglasnost.")
        elif radnja == "potvrda":
            poruka = potvrdi(predaja, gubitak, nalaz)
        elif radnja == "dogovor":
            if predaja.potvrda_vlasnika or predaja.potvrda_pronalazaca:
                konflikt("Posle prve potvrde dogovor je zaključan.")
            mesto = request.form.get("mesto", "").strip()
            vreme = request.form.get("termin", "")
            try:
                termin = datetime.strptime(vreme, "%Y-%m-%dT%H:%M")
            except ValueError:
                termin = None
            if not termin or not 1 <= len(mesto) <= 200 or not mesto.isprintable():
                db.session.rollback()
                return render_template("primopredaje/dogovor.html", mesto=mesto,
                                       vreme=vreme, greska=True), 422
            predaja.mesto_predaje = mesto
            predaja.termin_predaje = termin
            predaja.status_primopredaje = "DOGOVORENA"
            poruka = "Dogovor je sačuvan."
        else:
            db.session.rollback()
            abort(400)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        raise
    flash(poruka, "uspeh")
    return redirect(url_for("primopredaje.detalji", zahtev_id=zahtev_id), code=303)
