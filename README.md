# Lost & Found

## O projektu

Lost & Found je veb aplikacija namenjena evidentiranju izgubljenih i pronađenih predmeta, njihovoj pretrazi i organizovanju procesa preuzimanja.

Projekat se izrađuje u okviru predmeta Razvoj softvera na Ekonomskom fakultetu Univerziteta u Beogradu, akademske 2026/2027. godine.

## Članovi tima

- Matija Radanović
- Tara Radosavljević

## Šta radi aplikacija

Faze 0–8 obuhvataju naloge, dve uloge, prijave izgubljenih i pronađenih predmeta, pretragu i podudarnosti, podnošenje zahteva i dokaza, administratorsku obradu i obrazložene odluke, konkurentske zahteve i sporove. Korisnici vide ažurirane statuse i mogu dostaviti dodatne dokaze tokom obrade ili spora. Posle odobrenja korisnici odlučuju o razmeni kontakata, dogovaraju predaju i pojedinačno potvrđuju da je predmet predat.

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

Još samo jednom pripremite tabele.

```cmd
python -m flask --app app init-db
```

Komanda kreira nedostajuće tabele u `instance/lost_and_found.db` i proverava strukturu. Postojeće zapise čuva. Ako već imate pripremljenu bazu, odmah pređite na sledeći korak.

## Svako sledeće pokretanje

Iz korena projekta u CMD terminalu pokrenite:

```cmd
.venv\Scripts\activate.bat
python -m flask --app app run
```

