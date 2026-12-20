"""Lokalne tajne jedne instalacije. Testovi imaju sopstvene vrednosti u memoriji."""

import json
import os
import secrets
import string
from pathlib import Path
from tempfile import NamedTemporaryFile

from click import ClickException


def nove_vrednosti():
    znaci = string.ascii_letters + string.digits
    return {
        "SECRET_KEY": secrets.token_hex(32),
        "ADMIN_REGISTRATION_CODE": "".join(secrets.choice(znaci) for _ in range(16)),
    }


def sacuvaj_prvi_put(putanja):
    # Objavljujemo tek potpuno zapisan fajl. Drugi proces ne može da ga prepiše.
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=putanja.parent,
                            delete_on_close=False) as fajl:
        json.dump(nove_vrednosti(), fajl, indent=2)
        fajl.close()
        try:
            os.link(fajl.name, putanja)
        except FileExistsError:
            pass  # Drugi proces je prvi završio. Oba će pročitati isti fajl.


def lokalne_vrednosti(folder):
    putanja = Path(folder) / "konfiguracija.json"
    try:
        if putanja.is_symlink() or putanja.is_junction():
            raise ValueError
        # Os.link objavljuje ceo privremeni fajl i neće zameniti postojeći.
        if not putanja.exists():
            sacuvaj_prvi_put(putanja)
        podaci = json.loads(putanja.read_text(encoding="utf-8"))
        kljuc = podaci["SECRET_KEY"]
        kod = podaci["ADMIN_REGISTRATION_CODE"]
        if (not isinstance(kljuc, str) or len(kljuc.strip()) < 32
                or not isinstance(kod, str) or len(kod) < 16 or not kod.isprintable()
                or kod != kod.strip() or kod == kljuc):
            raise ValueError
        return podaci
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        raise ClickException(
            "Ne mogu da učitam instance/konfiguracija.json. Proverite sadržaj i dozvole "
            "ili vratite ispravnu kopiju. Postojeći fajl nije zamenjen."
        ) from None


def podesi_kljuceve(app):
    if app.testing:
        app.config.update(nove_vrednosti())
        return
    lokalno = lokalne_vrednosti(app.instance_path)
    for ime in ("SECRET_KEY", "ADMIN_REGISTRATION_CODE"):
        app.config[ime] = os.getenv(ime, lokalno[ime])
    if os.getenv("ADMIN_REGISTRATION_ENABLED", "1") != "1":
        app.config["ADMIN_REGISTRATION_CODE"] = ""
