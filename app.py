import os

from click import ClickException
from flask import Flask, render_template
from flask_wtf.csrf import CSRFError, CSRFProtect
from sqlalchemy.exc import SQLAlchemyError

from baza import RAZVOJNA, adresa_baze, kreiraj_tabele
from models import db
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
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    CSRFProtect(app)
    app.register_blueprint(main)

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
