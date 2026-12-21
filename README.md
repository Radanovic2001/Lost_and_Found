# Lost & Found

Lost & Found je studentska veb aplikacija za prijavu izgubljenih i pronađenih predmeta, proveru podudarnosti i dogovor o njihovom preuzimanju. Projekat je izrađen za predmet Razvoj softvera na Ekonomskom fakultetu Univerziteta u Beogradu.

## Tim

- Matija Radanović
- Tara Radosavljević

## Tehnologije

Python 3.13.17, Flask, Jinja2, Flask-SQLAlchemy, SQLite, Flask-WTF, HTML i CSS. Testovi koriste Python `unittest` i Flask test klijent.

## Funkcionalnosti

- Registracija i prijavljivanje korisnika i administratora.
- Prijave izgubljenih i pronađenih predmeta, pretraga i filtriranje.
- Administratorsko povezivanje prijava i pregled podudarnosti.
- Zahtevi za preuzimanje, dokazi, obrada i sporovi.
- Saglasnosti za razmenu kontakata i primopredaja koju potvrđuju obe strane.
- Provere uloge, vlasništva, unosa i CSRF tokena.

## Pokretanje u Windows PowerShell-u

U terminalu otvorite folder projekta. Potrebna je instalacija Python-a 3.13; ova verzija je proverena pri razvoju. Napravite lokalno okruženje i instalirajte biblioteke:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Pripremite lokalnu bazu i pokrenite aplikaciju:

```powershell
.\.venv\Scripts\python.exe -m flask --app app init-db
.\.venv\Scripts\python.exe -m flask --app app run
```

Otvorite <http://127.0.0.1:5000/>. Baza i lokalne tajne se kreiraju u `instance/`. Svaki član projekta koristi svoju lokalnu bazu; ona se ne predaje niti deli.

## Registracija naloga

Na stranici za registraciju običan korisnik ostavlja ulogu `Korisnik`, popunjava podatke i bira lozinku od 10 do 30 znakova.

Za registraciju administratora izaberite ulogu `Administrator` i unesite `ADMIN_REGISTRATION_CODE` iz lokalnog fajla `instance/konfiguracija.json`. Taj fajl ne šaljite, ne prikazujte tokom demonstracije i ne dodajte u Git. Administratorska registracija se može isključiti promenljivom okruženja `ADMIN_REGISTRATION_ENABLED=0`. Aplikacija ima i lokalnu CLI komandu za kreiranje prvog administratora:

```powershell
.\.venv\Scripts\python.exe -m flask --app app kreiraj-administratora
```

## Probni podaci

Za demonstraciju koristite izmišljena imena, kontakte i predmete. Na primer, Ana može prijaviti izgubljen „Plavi časovnik“, a Iva pronađeni „Ručni sat“ sa opisom „Okrugli sat sa plavim kaišem“. Administrator povezuje prijave, Ana podnosi zahtev sa dokazom, a korisnici prolaze saglasnosti i primopredaju. Detaljan proces i pravila nalaze se u [projektnoj dokumentaciji](docs/dokumentacija_projekta.md).

## Testiranje

Pokrenite kompletan skup iz korena projekta:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Testovi koriste izdvojenu testnu bazu. Ne pokrećite istovremeno više instanci testnog skupa. Sažetak rezultata i reprezentativni slučajevi su u [evidenciji testiranja](docs/testiranje.md).

## Poznata ograničenja

- Projekat je namenjen lokalnom pokretanju i studentskoj demonstraciji; nema potvrdu e-pošte, obnovu lozinke ni produkciono HTTPS podešavanje.
- Direktni SQL upisi ne prolaze sve validacije koje sprovode aplikacione forme. Baza i dalje sprovodi strane ključeve, jedinstvenost i poslovna CHECK ograničenja.
- Odbijena podudarnost ostaje u istoriji i prijava pronađenog predmeta ostaje aktivna. Izmena opisa nakon otvaranja poređenja nije automatski detektovana, jer poređenje nema podatak o verziji prijave.
- Korisnici ne treba da unose kontaktne ili poverljive podatke u javno prikazana tekstualna polja.

## Dokumentacija

- [Projektna dokumentacija](docs/dokumentacija_projekta.md)
- [Dijagram konteksta](docs/dijagram_konteksta.png)
- [DTP prvog nivoa](docs/dtp_prvog_nivoa.png)
- [DTP drugog nivoa – prijava predmeta](docs/dtp_drugog_nivoa_prijava.png)
- [DTP drugog nivoa – preuzimanje predmeta](docs/dtp_drugog_nivoa_preuzimanje.png)
- [Polazni ER model](docs/er_model_polazni.png)
- [Implementirani ER model](docs/er_model_implementirani.png)
- [Evidencija testiranja](docs/testiranje.md)
- [Obrazloženje dijagrama](docs/obrazlozenje_dijagrama.docx)

AI statement se predaje kao zaseban dokument prema uputstvu predmeta.
