# SQLite za odbranu i nastavak rada

Commit `56f2ae0` evidentira prelazak sa MariaDB na SQLite. Praktična korist za lokalnu demonstraciju je pokretanje bez posebnog servera baze i njegovih pristupnih podataka. Sam opis commita ne dokazuje ko je tražio promenu niti da je profesor prihvatio SQLite. U dostupnom AGENTS.md SQLite je predviđen za ovaj projekat. Originalno uputstvo predmeta nije priloženo. Za više istovremenih pisaca važno je da SQLite dopušta samo jednog u datom trenutku.

## Šta se prenosi

Prenosi se struktura kroz modele. Podaci ostaju u starom sistemu. Nova baza počinje prazna. Nema uvoza naloga, povezivanja na server, podešavanja porta, SQL režima ili lozinke baze. Stari izvozi i rezervne kopije ostaju van repozitorijuma. Svaki član prati [README](../README.md). Za čuvanje lokalne baze zaustavite aplikaciju i testove i sačuvajte privatnu kopiju celog instance direktorijuma.

## app.py i baza.py

1. create_app(testiranje) bira režim pre inicijalizacije ORM-a. podesi_bazu(app, testiranje) pravi direktorijum i preko URL.create predaje apsolutno ime fajla SQLite drajveru. Flask SECRET_KEY ostaje poseban ključ za sesije, CSRF i HMAC.
2. proveri_putanju(folder, naziv) vraća proverenu apsolutnu putanju. Odbija simboličke veze i Windows junction za instance, nedozvoljene nazive, veze i nestandardne fajlove za obe baze i njihove dnevnike. st_nlink broji imena istog fajla. Dva imena mogla bi da vode do istih bajtova. Nedostajući fajl je dozvoljen zbog prvog pokretanja. Očekuje se privatni folder bez konkurentske spoljne zamene fajlova tokom otvaranja.
3. event.listens_for povezuje funkciju sa događajem određenog SQLAlchemy motora. NullPool zatvara vraćenu fizičku konekciju. pre_otvaranja na do_connect proverava režim, konfiguraciju i stvarni argument drajvera pre otvaranja. pripremi_vezu na connect uključuje i odmah čita PRAGMA foreign_keys. Na svakoj novoj konekciji proverava i da PRAGMA ignore_check_constraints vraća 0. Ako provera ne uspe, odbija konekciju pre prvog upita aplikacije. Dijalekt i zapis su parametri koje prosleđuje SQLAlchemy.
4. proveri_vezu(veza, ocekivana) koristi PRAGMA database_list da potvrdi upravo otvorenu glavnu bazu. Proverava i sprovođenje FK i CHECK uslova. proveri_tabele čita definicije iz sqlite_master bez internih tabela, poredi ih sa CreateTable iz modela i proverava veze i celovitost fajla. Različit zapis ekvivalentne šeme takođe može izazvati odbijanje. Pregledati razliku pre bilo kakve intervencije.
5. kreiraj_tabele prvo proverava cilj, zatim unutar jednog upisa dopušta nedostajuće tabele, poziva db.metadata.create_all(veza) na upravo proverenoj konekciji i ponavlja proveru sa kompletna=True. Izlazak iz bloka with potvrđuje uspeh ili poništava rad na izuzetku. init-db ne prepravlja stare tabele.

## models.py

Svaki jednostavan celobrojni ključ koristi sqlite_autoincrement. SQLite u internoj sqlite_sequence pamti dostignuti broj, pa automatski dodeljen broj prethodno potvrđenog i obrisanog korisnika neće naslediti novi nalog. To štiti postojeće sesije. Ne zadavati brojeve ručno. Rupe u numeraciji su normalne. SAGLASNOST identifikuje kombinacija dva strana ključa.

Ostaje deset poslovnih CHECK uslova. SQLite sam ne ograničava VARCHAR(n), pa petlja po tabelama i kolonama dodaje još 30 provera. Imena i dužine dolaze isključivo iz metapodataka modela. typeof proverava sačuvan tip, instr traži zabranjeni nulti znak, length meri tekst. Za opcione vrednosti prvi deo uslova dopušta NULL. Datum se poredi sa ponovo izračunatim danom posle dodavanja nula dana. IS sprečava da neuspešna konverzija prođe kao nepoznat rezultat. Vreme se proverava do sekundi, a opcioni deo posle tačke mora imati šest cifara po GLOB obrascu. Oznake statusa i uloga zahtevaju tačan zapis, logičke vrednosti 0 ili 1. NOCASE na email adresi pokriva ASCII slova dozvoljena validacijom. Pravila vlasništva i prelaza statusa proveravaju rute.

## Pretraga i privatnost

normalizuj(tekst) vraća None za SQL NULL. NFKD rastavlja znakove, casefold ujednačava veličinu slova, đ postaje dj, a kombinovani akcenti i nevidljivi formatni znaci se izostavljaju. Časovnik i casovnik se poklapaju. Sačuvani tekst ostaje isti. create_function registruje funkciju sa jednim argumentom na svakoj konekciji. deterministic znači da za isti argument vraća isti rezultat.

