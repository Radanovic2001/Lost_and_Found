# AGENTS.md – Instrukcije za razvoj aplikacije Lost & Found

## 1. Kontekst projekta

Lost & Found je studentski projekat iz predmeta Razvoj softvera na Ekonomskom fakultetu Univerziteta u Beogradu.

Cilj projekta je razvoj funkcionalne veb aplikacije za evidentiranje izgubljenih i pronađenih predmeta, proveru vlasništva i realizaciju primopredaje.

Na projektu rade dva člana projektnog tima.

## 2. Obavezna dokumentacija

Pre početka programiranja AI agent mora pregledati sledeće fajlove:

- README.md
- docs/er-model.png
- docs/opis-projekta.md
- docs/poslovna-pravila.md
- docs/relacioni-model.md
- docs/migracija-sqlite.md

Navedeni dokumenti predstavljaju osnovu za razvoj aplikacije.

Ukoliko postoji neusaglašenost između dokumenata, agent mora ukazati na problem i zatražiti potvrdu pre implementacije.

Agent ne sme samostalno menjati poslovne procese, strukturu baze podataka ili odgovornosti korisnika.

## 3. Tehnologije

Za razvoj aplikacije koristiti:

- Python
- Flask
- Jinja2
- HTML
- CSS
- SQLite preko standardnog Python modula sqlite3
- Flask-SQLAlchemy
- Flask-WTF za CSRF zaštitu
- Python unittest i Flask test client
- Git
- GitHub

JavaScript koristiti samo kada je potreban za funkcionalnost korisničkog interfejsa.

Ne uvoditi dodatne biblioteke, razvojne okvire ili tehnologije bez prethodnog odobrenja članova projektnog tima.

## 4. Predložena struktura projekta

- app.py – pokretanje i konfiguracija Flask aplikacije.
- models.py – Flask-SQLAlchemy modeli baze podataka od Faze 2.
- routes/ – rute i funkcije poslovnih procesa.
- templates/ – HTML i Jinja2 šabloni.
- static/css/ – CSS fajlovi.
- static/js/ – JavaScript fajlovi, ukoliko su potrebni.
- static/images/ – slike i grafički elementi.
- instance/ – opciona lokalna konfiguracija izvan Git evidencije.
- tests/ – testovi funkcionalnosti.
- docs/ – projektna dokumentacija.
- requirements.txt – potrebne Python biblioteke.
- README.md – opis i uputstvo za pokretanje aplikacije.
- AGENTS.md – instrukcije za AI agenta.
- .gitignore – fajlovi i direktorijumi koji se ne objavljuju na GitHub-u.

Strukturu projekta moguće je prilagoditi uz prethodno odobrenje članova tima.

## 5. Baza podataka

Lokalne tajne se pri prvom pokretanju generišu u instance/konfiguracija.json (SECRET_KEY i poseban alfanumerički kod od 16 znakova). Fajl mora ostati van Gita. Učitati postojeće vrednosti bez zamene. Prijaviti oštećenje i grešku čitanja. Promenljive okruženja imaju prednost. ADMIN_REGISTRATION_ENABLED=0 isključuje registraciju administratora. Testiranje koristi nezavisne tajne u memoriji. Ne ispisivati vrednosti u logove ili HTML.

Koristiti instance/lost_and_found.db za lokalni rad i instance/lost_and_found_test.db za testove. Ne deliti fajlove baze, dnevnike ili tajni ključ. Koristiti create_app(testiranje=True) pre povezivanja za svaki test sa upisom. Proveriti putanju, fizičku odvojenost fajlova, aktivne strane ključeve i CHECK na svakoj konekciji. Testovi izolacije koriste privremeni folder. Ne preskakati testove zbog odsustva serverske konfiguracije. Ne menjati niti brisati ranije baze ili rezervne kopije.

U fazama 6 i 7 pre prve izmene pozvati zapocni_promenu(uloga) za zaštićene rute. Ona zatvara prethodno čitanje i preko zapocni_upis() pokreće BEGIN IMMEDIATE. Ponovo učitati nalog i relevantne zapise, proveriti vlasništvo, statuse, konkurentske zahteve i sporove u istoj transakciji. Ne započinjati novu transakciju unutar započetog upisa. Uspeh potvrditi jednim commit-om, a na grešku izvršiti rollback. Ne držati pravo upisa tokom ručnog unosa. Ne koristiti zaključavanje redova. Pogledati docs/migracija-sqlite.md.

Implementirati svih osam entiteta:

1. KORISNIK
2. PRIJAVA
3. PODUDARNOST
4. ZAHTEV
5. DOKAZ
6. SPOR
7. SAGLASNOST
8. PRIMOPREDAJA

