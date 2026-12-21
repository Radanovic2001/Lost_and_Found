# Lost & Found — projektna dokumentacija

## Poslovni problem i cilj

Kada se predmet izgubi ili pronađe, vlasnik i pronalazač često nemaju zajedničko mesto za prijavu, proveru mogućeg poklapanja i bezbedan dogovor o povraćaju. Lost & Found vodi taj proces od prijave do potvrđene primopredaje. Aplikacija čuva dokaze i odluke, a kontakt podatke prikazuje tek nakon saglasnosti obe strane.

Projekat je studentski rad iz predmeta Razvoj softvera na Ekonomskom fakultetu Univerziteta u Beogradu. Obim i uputstvo za pokretanje nalaze se u [README-u](../README.md).

## Obim i korisničke uloge

Običan korisnik može da registruje izgubljeni ili pronađeni predmet, pretražuje aktivne prijave, pregleda svoje prijave i podudarnosti, podnese zahtev za predmet koji je izgubio, dostavi dokaze, prati obradu, da saglasnost za razmenu kontakata i dogovori i potvrdi primopredaju.

Administrator se registruje kroz isti obrazac uz poseban administratorski kod. Može da pregleda sve prijave, evidentira i odbije podudarnosti, obrađuje zahteve i dokaze, otvara i rešava sporove i prati saglasnosti i primopredaju. Administrator ne dogovara niti potvrđuje predaju.

## Poslovni procesi i pravila

### Prijava i povezivanje predmeta

Korisnik prijavljuje gubitak ili pronalazak. Unos proveravaju serverske rute. Aktivne prijave korisnici mogu pretraživati po osnovnim podacima. Opis prijave i karakteristični detalji dostupni su vlasniku prijave i administratoru, ne drugim običnim korisnicima.

Administrator može povezati samo dve aktivne prijave različitog tipa koje pripadaju različitim korisnicima. Ista kombinacija prijava može se evidentirati samo jednom, ali jedna prijava može biti deo više različitih parova. Par se evidentira kao `POTENCIJALNA`; samo odobrenje zahteva menja ga u `POTVRDJENA`. Administrator može odbiti potencijalnu podudarnost kada nema aktivnih ili odobrenih zahteva za taj par. Odbijanje ne briše vezu i ne zatvara prijavu pronađenog predmeta. Ta prijava ostaje aktivna i može se povezati sa drugim gubitkom; pronalazaču se to objašnjava na stranici podudarnosti.

Korisnik može menjati ili fizički obrisati samo svoju aktivnu prijavu pre prve podudarnosti. Svaka evidentirana podudarnost, uključujući odbijenu, trajno blokira izmenu i brisanje. Posle odobrenja zahteva obe prijave prelaze u `U_PROCESU_PREUZIMANJA`; po drugoj potvrdi primopredaje prelaze u `ZATVORENA`.

### Zahtev, dokaz i spor

Zahtev može podneti korisnik koji je prijavio gubitak, za potencijalnu podudarnost dve aktivne prijave. Pri podnošenju mora uneti obrazloženje i najmanje jedan dokaz o vlasništvu. Dokaz mogu pregledati podnosilac zahteva i administrator. Drugi korisnik nema rutu za čitanje tuđeg zahteva ili dokaza.

Za isti par aktivan ili odobren zahtev sprečava novi zahtev. Posle odbijanja zahteva može se podneti novi uz novo obrazloženje i najmanje jedan novi dokaz; istorija ostaje sačuvana. Administrator preuzima zahtev u obradu i pojedinačno obrazlaže odluku. Pre odobrenja rešava relevantne sporove i odbija druge aktivne konkurentske zahteve. Za svaku prijavu gubitka i pronalaska može postojati najviše jedan odobren zahtev. Odobrenjem se u istoj transakciji potvrđuje podudarnost i ažuriraju statusi povezanih prijava.

Administrator može otvoriti najviše jedan aktivan spor za zahtev u obradi. Otvaranje menja zahtev u `U_SPORU`; obrazloženo rešenje zatvara spor i vraća zahtev u `U_OBRADI`. Nerešen relevantan spor sprečava odobrenje.

### Saglasnost i primopredaja

Nakon odobrenja zahteva vlasnik i pronalazač odvojeno daju ili odbijaju saglasnost za razmenu kontakata. Kontakti su dostupni tek kada oba korisnika pristanu. Povlačenje saglasnosti ponovo ih skriva i blokira nastavak primopredaje dok obe strane ponovo ne pristanu.

