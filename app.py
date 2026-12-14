import os
import time
from datetime import timedelta

from click import ClickException, prompt
from flask import Flask, g, render_template, request, session
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.exc import SQLAlchemyError

from baza import RAZVOJNA, TESTNA, adresa_baze, kreiraj_tabele, proveri_vezu
from models import Korisnik, db
from routes.autentifikacija import (ZAUZET_EMAIL, autentifikacija, sacuvaj_nalog,
                                    ucitaj_korisnika, validiraj_registraciju)
from routes.paneli import paneli
from routes.prijave import prijave
from routes.podudarnosti import podudarnosti
from routes.main import main


def create_app(testiranje=False):
    app = Flask(__name__)
    app.config["TESTING"] = testiranje
    # Početna stranica i CSRF ne zahtevaju bazu. Pogrešna konfiguracija
    # zaustavlja samo rad sa bazom, a u testnom režimu odmah prijavljuje grešku.
    try:
        app.config["SQLALCHEMY_DATABASE_URI"] = adresa_baze(testiranje)
    except ValueError as greska:
        if testiranje:
            raise
        app.config["DB_GRESKA"] = str(greska)
    else:
        db.init_app(app)
    app.config.update(SECRET_KEY=os.getenv("SECRET_KEY"), SESSION_COOKIE_HTTPONLY=True,
                      SESSION_COOKIE_SAMESITE="Lax", SESSION_REFRESH_EACH_REQUEST=False,
                      PERMANENT_SESSION_LIFETIME=timedelta(minutes=60))
    # Proveravamo dostupnost ključa pre nego što Flask-WTF pokuša da ga koristi.
    app.before_request(ucitaj_korisnika)
    CSRFProtect(app)
    app.register_blueprint(main)
    app.register_blueprint(autentifikacija)
    app.register_blueprint(paneli)
    app.register_blueprint(prijave)
    app.register_blueprint(podudarnosti)

    @app.after_request
    def privatni_odgovor(odgovor):
        if request.endpoint == "static":
            return odgovor
        odgovor.headers["Cache-Control"] = "no-store"
        # Tek posle CSRF provere i obrade rute znamo da li je pristup uspeo.
        uspeh = 200 <= odgovor.status_code < 300 or odgovor.status_code == 303
        if (uspeh and request.endpoint and request.method in ("GET", "POST")
                and g.get("korisnik") is not None and "korisnik_id" in session):
            session["aktivnost"] = int(time.time())
        return odgovor

    @app.cli.command("kreiraj-administratora")
    def kreiraj_administratora():
        """Kreiraj prvi administratorski nalog lokalnim unosom."""
        if "sqlalchemy" not in app.extensions:
            raise ClickException(app.config["DB_GRESKA"])
        try:
            proveri_vezu(db.session.connection(), TESTNA if testiranje else RAZVOJNA)
            upit = db.select(Korisnik.korisnik_id).where(Korisnik.uloga == "ADMINISTRATOR")
            if db.session.scalar(upit) is not None:
                raise ClickException("Administrator već postoji.")
            podaci = {}
            for polje in ("ime", "prezime", "email", "telefon"):
                podaci[polje] = prompt(polje.capitalize()).strip()
            podaci["email"] = podaci["email"].lower()
            lozinka = prompt("Lozinka", hide_input=True)
            potvrda = prompt("Potvrda lozinke", hide_input=True)
            greske = validiraj_registraciju(podaci, lozinka, potvrda)
            if greske:
                raise ClickException(" ".join(greske.values()))
            db.session.rollback()  # Završavamo čitanje započeto pre ručnog unosa.
            if db.session.scalar(upit.with_for_update()) is not None:
                raise ClickException("Administrator već postoji.")
            if not sacuvaj_nalog(podaci, lozinka, "ADMINISTRATOR"):
                raise ClickException(ZAUZET_EMAIL)
        except (SQLAlchemyError, ValueError):
            db.session.rollback()
            raise ClickException("Proverite vezu, bazu i dozvole za upis.") from None
        print("Administratorski nalog je uspešno kreiran.")

    @app.errorhandler(409)
    def promenjeno_stanje(greska):
        return render_template("errors/409.html", poruka=greska.description), 409

    @app.errorhandler(403)
    def zabranjen_pristup(greska):
        return render_template("errors/403.html"), 403

    @app.errorhandler(503)
    @app.errorhandler(SQLAlchemyError)
    def usluga_nedostupna(greska):
        g.korisnik = None
        if isinstance(greska, SQLAlchemyError):
            db.session.rollback()
        return render_template("errors/503.html"), 503

    @app.cli.command("init-db")
    def init_db():
        """Proveri razvojnu bazu i kreiraj samo tabele koje nedostaju."""
        if "sqlalchemy" not in app.extensions:
            raise ClickException(app.config["DB_GRESKA"])
        try:
            kreiraj_tabele(RAZVOJNA)
        except ValueError as greska:
            raise ClickException(str(greska)) from None
        except SQLAlchemyError as greska:
            uzrok = getattr(greska, "orig", None)
            kod = uzrok.args[0] if uzrok and uzrok.args and isinstance(uzrok.args[0], int) else "?"
            raise ClickException(f"MariaDB ({kod}). Proverite server, nalog i tabele prema README.md.") from None
        print(f"Provereno je {len(db.metadata.tables)} tabela u bazi {RAZVOJNA}.")

    @app.errorhandler(CSRFError)
    def neispravan_token(greska):
        return render_template("errors/400.html"), 400

    @app.errorhandler(404)
    def stranica_nije_pronadjena(greska):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def interna_greska(greska):
        return render_template("errors/500.html"), 500

    return app


if __name__ == "__main__":
    create_app().run()
