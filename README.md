# Lost & Found

## O projektu

Lost & Found je veb aplikacija namenjena evidentiranju izgubljenih i pronađenih predmeta, njihovoj pretrazi i organizovanju procesa preuzimanja.

Projekat se izrađuje u okviru predmeta Razvoj softvera na Ekonomskom fakultetu Univerziteta u Beogradu, akademske 2026/2027. godine.

## Članovi tima

- Matija Radanović
- Tara Radosavljević

## Planirane funkcionalnosti

- Evidentiranje izgubljenih predmeta
- Evidentiranje pronađenih predmeta
- Pregled i pretraga predmeta
- Izmena i brisanje podataka u skladu sa poslovnim pravilima
- Podnošenje zahteva za preuzimanje predmeta
- Provera vlasništva
- Odobravanje i evidentiranje predaje predmeta

## Tehnologije

- Python
- Flask
- HTML
- CSS
- Jinja2
- SQLAlchemy
- SQLite
- Git i GitHub

## Dokumentacija

- [Opis projekta i podela rada](docs/opis-projekta.md)
- [Poslovna pravila i statusi](docs/poslovna-pravila.md)
- [ER dijagram](docs/er-model.png)
- [Relacioni model](docs/relacioni-model.md)

## Planirana organizacija razvoja

Fajl `app.py` služiće za konfiguraciju i pokretanje, a `models.py` za osam SQLAlchemy modela. Flask Blueprint moduli u `routes/` obuhvatiće autentifikaciju, početne stranice i pojedinačne poslovne funkcionalnosti. Šabloni u `templates/` koristiće zajednički `base.html`. Stilovi će biti u `static/css/`, lokalna baza u `instance/`, a testovi u `tests/`.

Stabilna verzija biće na grani `main`. Za svaku funkcionalnu celinu tim će otvarati zasebnu granu. Matija radi na prijavama i podudarnostima, a Tara na preuzimanju od zahteva do zatvaranja prijava. Primeri grana su `feature/prijave` i `feature/zahtevi-dokazi`. Članovi zajedno razvijaju osnovu aplikacije, pregledaju izmene kroz Pull Request i proveravaju povezane procese pre spajanja.

## Pokretanje aplikacije

Uputstvo će biti dopunjeno tokom razvoja aplikacije.

Za prvi administratorski nalog planirana je kontrolisana lokalna Flask komanda. Lozinka se neće čuvati u izvornom kodu.

## Status projekta

Dokumentacija je usklađena u fazi 0. Implementacija aplikacije još nije započeta.

## Evidencija korišćenja veštačke inteligencije

U fazi 0 AI asistent je uporedio ER dijagram sa dokumentacijom i izdvojio otvorena pitanja. Tim je pregledao izmene i odobrio pravila A–F uz preciziranja. Asistent je uneo odluke i proverio usklađenost dokumenata.
