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
- Pregleda sopstvene prijave. Menja ili briše samo svoje aktivne prijave bez podudarnosti i drugih zavisnih zapisa.
- Pregleda podudarnosti svojih prijava.
- Podnosi zahteve za preuzimanje predmeta.
- Dostavlja dokaze o vlasništvu.
- Prati status svojih zahteva.
- Prati status sporova koji se odnose na njegove zahteve.
- Dostavlja dodatne dokaze dok je zahtev u obradi ili sporu.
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
- Preuzima zahteve u obradu i donosi obrazložene odluke.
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

Administrator pregleda prijave i utvrđuje potencijalne podudarnosti između prijave gubitka i prijave pronalaska različitih korisnika.

Utvrđena podudarnost evidentira se u bazi podataka i prikazuje odgovarajućim korisnicima.

### 4.2. Proces preuzimanja predmeta

Već prva podudarnost trajno sprečava izmenu i brisanje obe prijave. Ako se ispostavi da su predmeti različiti, administrator može odbiti potencijalnu podudarnost po rešavanju aktivnih zahteva. Odbijena podudarnost ne dopušta nove zahteve.

Korisnik koji je prijavio gubitak može podneti zahtev za potencijalnu podudarnost dve aktivne prijave ako za nju nema aktivnog ili odobrenog zahteva. Odbijanje zahteva samo po sebi ne odbija podudarnost. Za ponovni zahtev važe isti uslovi uz novo obrazloženje i najmanje jedan novi dokaz. Raniji zahtevi, dokazi i odluke ostaju sačuvani.

Korisnik uz zahtev dostavlja najmanje jedan dokaz o vlasništvu. Dodatne dokaze može dostaviti tokom obrade zahteva ili spora.

Administrator pregleda zahtev i dostavljene dokaze.

Za svaki sporni zahtev administrator pokreće poseban spor. Po zahtevu može biti otvoren najviše jedan spor. Nakon obrazloženog rešenja zahtev se vraća u obradu.

Administrator zajedno pregleda zahteve koji dele prijavu pronalaska ili prijavu gubitka i pojedinačno obrazlaže odluke. Nerešeni relevantni sporovi sprečavaju odobrenje. Za svaku prijavu gubitka i svaku prijavu pronalaska dozvoljen je najviše jedan odobren zahtev.

Pre odobrenja administrator rešava relevantne sporove i pojedinačno odbija ostale aktivne konkurentske zahteve. Može odbiti sve ako niko ne dokaže vlasništvo. Odobrenjem zahteva podudarnost postaje potvrđena, a obe prijave prelaze iz statusa „Aktivna“ u status „U procesu preuzimanja“. Sistem zatim odbija sve ostale potencijalne podudarnosti koje uključuju bilo koju od te dve prijave.

Nakon odobravanja zahteva, korisnik koji je izgubio predmet i korisnik koji ga je pronašao pojedinačno daju saglasnost za razmenu kontakt podataka.

Tek nakon obostrane saglasnosti učesnici vide međusobne kontakte i sistem kreira zapis primopredaje. Mesto i termin mogu biti prazni do unosa dogovora. Obe potvrde su početno FALSE.

Ako neko povuče saglasnost pre završetka, aplikacija skriva kontakte i blokira dalje aktivnosti primopredaje do ponovne obostrane saglasnosti. Dogovor ostaje sačuvan. Aplikacija ne može povući podatke koje je korisnik već video.

Korisnici samostalno dogovaraju mesto i termin primopredaje predmeta.

Kada jedan od učesnika evidentira mesto i termin, primopredaja prelazi iz statusa „U dogovoru“ u „Dogovorena“. Oboje mogu menjati dogovor do prve potvrde, čak i ako je termin prošao.

Svaki učesnik potvrđuje izvršenu primopredaju za sebe, najranije u evidentiranom terminu. Prva potvrda zaključava dogovor i postavlja status „Čeka potvrdu“. Povlačenje saglasnosti čuva prvu potvrdu i status do nastavka procesa.

