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
- Flask-WTF za CSRF zaštitu
- MariaDB, Flask-SQLAlchemy i PyMySQL od Faze 2
- XAMPP i phpMyAdmin za lokalni rad od Faze 2
- Python unittest i Flask test client
- Git i GitHub

## Dokumentacija

- [Opis projekta i podela rada](docs/opis-projekta.md)
- [Poslovna pravila i statusi](docs/poslovna-pravila.md)
- [ER dijagram](docs/er-model.png)
- [Relacioni model](docs/relacioni-model.md)

## Organizacija razvoja

Funkcija `create_app()` u `app.py` omogućava zasebnu aplikaciju za svaki test. Registruje CSRF zaštitu, Blueprint iz `routes/main.py` i prikaz grešaka CSRF (400), 404 i 500. Blueprint omogućava da Matija i Tara kasnije odvojeno razvijaju rute. Šabloni u `templates/` nasleđuju `base.html`. Stilovi su u `static/css/`, a testovi u `tests/`.

Stabilna verzija biće na grani `main`. Za svaku funkcionalnu celinu tim će otvarati zasebnu granu. Matija radi na prijavama i podudarnostima, a Tara na preuzimanju od zahteva do zatvaranja prijava. Primeri grana su `feature/prijave` i `feature/zahtevi-dokazi`. Članovi zajedno razvijaju osnovu aplikacije, pregledaju izmene kroz Pull Request i proveravaju povezane procese pre spajanja.

## Pokretanje na Windows-u

Otvorite PowerShell u korenu repozitorijuma. Potreban je Python sa pip-om. Projekat je proveren na Python-u 3.15.2.

### Prvo pokretanje na novom računaru

Za novu kopiju izaberite roditeljski direktorijum. Kloniranje preuzima objavljeni kod. Za neobjavljenu reviziju koristite postojeći lokalni folder ili kopirajte projektne fajlove bez `.venv`, lokalnih podešavanja i keša.

```powershell
git clone https://github.com/Radanovic2001/Lost_and_Found.git Lost_and_Found
Set-Location Lost_and_Found
```

Ako direktorijum `.venv` već postoji, preskočite prvu komandu. Ako komanda `py` nije dostupna, zamenite je sa `python` ili punom putanjom do instaliranog Python-a.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Za Fazu 1 ne treba pokretati XAMPP. Paketi za buduću bazu uključeni su u requirements.txt, ali aplikacija još ne otvara vezu.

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

### Probni podaci i buduća lokalna baza

U Fazi 1 nema unosa poslovnih podataka. Testovi sami kreiraju privremeni ključ i probne rute za CSRF i grešku 500. Za njih nije potrebna baza.

Od Faze 2 svaki član će pokrenuti MariaDB iz XAMPP-a i preko phpMyAdmin-a pripremiti svoju praznu bazu sa `utf8mb4`. Za phpMyAdmin u XAMPP-u pokrenuti i Apache. Lokalno podesiti `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` i `DB_PASSWORD` prema [planu povezivanja](docs/relacioni-model.md#plan-rada-sa-bazom). Za testove koristiti odvojenu probnu bazu. Komande za kreiranje tabela i prvog administratora biće dodate kada budu implementirane.

Kada odgovarajući moduli budu dostupni, pripremiti sledeći probni scenario.

1. Lokalnom Flask komandom kreirati probnog administratora. Registrovati dva izmišljena korisnika sa adresama `ana@example.org` i `iva@example.org`.
2. Ana prijavljuje gubitak plavog ranca, a Iva pronalazak u biblioteci istog dana u prošlosti. Za proveru fizičkog brisanja Ana unosi još jednu nepovezanu prijavu greškom i briše je pre povezivanja.
3. Administrator povezuje prve dve prijave. Ana podnosi zahtev uz dokaz o skrivenoj oznaci u unutrašnjem džepu. Posle provere i odobrenja obe daju saglasnost i unose dogovor.
4. Proveriti odbijanje potvrde pre termina i dozvolu tačno u terminu uz ispunjene ostale uslove. Posle druge potvrde proveriti zatvaranje obe prijave i trajnost podataka posle ponovnog pokretanja.

## Status projekta

Faza 1 obuhvata informativnu početnu stranicu, zajednički izgled, CSRF zaštitu, obradu grešaka i automatske testove. Baza, nalozi i poslovni procesi planirani su za naredne faze.

### Provere revizije faza 0 i 1

Svih 12 testova je prošlo u radnom okruženju i u novom folderu sa svežom instalacijom iz `requirements.txt`. Prva četiri reda su proverena na lokalnom serveru, a simulirani kvar i CSRF preko Flask test klijenta.

| Slučaj | Očekivano | Dobijeno |
|---|---|---|
| GET / | 200, početna stranica | 200 |
| GET /static/css/style.css | 200, CSS | 200 |
| Nepostojeća adresa | 404 | 404 |
| POST na rutu samo za čitanje | 405 | 405 |
| Simuliran kvar | 500 bez internih detalja | 500, detalji skriveni |
| Izostavljen ili izmenjen CSRF token | 400 u oba slučaja | 400 u oba slučaja |
| Ispravan CSRF token u istoj sesiji | 303 ka / | 303 ka / |

Za naredne faze beležiti i granične slučajeve iz probnog scenarija sa očekivanim i stvarnim ishodom nakon izvršenja.

## Evidencija korišćenja veštačke inteligencije

U fazi 0 AI asistent je uporedio ER dijagram sa dokumentacijom i izdvojio otvorena pitanja. Tim je pregledao izmene i odobrio pravila A–F uz preciziranja. Asistent je uneo odluke i proverio usklađenost dokumenata.

U fazi 1 AI asistent je pripremio Flask aplikaciju, šablone, stilove i uputstvo za pokretanje. Napisao je i izvršio devet testova. Članovi tima treba da pregledaju kod i samostalno provere pokretanje i testove.

Tokom revizije faza 0 i 1 asistent je uskladio dokumentaciju sa smernicama tima, pripremio plan MariaDB veze, uključio Flask-WTF, dodao tri CSRF testa i proverio rute. Ova evidencija je osnova za zaseban AI statement prema šablonu fakulteta pri konačnoj predaji. Oba člana treba da razumeju sav predati kod.
