# SQLite za odbranu i nastavak rada

Commit `56f2ae0` evidentira prelazak sa MariaDB na SQLite. Praktična korist za lokalnu demonstraciju je pokretanje bez posebnog servera baze i njegovih pristupnih podataka. Sam opis commita ne dokazuje ko je tražio promenu niti da je profesor prihvatio SQLite. U dostupnom AGENTS.md SQLite je predviđen za ovaj projekat. Originalno uputstvo predmeta nije priloženo. Za više istovremenih pisaca važno je da SQLite dopušta samo jednog u datom trenutku.

## Šta se prenosi

Prenosi se struktura kroz modele. Podaci ostaju u starom sistemu. Nova baza počinje prazna. Nema uvoza naloga, povezivanja na server, podešavanja porta, SQL režima ili lozinke baze. Stari izvozi i rezervne kopije ostaju van repozitorijuma. Svaki član prati [README](../README.md). Za čuvanje lokalne baze zaustavite aplikaciju i testove i sačuvajte privatnu kopiju celog instance direktorijuma.

## app.py i baza.py

1. create_app(testiranje) bira režim pre inicijalizacije ORM-a. podesi_bazu(app, testiranje) pravi direktorijum i preko URL.create zadaje fiksni naziv razvojne ili testne baze. Testovi zato dobijaju lost_and_found_test.db, dok lokalna aplikacija koristi lost_and_found.db. Flask SECRET_KEY služi za sesije i CSRF.
2. proveri_putanju prihvata samo dva poznata naziva baze. proveri_izolaciju poredi razvojnu i testnu bazu i njihove journal, WAL i SHM fajlove pomoću Path.samefile. Tako odbija fizičke aliase koji bi testove usmerili na razvojnu bazu. Više se ne proverava da li su ostali SQLite fajlovi linkovi, junctioni ili regularni fajlovi.
3. SQLAlchemy do_connect proverava da li su režim aplikacije, konfigurisan URL i putanja drajvera saglasni sa izabranom bazom. Posle otvaranja proveri_vezu koristi PRAGMA database_list da potvrdi glavnu bazu. Na svakoj konekciji uključuje se foreign_keys i proverava da CHECK ograničenja nisu isključena. NullPool zatvara fizičku konekciju po završetku.
4. proveri_integritet koristi PRAGMA foreign_key_check i PRAGMA integrity_check. init-db poziva db.metadata.create_all da kreira tabele koje nedostaju. Ne poredi tekstualne definicije postojećih tabela sa modelima i ne migrira ih. Zbog toga postojeća nekompatibilna tabela može biti prihvaćena pri init-db, a kasniji upit može prijaviti nedostajuću kolonu. Za studentsku demonstraciju koristiti novu bazu kada se model promeni.

## models.py

Svaki jednostavan celobrojni ključ koristi sqlite_autoincrement. SQLite u internoj sqlite_sequence pamti dostignuti broj, pa automatski dodeljen broj prethodno potvrđenog i obrisanog korisnika neće naslediti novi nalog. To štiti postojeće sesije. Ne zadavati brojeve ručno. Rupe u numeraciji su normalne. SAGLASNOST identifikuje kombinacija dva strana ključa.

Modeli eksplicitno definišu deset poslovnih CHECK ograničenja za uloge, statuse i logičke vrednosti. Dinamički CHECK-i za dužinu teksta i format datuma/vremena su uklonjeni. SQLite prihvata takve vrednosti pri direktnom SQL upisu. Korisničke rute i dalje proveravaju dužine, datume, NUL znakove i dozvoljene vrednosti pre upisa. Baza napravljena pre ove izmene može zadržati ranija CHECK ograničenja, jer init-db ne menja postojeće tabele; pojednostavljena šema važi za novu bazu. FK, UNIQUE i CHECK poslovna ograničenja ostaju aktivna i pri direktnom SQL-u.

## Pretraga i privatnost

normalizuj(tekst) vraća None za SQL NULL. NFKD rastavlja znakove, casefold ujednačava veličinu slova, đ postaje dj, a kombinovani akcenti i nevidljivi formatni znaci se izostavljaju. Časovnik i casovnik se poklapaju. Sačuvani tekst ostaje isti. create_function registruje funkciju sa jednim argumentom na svakoj konekciji. deterministic znači da za isti argument vraća isti rezultat.

U routes/prijave.py javni_tekst proverava izvorni i normalizovani tekst, kontakt obrasce i ime vlasnika. REGEXP koristi podršku SQLite dijalekta SQLAlchemy za Python regularne izraze. CASE skriva rizična polja pre WHERE, brojanja i izbora strane. instr traži doslovan podniz, uključujući % i _. Korisničke vrednosti ostaju parametri. Normalizacija može spojiti različite reči. Ne unositi identitet ili kontakte u slobodan tekst jer se ne može prepoznati svaki način pisanja.

## Tok upisa i uputstvo za Taru