U routes/prijave.py javni_tekst proverava izvorni i normalizovani tekst, kontakt obrasce i ime vlasnika. REGEXP koristi podršku SQLite dijalekta SQLAlchemy za Python regularne izraze. CASE skriva rizična polja pre WHERE, brojanja i izbora strane. instr traži doslovan podniz, uključujući % i _. Korisničke vrednosti ostaju parametri. Normalizacija može spojiti različite reči. Ne unositi identitet ili kontakte u slobodan tekst jer se ne može prepoznati svaki način pisanja.

## Tok upisa i uputstvo za Taru

- SQLAlchemy može automatski otvoriti transakciju već kada before_request pročita korisnika. Kombinacija LEGACY_TRANSACTION_CONTROL i isolation_level=None isključuje dodatni automatski BEGIN drajvera. Funkcija pocetak na događaj begin šalje BEGIN za čitanje ili BEGIN IMMEDIATE za opciju upis=True. Drugi pisac čeka do pet sekundi. Duža čitanja mogu odložiti potvrdu upisa. Ne držati transakciju tokom korisničkog unosa.
- zapocni_upis proverava skupove novih, promenjenih i obrisanih objekata. remove zatvara prethodno čitanje i uklanja stare ORM objekte. connection otvara novu transakciju sa opcijom upis. Pozvati jednom pre bilo kakve promene ili flush, jer bi zatvaranje odbacilo ranije nepotvrđene promene. Ovo je sesija baze, odvojena od prijave korisnika u pregledaču.
- U routes/autentifikacija.py sacuvaj_nalog računa heš pre zauzimanja upisa. Samo rezervna CLI komanda preko samo_prvi_admin=True ponovo proverava postoji li već administrator. Registracija preko obrasca prihvata više administratora uz prethodno proveren kod. Oba postupka proveravaju jedinstvenost adrese u istoj transakciji. Jedinstveni ključ je poslednja zaštita. Posle IntegrityError prvo sledi rollback. Samo odgovarajući SQLite kod jedinstvenosti uz pronađeni email označava duplikat.
- Za zaštićeni POST prvo proveriti CSRF, pristup i unos. Pozvati zapocni_promenu sa očekivanom ulogom. Ona čuva identifikator, pokreće upis i osvežava korisnika i ovlašćenja. Koristiti sveže učitane objekte. populate_existing omogućava zamenu ranije učitanih vrednosti iz trenutnog upita.
- Primer iz routes/podudarnosti.py. Administrator pregleda par. Ako vlasnik u međuvremenu promeni opis, ponovno čitanje i računanje HMAC nad svih deset polja obe prijave otkriva razliku. Sledi rollback i 409. Ako je par i dalje validan, jedinstven i potpis odgovara, commit čuva potencijalnu podudarnost. Ako se zatim pokuša brisanje prijave, routes/prijave.py proverava oba strana ključa i odbija brisanje čak i za odbijenu vezu.
- U administratorskoj obradi ponovo učitavati nalog, prijave, podudarnost, zahtev, konkurentske zahteve i sporove nakon `zapocni_promenu("ADMINISTRATOR")`. Sve odluke i povezane izmene izvršiti u istoj transakciji. Zahtev može u obradu samo iz `NA_CEKANJU`; odluka se donosi samo iz `U_OBRADI`; spor se otvara iz `U_OBRADI`, a njegovo rešenje vraća zahtev u `U_OBRADI`. Pre odobrenja proveriti da nema otvorenih relevantnih sporova ni aktivnih konkurentskih zahteva. Odbiti svaki konkurentski zahtev pojedinačnom obrazloženom odlukom. Odobrenje u jednom commit-u postavlja zahtev na `ODOBREN`, podudarnost na `POTVRDJENA`, obe prijave na `U_PROCESU_PREUZIMANJA` i druge potencijalne veze koje dele te prijave na `ODBIJENA`. U Fazi 8 obe saglasnosti omogućavaju razmenu kontakata. Druga potvrda i zatvaranje obe prijave čine jednu transakciju.
- Sve povezane izmene potvrditi jednim commit. Kod konflikta rollback i odgovarajuća poruka. Kod greške baze postojeća obrada poništava upis i vraća 503. Posle čekanja ponoviti ceo postupak sa novim proverama.

## Kako braniti testove

Testovi koriste samo testni fajl i privremene foldere. Provere porta, drajvera, kolacije i SQL režima zamenjene su proverama fizičkog fajla, svake konekcije, ograničenja i poređenja teksta. Direktni SQL zaobilazi validaciju forme da bi se proverila zaštita u samoj bazi. Kontrolni fajl proverava da pogrešan cilj ostaje netaknut.

U paralelnim testovima nezavisni klijenti i konekcije koriste niti. Barrier usklađuje početak dva pokušaja. Event omogućava čekanje na određenu tačku izvršavanja. Proveravaju se odgovori i konačni zapisi. Skraćeno čekanje na zauzetu bazu važi samo za test isteka. Na Windows sistemima bez prava za stvaranje simboličke veze test simulira detekciju veze. Čvrsta veza se proverava fizički.

AI je pomogao u prilagođavanju prethodnih 109 scenarija, dodavanju 24 SQLite testa, proveri čistog okruženja i izradi ovog vodiča. Tim treba da ponovi postupak iz README i objasni zašto je ponovno čitanje potrebno posle čekanja.