Korisnici sami unose mesto i termin. Obe potvrde su potrebne za završetak, a potvrda nije dozvoljena pre zakazanog termina. Prva potvrda zaključava dogovor; druga u jednoj transakciji završava primopredaju i zatvara obe prijave. Sistem ne otkazuje automatski odobrene zahteve ili nedovršene primopredaje.

### Statusi

| Tabela | Dozvoljeni statusi i glavne promene |
|---|---|
| PRIJAVA | `AKTIVNA` → `U_PROCESU_PREUZIMANJA` pri odobrenju → `ZATVORENA` posle obe potvrde |
| PODUDARNOST | `POTENCIJALNA` → `POTVRDJENA` pri odobrenju ili `ODBIJENA` odlukom administratora / kao konkurentska veza |
| ZAHTEV | `NA_CEKANJU` → `U_OBRADI` → `ODOBREN` ili `ODBIJEN`; `U_OBRADI` → `U_SPORU` → `U_OBRADI` |
| SPOR | `OTVOREN` → `RESEN` |
| SAGLASNOST | `saglasnost_za_kontakt` je `TRUE` ili `FALSE`; beleži poslednju odluku korisnika |
| PRIMOPREDAJA | `U_DOGOVORU` → `DOGOVORENA` → `CEKA_POTVRDU` → `ZAVRSENA` |

## ER i relacioni model

Polazni ER model izrađen je u fazi modelovanja poslovnog sistema. Tokom razvoja aplikacije model je prilagođen realizovanim funkcionalnostima, što je prikazano implementiranim ER modelom.

- [Polazni ER model](er_model_polazni.png)
- [Implementirani ER model](er_model_implementirani.png)

Sledeći pregled navodi sva polja implementiranog modela, primarne i strane ključeve i bitna ograničenja. `NULL` označava opcionu vrednost; polja koja nisu označena kao opciona obavezna su.

## Tabela KORISNIK

| Atribut | Tip | Ključ / ograničenje |
|---|---|---|
| korisnik_id | INTEGER | PK, automatski |
| ime | STRING(50) | NOT NULL |
| prezime | STRING(50) | NOT NULL |
| email | STRING(150) | UNIQUE, NOT NULL, poređenje bez razlike velikih/malih slova |
| telefon | STRING(30) | NOT NULL |
| lozinka_hash | STRING(255) | NOT NULL |
| uloga | STRING(20) | NOT NULL, CHECK `KORISNIK` ili `ADMINISTRATOR`, podrazumevano `KORISNIK` |

## Tabela PRIJAVA

| Atribut | Tip | Ključ / ograničenje |
|---|---|---|
| prijava_id | INTEGER | PK, automatski |
| korisnik_id | INTEGER | FK → KORISNIK.korisnik_id, NOT NULL |
| tip_prijave | STRING(20) | NOT NULL, CHECK `GUBITAK` ili `PRONALAZAK` |
| vrsta_predmeta | STRING(100) | NOT NULL |
| naziv_predmeta | STRING(150) | NOT NULL |
| opis_predmeta | TEXT | NOT NULL |
| mesto_dogadjaja | STRING(200) | NOT NULL |
| datum_dogadjaja | DATE | NOT NULL |
| datum_prijave | DATETIME | NOT NULL, automatski |
| status_prijave | STRING(30) | NOT NULL, CHECK `AKTIVNA`, `U_PROCESU_PREUZIMANJA` ili `ZATVORENA`, podrazumevano `AKTIVNA` |

Strani ključ: korisnik_id → KORISNIK.korisnik_id.

## Tabela PODUDARNOST

| Atribut | Tip | Ključ / ograničenje |
|---|---|---|
| podudarnost_id | INTEGER | PK, automatski |
| izgubljena_prijava_id | INTEGER | FK → PRIJAVA.prijava_id, NOT NULL |
| pronadjena_prijava_id | INTEGER | FK → PRIJAVA.prijava_id, NOT NULL |
| korisnik_id | INTEGER | FK → KORISNIK.korisnik_id, NOT NULL; administrator koji evidentira vezu |
| status_podudarnosti | STRING(30) | NOT NULL, CHECK `POTENCIJALNA`, `POTVRDJENA` ili `ODBIJENA`, podrazumevano `POTENCIJALNA` |

Par `izgubljena_prijava_id`, `pronadjena_prijava_id` ima UNIQUE ograničenje. Poslovna validacija zahteva da su tipovi prijava suprotni, da su obe aktivne i da pripadaju različitim korisnicima.