- SQLAlchemy može automatski otvoriti transakciju već kada before_request pročita korisnika. Kombinacija LEGACY_TRANSACTION_CONTROL i isolation_level=None isključuje dodatni automatski BEGIN drajvera. Funkcija pocetak na događaj begin šalje BEGIN za čitanje ili BEGIN IMMEDIATE za opciju upis=True. Drugi pisac čeka do pet sekundi. Duža čitanja mogu odložiti potvrdu upisa. Ne držati transakciju tokom korisničkog unosa.
- zapocni_upis proverava skupove novih, promenjenih i obrisanih objekata. remove zatvara prethodno čitanje i uklanja stare ORM objekte. connection otvara novu transakciju sa opcijom upis. Pozvati jednom pre bilo kakve promene ili flush, jer bi zatvaranje odbacilo ranije nepotvrđene promene. Ovo je sesija baze, odvojena od prijave korisnika u pregledaču.
- U routes/autentifikacija.py sacuvaj_nalog računa heš pre zauzimanja upisa. Samo rezervna CLI komanda preko samo_prvi_admin=True ponovo proverava postoji li već administrator. Registracija preko obrasca prihvata više administratora uz prethodno proveren kod. Oba postupka proveravaju jedinstvenost adrese u istoj transakciji. Jedinstveni ključ je poslednja zaštita. Posle IntegrityError prvo sledi rollback. Samo odgovarajući SQLite kod jedinstvenosti uz pronađeni email označava duplikat.
- Za zaštićeni POST prvo proveriti CSRF, pristup i unos. Pozvati zapocni_promenu sa očekivanom ulogom. Ona čuva identifikator, pokreće upis i osvežava korisnika i ovlašćenja. Koristiti sveže učitane objekte. populate_existing omogućava zamenu ranije učitanih vrednosti iz trenutnog upita.
- Primer iz routes/podudarnosti.py. Administrator pregleda par, a POST ponovo učitava obe prijave posle BEGIN IMMEDIATE. Server ponovo proverava da su obe aktivne, suprotnog tipa, različitih vlasnika i da par ne postoji. Ako su uslovi dobri, jedan commit čuva potencijalnu podudarnost. Nema verzije reda ili potpisa prikazanog sadržaja, pa izmena opisa posle GET-a ne blokira POST. Administrator treba ponovo da otvori poređenje pre slanja ako su se podaci možda promenili. Ako se zatim pokuša brisanje prijave, routes/prijave.py proverava oba strana ključa i odbija brisanje čak i za odbijenu vezu.
- U administratorskoj obradi ponovo učitavati nalog, prijave, podudarnost, zahtev, konkurentske zahteve i sporove nakon `zapocni_promenu("ADMINISTRATOR")`. Sve odluke i povezane izmene izvršiti u istoj transakciji. Zahtev može u obradu samo iz `NA_CEKANJU`; odluka se donosi samo iz `U_OBRADI`; spor se otvara iz `U_OBRADI`, a njegovo rešenje vraća zahtev u `U_OBRADI`. Pre odobrenja proveriti da nema otvorenih relevantnih sporova ni aktivnih konkurentskih zahteva. Odbiti svaki konkurentski zahtev pojedinačnom obrazloženom odlukom. Odobrenje u jednom commit-u postavlja zahtev na `ODOBREN`, podudarnost na `POTVRDJENA`, obe prijave na `U_PROCESU_PREUZIMANJA` i druge potencijalne veze koje dele te prijave na `ODBIJENA`. U Fazi 8 obe saglasnosti omogućavaju razmenu kontakata. Druga potvrda i zatvaranje obe prijave čine jednu transakciju.
- Sve povezane izmene potvrditi jednim commit. Kod konflikta rollback i odgovarajuća poruka. Kod greške baze postojeća obrada poništava upis i vraća 503. Posle čekanja ponoviti ceo postupak sa novim proverama.

## Kako braniti testove

Testovi koriste samo testni fajl i privremene foldere. Proveravaju da testni fajl ni journal ne može biti isti fizički fajl kao razvojna baza, da se koristi prava putanja i režim, i da su FK/CHECK provere uključene. Ne proverava se identičnost cele šeme. Direktni SQL test pokazuje da se poslovni CHECK-i sprovode, ali da dužina i format koje proveravaju forme nisu zaštićeni zaobilaznim direktnim upisom.

U paralelnim testovima nezavisni klijenti i konekcije koriste niti. Barrier usklađuje početak dva pokušaja. Event omogućava čekanje na određenu tačku izvršavanja. Proveravaju se odgovori i konačni zapisi. Skraćeno čekanje na zauzetu bazu važi samo za test isteka.

AI je pomogao u prilagođavanju prethodnih 109 scenarija, dodavanju 24 SQLite testa, proveri čistog okruženja i izradi ovog vodiča. Tim treba da ponovi postupak iz README i objasni zašto je ponovno čitanje potrebno posle čekanja.
