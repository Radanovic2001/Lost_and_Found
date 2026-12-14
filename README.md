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

U VS Code-u otvorite Command Prompt (CMD) u korenu repozitorijuma. Potreban je Python sa pip-om. Projekat je proveren na Python-u 3.15.2.

### Prvo pokretanje na novom računaru

Za novu kopiju izaberite roditeljski direktorijum. Kloniranje preuzima objavljeni kod. Za neobjavljenu reviziju koristite postojeći lokalni folder ili kopirajte projektne fajlove bez `.venv`, lokalnih podešavanja i keša.

```cmd
git clone https://github.com/Radanovic2001/Lost_and_Found.git Lost_and_Found
cd /d Lost_and_Found
```

Ako direktorijum `.venv` već postoji, preskočite prvu komandu. Ako komanda `py` nije dostupna, zamenite je sa `python` ili punom putanjom do instaliranog Python-a.

```cmd
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Početna stranica i CSRF provere rade i bez baze. Komanda init-db i testovi baze proveravaju pristup pre rada.

### Faza 2 – lokalna MariaDB

Pre prvog poziva `init-db` proverite strogi SQL režim prema uputstvu ispod. Modul `baza.py` sadrži podešavanje veze i provere baze, `models.py` definiše tabele, a `app.py` registruje Flask komandu.

Matija i Tara prate iste korake na svojim računarima. Ne razmenjujte naloge, lozinke ili izvoze baze.

1. U XAMPP Control Panel-u pokrenite **MySQL** (MariaDB na portu 3306) i **Apache** za [phpMyAdmin](http://localhost/phpmyadmin/).
2. U **Databases** pronađite `lost_and_found`. Ako nedostaje, unesite to ime, izaberite `utf8mb4_unicode_ci` i kliknite **Create**. Ponovite za zasebnu praznu `lost_and_found_test`. Ako baza već postoji, proverite kolaciju u **Operations** i tabele u **Structure**. Ne brišite ih. Testna baza mora služiti isključivo testovima.
3. U **User accounts → Add user account** napravite namenski lokalni nalog sa jakom lozinkom za lokalnu vezu. Bez globalnih prava, kroz **Edit privileges → Database-specific privileges** za odgovarajuću bazu dodelite SELECT, INSERT, UPDATE, DELETE, CREATE i REFERENCES. Preporučuju se odvojeni nalozi za razvojnu i testnu bazu. Isti nalog može koristiti obe samo ako ima prava na obe.
4. U CMD-u unesite sledeće komande. Kada se pojavi pitanje za korisnika, unesite ime svog naloga. Lozinku unesite samo na skrivenom Python upitu. Komanda otvara podređeni CMD u istom prozoru. U njemu nastavite od koraka 5. Lozinka se prenosi promenljivom okruženja, bez prikaza u istoriji. Ne ispisujte ceo sadržaj okruženja i ne šaljite lozinku.

```cmd
set "DB_HOST=127.0.0.1"
set "DB_PORT=3306"
set "DB_NAME=lost_and_found"
set "DB_TEST_NAME=lost_and_found_test"
set "DB_ALLOW_EMPTY_PASSWORD="
set "DB_USER="
set /p "DB_USER=MariaDB korisnik: "
.venv\Scripts\python.exe -c "import os,getpass,subprocess; os.environ['DB_PASSWORD']=getpass.getpass('MariaDB lozinka: '); subprocess.run(['cmd.exe','/d'])"
```

Samo ako vaš postojeći lokalni nalog stvarno nema lozinku, umesto poslednje komande koristite sledeće dve. CMD uklanja promenljivu kada joj zadate praznu vrednost. Zato je za ovaj slučaj potrebna izričita dozvola.

```cmd
set "DB_PASSWORD="
set "DB_ALLOW_EMPTY_PASSWORD=1"
```

Podešavanja važe u trenutnom terminalu i njegovim potomcima. Posle rada zatvorite terminal. Za promenu naloga izađite iz podređenog CMD-a sa `exit`, zatim ponovite korak 4. Ako je kolacija prazne testne baze `utf8mb4_general_ci`, u phpMyAdmin-u izaberite baš **lost_and_found_test → Operations → Collation → utf8mb4_unicode_ci**. Ne uređujte db.opt ručno i ne menjajte postojeće tabele.

5. Prvo pokrenite sve testove. Grupa TestMariaDB kreira samo nedostajuće tabele u postojećoj testnoj bazi. Proverite da nema preskočenih testova ili grešaka.

```cmd
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

6. Posle provera ponovite korak 4 sa razvojnim nalogom ako je različit. Kreirajte nedostajuće tabele u razvojnoj bazi.

```cmd
.\.venv\Scripts\python.exe -m flask --app app init-db
```

7. Osvežite **Structure** i proverite osam tabela prema [relacionom modelu](docs/relacioni-model.md). Windows može prikazati mala slova. Komanda broji proverene modele, uključujući postojeće tabele. Ne menja strukturu postojećih tabela. Ako se strukture razlikuju, prvo uporedite definicije. MariaDB može zadržati tabele kreirane pre greške u nekoj narednoj CREATE naredbi.

**Problemi sa vezom.** Kod 1045 upućuje na podatke naloga, 1044 na prava, 1049 na nepostojeću bazu, a 2003 na dostupnost servera i port. Proverite da su uključene provere stranih ključeva, CHECK ograničenja i strogi SQL režim. Ako je grupa preskočena, proverite DB_TEST_NAME, DB_USER i DB_PASSWORD u istom terminalu.

### Trajno podešavanje strogog SQL režima u XAMPP-u

1. U phpMyAdmin-u na kartici SQL izvršite sledeći upit i zabeležite obe liste. Prva opisuje podrazumevane režime servera, druga trenutnu vezu.

   ```sql
   SELECT @@GLOBAL.sql_mode AS globalni_rezimi, @@SESSION.sql_mode AS rezimi_veze;
   ```

2. U XAMPP Control Panel-u u redu MySQL otvorite **Config → my.ini**. U standardnoj instalaciji putanja je `C:\xampp\mysql\bin\my.ini`. Sačuvajte rezervnu kopiju van projekta. U odeljku `[mysqld]` pronađite aktivnu liniju `sql_mode` ili `sql-mode`. Ako već sadrži `STRICT_TRANS_TABLES` ili `STRICT_ALL_TABLES`, drugi strogi režim nije potreban.
3. Promena utiče na sve aplikacije na tom serveru. Kada je bezbedno prekinuti rad, zatvorite aplikacije koje koriste bazu i kliknite **Stop** za MySQL. Dopunite postojeću liniju uz očuvanje svih ostalih režima. Ako linije nema, dodajte je jednom u `[mysqld]` koristeći prethodno zabeleženu globalnu listu i strogi režim. Ako se liste razlikuju, proverite da li uređujete aktivni fajl pre izmene.

   Primer postojeće linije

   ```ini
   sql_mode=NO_ZERO_IN_DATE,NO_ZERO_DATE,NO_ENGINE_SUBSTITUTION
   ```

   Ista linija posle dopune

   ```ini
   sql_mode=NO_ZERO_IN_DATE,NO_ZERO_DATE,NO_ENGINE_SUBSTITUTION,STRICT_TRANS_TABLES
   ```

4. Sačuvajte fajl, kliknite **Start** za MySQL i ponovite upit iz nove veze u phpMyAdmin-u. Proverite da obe liste sadrže strogi režim i prethodne režime. Ako se server ne pokrene, proverite XAMPP dnevnik i vratite rezervnu kopiju dok je server zaustavljen. `SET SESSION` važi samo za tekuću vezu.
5. Ponovite `init-db` i automatske testove iz CMD-a sa podešenim promenljivama okruženja. Ponovo pokrenite Flask da bi koristio nove veze.

### Pokretanje lokalnog servera

Komanda koristi virtuelno okruženje direktno. Ako SECRET_KEY nije podešen, sledeća komanda generiše privremeni ključ samo za serverski proces.

```cmd
.venv\Scripts\python.exe -c "import os,secrets; os.environ.setdefault('SECRET_KEY',secrets.token_hex(32)); from app import create_app; create_app().run()"
```