Strani ključevi: izgubljena_prijava_id → PRIJAVA.prijava_id; pronadjena_prijava_id → PRIJAVA.prijava_id; korisnik_id → KORISNIK.korisnik_id.

## Tabela ZAHTEV

| Atribut | Tip | Ključ / ograničenje |
|---|---|---|
| zahtev_id | INTEGER | PK, automatski |
| podudarnost_id | INTEGER | FK → PODUDARNOST.podudarnost_id, NOT NULL |
| korisnik_id | INTEGER | FK → KORISNIK.korisnik_id, NULL do preuzimanja zahteva; zatim administrator |
| datum_zahteva | DATETIME | NOT NULL, automatski |
| opis_zahteva | TEXT | NOT NULL |
| status_zahteva | STRING(30) | NOT NULL, CHECK `NA_CEKANJU`, `U_OBRADI`, `U_SPORU`, `ODOBREN` ili `ODBIJEN`, podrazumevano `NA_CEKANJU` |
| datum_odluke | DATETIME | NULL |
| opis_odluke | TEXT | NULL |

Strani ključevi: podudarnost_id → PODUDARNOST.podudarnost_id; korisnik_id → KORISNIK.korisnik_id.

## Tabela DOKAZ

| Atribut | Tip | Ključ / ograničenje |
|---|---|---|
| dokaz_id | INTEGER | PK, automatski |
| zahtev_id | INTEGER | FK → ZAHTEV.zahtev_id, NOT NULL |
| vrsta_dokaza | STRING(100) | NOT NULL |
| opis_dokaza | TEXT | NOT NULL |

Strani ključ: zahtev_id → ZAHTEV.zahtev_id.

## Tabela SPOR

| Atribut | Tip | Ključ / ograničenje |
|---|---|---|
| spor_id | INTEGER | PK, automatski |
| zahtev_id | INTEGER | FK → ZAHTEV.zahtev_id, NOT NULL |
| korisnik_id | INTEGER | FK → KORISNIK.korisnik_id, NOT NULL; administrator koji pokreće spor |
| razlog_spora | TEXT | NOT NULL |
| status_spora | STRING(20) | NOT NULL, CHECK `OTVOREN` ili `RESEN`, podrazumevano `OTVOREN` |
| resenje_spora | TEXT | NULL |

Strani ključevi: zahtev_id → ZAHTEV.zahtev_id; korisnik_id → KORISNIK.korisnik_id.

## Tabela SAGLASNOST

| Atribut | Tip | Ključ / ograničenje |
|---|---|---|
| zahtev_id | INTEGER | PK deo, FK → ZAHTEV.zahtev_id |
| korisnik_id | INTEGER | PK deo, FK → KORISNIK.korisnik_id |
| saglasnost_za_kontakt | BOOLEAN | NOT NULL, CHECK `0` ili `1` |
| datum_saglasnosti | DATETIME | NOT NULL, automatski se ažurira pri promeni odluke |

Primarni ključ je složeni `(zahtev_id, korisnik_id)`. Poslovna validacija dozvoljava saglasnost samo vlasniku ili pronalazaču predmeta iz odobrenog zahteva.

Strani ključevi: zahtev_id → ZAHTEV.zahtev_id; korisnik_id → KORISNIK.korisnik_id.

## Tabela PRIMOPREDAJA

| Atribut | Tip | Ključ / ograničenje |
|---|---|---|
| primopredaja_id | INTEGER | PK, automatski |
| zahtev_id | INTEGER | FK → ZAHTEV.zahtev_id, UNIQUE, NOT NULL |
| korisnik_id | INTEGER | FK → KORISNIK.korisnik_id, NOT NULL; administrator koji je obradio zahtev |
| mesto_predaje | STRING(200) | NULL do dogovora |
| termin_predaje | DATETIME | NULL do dogovora |
| potvrda_vlasnika | BOOLEAN | NOT NULL, CHECK `0` ili `1`, podrazumevano `0` |
| potvrda_pronalazaca | BOOLEAN | NOT NULL, CHECK `0` ili `1`, podrazumevano `0` |
| status_primopredaje | STRING(30) | NOT NULL, CHECK `U_DOGOVORU`, `DOGOVORENA`, `CEKA_POTVRDU` ili `ZAVRSENA`, podrazumevano `U_DOGOVORU` |
| datum_zatvaranja | DATETIME | NULL do završetka |

Strani ključevi: zahtev_id → ZAHTEV.zahtev_id; korisnik_id → KORISNIK.korisnik_id.

