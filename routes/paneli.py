from flask import Blueprint, g, render_template

from routes.autentifikacija import proveri_pristup

paneli = Blueprint("paneli", __name__)


@paneli.get("/korisnik")
def korisnicki_panel():
    odgovor = proveri_pristup("KORISNIK")
    if odgovor:
        return odgovor
    return render_template("paneli/korisnik.html")


@paneli.get("/administrator")
def administratorski_panel():
    odgovor = proveri_pristup("ADMINISTRATOR")
    if odgovor:
        return odgovor
    return render_template("paneli/administrator.html")