Otvorite [početnu stranicu](http://127.0.0.1:5000/). Zaustavite server sa Ctrl+C. Ako je okruženje već aktivno, dovoljna je druga komanda.

## Registracija i lokalne tajne

Prvo pokretanje aplikacije ili init-db kreira `instance/konfiguracija.json`. Svaki član tima dobija svoj SECRET_KEY i zaseban administratorski kod od 16 nasumičnih slova i cifara. Oba ostaju ista posle ponovnog pokretanja. Fajl je privatan i čuva tajne u čitljivom obliku. Ne prikazujte ga na projektoru, ne šaljite ga, ne dodajte ga u Git i ne delite folder instance. Čuvajte privatnu rezervnu kopiju. Ako je fajl oštećen, vratite ispravnu kopiju ili proverite dozvole. Brisanje fajla dovodi do generisanja novih vrednosti pri narednom pokretanju, prekida ranije sesije, a administratorski kod se ponovo kreira.

- **Običan korisnik** — na [registraciji](http://127.0.0.1:5000/registracija) ostavite podrazumevani izbor, popunite kontaktna polja, unesite dvaput lozinku od 10 do 30 znakova, pa se prijavite.
- **Administrator** — vlasnik lokalne instalacije u VS Code Exploreru privatno otvara instance → konfiguracija.json i kopira samo vrednost ADMIN_REGISTRATION_CODE bez navodnika. Zatvorite fajl pre prezentacije. Na istom obrascu izaberite Administrator i unesite kod uz ostale podatke. Za prijavljivanje koristite adresu e-pošte i lozinku naloga. Možete registrovati više administratora sa različitim adresama. Komanda `python -m flask --app app kreiraj-administratora` ostaje opciona za prvog administratora.

Pet neuspeha sa iste IP adrese u 15 minuta blokira proveru koda na 15 minuta od petog pokušaja. HTTP 429 sadrži Retry-After u sekundama. Evidencija važi samo u jednom procesu i nestaje po gašenju.

### Opciono isključivanje registracije administratora

Pre pokretanja u istom CMD-u unesite `set "ADMIN_REGISTRATION_ENABLED=0"`. Za povratak na podrazumevano ponašanje unesite `set "ADMIN_REGISTRATION_ENABLED="` i ponovo pokrenite server. Postojeći administratori se i dalje prijavljuju. Isključivanje ne menja kod u fajlu.

Ako su SECRET_KEY ili ADMIN_REGISTRATION_CODE već podešeni u okruženju, pojedinačno imaju prednost nad vrednostima u fajlu. Njihove vrednosti ne upisujemo u fajl. Za povratak na lokalne vrednosti uklonite stara podešavanja u trenutnom CMD-u sa `set "SECRET_KEY="` i `set "ADMIN_REGISTRATION_CODE="`. Kod mora imati najmanje 16 štampivih znakova bez rubnih razmaka i razlikovati se od SECRET_KEY. Neispravna zamena koda iz okruženja isključuje administratorsku registraciju. Čuvajte isti ključ sesije između pokretanja.

## Testiranje

U aktiviranom okruženju pokrenite ceo skup.

```cmd
python -m unittest discover -s tests -v
```

Testovi sami pripremaju `instance/lost_and_found_test.db` i privremene testne fajlove. Koristite jednu instancu testnog skupa u datom trenutku. Ne dodajte ručno administratora u testnu bazu jer se proverava kreiranje prvog administratora. Aplikacija odbija da testna i razvojna baza ili njihovi SQLite prateći fajlovi (journal, WAL i SHM) budu isti fizički fajl. Ne brišite baze i ne isključujte FK/CHECK provere. Testovi koriste sopstveni administratorski kod.

Serverske forme proveravaju dužine i format unosa. SQLite i dalje sprovodi FK, UNIQUE, statusne i logičke CHECK uslove, ali direktni SQL upis ne prolazi sve validacije koje važe za korisnički obrazac. `init-db` kreira nedostajuće tabele i proverava integritet podataka; ne migrira niti poredi postojeću šemu sa modelima.

## Ponovljiva demonstracija

Za čist početak koristite **zasebnu kopiju projekta bez instance i .venv**. Pokrenite aplikaciju uz administratorski kod i koristite izmišljene podatke. Za svaki nalog odaberite novu probnu lozinku koju ne objavljujete. Za sledeće izvođenje možete upotrebiti drugi čist folder ili promeniti sufiks adresa e-pošte i nazive predmeta. Ne brišite povezane zapise.

| Ime i prezime | Email | Telefon | Način kreiranja |
| --- | --- | --- | --- |
| Mira Primer | mira.demo@example.org | 0600000001 | Registracija uz kod ili rezervna komanda za prvi nalog |
| Ana Primer | ana.demo@example.org | 0600000002 | Registracija |
| Iva Primer | iva.demo@example.org | 0600000003 | Registracija |

1. Ana prijavljuje gubitak. Izaberite kategoriju Nakit i satovi, naziv Plavi časovnik, opis Plavi kaiš i okruglo kućište, mesto Čitaonica i današnji datum.
2. Iva prijavljuje pronalazak u istoj kategoriji, na istom mestu i istog dana. Naziv je Ručni sat, a opis Okrugli sat sa plavim kaišem. Zapišite oba dodeljena broja.
3. Ana proverava pretragu po broju druge prijave i reči sat. Nema tuđeg opisa ili kontakata. Pre povezivanja proverite izmenu. Za probu brisanja unesite još jednu nepovezanu prijavu i obrišite samo taj probni duplikat.
4. Mira bira Sve prijave, detalje Anine prijave, Pronađi kandidate, Uporedi prijave i Evidentiraj podudarnost. Obe korisničke table po ponovnom učitavanju prikazuju po jednu potencijalnu vezu. Izmena i brisanje su blokirani.
5. Za demonstraciju odbijanja povežite posebne probne prijave različitih predmeta pa odbijte taj par. Odbijena veza ostaje u istoriji. Prekinite i ponovo pokrenite aplikaciju, prijavite se i proverite trajnost zapisa.
6. Ana šalje zahtev za potencijalnu podudarnost i unosi obrazloženje i dokaz. Mira otvara administratorsku tablu, bira „Zahtevi za preuzimanje“, pregleda zahtev i dokaze, a zatim ga preuzima u obradu.
7. Mira može da pokrene spor uz obrazloženje. Ana vidi status i razlog spora u „Mojim zahtevima“ i može dodati dokaz. Administrator obrazlaže rešenje spora; zahtev se vraća u obradu.
8. Ako za iste prijave postoje konkurentski zahtevi, administrator ih preuzima i za svaki donosi pojedinačnu obrazloženu odluku. Zahtev se ne može odobriti dok postoje aktivni konkurentski zahtevi ili otvoreni relevantni sporovi. Odobrenjem se potvrđuje podudarnost i obe prijave prelaze u proces preuzimanja.
9. U dva odvojena pregledača otvorite „Primopredaje“ kao vlasnik i pronalazač. Otvorite isti zahtev. Prvo prihvatite razmenu na jednom nalogu i odbijte je na drugom. Proverite da kontakti nisu vidljivi. Zatim prihvatite na drugom nalogu i osvežite prvi prikaz.
10. Unesite mesto i termin prema lokalnom vremenu servera. Za probu izaberite tekući minut. Potvrdite predaju na jednom nalogu. Povucite saglasnost i proverite da drugi nalog posle osvežavanja nema pristup kontaktu i potvrdi. Ponovo prihvatite razmenu. Prva potvrda ostaje sačuvana.
11. Potvrdite predaju na drugom nalogu. Proverite zatvaranje obe prijave i prikaz „Završena“ u detaljima zahteva kod administratora. Za Fazu 8 nisu potrebne izmene šeme postojeće baze iz Faze 7.

## Dokumentacija i ograničenja

- [Detaljna i skraćena demonstracija](docs/demonstracija.md)
- [Provere i ograničenja Faze 9](docs/testiranje.md)
- [Nacrt izjave o korišćenju AI za pregled oba člana](docs/ai-statement-nacrt.md)

- [SQLite, provere, transakcije i uputstvo za Taru](docs/migracija-sqlite.md)
- [Odbrana funkcionalnosti faza 0–7](docs/odbrana.md)
- [Opis projekta i podela rada](docs/opis-projekta.md)
- [Poslovna pravila](docs/poslovna-pravila.md)
- [ER dijagram](docs/er-model.png) i [relacioni model](docs/relacioni-model.md)

Lokalni studentski projekat nema ograničavanje pokušaja prijave, potvrdu adrese e-pošte, resetovanje lozinke ni produkciono podešavanje HTTPS-a. Ne koristite stvarne lične podatke. Slobodan tekst ne može se pouzdano anonimizovati. Ne delite aktivni SQLite fajl preko mrežnog ili sinhronizovanog direktorijuma. Git prenosi kod i dokumentaciju. Svako pokreće init-db lokalno.

## Evidencija korišćenja AI

U Fazi 9 AI asistent je proveravao vezu poslovnih procesa, pokretanje i prikaz, pripremio integracione provere, ispravke teksta i širine početne stranice i nacrte dokumenata. Članovi tima treba da pregledaju i potvrde konačnu izjavu.

U Fazi 7 AI je pomogao u administratorskoj obradi zahteva, proverama konkurentskih zahteva, sporovima, validaciji, testovima i pratećoj dokumentaciji.

U Fazi 8 AI je pomogao pri izradi ruta, prikaza i testova za saglasnosti i primopredaju, proveri transakcija i pripremi objašnjenja za odbranu.

AI je pomogao u automatizaciji lokalne konfiguracije, proveri istovremenog pokretanja i izolaciji testova. AI je pomogao u dopuni registracije obe uloge, proveri blokade, skrivenog unosa i prilagođavanju testova. AI je pomoć pri planiranju, proveri dokumentacije, izradi koda, testiranju i objašnjavanju rešenja. U migraciji je prilagodio konfiguraciju, ograničenja, pretragu i transakcije, testove i uputstva. Tim pregleda izmene, ponavlja demonstraciju i samostalno objašnjava kod. Za predaju pripremiti zaseban AI statement prema uputstvu fakulteta. [Detaljnija evidencija prethodnih faza](docs/odbrana.md#evidencija-korišćenja-veštačke-inteligencije).