Otvorite [lokalnu aplikaciju](http://127.0.0.1:5000/) ili u drugom CMD prozoru izvršite sledeću komandu.

```cmd
start "" "http://127.0.0.1:5000/"
```

Server se zaustavlja kombinacijom Ctrl+C u prvom terminalu. Koristite ga samo za lokalni razvoj. Ne objavljujte tajni ključ, lokalnu konfiguraciju ili virtuelno okruženje.

### Automatski testovi

Pokrenite iz korena projekta. Testovi koriste Flask test klijent i ne zahtevaju pokrenut server.

```cmd
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Za samo 12 provera interfejsa i CSRF zaštite bez MariaDB pokrenite sledeću komandu.

```cmd
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_app.py -v
```

### Probni podaci

U Fazi 1 nema unosa poslovnih podataka. Testovi sami kreiraju privremeni ključ i probne rute za CSRF i grešku 500. Za njih nije potrebna baza.

U Fazi 2 testovi sami generišu izmišljene zapise u testnoj bazi. Ne uvozite SQL izvoz i ne unosite stvarne podatke. Testovi poništavaju nepotvrđene izmene. Test trajnosti uklanja samo sopstveni par korisnik–prijava. Pri prekidu procesa nakon commit-a probni redovi mogu ostati u testnoj bazi.

Kada odgovarajući moduli budu dostupni, pripremiti sledeći probni scenario.

1. Lokalnom Flask komandom kreirati probnog administratora. Registrovati dva izmišljena korisnika sa adresama `ana@example.org` i `iva@example.org`.
2. Ana prijavljuje gubitak plavog ranca, a Iva pronalazak u biblioteci istog dana u prošlosti. Za proveru fizičkog brisanja Ana unosi još jednu nepovezanu prijavu greškom i briše je pre povezivanja.
3. Administrator povezuje prve dve prijave. Ana podnosi zahtev uz dokaz o skrivenoj oznaci u unutrašnjem džepu. Posle provere i odobrenja obe daju saglasnost i unose dogovor.
4. Proveriti odbijanje potvrde pre termina i dozvolu tačno u terminu uz ispunjene ostale uslove. Posle druge potvrde proveriti zatvaranje obe prijave i trajnost podataka posle ponovnog pokretanja.

## Status projekta

[Faza 5](#faza-5--pretraga-i-podudarnosti) obuhvata pretragu aktivnih predmeta, administrativni pregled, poređenje kandidata, evidentiranje i odbijanje parova i korisnički pregled podudarnosti. Šema baze i postupak pokretanja ostaju isti. Za nastavak razvoja pogledajte [uputstvo za Taru](#uputstvo-za-taru).

Faza 4 dodaje evidentiranje gubitka i pronalaska, pregled, izmenu i fizičko brisanje dozvoljenih prijava. Administrator ima pregled svih prijava. [Vodič za Fazu 4](#faza-4--prijave-predmeta) sadrži postupak provere.

Faza 1 obuhvata početnu stranicu, obradu grešaka i CSRF zaštitu. U Fazi 2 dodati su modeli, konfiguracija, komanda init-db i testovi. Faza 3 obuhvata naloge, sesiju, autorizaciju i kontrolne table. [Pokretanje Faze 3 i vodič za odbranu](#faza-3--pokretanje-i-odbrana) objašnjavaju prijavljivanje i lokalno kreiranje administratora.

### Provera Faze 2 na izolovanim instancama XAMPP MariaDB 10.4.32

Svih 26 testova prošlo je bez preskakanja na obe izolovane instance, jednoj sa `STRICT_TRANS_TABLES` i drugoj sa `STRICT_ALL_TABLES`. Provereni su upis, čitanje, rollback, strani ključevi, zabrana duplikata, uloge, statusi i logičke vrednosti. Na svakoj instanci komanda `init-db` uspešno je izvršena dva puta. Pregled informacionih tabela servera potvrdio je 8 InnoDB tabela, 53 kolone, 8 primarnih i 13 stranih ključeva, 3 UNIQUE i 10 CHECK ograničenja. Pristup glavnom XAMPP serveru proverava se zasebno na računaru svakog člana tima.

Pri nepotpunoj CMD konfiguraciji prethodno je svih 12 testova interfejsa padalo već pri kreiranju aplikacije. Sada se greška podešavanja čuva u DB_GRESKA i prijavljuje pri pozivu init-db. Testni režim odmah prijavljuje neispravnu konfiguraciju kada je DB_TEST_NAME zadat. Ako ime nije zadato, grupa se označava kao preskočena i rezultat ne predstavlja potpunu proveru. Server mora prijaviti isti port kao konfiguracija veze. Podrazumevani port je 3306.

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

## Faza 2 – vodič za odbranu

### app.py i baza.py – redosled izvršavanja

`app.py` registruje komandu i obrađuje greške. Funkcije u `baza.py` koriste isti objekat `db` iz `models.py`. Konstante `RAZVOJNA` i `TESTNA` određuju dozvoljene nazive baza. Komanda prosleđuje prvi naziv funkciji `kreiraj_tabele(ocekivana)`, a integracioni testovi drugi.

U `proveri_vezu(veza, ocekivana)` rezultat upita se raspakuje u imenovane promenljive. Vrednost `@@sql_mode` opisuje trenutnu vezu. Metoda `split(",")` razdvaja režime, `strip()` uklanja okolne razmake, a `upper()` ujednačava velika slova. Skup omogućava proveru celih naziva. Ako oba dozvoljena naziva nedostaju, funkcija podiže `ValueError` pre kreiranja tabela. Test `test_strogi_sql_rezim` simulira odgovore servera i proverava i slučajeve kada je dozvoljeni naziv samo deo dužeg teksta.

1. `create_app(testiranje=False)` vraća Flask aplikaciju. Parametar bira konfiguraciju pre inicijalizacije. Bez konfiguracije aplikacija i dalje registruje Blueprint i CSRF zaštitu. Kada se traži baza, `adresa_baze` čita odgovarajući naziv, proverava host, port i pristupne podatke, pa vraća SQLAlchemy URL. `URL.create` odvojeno prima korisnika i lozinku, tako da posebni znaci ne menjaju strukturu adrese. `mysql+pymysql` bira dijalekt i drajver. `db.init_app(app)` povezuje zajednički objekat db sa konkretnom aplikacijom. Stvarna konekcija otvara se tek kada se zatraži.
2. Flask za CLI komandu automatski postavlja aplikacioni kontekst. U testovima se on eksplicitno otvara kroz `app.app_context()`. Funkcija `kreiraj_tabele` poredi očekivano ime sa konfiguracijom. Zatim `proveri_vezu` jednim SELECT upitom čita stvarnu bazu, verziju, port, kodiranje baze i veze, kolaciju i aktivne provere. Metoda `one()` očekuje jedan rezultat. Neodgovarajuća vrednost prekida postupak. `text()` označava SQL tekst koji SQLAlchemy izvršava.
3. `inspect(veza)` čita metapodatke servera. `proveri_tabele` poredi kolone, tipove, obaveznost, očekivane početne vrednosti, ključeve, jedinstvenost i imena CHECK ograničenja. Upit nad information_schema.TABLES proverava InnoDB i kolaciju. Ista imena CHECK ograničenja ne garantuju jednakost izraza. Zato u testnoj bazi pokušavamo i neispravne upise. Pre kreiranja nedostajuće tabele su dozvoljene, a posle `db.create_all()` parametar `kompletna=True` zahteva sve modele. Komanda ne vrši migracije. ClickException iz Flask-ove zavisnosti Click prikazuje grešku u terminalu bez ispisa lozinke i vraća neuspešan izlazni status.

### models.py i značenje veza

Svaka klasa predstavlja tabelu, objekat jedan red. `__tablename__` čuva dogovoreno ime. `db.Column` određuje tip, dužinu i ograničenja svakog [atributa](docs/relacioni-model.md). Integer je ceo broj, String ograničen tekst, Text duži opis, Date datum, DateTime datum sa vremenom, a Boolean logička vrednost. `nullable=False` zabranjuje NULL, ali prazne tekstove treba posebno proveravati. `default=datetime.now` prosleđuje funkciju koju ORM poziva pri unosu, a `onupdate` ažurira vreme pri promeni odluke preko ORM-a. `server_default` baza primenjuje kada se kolona izostavi. Obe potvrde počinju od nule.

`__table_args__` objedinjuje opcije tabele i ograničenja. Funkcija `dozvoljeno` od unapred definisanog imena kolone i liste oznaka pravi CHECK. U nju se ne prosleđuju korisnički unosi. Poređenje BINARY zahteva tačna slova i razmake jer utf8mb4_unicode_ci izjednačava velika i mala slova. Za tri logička polja CHECK ograničava vrednosti na 0 i 1.

| Klasa | Kako objasniti vezu i ključ |
|---|---|
| Korisnik | Jedan identifikator za obe uloge. Jedinstveni email sprečava dva naloga sa istom adresom. |
| Prijava | korisnik_id označava podnosioca. Tip razlikuje gubitak i pronalazak. |
| Podudarnost | foreign_keys određuje kojom se od dve kolone stiže do odgovarajuće prijave. UniqueConstraint zabranjuje ponavljanje para, ali dozvoljava svaku prijavu u drugim parovima. korisnik_id je administrator. |
| Zahtev | Preko podudarnosti i prijave gubitka dolazimo do podnosioca. Administrator može biti NULL dok ne preuzme zahtev. Ista podudarnost može imati istoriju zahteva. |
| Dokaz | Svaki dokaz pripada jednom zahtevu. Više dokaza može imati isti zahtev_id. |
| Spor | Povezuje zahtev sa administratorom. Rešenje je opciono do rešavanja. |
| Saglasnost | Oba strana ključa čine jedan primarni ključ. Promena odluke ažurira red. Izostanak reda znači da učesnik nije odlučio. |
| Primopredaja | Jedinstven zahtev_id dozvoljava najviše jednu predaju. Administrator se preuzima iz zahteva u budućem procesu. Dogovor i datum završetka mogu biti prazni. |

`db.ForeignKey` postavlja ograničenje u bazi. `db.relationship` omogućava čitanje povezanog objekta bez dodatne kolone. Od primopredaje preko zahteva i podudarnosti dolazimo do prijave gubitka, a zatim do korisnika. Bez kaskadnog brisanja baza odbija brisanje prijave na koju upućuje podudarnost.

**Granica odgovornosti.** Baza čuva ključeve, obaveznost, jedinstvenost i dozvoljene vrednosti. Uloge povezanih korisnika, poređenje tipova i vlasnika dve prijave, vremenske uslove, broj aktivnih zahteva i sporova, dokaze, prelaze statusa i saglasnosti proveravaće buduće poslovne funkcije u transakcijama. Sam strani ključ ne dokazuje da je korisnik administrator.

### tests/test_models.py i primer toka

Testovi bez servera porede definicije sa Markdown tabelama, generišu SQL bez izvršavanja i pomoću Mock i patch simuliraju pogrešna podešavanja. TestMariaDB u setUpClass bira samo testnu bazu. setUp pre svakog testa proverava sesiju. Pomoćne funkcije prave izmišljene osobe i prijave. UUID obezbeđuje različite adrese, a Werkzeug hešira privremenu lozinku.

U primeru se dve prijave ranca povezuju preko podudarnosti. `add` prijavljuje objekat sesiji, `flush` šalje izmene bazi i dodeljuje identifikatore bez završetka transakcije. `select` i `where` biraju zapise za određeni ključ, `scalar` vraća jednu vrednost, a `scalars(...).all()` listu objekata. `get` čita po primarnom ključu, uključujući par ključeva saglasnosti. `expire_all` i `refresh` omogućavaju ponovno čitanje iz baze.

Test trajnosti koristi `commit`, novu sesiju i proveru identiteta pre brisanja svojih redova. U testu duplog email-a `rollback` poništava i prvi još nepotvrđeni upis. Zatim se proverava da sesija prihvata ispravan unos. `begin_nested` čuva tačku povratka za svaku očekivanu grešku u složenom scenariju. Direktni UPDATE upiti sa vezanim parametrima proveravaju da sam server odbija nedozvoljene vrednosti. Kod 4025 označava prekršen CHECK, 1062 duplikat, 1048 nedozvoljeni NULL, a 1406 predugačak unos. `remove` na kraju testa zatvara sesiju i poništava nepotvrđene izmene.

## Faza 3 – pokretanje i odbrana

### Brzi početak u CMD-u

Uključite MySQL u XAMPP-u. U korenu projekta koristite postojeće virtuelno okruženje i namenski MariaDB nalog sa pravima samo za odgovarajuću bazu. Priprema praznih baza opisana je u Fazi 2. Za redovan rad nemojte koristiti root. Podaci za pristup MariaDB i nalozi u tabeli KORISNIK služe različitim svrhama.

U novom CMD terminalu za razvoj izvršite sledeće komande.

```cmd
.venv\Scripts\activate.bat
set "DB_HOST=127.0.0.1"
set "DB_PORT=3306"
set "DB_NAME=lost_and_found"
set "DB_TEST_NAME="
set "DB_ALLOW_EMPTY_PASSWORD="
set "DB_USER="
set /p "DB_USER=Namenski razvojni korisnik MariaDB: "
python -c "import getpass,os,secrets,subprocess; os.environ['DB_PASSWORD']=getpass.getpass('Lozinka MariaDB: '); os.environ['SECRET_KEY']=secrets.token_hex(32); subprocess.run(['cmd.exe','/d'])"
```

Poslednja komanda otvara podređeni CMD. Lozinka se unosi skriveno. Ključ od 32 nasumična bajta ostaje isti tokom rada u tom terminalu. Komanda ne ispisuje tajne i ne upisuje ih u fajl. Ne prikazujte celo okruženje komandom `set`. U podređenom CMD-u pokrenite sledeće komande.

```cmd
python -m flask --app app init-db
python -m flask --app app kreiraj-administratora
python app.py
```

Komandu za prvog administratora izvršite jednom po razvojnoj bazi i samo iz pouzdanog lokalnog terminala. Unesite ime, prezime, email, telefon i dva puta lozinku aplikacije od 10 do 30 znakova. Koristite zasebnu lozinku za aplikaciju. Ako administrator već postoji, preskočite tu komandu. Ponovljeni poziv neće promeniti postojeći nalog. Ne pokrećite dve inicijalizacije istovremeno.

Otvorite [početnu stranicu](http://127.0.0.1:5000/). Posle registracije prijavite se email adresom i lozinkom. Zaustavite server sa Ctrl+C i zatvorite podređeni CMD komandom `exit`. Sledeći novi ključ poništiće ranije potpisane sesije. Ako ključ postavljate zasebno, koristite dug nasumičan ključ samo iz lokalnog okruženja.

### Testiranje u posebnom CMD terminalu

Koristite isključivo namensku testnu bazu i njenog korisnika. Za test kreiranja prvog administratora potrebno je da u testnoj bazi nema ranije kreiranog administratora. Ne brišite postojeće naloge da biste dobili prolaz testa.

```cmd
.venv\Scripts\activate.bat
set "DB_HOST=127.0.0.1"
set "DB_PORT=3306"
set "DB_TEST_NAME=lost_and_found_test"
set "DB_ALLOW_EMPTY_PASSWORD="
set "DB_USER="
set /p "DB_USER=Namenski testni korisnik MariaDB: "
python -c "import getpass,os,subprocess; os.environ['DB_PASSWORD']=getpass.getpass('Lozinka MariaDB: '); subprocess.run(['cmd.exe','/d'])"
python -m unittest discover -s tests -v
exit
```

Testovi sami pripremaju privremeni ključ. Ako `DB_TEST_NAME` nedostaje, obe grupe koje zahtevaju MariaDB prijavljuju preskakanje. Pogrešno ime baze prekida proveru. Rezultat sa preskočenim grupama nije potpuna provera. Kod 1045 zahteva proveru naloga, lozinke i dozvoljenog lokalnog domaćina.

### Rute i očekivani odgovori

| Metoda i putanja | Funkcija | Ishod |
|---|---|---|
| GET / | pocetna | Javna početna stranica sa navigacijom prema prijavljenom korisniku |
| GET i POST /registracija | registracija | Obrazac, greške uz polja ili 303 ka prijavljivanju |
| GET i POST /prijavljivanje | prijavljivanje | Obrazac, zajednička poruka o grešci ili 303 ka odgovarajućoj tabli |
| POST /odjavljivanje | odjavljivanje | Čišćenje sesije i 303 ka početnoj stranici. GET vraća 405 |
| GET /korisnik | korisnicki_panel | Samo KORISNIK |
| GET /administrator | administratorski_panel | Samo ADMINISTRATOR |

### app.py – redosled obrade

1. `create_app(testiranje=False)` koristi razvojnu bazu. U testovima se prosleđuje True pre poziva `db.init_app`. Ovaj izbor određuje SQLAlchemy vezu. Naknadna promena `TESTING` ne menja već izabranu bazu. `app` je instanca Flask aplikacije. Blueprint objekti `main`, `autentifikacija` i `paneli` grupišu funkcije po zadatku. Dve nove grupe koriste postojeći objekat `db`.
2. `app.config.update` čita `SECRET_KEY` iz okruženja i postavlja trajanje potpisanog kolačića pomoću `timedelta(minutes=60)`. `HTTPONLY` ograničava pristup kolačiću iz skripti, a `SAMESITE=Lax` ograničava slanje u zahtevima sa drugih sajtova. Za lokalni HTTP kolačić nema zahtev Secure. Pre javnog korišćenja potrebno je uvesti HTTPS i Secure. Potpis štiti integritet sadržaja. Sadržaj je čitljiv, pa u sesiju ne stavljamo kontakt, lozinku, heš ili ulogu.
3. `before_request` poziva `ucitaj_korisnika` pre obrade rute i pre Flask-WTF provere. Tako se i za POST bez ključa na rutama autentifikacije može vratiti 503 bez pokušaja generisanja tokena. Uz ispravnu konfiguraciju `CSRFProtect` proverava skriveno polje `csrf_token` u sesiji pošiljaoca. Nedostajući, tuđi ili izmenjen token vraća 400 pre promene podataka.
4. `zabranjen_pristup(greska)` vraća šablon 403. `usluga_nedostupna(greska)` obrađuje i eksplicitni 503 i SQLAlchemy izuzetke. Prvo uklanja korisnika iz tekućeg prikaza, pa zajedničko zaglavlje neće generisati token odjave. Za grešku SQLAlchemy radi rollback. U odgovoru nema internih poruka drajvera. Parametar `greska` prosleđuje Flask.
5. `privatni_odgovor(odgovor)` je funkcija posle obrade zahteva. Postavlja `Cache-Control: no-store` na dinamičke odgovore i vraća isti HTTP odgovor. Statički resursi mogu da se keširaju.

### routes/autentifikacija.py – validacija i upis

- `ispravan_email(email)` deli adresu na `lokalni`, razdvojnik koji zanemarujemo kao `_` i `domen`. Odbija adresu preko 150 znakova, lokalni deo izvan 1–64, početnu, završnu ili dvostruku tačku. `re.fullmatch` poredi ceo tekst sa obrascem. Lokalni deo dozvoljava uobičajene ASCII znakove, a domen tačkama odvojene segmente bez crtice na krajevima i završni slovni deo. Funkcija vraća logičku vrednost. Ovo je ograničena provera formata, bez provere postojanja sandučeta.
- `ispravan_telefon(telefon)` proverava najviše 30 znakova, opcioni početni + i grupe cifara odvojene pojedinačnim razmakom ili crticom. `re.sub` u promenljivoj `cifre` ostavlja samo cifre za proveru dužine 8–15. Pri upisu uklanjamo samo razmake i crtice, pa početni + ili nula ostaju.
- `validiraj_registraciju(podaci, lozinka, potvrda)` vraća rečnik `greske`. Petlja za svako `polje` čita `vrednost` imena i prezimena i proverava 1–50 znakova sa slovima, razmakom, crticom ili apostrofom između delova. Zatim proverava email, telefon i obe vrednosti lozinke. Prazan rečnik znači da se unos može obraditi.
- **Obe uloge koriste lozinku od 10 do 30 znakova, uključujući granice.** Nema obaveznih kombinacija slova, brojeva ili simbola. Vrednost samo od razmaka se odbija. `strip()` služi za proveru praznog sadržaja. Pri poređenju i heširanju svi uneseni razmaci ostaju. Potvrda se nikada ne upisuje. HTML koristi required, minlength i maxlength. Server ponavlja provere nezavisno od pregledača.
- `pronadji_korisnika(email)` sastavlja `db.select(Korisnik).where(Korisnik.email == email)`. Parametar upita je normalizovana adresa. `db.session.scalar` vraća objekat ili None. SQLAlchemy odvojeno prosleđuje vrednost parametra. Jedinstvenost čuva baza sa svojom kolacijom.
- `sacuvaj_nalog(podaci, lozinka, uloga)` vraća False za zauzetu adresu. U suprotnom pravi objekat `korisnik` od imenovanih polja. Uloga dolazi iz funkcije koja poziva upis. `generate_password_hash` formira heš sa nasumičnom soli i parametrima algoritma. `db.session.add` prijavljuje red za upis, a `commit` šalje INSERT, dodeljuje primarni ključ i potvrđuje transakciju. True znači uspeh.
- Kod `IntegrityError` radi se rollback pre novog čitanja. `greska.orig.args[:1]` proverava prvi argument MariaDB drajvera čak i kada lista argumenata nema elemenata. Samo kod 1062 uz naknadno pronađenu istu adresu vraća False. Tako pokrivamo slučaj kada drugi zahtev zauzme adresu posle prve provere. Ostali izuzeci se prosleđuju obradi greške. Ponovljeni rollback bez aktivne transakcije ne menja već potvrđene redove.
- `registracija()` prikazuje prazan obrazac za GET. Za POST čita samo četiri dozvoljena profilna polja pomoću `request.form.get`. Podrazumevani prazan tekst omogućava prijavu propuštenog polja. `podaci` zadržava vrednosti za ponovni prikaz, a `lozinka` i potvrda ostaju van tog rečnika. Server zadaje KORISNIK čak i uz podmetnute parametre. Ako je adresa zauzeta koristi poruku `ZAUZET_EMAIL`. Posle uspeha `flash` priprema jednokratnu poruku i 303 zahteva novi GET, čime osvežavanje stranice ne ponavlja registraciju.

### Heširanje lozinki i greška pri pokretanju

U `routes/autentifikacija.py` konstanta `METOD_HESIRANJA` ima vrednost `pbkdf2:sha256:600000`. Argument `method` izričito bira PBKDF2 sa SHA-256 i 600.000 iteracija. Isti metod koriste probni heš za nepoznatu adresu, zajednička funkcija `sacuvaj_nalog` za korisnika i administratora i probni nalozi u testovima modela. Werkzeug za svaki novi heš generiše nasumičnu so. Testovi proveravaju oznaku metoda i broj iteracija na sva tri mesta u aplikaciji.

Pri učitavanju modula raniji podrazumevani scrypt mogao je da prekine pokretanje porukom `ValueError: [common libcrypto routines] malloc failure`. U lokalnom okruženju greška je ponovljena uz ograničenu memoriju probnog procesa. Sa PBKDF2 pod istim ograničenjem aplikacija se pokrenula. Za ovu izmenu nije potrebno menjati MariaDB, XAMPP ili strukturu tabela.

`check_password_hash` čita metod, parametre i so iz sačuvane vrednosti. Postojeći heševi se ne menjaju automatski. Raniji scrypt nalog i dalje zahteva dovoljno memorije za proveru pomoću scrypt-a. Promena metode za nove naloge ne pretvara postojeće heševe u PBKDF2.

### Identitet, sesija i provera uloga

- `prijavljivanje()` na GET prikazuje prazan obrazac. POST koristi `email` očišćen od okolnih razmaka i pretvoren u mala slova. Posle provere formata i dužine lozinke traži `korisnik`. Promenljiva `hes` sadrži sačuvani heš ili `PROBNI_HES` napravljen pri učitavanju modula od slučajne vrednosti. Time se i za nepoznatu adresu obavlja provera sličnog trajanja. `check_password_hash` proverava lozinku. Uslov zahteva i stvarnog korisnika. `greska` je ista za pogrešnu lozinku i nepoznatu adresu.
- Pri uspehu `session.clear()` uklanja stari sadržaj, `session.permanent` omogućava vremensko ograničenje, a `korisnik_id` i `aktivnost` čuvaju identifikator i vreme u sekundama. `g.korisnik` postoji samo u kontekstu tekućeg zahteva. Za sledeći obrazac generiše se token nove sesije.
- Pre obrade rute `ucitaj_korisnika()` postavlja prazan identitet i preskače statičke fajlove. `current_app` predstavlja aktivnu aplikaciju. Ako nedostaje ključ ili SQLAlchemy, rute naloga i panela vraćaju 503, a javna početna ostaje dostupna. Odjava može da ukloni sesiju bez čitanja korisnika. Kada nema identifikatora `sifra` u sesiji, GET obrasca proverava dostupnost konekcije. Ako je od poslednje aktivnosti prošlo najmanje 3.600 sekundi, funkcija briše sesiju. Inače `db.session.get(Korisnik, sifra)` učitava nalog po primarnom ključu. Ako je nalog uklonjen, sesija se briše.
- Posle CSRF provere i provere ovlašćenja Flask poziva `privatni_odgovor(odgovor)` kroz `after_request`. Promenljiva `uspeh` označava odgovor 2xx ili preusmeravanje 303 koje koristimo posle uspešnog POST zahteva. Za GET ili POST na poznatoj dinamičkoj ruti, uz učitanog korisnika i identifikator u sesiji, tada se u `session["aktivnost"]` upisuje tekuće vreme u sekundama. Ovo važi i za prvu uspešnu prijavu. Odjava briše identitet pa se vreme ne upisuje ponovo. `SESSION_REFRESH_EACH_REQUEST=False` sprečava automatsko produžavanje pri svakom zahtevu.
- Primer za odbranu. Ako je poslednji uspešan zahtev bio u 10.00, dozvoljen POST u 10.59 pomera istek na 11.59. Ako su u 10.59 stigli samo pogrešan CSRF token (400), zabranjen pristup (403), nepoznata ruta (404), pogrešna metoda (405) ili zahtev za CSS, prijava ističe u 11.00. Kucanje bez slanja zahteva takođe ne obnavlja sesiju.
- `preusmeri_na_panel()` bira rutu iz trenutne uloge za upravo prijavljenog korisnika ili korisnika koji ponovo otvori registraciju ili prijavljivanje. `url_for` gradi internu adresu. Nepoznata uloga izaziva 403.
- `proveri_pristup(uloga)` gostu vraća preusmeravanje uz poruku, za različitu ulogu prekida obradu sa `abort(403)`, a za dozvoljen pristup nema poseban odgovor. U `routes/paneli.py` funkcije `korisnicki_panel()` i `administratorski_panel()` vraćaju dobijeni `odgovor` ako postoji. Tek po uspešnoj proveri pozivaju `render_template`. Parametri URL-a i obrasca ne određuju ovlašćenja.
- `odjavljivanje()` posle CSRF provere briše sesiju, postavlja poruku o odjavi i šalje 303 ka javnoj početnoj stranici. Ponovni pristup privatnoj stranici zahteva prijavu.

### Prvi administrator, prikaz i primer za odbranu

`kreiraj_administratora()` u app.py koristi Click koji već dolazi uz Flask. Komanda prvo proverava SQLAlchemy i stvarnu konekciju funkcijom `proveri_vezu`. Očekivana baza se bira prema parametru fabrike aplikacije. `upit` bira samo identifikator reda sa ulogom ADMINISTRATOR. Postojanje takvog reda prekida unos. Petlja čita četiri polja, a `prompt` sa `hide_input=True` skriva lozinku i potvrdu. `greske` iz iste validacije se spajaju u poruku. Posle ručnog unosa rollback završava ranije čitanje. `with_for_update()` dodaje zaključavanje za ponovno čitanje u novoj transakciji pre upisa. Model dopušta više administratora, pa se ova komanda koristi serijski za prvi nalog. Zauzeta adresa nikada se ne pretvara u administratorski nalog. `ClickException` javlja neuspeh u terminalu bez prikazivanja SQL detalja.

U base.html grananje prema `g.korisnik` i ulozi bira veze i POST obrazac za odjavu. `vrsta` i `poruka` dolaze iz jednokratnih poruka. Jinja2 podrazumevano štiti HTML prikaz unetog teksta. U registraciji `polje`, `naziv`, `tip`, `unos` i `duzina` određuju ime, oznaku, HTML tip, automatsko popunjavanje i maksimalnu dužinu. Greške su povezane sa poljima preko aria-describedby. Na tablama `naslov`, `stavke`, `stavka` i `loop.index` grade numerisane kartice. CSS koristi mrežu za kolone, fleksibilan raspored navigacije i medijske upite za uske ekrane. Kartice „U pripremi“ su informativne. Samo administrator ima predviđeno pokretanje sporova. On prati primopredaju, a dogovor i potvrda pripadaju korisnicima.

**Primer za usmenu odbranu.** Ana registruje izmišljeni nalog. Neispravna potvrda ostavlja kontaktna polja u obrascu bez upisa i bez prikaza lozinki. Sa ispravnom potvrdom nastaje jedan red KORISNIK. Posle prijave pregledač dobija potpisanu sesiju. Zahtev za /korisnik čita Anin red i vraća 200. Direktan zahtev za /administrator vraća 403. Posle odjave ili isteka sesije zahtev za tablu vodi na prijavljivanje.

### Kako čitati tests/test_autentifikacija.py

`podaci(duzina)` pravi izmišljeni unos pomoću UUID adrese i slučajne lozinke. `token(klijent, putanja)` čita stvarni skriveni token iz odgovora na GET. `TestBezBaze.setUp` izoluje okruženje. `patch` privremeno menja konfiguraciju, vreme ili ponašanje funkcije i po izlasku vraća prethodno stanje. `subTest` proverava više graničnih slučajeva uz jednu metodu.

`TestAutentifikacije.setUpClass` priprema samo testnu aplikaciju i proverava bazu. `setUp` daje svakom testu novi klijent i proverava da probna adresa nije zauzeta. `addCleanup` registruje `ukloni_probne` za uklanjanje samo naloga sa generisanim adresama iz liste `adrese`, posle ponovne provere baze. `posalji` dodaje token prosleđenom unosu. `registruj` i `prijavi(cilj)` proveravaju 303 i odredište. `komanda` prosleđuje probne vrednosti lokalnom Flask testnom terminalu. Aktivna CSRF zaštita ostaje uključena tokom testiranja. Prekid procesa pre čišćenja može ostaviti probne podatke.

| Provera | Očekivano i dobijeno pri proveri Faze 3 |
|---|---|
| Običan korisnik i prvi administrator | 9 i 31 znak odbijeni, 10 i 30 prihvaćeni |
| Upis, duplikat i kvar | Jedan nalog, odbijen duplikat, rollback i 503 za drugu grešku |
| Prijava i ovlašćenja | Ispravna tabla, pogrešna uloga 403, gost preusmeren |
| Istek | Aktivnost posle 3.599 s produžava sesiju, tačno 3.600 s bez aktivnosti prekida je |
| CSRF i odjava | Tuđi, izmenjen i izostavljen token daju 400, GET odjave 405, ispravan POST 303 |
| Bez ključa i nedostupna baza | 503 bez sekundarne greške u šablonu |
| Obnova aktivnosti | GET 200, POST 204 i POST 303 obnavljaju vreme. CSRF greška, zabrana, nepoznata ruta, pogrešna metoda i CSS ne pomeraju istek |
| Završna provera Faze 3 | Svih 52 testa prošlo je bez preskakanja uz potvrđenu bazu lost_and_found_test. |

Klasa `TestAktivnosti` dodaje tri metode uz prethodnih 49. U testnoj aplikaciji ruta `/proba` proverava ulogu običnog korisnika i vraća 204 bez upisa u bazu. `patch` zamenjuje samo čitanje korisnika i vreme. CSRF zaštita i provera ovlašćenja ostaju aktivne. Metoda `aktivnost()` čita vreme iz sesije testnog klijenta bez dodatnog HTTP zahteva. Tako sama provera ne obnavlja prijavu.

### Ograničenja lokalne verzije

Projekat služi studentskoj demonstraciji na lokalnom računaru. Za javno produkciono korišćenje nedostaju ograničenje broja neuspešnih pokušaja prijave, potvrda email adrese, resetovanje lozinke, HTTPS i centralno opozivanje kopiranih sesija. Odjava uklanja trenutnu sesiju u pregledaču. Ne objavljujte ključeve, izvoze baze ni stvarne podatke. Profil i preuzimanje ostaju u pripremi.

## Faza 4 – prijave predmeta

### Ručna provera

U odeljku „Testiranje u posebnom CMD terminalu“ pratite korake do uspešnog završetka testova. Koristite nalog sa pravima samo nad lost_and_found_test. Pre komande `exit` pokrenite sledeću komandu koja priprema privremeni ključ samo za taj proces i bira testnu bazu.

```cmd
python -c "import secrets,os; os.environ['SECRET_KEY']=secrets.token_hex(32); from app import create_app; create_app(testiranje=True).run()"
```

Otvorite http://127.0.0.1:5000/. Zaustavite server sa Ctrl+C. Administratorski deo ručnog scenarija koristite samo uz postojeći probni nalog. Trajno kreiranje administratora u testnoj bazi ometa test prvog administratora. Automatski testovi samostalno pripremaju i uklanjaju svoje probne naloge.

1. Kao izmišljeni korisnik na tabli izaberite „Prijavi gubitak“. Proverite današnji datum. Unesite kategoriju Ključevi, naziv Plavi ključevi, opis Dva ključa sa priveskom i mesto Čitaonica. Sačuvajte i zabeležite broj iz detalja.
2. Prijavite pronalazak od juče. Na stranici „Moje prijave“ proverite redosled i oba broja. Otvorite izmenu prve prijave, pokušajte sa prekratkim opisom pa ispravite opis i proverite da je broj ostao isti.
3. Drugi korisnik ne vidi tuđe kartice. Direktna adresa tuđih detalja daje 403. Administrator kroz „Sve prijave“ vidi oba zapisa i ime podnosioca, bez radnji za izmenu i brisanje.
4. Kao vlasnik otvorite brisanje, odustanite i proverite da zapis postoji. Ponovite i potvrdite brisanje isključivo probnog zapisa. Stara adresa sada daje 404. Druga prijava ostaje.

### Tok zahteva i funkcije za odbranu

`app.py` registruje Blueprint `prijave`. U `routes/autentifikacija.py` funkcija `ucitaj_korisnika` obuhvata i ovu grupu proverom konfiguracije. Identitet dolazi iz sesije i baze. Flask-WTF proverava token pre POST rute (400 za neispravan token). `proveri_pristup` vraća preusmeravanje gostu ili prekida obradu za pogrešnu ulogu. Uspešne rute koriste postojeću obnovu aktivnosti. Neuspešni odgovori je ne produžavaju.

| Putanja i metoda | Funkcija u routes/prijave.py i rezultat |
| --- | --- |
| GET, POST /prijave/gubitak | prijavi_gubitak prosleđuje GUBITAK funkciji kreiraj_prijavu |
| GET, POST /prijave/pronalazak | prijavi_pronalazak prosleđuje PRONALAZAK istoj funkciji |
| GET /prijave/moje | moje_prijave filtrira po identifikatoru prijavljenog korisnika |
| GET /administrator/prijave | sve_prijave prikazuje sve zapise samo administratoru |
| GET /prijave/42 | detalji_prijave učitava primer broja 42 za vlasnika ili administratora |
| GET, POST /prijave/42/izmena | izmeni_prijavu poziva promeni_prijavu sa brisanje=False |
| GET, POST /prijave/42/brisanje | obrisi_prijavu poziva istu funkciju sa brisanje=True |

**Unos.** GET prikazuje obrazac. Kod nove prijave `tip` bira ruta, a datum je današnji po lokalnom satu servera. POST poziva `procitaj_obrazac()`. Rečnik `podaci` sadrži samo pet dozvoljenih polja. `greske` povezuje ime polja sa porukom. Petlja uklanja spoljne razmake, ujednačava prelome reda i proverava uključive granice. Naziv ima 3–150 znakova, mesto 2–200, opis 10–2.000. Prve dve gornje granice prate VARCHAR, a poslednja je ograničenje obrasca za TEXT. Kategorija mora biti iz liste KATEGORIJE čije stavke staju u VARCHAR(100). Metoda date.fromisoformat proverava kalendar, a poređenje sa isoformat zahteva oblik GGGG-MM-DD. Datum je od 01.01.1000. do danas. Neispravan unos vraća obrazac sa porukama i statusom 422.

**Kreiranje.** `kreiraj_prijavu(tip)` formira objekat `nova`. Izraz `**podaci` raspakuje proverena polja u imenovane argumente modela. Vlasnik je prijavljeni korisnik. Model dodaje vreme evidentiranja, a baza broj i status AKTIVNA. Poziv add priprema unos, commit ga potvrđuje. Posle poruke sledi 303 na detalje, tako da osvežavanje ponavlja GET.

**Čitanje.** `podudarnosti(broj)` sastavlja upit po oba strana ključa povezana uslovom ILI. Od Faze 5 jedan dodatni upit sa EXISTS izdvaja brojeve povezanih prijava na trenutnoj stranici. Šablon proverava pripadnost skupu `povezane` bez posebnog upita za svaku karticu. Administratorski upit koristi joinedload da zajedno učita prijavu i podnosioca. Oba pregleda sortiraju opadajuće po vremenu evidentiranja, pa po broju kod jednakog vremena.

**Izmena i brisanje.** `ucitaj_prijavu(broj, zakljucaj)` vraća objekat `p` i logičku vrednost `dozvoljeno`. Za nepostojeći broj sledi 404, za tuđu prijavu običnog korisnika 403. Administrator može da čita detalje. Rute za upis prethodno zahtevaju ulogu KORISNIK. GET otvara obrazac bez zaključavanja. U `promeni_prijavu` promenljiva `upis` je tačna za POST. Tada SELECT FOR UPDATE zaključava red do završetka transakcije. Posle provere vlasnika i aktivnog statusa drugi zaključavajući upit traži prvu vezu po bilo kom ključu. Dovoljna je jedna, uključujući odbijenu. PODUDARNOST je jedina direktna zavisnost prijave u sadašnjem modelu. Ostale poslovne veze prolaze kroz nju.

Ako je Ana otvorila obrazac pre evidentiranja podudarnosti, novi POST čita trenutno stanje pod zaključavanjem. Kada veza već postoji, rollback oslobađa zaključavanje i detalji objašnjavaju zabranu uz 409. Ako je promena dozvoljena, izmena dodeljuje samo pet proverenih vrednosti. Brisanje zahteva dugme koje šalje potvrda=da. Delete fizički uklanja samo tu prijavu pri commit-u. Neispravan unos ili izostanak potvrde oslobađa zaključavanje uz rollback i vraća 422. Postojeći rukovalac SQLAlchemyError u app.py poništava neuspešan upis i vraća 503. Prekinut zahtev bez potvrde završava se uklanjanjem sesije baze i oslobađanjem zaključavanja.

**Dogovor za Fazu 5.** Pri budućem formiranju para treba zaključati obe prijave rastućim redom brojeva u istoj transakciji. Posle čekanja ponovo pročitati trenutno stanje, proveriti postojanje, tipove, različite vlasnike, aktivnost, aktuelne opise i postojeće veze pa tek tada upisati par. Ako je prijava obrisana ili više ne odgovara izboru, poništiti pokušaj. Redosled smanjuje rizik od međusobnog čekanja. Faza 4 ne kreira podudarnosti u aplikaciji.

**Prikaz.** Funkcija `oznake` preko context_processor daje šablonima rečnike tipova i statusa. U templates/prijave zajednički obrazac koristi unete vrednosti ili objekat prijave. Lista koristi grananje po ulozi i for/else za prazan pregled. Detalji prikazuju broj, opis i datume. Zaseban šablon potvrde štiti od slučajnog brisanja. Jinja automatski prikazuje korisnički unos kao tekst. Veze u base.html i panelima zavise od uloge. CSS na užem ekranu slaže polja i ćelije tabele jedno ispod drugog.

### Automatska provera Faze 4

U testnom terminalu pokrenite `python -m unittest discover -s tests -v`. U tests/test_prijave.py setUpClass bira testni režim, setUp proverava bazu i pravi tri izmišljena naloga. Funkcija pristup simulira sesiju i uzima pravi CSRF token. Funkcije posalji i nova šalju obrasce, procitaj proverava sačuvani red, a proveri_zabranu ispituje obe radnje. Funkcija ocisti uklanja probne veze, prijave i naloge po identifikatorima iz tog testa. Test rollback koristi privremeno simuliranu grešku commit-a. Provera naknadne veze simulira promenu između GET i POST zahteva, bez paralelnih procesa.

Prošlo je 52 prethodna i 13 novih testova na potvrđenoj lost_and_found_test. Provereni su tipovi, zaštićena polja, datumi, granice, prikaz, izolacija vlasnika, izmene, potvrda brisanja, ovlašćenja, istek sesije, CSRF, oba neaktivna statusa i oba ključa za sva tri statusa podudarnosti.

## Faza 5 – pretraga i podudarnosti

### Ručna provera i primer za odbranu

Pratite postupak iz Faze 4 za pokretanje nad potvrđenom bazom lost_and_found_test, sa namenskim nalogom i privremenim ključem. Koristite izmišljene podatke. Ako nemate probnog administratora, administratorski deo proverite automatskim testovima koji sami pripremaju naloge. Ne brišite postojeće administratore zbog testiranja.

1. Ana prijavljuje gubitak plavog sata, Iva pronalazak ručnog sata. Izaberite istu kategoriju i mesto. Zapišite stvarne brojeve koje je dodelila baza.
2. Ana otvara Pretragu, unosi broj sa znakom # ili deo naziva i bira period. Rezultat prikazuje osnovne podatke. Tuđi opis i identitet ostaju skriveni. Pokušaj otvaranja privatnih detalja tuđe prijave vraća 403.
3. Administrator bira Sve prijave, detalje gubitka i Pronađi kandidate. Preko opcije Sve kategorije može proširiti izbor. Otvara poređenje i proverava naziv, vrstu, mesto, datume i opise. Za proveru zastarelog prikaza Iva u drugom pregledaču prvo izmeni opis. Slanje starog poređenja daje 409. Ponovnim pregledom i slanjem administrator evidentira potencijalnu podudarnost.
4. Obe table pri sledećem učitavanju prikazuju uvećan broj potencijalnih podudarnosti. Obe prijave ostaju aktivne. Otvaranje stare forme za izmenu ili brisanje više ne omogućava upis. Treći korisnik ne vidi tuđu vezu ni preko direktne adrese.
5. Za probni par različitih predmeta administrator iz detalja bira Odbij podudarnost. Proverite prvo odustajanje, potom potvrdu. Brojač se smanjuje, veza ostaje u istoriji, isti par više nije kandidat. Izmena i brisanje ostaju zabranjeni. Ovaj scenario ostavlja trajne probne zapise.

### Rute i tok izvršavanja

| Metoda i putanja | Funkcija i rezultat |
| --- | --- |
| GET /prijave/pretraga | pretraga_prijava prikazuje aktivne prijave korisniku |
| GET /administrator/prijave | sve_prijave omogućava administratoru filtriranje svih statusa |
| GET /administrator/prijave/42/kandidati | kandidati polazi od aktivne prijave broj 42 |
| GET /administrator/podudarnosti/poredjenje?prva=42&druga=57 | poredjenje_prijava prikazuje obe prijave i potpis |
| POST /administrator/podudarnosti/kreiranje | evidentiraj_podudarnost čuva dozvoljeni par |
| GET /administrator/podudarnosti | sve_podudarnosti prikazuje sve parove |
| GET /administrator/podudarnosti/11 | admin_detalji prikazuje oba predmeta sa opisima |
| GET i POST /administrator/podudarnosti/11/odbijanje | odbij_podudarnost traži potvrdu pa obrađuje odluku |
| GET /podudarnosti/moje | moje_podudarnosti prikazuje korisnikove parove svih statusa |
| GET /podudarnosti/11 | detalji_podudarnosti prikazuje ograničene podatke učesniku |

Brojevi u tabeli su primeri. U app.py je registrovan Blueprint podudarnosti, a u routes/autentifikacija.py obuhvaćen je postojećom proverom konfiguracije. Pre ulaska u POST rutu Flask-WTF proverava token. Funkcija proveri_pristup proverava ulogu na serveru. Gost se na GET preusmerava na prijavljivanje, a pogrešna uloga dobija 403. Uspešna promena završava se porukom i odgovorom 303. Neuspešni zahtevi ne obnavljaju aktivnost. Neispravan CSRF dobija 400, nedostupna baza 503.

### Pretraga, prikaz i granice privatnosti

U routes/prijave.py funkcija `procitaj_filtere` čita samo dozvoljene GET parametre. Rečnik `f` čuva vrednosti za obrazac i linkove. Lista `greske` zaustavlja pretragu uz 422. Parametar admin dozvoljava status, a kandidat izostavlja tip i status zato što ih server određuje iz polazne prijave. Funkcija `pozitivan_broj` vraća ceo broj u opsegu 1–2147483647 ili None. Kod pretrage broja uklanja se najviše jedan početni znak #. Naziv je ograničen na 150, a mesto na 200 znakova. Datumi moraju biti ispravni, od 01.01.1000. do danas i hronološki uređeni.

`primeni_filtere(upit, f, javno)` dodaje po jedan WHERE uslov za svaki popunjen filter. Svi moraju važiti zajedno. Broj, kategorija, tip i status traže se tačno. Naziv i mesto koriste contains sa autoescape=True. Znakovi % i _ zato se traže doslovno, a poređenje slova zavisi od utf8mb4_unicode_ci. Granice datuma uključuju oba kraja. SQLAlchemy prosleđuje vrednosti kao parametre. Rezultati su sortirani po datumu prijave pa po broju, opadajuće. Podudarnosti se sortiraju po broju jer nemaju datum.

`podeli` proverava parametar strana i poziva db.paginate. Stavke tekuće stranice su u items, ukupan broj u total. Neispravan format broja strane daje 400, nepostojeća naredna stranica 404. Prva može biti prazna. Kartice imaju do 12 stavki, administratorski spiskovi po 15. Šablon delovi/paginacija.html koristi iter_pages za brojeve i čuva odobrene filtere i argumente putanje. U delovi/filteri_prijava.html novi GET obrazac ne prenosi staru stranicu.

Korisnička pretraga prvo bira samo brojeve aktivnih prijava. `javne_prijave` za te brojeve ili za parove učesnika čita samo broj, tip, kategoriju, datum događaja, naziv i mesto. Rečnik po broju omogućava spajanje sa parovima bez pojedinačnog upita za svaku karticu. Isti ograničeni prikaz važi i za sopstveni predmet na tim stranicama. Privatni detalji su i dalje dostupni vlasniku iz njegovih prijava. Email, telefon, opis, ime i identifikator drugog korisnika nisu deo javnih rezultata.

`javni_tekst` u SQL CASE vraća NULL za sumnjiva polja. REGEXP prepoznaje @, uobičajene adrese sajtova i nizove sa najmanje šest cifara čak i sa separatorima. LOCATE uz EXISTS proverava i puno ime podnosioca u oba redosleda. `javna_kategorija` nepoznate kategorije svrstava u Ostalo. Isti izrazi se primenjuju **pre brojanja i paginacije** u WHERE uslovima. Zato skriveni deo naziva ili mesta ne utiče na pogotke. Opis i identitet nemaju korisnički filter. U obrascu prijave Python re odbija očigledne kontakte u nazivu i mestu, a SQL zaštita pokriva i ranije zapise.

Ovo je ograničena provera slobodnog teksta. Nadimci, sama imena, privatne adrese, drugačije napisani kontakti i informacije podeljene između polja mogu ostati prepoznatljivi. Dugački brojevi modela mogu biti sakriveni i kada su bezazleni. Ne unosite poverljive podatke ni u pretragu jer GET parametri ostaju u adresi i istoriji pregledača. Kod velikog broja prijava pretraga dela teksta i regularni izrazi mogu biti sporiji.

### Podudarnosti i potpis poređenja

U routes/podudarnosti.py `oznake` prosleđuje šablonima srpske nazive. `moje_veze` izdvaja brojeve prijava prijavljenog korisnika. Uslov OR proverava oba strana ključa para. Funkcija `broj_potencijalnih` koristi COUNT samo za POTENCIJALNA. U routes/paneli.py korisnicki_panel poziva je pri otvaranju table. Nema periodičnog osvežavanja ni slanja poruka.

`pregled(admin, broj)` koristi ulogu koju bira sama ruta. Kada broj nedostaje, dobija se lista. Kada postoji, uslov se dodaje istom upitu pa je tuđa veza korisniku jednako nedostupna kao nepostojeća (404). Administrator koristi joinedload za obe prijave. Korisniku se prosleđuju ograničene vrednosti iz javne_prijave, a skup moje služi za označavanje sopstvene strane. Šablon par.html se koristi i za poređenje i za detalje. Samo administratorski prikaz čita opise. CSS slaže predmete jedan ispod drugog na uskim ekranima.

`par(gubitak, pronalazak)` sastavlja upit po tačnoj kombinaciji ključeva. Funkcija `kandidati` koristi NOT EXISTS da isključi svaki raniji par, čak i odbijen. Uzima aktivne prijave suprotnog tipa drugog korisnika. Kategorija je početni filter. Prazna vrednost ga uklanja. Administrator sam procenjuje sličnost, a redosled datuma služi za upozorenje.

`proveri_par(unos, upis)` čita dva različita pozitivna broja iz URL-a ili obrasca. Pri pregledu ih učitava bez zaključavanja. Pri upisu poziva zakljucaj_prijave. Proverava aktivnost, različite tipove i različite vlasnike, prvo vraća gubitak pa pronalazak i odbija duplikat. Jedna prijava može učestvovati u više različitih parova.

`potpis_poredjenja` uređuje svih devet atributa svake prijave istim redom i pretvara datume u ISO tekst. JSON precizno razdvaja vrednosti i uključuje oznaku namene i broj prijavljenog administratora. encode pretvara tekst u bajtove. HMAC-SHA256 iz postojećeg SECRET_KEY i tih bajtova pravi potpis. U skrivenom polju šalje se samo potpis uz brojeve para i zaseban CSRF token. Server ponavlja računanje nad zaključanim redovima i poredi potpise funkcijom compare_digest. Izmena opisa, vlasnika, datuma ili identifikatora čini prethodno poređenje nevažećim. Potpis ne šifruje podatke i ne predstavlja saglasnost ili potvrdu vlasništva. Ako su sve vrednosti vraćene na prvobitne, potpis ne otkriva međukorake.

`evidentiraj_podudarnost` uzima administratora iz g.korisnik. Baza dodeljuje početni status. Postojeći jedinstveni ključ ostaje poslednja provera duplikata. Kod 1062 i poslovni konflikti pozivaju `konflikt` koji radi rollback i vraća šablon errors/409.html sa objašnjenjem. Druge greške baze obrađuje postojeći rukovalac SQLAlchemyError. `odbij_podudarnost` na GET prikazuje upozorenje. Na POST proverava potvrdu, ponovo čita zaključani par i proverava da nijedan povezani zahtev nema status različit od ODBIJEN. Menja samo status veze. Model nema poseban datum, razlog odbijanja ili polje za drugog administratora.

### Uputstvo za Taru

Redosled zaključavanja za buduće promene u Fazi 6 treba uskladiti sa sledećim postupkom. Svaki korak jedne odluke pripada istoj transakciji.

1. **PRIJAVA.** Utvrditi brojeve potrebnih prijava. Funkcija `zakljucaj_prijave(a, b)` izvršava dva SELECT FOR UPDATE po primarnom ključu, u rastućem redosledu brojeva. Vraća objekte u traženom redosledu. I CRUD funkcija ucitaj_prijavu koristi populate_existing=True. Time SQLAlchemy osvežava već učitani objekat iz trenutnog zaključavajućeg čitanja. Ove provere raditi pre dodeljivanja novih vrednosti.
2. **PODUDARNOST.** Potom zaključati potrebne parove prema rastućem podudarnost_id. Ponovo proveriti oba strana ključa, vlasnike, tipove i statuse. Pri kreiranju novog para proverava se njegovo postojanje. Pri odbijanju se ponovo učitava postojeći red. Ako se skup potrebnih prijava promenio, prekinuti transakciju i ponoviti proveru od početka.
3. **ZAHTEV.** Tek potom zaključati relevantne zahteve po rastućem zahtev_id i proveriti relevantne sporove. Pri budućem podnošenju zahteva koristiti isto zaključavanje roditelja da istovremeno odbijanje ne ostavi nov zahtev nad odbijenim parom. Trenutna Faza 5 proverava samo postojanje blokirajućeg zahteva i ne menja zahteve.
4. **Završetak.** Jedan commit potvrđuje povezane promene. Na grešku ili konflikt uraditi rollback i osloboditi zaključavanja. Ne držati transakciju otvorenom dok korisnik čita obrazac. Posle isteka čekanja ili zastoja ponovo pročitati stanje pre narednog pokušaja.

| Događaj | Posledica |
| --- | --- |
| Administrator evidentira par | POTENCIJALNA, obe prijave ostaju AKTIVNA. Čak i prva veza trajno sprečava izmenu i brisanje obe prijave. |
| Predmeti su različiti | Administrator može odbiti samo POTENCIJALNA posle pojedinačnog rešavanja aktivnih zahteva. NA_CEKANJU, U_OBRADI, U_SPORU i ODOBREN blokiraju odbijanje. ODBIJENA ostaje u istoriji bez ponavljanja para ili novih zahteva. |
| Budući zahtev je odbijen zbog dokaza | Samo odbijanje zahteva ne menja podudarnost. Za ponavljanje važe pravila o novom obrazloženju i dokazima. |
| Budući zahtev je odobren | Tek tada par postaje POTVRDJENA. Obe prijave prelaze u U_PROCESU_PREUZIMANJA. U istoj transakciji odbijaju se preostali potencijalni parovi koji dele bilo koju od te dve prijave. |

Za buduće odobrenje proveriti konkurenciju po oba ključa. Pre odobrenja rešiti relevantne sporove i pojedinačno obrazložiti odluke o konkurentskim aktivnim zahtevima. Ne smeju postojati dva odobrena zahteva za istu prijavu gubitka ili pronalaska. Podnosilac se utvrđuje preko vlasnika prijave gubitka. Kontakt ostaje skriven do odgovarajućih obostranih saglasnosti. Funkcionalnosti faza 6 i 7 nisu uvedene.

### Testovi Faze 5 i objašnjenje paralelne provere

U posebnom CMD terminalu iz odeljka o testiranju Faze 3, sa namenskim nalogom i potvrđenom bazom lost_and_found_test, izvršite `python -m unittest discover -s tests -v`. Izostanak testne konfiguracije znači da će grupe zavisne od baze biti preskočene. Takav prolaz nije potpuna provera. Pre početka rada prošlo je 65 testova. Prvi prošireni prolaz otkrio je nedostajući import Korisnik u novom testu. Posle ispravke i dve dodatne provere prošlo je **109 od 109 testova** za 19,842 sekunde, bez preskakanja.

- U tests/test_autentifikacija.py priprema izolovanih testova aktivnosti privremeno zamenjuje samo novi poziv brojača da bi isti testovi i dalje radili bez MariaDB. Stvarni COUNT proverava se nad testnom bazom za oba učesnika, trećeg korisnika, više parova i odbijanje.
- U tests/test_pretraga.py ProbniPodaci priprema tri korisnika, dva administratora i dve prijave. Funkcija pristup pravi klijenta i preuzima CSRF token iz HTML-a. Posle testa ocisti uklanja probne zahteve, parove, prijave i korisnike po identifikatorima kreiranim u tom testu. Četrnaest testova proverava filtere, granice, privatnost, paginaciju i pristup.
- U tests/test_podudarnosti.py trideset testova proverava izbor kandidata, oba smera para, potpis, zabrane, prikaz, brojač, odbijanje, osvežavanje objekata i istovremene upise. Funkcija obrazac uzima stvarni potpis preko GET rute, kreiraj šalje POST, a veze proverava sačuvane redove. Probni zapisi zahteva služe samo proveri zabrane odbijanja.

U funkciji paralelno dve niti iz ThreadPoolExecutor šalju zahteve kroz različite Flask klijente. Svaki zahtev ima svoju SQLAlchemy sesiju. Događaji SQLAlchemy pre i posle izvršenja naredbe služe isključivo za sinhronizaciju testova. Posle stvarnog INSERT, UPDATE ili DELETE prva nit signalizira upisano i čeka signal pusti pre potvrde. Druga signalizira pokusaj pred SELECT FOR UPDATE. Test proverava različite MariaDB identifikatore konekcija i da se druga operacija ne završava dok prva drži zaključavanje. Event.wait ima vremensku granicu. Blok finally oslobađa prvu nit i uklanja posmatrače čak i pri grešci.

| Prva operacija pa druga | Očekivani i ostvareni HTTP odgovori |
| --- | --- |
| Povezivanje pa izmena | 303, 409 |
| Izmena pa zastarelo povezivanje | 303, 409 |
| Povezivanje pa brisanje | 303, 409 |
| Brisanje pa povezivanje | 303, 404 |
| Dva administratora, isti par | 303, 409 i jedna veza |
| Dva različita para sa zajedničkom prijavom | 303, 303 i dve veze |
| Izazvana greška posle INSERT pre potvrde, zatim izmena | 503, 303 bez delimičnog upisa. Novi pokušaj povezivanja uspeva. |
| Izmena drži zaključavanje dok povezivanje čeka | 303, 503 zbog isteka čekanja. Novi pokušaj uspeva. |

U poslednjoj proveri SET SESSION skraćuje čekanje samo na drugoj testnoj konekciji na jednu sekundu. Na kraju se poziva dispose da se konekcije sa privremenim podešavanjem ne koriste ponovo. Nema promene globalnog režima MariaDB ni fajla my.ini. Provereno je čekanje na zaključavanje. Poseban ciklični zastoj nije namerno izazivan.

## Evidencija korišćenja veštačke inteligencije

U Fazi 5 AI asistent je pripremio pretragu i paginaciju, ograničeni prikaz podataka, administratorsko poređenje i evidentiranje parova, odbijanje, korisnički brojač i prikaz podudarnosti. Dopunio je dokumentaciju za odbranu i nastavak rada i izvršio 109 testova. U Chrome-u je pregledao devet prikaza na širinama 1280, 390 i 320 px koristeći izmišljene podatke u šablonima. Članovi tima treba da pregledaju kod, posebno pravila privatnosti, transakcije i prelaze statusa.

U Fazi 4 AI asistent je pripremio rute i šablone prijava, povezao table, dopunio stilove, testove i vodič za odbranu. Izvršio je 65 testova i pregledao šest prikaza sa izmišljenim podacima u Chrome-u na širinama 1280, 390 i 320 px. Tim treba da pregleda izmene i ponovi ručni scenario.

U završnoj doradi Faze 3 AI asistent je premestio obnovu sesije u obradu odgovora, dodao tri testa aktivnosti i proverio broj ranijih scrypt heševa agregatnim upitom u razvojnoj bazi samo za čitanje.

Pri doradi Faze 3 AI asistent je ispitao grešku alokacije memorije, ujednačio heširanje pomoću PBKDF2-SHA256 i dopunio postojeće testove za proveru oznake metoda.

U Fazi 3 AI asistent je implementirao registraciju, prijavljivanje, odjavljivanje, autorizaciju, lokalnu administratorsku komandu, kontrolne table i testove. Na namenskoj testnoj bazi prošlo je 49 testova. U Chrome-u su pregledani renderovani šabloni sa probnim identitetima i ispravljen je raspored na uskim ekranima.

Pri završnoj doradi Faze 2 AI asistent je izdvojio modul `baza.py`, precizirao proveru SQL režima, dopunio testove i uputstvo za XAMPP i proverio oba režima na izolovanim instancama.

Pri naknadnoj dijagnostici AI asistent je reprodukovao greške pokretanja iz CMD-a, ispravio obradu nepotpune konfiguracije, dopunio testove i proverio kreiranje tabela na izdvojenim lokalnim instancama MariaDB.

U Fazi 2 AI asistent je pripremio osam modela, konfiguraciju i inicijalizaciju baze, testove i vodič za odbranu. Prošlo je 12 postojećih i šest novih provera bez servera. Grupa TestMariaDB je preskočena zbog nedostupne testne konfiguracije. Potrebna je provera na lokalnoj MariaDB bazi pre potvrde završetka faze.

U fazi 0 AI asistent je uporedio ER dijagram sa dokumentacijom i izdvojio otvorena pitanja. Tim je pregledao izmene i odobrio pravila A–F uz preciziranja. Asistent je uneo odluke i proverio usklađenost dokumenata.

U fazi 1 AI asistent je pripremio Flask aplikaciju, šablone, stilove i uputstvo za pokretanje. Napisao je i izvršio devet testova. Članovi tima treba da pregledaju kod i samostalno provere pokretanje i testove.

Tokom revizije faza 0 i 1 asistent je uskladio dokumentaciju sa smernicama tima, pripremio plan MariaDB veze, uključio Flask-WTF, dodao tri CSRF testa i proverio rute. Ova evidencija je osnova za zaseban AI statement prema šablonu fakulteta pri konačnoj predaji. Oba člana treba da razumeju sav predati kod.