## Povezanost procesa i implementacije

| Deo aplikacije | Glavna implementacija |
|---|---|
| Fabrika aplikacije, konfiguracija, sesija i CLI za prvog administratora | `app.py`, `konfiguracija.py` |
| SQLAlchemy modeli i SQLite konekcije/transakcije | `models.py`, `baza.py` |
| Registracija, prijava, odjava, uloge i pristup | `routes/autentifikacija.py` |
| Prijave, pretraga, osnovni javni prikaz i vlasničke izmene | `routes/prijave.py`, `templates/prijave/` |
| Administratorsko povezivanje i korisnički pregled podudarnosti | `routes/podudarnosti.py`, `templates/podudarnosti/` |
| Zahtevi, dokazi i sporovi | `routes/zahtevi.py`, `templates/zahtevi/` |
| Saglasnosti i primopredaja | `routes/primopredaje.py`, `templates/primopredaje/` |
| Kontrolne table | `routes/paneli.py`, `templates/paneli/` |

Rute proveravaju ulogu, vlasništvo, statuse i korisnički unos. Za kritične upise aplikacija koristi `BEGIN IMMEDIATE`, ponovo učitava povezane zapise i potvrđuje povezane promene jednim `commit`-om ili ih poništava sa `rollback`-om. Strani ključevi i deklarativni poslovni CHECK uslovi ostaju uključeni.

## Tehnologije i zaštita podataka

Projekat koristi Python, Flask, Jinja2, Flask-SQLAlchemy, SQLite, HTML i CSS. Flask-WTF štiti POST obrasce CSRF tokenima. Lozinke se heširaju i proveravaju Werkzeug funkcijama; sesija čuva identitet prijavljenog korisnika. Uloga i vlasništvo proveravaju se na serveru. Korisnički prikaz pretrage i podudarnosti izostavlja opise i dokaze, dok ih vlasnik odgovarajuće prijave, podnosilac svog zahteva i administrator vide u okviru svojih ovlašćenja. Kontakt podaci se prikazuju tek posle obostrane saglasnosti.

Lokalna baza i konfiguracija sa tajnama nalaze se u `instance/`; testovi koriste odvojenu testnu bazu. Izolacija, FK, CHECK i transakcije opisani su uz modele u ovom dokumentu, a postupak pokretanja u README-u.

## Studentska verzija i ograničenja

- Aplikacija je namenjena lokalnom pokretanju i demonstraciji. Nema potvrdu adrese e-pošte, obnovu zaboravljene lozinke ni produkciono HTTPS podešavanje.
- Validacija dužine teksta i formata datuma i vremena vrši se na nivou aplikacije. Direktni SQL upis može zaobići te validacije, ali FK, UNIQUE i poslovna CHECK ograničenja ostaju.
- `init-db` kreira nedostajuće tabele i proverava integritet, ali ne migrira postojeću šemu. Baza napravljena ranijom verzijom može zadržati svoja ograničenja.
- Pri evidentiranju podudarnosti ponovo se proveravaju obe prijave, njihovi statusi, tipovi, vlasnici i postojanje duplikata. Sistem ne evidentira verzije prijava, zbog čega administrator treba ponovo da pregleda podatke ako je u međuvremenu došlo do izmene opisa.
- Odbijena podudarnost ostaje u istoriji i blokira izmenu ili brisanje obe prijave. Prijava pronalaska ostaje aktivna i može učestvovati u drugoj podudarnosti.
- Slobodan tekst ne može se potpuno anonimizovati automatski. Korisnici ne treba da unose kontakte ili poverljive detalje u javno prikazana polja naziva i mesta.

## Podela rada

Prema dogovorenoj podeli projekta, Matija vodi proces prijave predmeta: prijave, pretragu, izmene i dozvoljeno brisanje i podudarnosti. Tara vodi proces preuzimanja: zahteve, dokaze, obradu, sporove, saglasnosti i primopredaju. Konfiguracija, autentifikacija, baza, povezivanje procesa, testiranje i dokumentacija zajedničke su aktivnosti. Ova podela opisuje zaduženja, ne pripisuje pojedinačno autorstvo svake linije koda.

## Pokretanje i testiranje

Uputstvo za instalaciju, lokalne tajne, pokretanje i demonstraciju nalazi se u [README-u](../README.md). Evidencija obuhvata testove funkcionalnosti, zaštite i poznata ograničenja u [evidenciji testiranja](testiranje.md). AI statement se predaje kao zaseban dokument prema uputstvu predmeta.
