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

## Organizacija razvoja

Funkcija `create_app()` u `app.py` kreira aplikaciju, registruje Blueprint iz `routes/main.py` i povezuje stranice za greške 404 i 500. Šabloni u `templates/` nasleđuju zajednički `base.html`. Stilovi su u `static/css/`, a testovi u `tests/`. Za fazu 2 planirano je osam SQLAlchemy modela u `models.py` i lokalna SQLite baza u `instance/`.

Stabilna verzija biće na grani `main`. Za svaku funkcionalnu celinu tim će otvarati zasebnu granu. Matija radi na prijavama i podudarnostima, a Tara na preuzimanju od zahteva do zatvaranja prijava. Primeri grana su `feature/prijave` i `feature/zahtevi-dokazi`. Članovi zajedno razvijaju osnovu aplikacije, pregledaju izmene kroz Pull Request i proveravaju povezane procese pre spajanja.

## Pokretanje na Windows-u

Otvorite PowerShell u korenu repozitorijuma. Potreban je Python sa pip-om. Projekat je proveren na Python-u 3.15.2.

### Prvo pokretanje na novom računaru

Ako direktorijum `.venv` već postoji, preskočite prvu komandu. Ako komanda `py` nije dostupna, zamenite je sa `python` ili punom putanjom do instaliranog Python-a.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Pokretanje lokalnog servera

Komande direktno koriste virtuelno okruženje, pa aktivacija nije potrebna. Prva komanda generiše privremeni ključ za trenutni terminal. Ako već imate podešenu promenljivu `SECRET_KEY`, preskočite je. U fazi 1 nema korisničkih sesija i informativna stranica radi i bez ključa.

```powershell
$env:SECRET_KEY = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
.\.venv\Scripts\python.exe app.py
```

Otvorite [lokalnu aplikaciju](http://127.0.0.1:5000/) ili u drugom PowerShell prozoru izvršite sledeću komandu.

```powershell
Start-Process "http://127.0.0.1:5000/"
```

Server se zaustavlja kombinacijom Ctrl+C u prvom terminalu. Koristite ga samo za lokalni razvoj. Ne objavljujte tajni ključ, lokalnu konfiguraciju ili virtuelno okruženje.

### Automatski testovi

Pokrenite iz korena projekta. Testovi koriste Flask test klijent i ne zahtevaju pokrenut server.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Za prvi administratorski nalog planirana je kontrolisana lokalna Flask komanda. Lozinka se neće čuvati u izvornom kodu.

## Status projekta

Faza 1 obuhvata informativnu početnu stranicu, zajednički izgled, obradu grešaka i automatske testove. Baza, nalozi i poslovni procesi planirani su za naredne faze.

## Evidencija korišćenja veštačke inteligencije

U fazi 0 AI asistent je uporedio ER dijagram sa dokumentacijom i izdvojio otvorena pitanja. Tim je pregledao izmene i odobrio pravila A–F uz preciziranja. Asistent je uneo odluke i proverio usklađenost dokumenata.

U fazi 1 AI asistent je pripremio Flask aplikaciju, šablone, stilove i uputstvo za pokretanje. Napisao je i izvršio devet testova. Članovi tima treba da pregledaju kod i samostalno provere pokretanje i testove.
