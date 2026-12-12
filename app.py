import os

from flask import Flask, render_template

from routes.main import main


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")
    app.register_blueprint(main)

    @app.errorhandler(404)
    def stranica_nije_pronadjena(greska):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def interna_greska(greska):
        return render_template("errors/500.html"), 500

    return app


if __name__ == "__main__":
    create_app().run()
