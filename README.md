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

Faza 1 obuhvata početnu stranicu, obradu grešaka i CSRF zaštitu. U Fazi 2 dodati su modeli, konfiguracija, komanda init-db i testovi. Nalozi i poslovni procesi pripadaju narednim fazama.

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

## Evidencija korišćenja veštačke inteligencije

Pri završnoj doradi Faze 2 AI asistent je izdvojio modul `baza.py`, precizirao proveru SQL režima, dopunio testove i uputstvo za XAMPP i proverio oba režima na izolovanim instancama.

Pri naknadnoj dijagnostici AI asistent je reprodukovao greške pokretanja iz CMD-a, ispravio obradu nepotpune konfiguracije, dopunio testove i proverio kreiranje tabela na izdvojenim lokalnim instancama MariaDB.

U Fazi 2 AI asistent je pripremio osam modela, konfiguraciju i inicijalizaciju baze, testove i vodič za odbranu. Prošlo je 12 postojećih i šest novih provera bez servera. Grupa TestMariaDB je preskočena zbog nedostupne testne konfiguracije. Potrebna je provera na lokalnoj MariaDB bazi pre potvrde završetka faze.

U fazi 0 AI asistent je uporedio ER dijagram sa dokumentacijom i izdvojio otvorena pitanja. Tim je pregledao izmene i odobrio pravila A–F uz preciziranja. Asistent je uneo odluke i proverio usklađenost dokumenata.

U fazi 1 AI asistent je pripremio Flask aplikaciju, šablone, stilove i uputstvo za pokretanje. Napisao je i izvršio devet testova. Članovi tima treba da pregledaju kod i samostalno provere pokretanje i testove.

Tokom revizije faza 0 i 1 asistent je uskladio dokumentaciju sa smernicama tima, pripremio plan MariaDB veze, uključio Flask-WTF, dodao tri CSRF testa i proverio rute. Ova evidencija je osnova za zaseban AI statement prema šablonu fakulteta pri konačnoj predaji. Oba člana treba da razumeju sav predati kod.
