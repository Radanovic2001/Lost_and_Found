from flask import Blueprint, g, render_template

from routes.autentifikacija import proveri_pristup
from routes.podudarnosti import broj_potencijalnih

paneli = Blueprint("paneli", __name__)


@paneli.get("/korisnik")
def korisnicki_panel():
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    broj = broj_potencijalnih(g.korisnik.korisnik_id)
    return render_template("paneli/korisnik.html", broj=broj)


@paneli.get("/administrator")
def administratorski_panel():
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    return render_template("paneli/administrator.html")
