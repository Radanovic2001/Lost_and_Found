# Lost & Found – Opis projekta

## 1. Poslovni problem

Gubitak ličnih predmeta predstavlja čest problem, dok pronalazači nemaju uvek odgovarajući način da pronađu vlasnika i bezbedno mu vrate predmet.

Aplikacija Lost & Found omogućava centralizovano evidentiranje izgubljenih i pronađenih predmeta, utvrđivanje podudarnosti, proveru vlasništva, rešavanje sporova i evidentiranje primopredaje.

## 2. Cilj aplikacije

Cilj aplikacije je da omogući jednostavno, pouzdano i bezbedno vraćanje izgubljenih predmeta njihovim vlasnicima, uz zaštitu ličnih podataka korisnika i sprečavanje neovlašćenog preuzimanja predmeta.

## 3. Akteri sistema

### Običan korisnik

Korisnik aplikacije može biti osoba koja je izgubila predmet ili osoba koja je pronašla predmet.

Korisnik ima mogućnost da:

- Kreira korisnički nalog.
- Prijavi se na aplikaciju.
- Prijavi izgubljeni predmet.
- Prijavi pronađeni predmet.
- Pregleda i pretražuje predmete.
- Pregleda i uređuje sopstvene prijave.
- Pregleda podudarnosti svojih prijava.
- Podnosi zahteve za preuzimanje predmeta.
- Dostavlja dokaze o vlasništvu.
- Prati status svojih zahteva.
- Prati status sporova koji se odnose na njegove zahteve.
- Daje ili odbija saglasnost za razmenu kontakt podataka.
- Dogovara mesto i termin primopredaje sa drugim korisnikom.
- Potvrđuje izvršenu primopredaju.

### Administrator

Administrator je korisnik aplikacije sa posebnim ovlašćenjima. Razlikovanje običnog korisnika i administratora vrši se na osnovu atributa uloga u entitetu KORISNIK.

Administrator ima mogućnost da:

- Pregleda sve evidentirane prijave.
- Utvrđuje podudarnosti između prijava izgubljenih i pronađenih predmeta.
- Pregleda zahteve za preuzimanje.
- Proverava dostavljene dokaze o vlasništvu.
- Pokreće sporove u slučaju nejasnog ili spornog vlasništva.
- Rešava sporove.
- Odobrava ili odbija zahteve za preuzimanje.
- Pregleda status saglasnosti korisnika.
- Prati status primopredaje.

Administrator ne dogovara mesto i termin primopredaje. Dogovor o primopredaji obavljaju korisnici.

## 4. Poslovni procesi

### 4.1. Proces prijave predmeta

Korisnik se registruje i prijavljuje na aplikaciju.

Nakon prijavljivanja bira da li želi da evidentira izgubljeni ili pronađeni predmet.

Prilikom prijave korisnik unosi podatke o predmetu, uključujući:

- Tip prijave.
- Vrstu predmeta.
- Naziv predmeta.
- Opis predmeta.
- Mesto događaja.
- Datum događaja.

Sistem proverava ispravnost unetih podataka i evidentira prijavu u bazi podataka.

Korisnici mogu da pregledaju i pretražuju evidentirane predmete, kao i da upravljaju sopstvenim prijavama u skladu sa poslovnim pravilima.

Administrator pregleda prijave i utvrđuje potencijalne podudarnosti između izgubljenih i pronađenih predmeta.

Utvrđena podudarnost evidentira se u bazi podataka i prikazuje odgovarajućim korisnicima.

### 4.2. Proces preuzimanja predmeta

Nakon utvrđivanja podudarnosti, korisnik koji je prijavio gubitak može podneti zahtev za preuzimanje pronađenog predmeta.

Korisnik uz zahtev dostavlja dokaze o vlasništvu, odnosno informacije kojima može potvrditi da predmet pripada njemu.

Administrator pregleda zahtev i dostavljene dokaze.

Ukoliko postoji nejasnoća u vezi sa vlasništvom ili više konkurentskih zahteva za isti predmet, administrator može pokrenuti spor.

Administrator proverava raspoložive dokaze, rešava spor i donosi odluku o odobravanju ili odbijanju zahteva.

Nakon odobravanja zahteva, korisnik koji je izgubio predmet i korisnik koji ga je pronašao pojedinačno daju saglasnost za razmenu kontakt podataka.

Kontakt podaci postaju dostupni drugoj strani tek nakon obostrane saglasnosti.

Korisnici samostalno dogovaraju mesto i termin primopredaje predmeta.

Dogovoreni podaci o primopredaji evidentiraju se u aplikaciji.

Nakon izvršene primopredaje, oba korisnika potvrđuju da je predmet uspešno predat i preuzet.

Nakon potvrde obe strane, sistem evidentira završetak primopredaje i zatvara odgovarajuće prijave.

## 5. Korisnički interfejs

### Pristup aplikaciji

Aplikacija omogućava:

- Registraciju korisnika.
- Prijavljivanje korisnika.
- Odjavljivanje korisnika.

Nakon uspešnog prijavljivanja prikazuje se početna stranica prilagođena ulozi korisnika.

### Početna stranica običnog korisnika

Korisniku su dostupne sledeće opcije:

