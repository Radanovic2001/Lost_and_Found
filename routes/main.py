from flask import Blueprint, render_template

main = Blueprint("main", __name__)


@main.get("/")
def pocetna():
    return render_template("pocetna.html")