Poštovati nazive atributa, primarne ključeve, strane ključeve i veze definisane u relacionom modelu.

Ne dodavati, uklanjati ili preimenovati entitete i atribute bez prethodnog odobrenja.

Posebno obratiti pažnju na:

- Dva strana ključa prema tabeli PRIJAVA u tabeli PODUDARNOST.
- Složeni primarni ključ u tabeli SAGLASNOST.
- Razlikovanje običnih korisnika i administratora.
- Značenje atributa korisnik_id u različitim tabelama.
- Ograničenja jedinstvenosti.
- Integritet stranih ključeva.
- Dozvoljene vrednosti statusa.
- Povezivanje poslovnih aktivnosti kroz transakcije.

## 6. Korisničke uloge

Aplikacija mora podržavati dve korisničke uloge:

- KORISNIK
- ADMINISTRATOR

Na /registracija podrazumevana uloga je KORISNIK. ADMINISTRATOR zahteva serversku proveru ADMIN_REGISTRATION_CODE (najmanje 16 štampivih znakova, bez rubnih razmaka, različit od SECRET_KEY). Ne ispisivati i ne čuvati kod u obrascu, sesiji, bazi, logovima ili repozitorijumu. Dozvoliti više administratora uz kod. Rezervna lokalna komanda kreira samo prvog. Sačuvati atomsku proveru pet neuspeha po IP adresi u 15 minuta, blokadu od 15 minuta i HTTP 429 sa Retry-After.

Administrator pripada entitetu KORISNIK i nije poseban entitet.

Obični korisnici prijavljuju izgubljene i pronađene predmete, podnose zahteve, dostavljaju dokaze, daju saglasnosti i realizuju primopredaju.

Administrator utvrđuje podudarnosti, obrađuje zahteve, proverava dokaze, pokreće i rešava sporove i donosi odluke o zahtevima.

Isključivo administrator može pokrenuti i rešiti spor.

Administrator ne organizuje primopredaju.

Korisnik koji je izgubio predmet i korisnik koji ga je pronašao samostalno dogovaraju mesto i termin predaje.

## 7. Poslovni procesi

Implementirati dva osnovna poslovna procesa.

### Proces prijave predmeta

- Evidentiranje izgubljenog predmeta.
- Evidentiranje pronađenog predmeta.
- Provera ispravnosti podataka.
- Čuvanje prijava.
- Pregled i pretraga predmeta.
- Izmena sopstvenih prijava.
- Dozvoljeno brisanje prijava.
- Utvrđivanje podudarnosti.
- Prikaz podudarnosti odgovarajućim korisnicima.

### Proces preuzimanja predmeta

- Podnošenje zahteva za preuzimanje.
- Evidentiranje dokaza o vlasništvu.
- Provera zahteva i dokaza.
- Pokretanje spora od strane administratora, ukoliko je potrebno.
- Rešavanje spora.
- Odobravanje ili odbijanje zahteva.
- Evidentiranje pojedinačnih saglasnosti.
- Razmena kontakt podataka nakon obostrane saglasnosti.
- Samostalno dogovaranje primopredaje između korisnika.
- Evidentiranje mesta i termina predaje.
- Potvrđivanje primopredaje od strane oba korisnika.
- Zatvaranje odgovarajućih prijava.

## 8. Podela rada

### Prvi član tima – Matija

Zadužen za proces prijave predmeta:

- Evidentiranje izgubljenih predmeta.
- Evidentiranje pronađenih predmeta.
- Pregled i pretragu prijava.
- Izmenu i dozvoljeno brisanje prijava.
- Evidentiranje podudarnosti.

### Drugi član tima – Tara

Zadužen za proces preuzimanja predmeta:

- Zahteve za preuzimanje.
- Dokaze o vlasništvu.
- Obradu zahteva.
- Sporove.
- Saglasnosti.
- Primopredaju.
- Završetak procesa preuzimanja.

### Zajedničke aktivnosti

- Konfiguracija aplikacije.
- Autentifikacija i autorizacija.
- Struktura baze podataka.
- Osnovni dizajn korisničkog interfejsa.
- Povezivanje poslovnih procesa.
- Testiranje.
- Dokumentacija.

Agent ne sme menjati funkcionalnosti drugog člana tima bez prethodnog odobrenja.

## 9. Korisnički interfejs

Aplikacija treba da ima moderan, pregledan i intuitivan korisnički interfejs.

Obezbediti:

- Stranicu za registraciju.
- Stranicu za prijavljivanje.
- Početnu stranicu običnog korisnika.
- Administratorski panel.
- Navigacioni meni.
- Forme za unos podataka.
- Pregled i pretragu podataka.
- Prikaz statusa poslovnih procesa.
- Poruke o uspešno ili neuspešno izvršenim aktivnostima.
- Prilagođavanje različitim veličinama ekrana.

Koristiti zajednički osnovni Jinja2 šablon base.html.

Izbegavati nepotrebno ponavljanje HTML i CSS koda.

Tekst korisničkog interfejsa treba da bude na srpskom jeziku, latinicom i ekavicom.

## 10. Pravila pisanja programskog koda

Prednost imaju funkcije, metode i način programiranja obrađeni na fakultetskim predavanjima i vežbama. Birati najjednostavnije razumljivo rešenje koje čuva sve potrebne bezbednosne mehanizme i odobrena poslovna pravila.

Ako je neophodna konstrukcija koja nije obrađena na nastavi, objasniti čemu služi, kako radi i zašto je potrebna baš na tom mestu u projektu. Ako nastavni materijali nisu dostupni, navesti šta nije bilo moguće proveriti.

Zadržati jednostavnu funkciju create_app() za izolovane testove i Blueprint module po funkcionalnostima. Koristiti jasne view funkcije i render_template(). Za pretragu koristiti GET i request.args.get(), a za promene POST i request.form.get(). Kod zajedničkih ruta razlikovati metode preko request.method. Posle uspešne promene po potrebi koristiti flash() i redirect(url_for(...), code=303). Za nedozvoljen pristup koristiti abort().

U Jinja2 šablonima koristiti extends, block, url_for, uslove, petlje i for/else za prazne rezultate. Prikazati greške uz polja i zadržati bezbedne vrednosti posle neuspešne validacije. Lozinke ne vraćati u obrazac.

- Pisati jednostavan, pregledan i razumljiv kod.
- Koristiti smisleno imenovanje promenljivih, funkcija i klasa.
- Poštovati nazive atributa iz relacionog modela.
- Razdvajati poslovnu logiku, modele baze podataka i korisnički interfejs.
- Dodavati komentare kada doprinose razumevanju koda.
- Izbegavati nepotrebno komplikovane programske konstrukcije.
- Ne koristiti funkcionalnosti koje nisu potrebne projektu.
- Ne ostavljati nedovršene funkcionalnosti predstavljene kao završene.
- Ne koristiti statičke podatke kao zamenu za funkcionalnu bazu podataka.
- Ne pojednostavljivati poslovne procese bez odobrenja članova tima.
- Objasniti nove delove koda tako da ih studenti mogu razumeti i predstaviti na odbrani projekta.

## 11. Bezbednost aplikacije

Koristiti Werkzeug za heširanje i proveru lozinki, Flask session za identitet i CSRFProtect iz Flask-WTF za zaštitu obrazaca. Svaki POST obrazac mora sadržati skriveno polje csrf_token. Pre uvođenja obrazaca zahtevati podešen SECRET_KEY. Pristupne podatke učitati iz okruženja ili lokalne konfiguracije. Posle greške pri upisu obavezno izvršiti db.session.rollback().

- Lozinke čuvati isključivo u heširanom obliku.
- Proveravati identitet prijavljenog korisnika.
- Proveravati korisničke uloge na serverskoj strani.
- Proveravati vlasništvo nad zapisima prilikom izmene i brisanja.
- Sprečiti neovlašćeni pristup tuđim zahtevima i dokazima.
- Zaštititi kontakt podatke korisnika.
- Proveravati ispravnost svih korisničkih unosa.
- Zaštititi forme od CSRF napada.
- Ne čuvati poverljive podatke direktno u programskom kodu.
- Ne objavljivati lozinke, tajne ključeve, stvarne lične podatke ili lokalnu bazu podataka na GitHub-u.
- Debug režim koristiti samo tokom lokalnog razvoja.

## 12. Testiranje

Nakon implementacije svake funkcionalnosti izvršiti odgovarajuće testiranje.

Testirati najmanje:

- Registraciju i prijavljivanje.
- Razlikovanje korisničkih uloga.
- Evidentiranje izgubljenih i pronađenih predmeta.
- Pregled, pretragu, izmenu i dozvoljeno brisanje prijava.
- Evidentiranje podudarnosti.
- Podnošenje zahteva.
- Dostavljanje dokaza.
- Odobravanje i odbijanje zahteva.
- Pokretanje i rešavanje sporova.
- Davanje i odbijanje saglasnosti.
- Zaštitu kontakt podataka.
- Evidentiranje primopredaje.
- Pojedinačne potvrde primopredaje.
- Automatsko zatvaranje prijava.
- Pokušaje neovlašćenog pristupa.
- Neispravne korisničke unose.

