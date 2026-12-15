# Lost & Found

## O projektu

Lost & Found je veb aplikacija namenjena evidentiranju izgubljenih i pronađenih predmeta, njihovoj pretrazi i organizovanju procesa preuzimanja.

Projekat se izrađuje u okviru predmeta Razvoj softvera na Ekonomskom fakultetu Univerziteta u Beogradu, akademske 2026/2027. godine.

## Članovi tima

- Matija Radanović
- Tara Radosavljević

## Šta radi aplikacija

Faze 0–5 obuhvataju naloge, dve uloge, unos izgubljenih i pronađenih predmeta, pregled, izmenu i dozvoljeno fizičko brisanje, pretragu, filtriranje i administriranje podudarnosti. Matija radi na prijavama i podudarnostima. Tara preuzima proces preuzimanja. Zahtevi, dokazi, sporovi, saglasnosti i primopredaja još nemaju korisničke rute.

## Prvo pokretanje u Windows CMD terminalu

Otvorite folder u kojem se nalazi `app.py`. Koristite Python 3.12 ili noviji sa ugrađenim sqlite3. Testovi su izvršeni na Pythonu 3.15.2. Za Python 3.12 proverene su sintaksa i deklarisane verzije zavisnosti. Izvršavanje na 3.12 još nije potvrđeno. Svaki član ima sopstveni lokalni fajl baze. Ne kopirajte tuđe virtuelno okruženje, bazu ili ključ.

```cmd
py -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt
```

Ako CMD ne prepoznaje `py`, umesto prve linije upotrebite `python -m venv .venv` ili punu putanju do instaliranog python.exe. Na računaru sa instalacijom Python 3.15 u korisničkom folderu možete koristiti sledeću komandu.

```cmd
"%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe" -m venv .venv
```

U aktiviranom okruženju podesite ključ za trenutni terminal i pripremite bazu.

```cmd
for /f %i in ('python -c "import secrets; print(secrets.token_hex(32))"') do @set "SECRET_KEY=%i"
python -m flask --app app init-db
python -m flask --app app kreiraj-administratora
python -m flask --app app run
```

Otvorite [početnu stranicu](http://127.0.0.1:5000/). Zaustavite server sa Ctrl+C. Komanda za administratora služi samo za prvi nalog. Unesite ime, prezime, email, telefon i dvaput lozinku od 10 do 30 znakova. Lozinka je skrivena tokom unosa. Ostali korisnici se registruju u pregledaču.

`init-db` stvara prazne tabele koje nedostaju u `instance/lost_and_found.db`. Može se ponoviti. Ako struktura postojećeg fajla ne odgovara modelima, zaustavite postupak i proverite fajl. Ne brišite bazu radi otklanjanja greške.

## Svako sledeće pokretanje

U novom CMD terminalu iz korena projekta pokrenite sledeće komande. Ako je prethodni terminal i dalje otvoren sa aktivnim okruženjem i ključem, dovoljna je poslednja linija.

```cmd
call .venv\Scripts\activate.bat
for /f %i in ('python -c "import secrets; print(secrets.token_hex(32))"') do @set "SECRET_KEY=%i"
python -m flask --app app run
```

Komande su za interaktivni CMD. U .bat fajlu umesto %i ide %%i. Novi ključ poništava ranije sesije i potpise poređenja. Podaci u bazi ostaju. Ne objavljujte ključ. Bez njega privatne stranice vraćaju 503.

## Testiranje

U aktiviranom okruženju pokrenite ceo skup.

```cmd
python -m unittest discover -s tests -v
```

Testovi sami pripremaju `instance/lost_and_found_test.db` i privremene testne fajlove. Koristite jednu instancu testnog skupa u datom trenutku. Ne dodajte ručno administratora u testnu bazu jer se proverava kreiranje prvog administratora. Na problem sa vezama između fajlova reagujte proverom lokalnih putanja. Ne brišite baze i ne isključujte provere. Na završnoj proveri prošla su 133 testa bez preskakanja.

## Ponovljiva demonstracija

Za čist početak koristite **zasebnu kopiju projekta bez instance i .venv**. Ponovite prvo pokretanje i koristite izmišljene podatke. Za svaki nalog odaberite novu probnu lozinku koju ne objavljujete. Za sledeće izvođenje možete upotrebiti drugi čist folder ili promeniti sufiks email adresa i nazive predmeta. Ne brišite povezane zapise.

| Ime i prezime | Email | Telefon | Način kreiranja |
| --- | --- | --- | --- |
| Mira Primer | mira.demo@example.org | 0600000001 | Lokalna komanda za administratora |
| Ana Primer | ana.demo@example.org | 0600000002 | Registracija |
| Iva Primer | iva.demo@example.org | 0600000003 | Registracija |

1. Ana prijavljuje gubitak. Izaberite kategoriju Nakit i satovi, naziv Plavi časovnik, opis Plavi kaiš i okruglo kućište, mesto Čitaonica i današnji datum.
2. Iva prijavljuje pronalazak u istoj kategoriji, na istom mestu i istog dana. Naziv je Ručni sat, a opis Okrugli sat sa plavim kaišem. Zapišite oba dodeljena broja.
3. Ana proverava pretragu po broju druge prijave i reči sat. Nema tuđeg opisa ili kontakata. Pre povezivanja proverite izmenu. Za probu brisanja unesite još jednu nepovezanu prijavu i obrišite samo taj probni duplikat.
4. Mira bira Sve prijave, detalje Anine prijave, Pronađi kandidate, Uporedi prijave i Evidentiraj podudarnost. Obe korisničke table po ponovnom učitavanju prikazuju po jednu potencijalnu vezu. Izmena i brisanje su blokirani.
5. Za demonstraciju odbijanja povežite posebne probne prijave različitih predmeta pa odbijte taj par. Odbijena veza ostaje u istoriji. Prekinite i ponovo pokrenite aplikaciju, prijavite se i proverite trajnost zapisa.

## Dokumentacija i ograničenja

- [SQLite, provere, transakcije i uputstvo za Taru](docs/migracija-sqlite.md)
- [Odbrana funkcionalnosti faza 0–5](docs/odbrana.md)
- [Opis projekta i podela rada](docs/opis-projekta.md)
- [Poslovna pravila](docs/poslovna-pravila.md)
- [ER dijagram](docs/er-model.png) i [relacioni model](docs/relacioni-model.md)

Lokalni studentski projekat nema ograničavanje pokušaja prijave, potvrdu email adrese, resetovanje lozinke ni produkciono podešavanje HTTPS-a. Ne koristite stvarne lične podatke. Slobodan tekst ne može se pouzdano anonimizovati. Ne delite aktivni SQLite fajl preko mrežnog ili sinhronizovanog direktorijuma. Git prenosi kod i dokumentaciju. Svako pokreće init-db lokalno.

## Evidencija korišćenja AI

AI je pomoć pri planiranju, proveri dokumentacije, izradi koda, testiranju i objašnjavanju rešenja. U migraciji je prilagodio konfiguraciju, ograničenja, pretragu i transakcije, testove i uputstva. Tim pregleda izmene, ponavlja demonstraciju i samostalno objašnjava kod. Za predaju pripremiti zaseban AI statement prema uputstvu fakulteta. [Detaljnija evidencija prethodnih faza](docs/odbrana.md#evidencija-korišćenja-veštačke-inteligencije).