- Prijavi izgubljeni predmet.
- Prijavi pronađeni predmet.
- Pretraži predmete.
- Pregled svih predmeta.
- Moje prijave.
- Podudarnosti.
- Podnesi zahtev za preuzimanje.
- Moji zahtevi.
- Dokazi o vlasništvu.
- Moji sporovi.
- Saglasnost za kontakt.
- Primopredaja predmeta.
- Moj profil.
- Odjava.

### Početna stranica administratora

Administratoru su dostupne sledeće opcije:

- Pregled prijava.
- Upravljanje podudarnostima.
- Pregled zahteva za preuzimanje.
- Provera dokaza o vlasništvu.
- Upravljanje sporovima.
- Odobravanje i odbijanje zahteva.
- Pregled saglasnosti.
- Pregled primopredaja.
- Moj profil.
- Odjava.

## 6. Struktura baze podataka

Baza podataka zasniva se na prethodno izrađenom ER modelu i obuhvata svih osam entiteta.

### KORISNIK

Čuva podatke o registrovanim korisnicima i administratorima, uključujući podatke potrebne za autentifikaciju i određivanje korisničke uloge.

### PRIJAVA

Čuva podatke o izgubljenim i pronađenim predmetima. Tip prijave određuje da li se prijava odnosi na gubitak ili pronalazak predmeta.

### PODUDARNOST

Povezuje prijavu izgubljenog predmeta sa prijavom pronađenog predmeta i evidentira administratora koji obrađuje podudarnost.

### ZAHTEV

Čuva podatke o zahtevima za preuzimanje predmeta, njihovim statusima i odlukama administratora.

Podnosilac zahteva utvrđuje se preko korisnika koji je evidentirao povezanu prijavu izgubljenog predmeta.

### DOKAZ

Čuva podatke o dokazima koje korisnik dostavlja radi potvrđivanja vlasništva nad predmetom.

### SPOR

Čuva podatke o sporovima, razlozima njihovog pokretanja, statusima i rešenjima.

Sporove pokreće i rešava isključivo administrator.

### SAGLASNOST

Čuva pojedinačne saglasnosti korisnika za razmenu kontakt podataka.

Saglasnost se evidentira zasebno za svakog učesnika u procesu preuzimanja predmeta.

### PRIMOPREDAJA

Čuva podatke o dogovorenom mestu i terminu predaje, potvrdama vlasnika i pronalazača, statusu primopredaje i datumu zatvaranja.

## 7. Tehnologije

Za razvoj aplikacije planirano je korišćenje sledećih tehnologija:

- Python – programski jezik.
- Flask – razvoj veb aplikacije.
- HTML – struktura veb stranica.
- CSS – vizuelni izgled aplikacije.
- Jinja2 – dinamički prikaz podataka.
- SQLAlchemy – komunikacija sa bazom podataka.
- SQLite – relaciona baza podataka.
- Git – upravljanje verzijama programskog koda.
- GitHub – zajednički razvoj aplikacije.

## 8. Podela rada

### Prvi član projektnog tima

Zadužen je za proces prijave predmeta:

- Evidentiranje izgubljenih predmeta.
- Evidentiranje pronađenih predmeta.
- Pregled i pretragu prijava.
- Izmenu i dozvoljeno brisanje prijava.
- Evidentiranje podudarnosti.

### Drugi član projektnog tima

Zadužen je za proces preuzimanja predmeta:

- Zahteve za preuzimanje.
- Dokaze o vlasništvu.
- Obradu zahteva.
- Pokretanje i rešavanje sporova.
- Saglasnosti za kontakt.
- Evidentiranje primopredaje.
- Završetak procesa preuzimanja.

Članovi tima zajednički rade na autentifikaciji, strukturi baze podataka, dizajnu aplikacije, povezivanju funkcionalnosti, testiranju i dokumentaciji.

## 9. Bezbednost aplikacije

Aplikacija treba da obezbedi:

- Čuvanje lozinki u heširanom obliku.
- Proveru identiteta prijavljenog korisnika.
- Kontrolu pristupa na osnovu korisničke uloge.
- Zaštitu ličnih i kontakt podataka.
- Sprečavanje neovlašćenog pristupa tuđim prijavama, zahtevima i dokazima.
- Proveru ispravnosti korisničkih unosa.
- Sprečavanje neovlašćenog odobravanja zahteva i pokretanja sporova.

## 10. Prioriteti razvoja

Aplikacija treba da predstavlja funkcionalan i praktično primenljiv sistem za evidentiranje i vraćanje izgubljenih predmeta.

Prioriteti razvoja su:

- Funkcionalnost aplikacije.
- Usklađenost sa ER modelom.
- Poštovanje poslovnih pravila.
- Pouzdanost baze podataka.
- Bezbednost korisničkih podataka.
- Moderan i intuitivan korisnički interfejs.
- Razumljivost programskog koda.
- Redovno testiranje funkcionalnosti.
- Dokumentovanje razvoja putem GitHub repozitorijuma.

Svih osam entiteta planirano je za implementaciju. Eventualna pojednostavljivanja ili prilagođavanja tokom razvoja biće zajednički dogovorena, dokumentovana i obrazložena.