Za testiranje koristiti izmišljene korisnike i podatke.

Agent mora navesti koji su testovi izvršeni, koji su uspešni i koji problemi još postoje.

Ne tvrditi da je funkcionalnost testirana ukoliko testiranje nije izvršeno.

## 13. Git i GitHub

- Pre početka rada proveriti trenutno stanje repozitorijuma.
- Proveriti postojeće izmene i ne prepisivati rad drugog člana tima.
- Raditi na odgovarajućoj Git grani.
- Svaki commit treba da predstavlja smislenu celinu.
- Commit poruke treba da jasno opisuju izvršene izmene.
- Ne menjati postojeću istoriju commit-ova.
- Ne koristiti force push.
- Ne kreirati lažne commit-ove radi prikazivanja aktivnosti.
- Ne izvršavati commit, push ili merge bez odobrenja člana tima.
- Ne objavljivati lokalnu bazu podataka i poverljive fajlove.

## 14. Način rada AI agenta

AI agent treba da radi postepeno, po funkcionalnim celinama.

Pre svake veće izmene:

1. Pregledati postojeći kod i dokumentaciju.
2. Utvrditi trenutno stanje projekta.
3. Predložiti plan implementacije.
4. Navesti fajlove koje je potrebno kreirati ili izmeniti.
5. Sačekati odobrenje korisnika.

Nakon odobrenja:

1. Implementirati dogovorenu funkcionalnost.
2. Proveriti usklađenost sa ER modelom.
3. Proveriti usklađenost sa poslovnim pravilima.
4. Izvršiti dostupne testove.
5. Ispraviti utvrđene greške.
6. Nakon svake faze pripremiti detaljno objašnjenje napisanog koda za studentsku odbranu. Po fajlovima objasniti ulogu funkcija, parametre i povratne vrednosti, značenje promenljivih, uslove i grananja. Za svaki upit objasniti koje podatke čita ili menja i kako se rezultat koristi. Na konkretnom primeru pratiti tok izvršavanja od ulaza do rezultata, uključujući provere, uspešan ishod i postupanje u slučaju greške.
7. Navesti sve kreirane i izmenjene fajlove.
8. Navesti probleme, ograničenja i otvorena pitanja.
9. Predložiti odgovarajuću commit poruku.

Agent ne sme samostalno donositi značajne odluke o arhitekturi, poslovnoj logici ili strukturi baze podataka.

## 15. Dokumentovanje upotrebe veštačke inteligencije

Tokom razvoja evidentirati značajnije aktivnosti u kojima je korišćena veštačka inteligencija.

Članovi projektnog tima moraju pregledati, razumeti i proveriti generisani programski kod.

Korišćenje veštačke inteligencije ne oslobađa članove tima odgovornosti za ispravnost aplikacije.

Dokumentaciju o korišćenju veštačke inteligencije pripremiti u skladu sa zahtevima predmeta.

## 16. Kriterijumi završetka projekta

Za predaju demonstrirati zaokružen proces od prijave do potvrđene predaje kroz povezane tabele u SQLite bazi. Pokazati sva četiri CRUD postupka na nivou aplikacije, pretragu, filtriranje i serversku validaciju. Matija implementira fizičko brisanje samo sopstvene aktivne prijave bez podudarnosti i drugih zavisnih zapisa.

Dokumentovati uspešne, neuspešne i granične slučajeve sa očekivanim i stvarnim ishodima. Održavati urednu Git istoriju i konkretnu podelu rada. README mora opisati pokretanje iz novog foldera i pripremu izmišljenih probnih podataka. Za konačnu predaju iz razvojne evidencije pripremiti zaseban AI statement prema šablonu fakulteta. Oba člana moraju razumeti sav predati kod.

Projekat se smatra završenim kada:

- Aplikacija može uspešno da se pokrene.
- Implementirano je svih osam entiteta.
- Funkcionalna su oba poslovna procesa.
- Implementirane su obe korisničke uloge.
- Omogućene su odgovarajuće CRUD operacije i pretraga.
- Poslovna pravila su ispoštovana.
- Podaci se trajno čuvaju u relacionoj bazi podataka.
- Korisnički interfejs je pregledan i funkcionalan.
- Izvršeno je testiranje.
- Projektna dokumentacija je ažurirana.
- Programski kod je objavljen na zajedničkom GitHub repozitorijumu.
- Oba člana tima razumeju implementirane funkcionalnosti i mogu ih predstaviti na odbrani projekta.