Nakon druge potvrde sistem beleži datum zatvaranja, postavlja status „Završena“ i zatvara obe prijave. Nema automatskog otkazivanja zahteva ili primopredaje. Ako učesnik odustane nakon odobrenja, obe prijave mogu trajno ostati u procesu preuzimanja i blokirati drugo odobrenje.

## 5. Korisnički interfejs

### Pristup aplikaciji

Aplikacija omogućava:

- Registraciju običnih korisnika i administratora na zajedničkom obrascu, uz poseban kod za administratorske naloge.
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

Atribut korisnik_id preuzima se iz odobrenog zahteva i označava administratora koji je obrađivao predmet. Administrator prati status, a učesnici organizuju i potvrđuju primopredaju.

## 7. Tehnologije

Za razvoj aplikacije planirano je korišćenje sledećih tehnologija:

- Python – programski jezik.
- Flask – razvoj veb aplikacije.
- HTML – struktura veb stranica.
- CSS – vizuelni izgled aplikacije.
- Jinja2 – dinamički prikaz podataka.
- Flask-WTF – CSRF zaštita.
- SQLite – lokalna relaciona baza u direktorijumu instance.
- Flask-SQLAlchemy i standardni Python sqlite3 – modeli, upiti i transakcije.
- Python unittest i Flask test client – automatske provere.
- Git – upravljanje verzijama programskog koda.
- GitHub – zajednički razvoj aplikacije.

## 8. Podela rada

### Matija Radanović

Zadužen je za proces prijave predmeta:

- Evidentiranje izgubljenih predmeta.
- Evidentiranje pronađenih predmeta.
- Pregled i pretragu prijava.
- Izmenu i dozvoljeno brisanje prijava.
- Evidentiranje podudarnosti.

### Tara Radosavljević

Zadužen je za proces preuzimanja predmeta:

- Zahteve za preuzimanje.
- Dokaze o vlasništvu.
- Obradu zahteva.
- Pokretanje i rešavanje sporova.
- Saglasnosti za kontakt.
- Evidentiranje primopredaje.
- Završetak procesa preuzimanja.

Administratorska obrada zahteva i sporovi implementirani su u Fazi 7. Razmena kontakt podataka, saglasnosti i primopredaja ostaju za narednu fazu.

Članovi tima zajednički rade na autentifikaciji, strukturi baze podataka, dizajnu aplikacije, povezivanju funkcionalnosti, testiranju i dokumentaciji.

## 9. Bezbednost aplikacije

Flask-WTF CSRFProtect štiti POST obrasce skrivenim tokenom. Autentifikacija koristi Werkzeug za heširanje lozinki i Flask session za identitet. Server proverava ulogu, vlasništvo, dozvoljene statuse i korisničke unose, a pri grešci upisa poništava nepotpunu transakciju. Nakon uspešnih promena koristi se preusmeravanje sa kodom 303 gde je primenljivo.

Aplikacija treba da obezbedi:

- Čuvanje lozinki u heširanom obliku.
- Proveru identiteta prijavljenog korisnika.
- Kontrolu pristupa na osnovu korisničke uloge.
- Zaštitu ličnih i kontakt podataka.
- Sprečavanje neovlašćenog pristupa tuđim prijavama, zahtevima i dokazima.
- Proveru ispravnosti korisničkih unosa.
- Sprečavanje neovlašćenog odobravanja zahteva i pokretanja sporova.

## 10. Prioriteti razvoja

Za odbranu treba demonstrirati zaokružen tok od dve prijave preko provere vlasništva do primopredaje i zatvaranja povezanih prijava. CRUD na nivou aplikacije obuhvata unos, pregled, izmenu i fizičko brisanje sopstvene aktivne prijave bez povezanih zapisa. Matija razvija i pretragu i filtriranje. Tara vodi proces preuzimanja. Oba člana proveravaju povezane tabele, validaciju i trajno čuvanje podataka u SQLite bazi.

Tim održava urednu Git istoriju i dokumentuje uspešne, neuspešne i granične slučajeve. Pre predaje oba člana proveravaju pokretanje iz novog foldera i pripremu probnih podataka prema README-u, objašnjavaju celokupan kod i pripremaju zaseban AI statement prema fakultetskom šablonu.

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
