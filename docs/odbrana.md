# Odbrana projekta Lost & Found

## Faza 7 – obrada zahteva i sporovi

Administrator otvara „Zahtevi za preuzimanje“, može filtrirati po statusu, pregleda zahtev i dokaze, pa POST obrascem preuzima zahtev u obradu. Obrazložena odluka može se sačuvati samo dok je zahtev u obradi. Odobrenje proverava konkurentske zahteve za obe prijave i sve otvorene sporove. Ako su uslovi ispunjeni, jedan `BEGIN IMMEDIATE` upis potvrđuje zahtev i podudarnost i zauzima obe prijave; preostale potencijalne veze koje dele bilo koju prijavu odbijaju se u istoj transakciji.

Spor može pokrenuti samo administrator za zahtev u obradi. Otvaranje spora i prelazak zahteva u `U_SPORU` čuvaju se zajedno. Obrazloženo rešenje zatvara spor i vraća zahtev u obradu. Korisnik vidi statuse i sporove svojih zahteva i može dostaviti dodatni dokaz u toku obrade ili spora. Svaki POST je zaštićen CSRF tokenom, a svaka izmena ponovo proverava ulogu, stanje i relevantne zapise nakon početka upisa.

U ovoj fazi nema saglasnosti za razmenu kontakata niti funkcija dogovaranja i potvrđivanja primopredaje.

Dodatno pogledati [SQLite i transakcije](migracija-sqlite.md).

### models.py i značenje veza

Svaka klasa predstavlja tabelu, objekat jedan red. `__tablename__` čuva dogovoreno ime. `db.Column` određuje tip, dužinu i ograničenja svakog [atributa](docs/relacioni-model.md). Integer je ceo broj, String ograničen tekst, Text duži opis, Date datum, DateTime datum sa vremenom, a Boolean logička vrednost. `nullable=False` zabranjuje NULL, ali prazne tekstove treba posebno proveravati. `default=datetime.now` prosleđuje funkciju koju ORM poziva pri unosu, a `onupdate` ažurira vreme pri promeni odluke preko ORM-a. `server_default` baza primenjuje kada se kolona izostavi. Obe potvrde počinju od nule.

`__table_args__` objedinjuje opcije tabele i ograničenja. Svaki CHECK je napisan direktno uz model i čuva dozvoljene uloge, statuse ili logičke vrednosti. SQLite ih sprovodi i pri direktnom SQL upisu. Dužine teksta i formati datuma/vremena proveravaju se u serverskim rutama, pa direktni SQL upis može zaobići te provere.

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
2. `podesi_kljuceve` priprema `SECRET_KEY`, a `app.config.update` postavlja trajanje potpisanog kolačića pomoću `timedelta(minutes=60)`. `HTTPONLY` ograničava pristup kolačiću iz skripti, a `SAMESITE=Lax` ograničava slanje u zahtevima sa drugih sajtova. Za lokalni HTTP kolačić nema zahtev Secure. Pre javnog korišćenja potrebno je uvesti HTTPS i Secure. Potpis štiti integritet sadržaja. Sadržaj je čitljiv, pa u sesiju ne stavljamo kontakt, lozinku, heš ili ulogu.
3. `before_request` poziva `ucitaj_korisnika` pre obrade rute i pre Flask-WTF provere. Tako se i za POST bez ključa na rutama autentifikacije može vratiti 503 bez pokušaja generisanja tokena. Uz ispravnu konfiguraciju `CSRFProtect` proverava skriveno polje `csrf_token` u sesiji pošiljaoca. Nedostajući, tuđi ili izmenjen token vraća 400 pre promene podataka.
4. `zabranjen_pristup(greska)` vraća šablon 403. `usluga_nedostupna(greska)` obrađuje i eksplicitni 503 i SQLAlchemy izuzetke. Prvo uklanja korisnika iz tekućeg prikaza, pa zajedničko zaglavlje neće generisati token odjave. Za grešku SQLAlchemy radi rollback. U odgovoru nema internih poruka drajvera. Parametar `greska` prosleđuje Flask.
5. `privatni_odgovor(odgovor)` je funkcija posle obrade zahteva. Postavlja `Cache-Control: no-store` na dinamičke odgovore i vraća isti HTTP odgovor. Statički resursi mogu da se keširaju.

### routes/autentifikacija.py – validacija i upis

- `ispravan_email(email)` deli adresu na `lokalni`, razdvojnik koji zanemarujemo kao `_` i `domen`. Odbija adresu preko 150 znakova, lokalni deo izvan 1–64, početnu, završnu ili dvostruku tačku. `re.fullmatch` poredi ceo tekst sa obrascem. Lokalni deo dozvoljava uobičajene ASCII znakove, a domen tačkama odvojene segmente bez crtice na krajevima i završni slovni deo. Funkcija vraća logičku vrednost. Ovo je ograničena provera formata, bez provere postojanja sandučeta.
- `ispravan_telefon(telefon)` proverava najviše 30 znakova, opcioni početni + i grupe cifara odvojene pojedinačnim razmakom ili crticom. `re.sub` u promenljivoj `cifre` ostavlja samo cifre za proveru dužine 8–15. Pri upisu uklanjamo samo razmake i crtice, pa početni + ili nula ostaju.
- `validiraj_registraciju(podaci, lozinka, potvrda)` vraća rečnik `greske`. Petlja za svako `polje` čita `vrednost` imena i prezimena i proverava 1–50 znakova sa slovima, razmakom, crticom ili apostrofom između delova. Zatim proverava email, telefon i obe vrednosti lozinke. Prazan rečnik znači da se unos može obraditi.
- **Obe uloge koriste lozinku od 10 do 30 znakova, uključujući granice.** Nema obaveznih kombinacija slova, brojeva ili simbola. Vrednost samo od razmaka se odbija. `strip()` služi za proveru praznog sadržaja. Pri poređenju i heširanju svi uneseni razmaci ostaju. Potvrda se nikada ne upisuje. HTML koristi required, minlength i maxlength. Server ponavlja provere nezavisno od pregledača.
- `pronadji_korisnika(email)` sastavlja `db.select(Korisnik).where(Korisnik.email == email)`. Parametar upita je normalizovana adresa. `db.session.scalar` vraća objekat ili None. SQLAlchemy odvojeno prosleđuje vrednost parametra. Jedinstvenost čuva baza sa svojom kolacijom.
- `sacuvaj_nalog(podaci, lozinka, uloga, samo_prvi_admin=False)` vraća False za zauzetu adresu. U suprotnom pravi objekat `korisnik` od imenovanih polja. Uloga dolazi iz funkcije koja poziva upis. `generate_password_hash` formira heš sa nasumičnom soli i parametrima algoritma. `db.session.add` prijavljuje red za upis, a `commit` šalje INSERT, dodeljuje primarni ključ i potvrđuje transakciju. True znači uspeh.
- Kod `IntegrityError` radi se rollback pre novog čitanja. Samo SQLITE_CONSTRAINT_UNIQUE uz naknadno pronađenu istu adresu vraća False. Tako pokrivamo slučaj kada drugi zahtev zauzme adresu posle prve provere. Ostali izuzeci se prosleđuju obradi greške. Ponovljeni rollback bez aktivne transakcije ne menja već potvrđene redove.
- `registracija()` prikazuje prazan obrazac za GET. Za POST čita samo četiri dozvoljena profilna polja pomoću `request.form.get`. Podrazumevani prazan tekst omogućava prijavu propuštenog polja. `podaci` zadržava vrednosti za ponovni prikaz, a `lozinka` i potvrda ostaju van tog rečnika. Server podrazumeva KORISNIK i proverava poseban kod pre dodeljivanja uloge ADMINISTRATOR. Ako je adresa zauzeta koristi poruku `ZAUZET_EMAIL`. Posle uspeha `flash` priprema jednokratnu poruku i 303 zahteva novi GET, čime osvežavanje stranice ne ponavlja registraciju.

### Heširanje lozinki i greška pri pokretanju

U `routes/autentifikacija.py` konstanta `METOD_HESIRANJA` ima vrednost `pbkdf2:sha256:600000`. Argument `method` izričito bira PBKDF2 sa SHA-256 i 600.000 iteracija. Isti metod koriste probni heš za nepoznatu adresu, zajednička funkcija `sacuvaj_nalog` za korisnika i administratora i probni nalozi u testovima modela. Werkzeug za svaki novi heš generiše nasumičnu so. Testovi proveravaju oznaku metoda i broj iteracija na sva tri mesta u aplikaciji.

Pri učitavanju modula raniji podrazumevani scrypt mogao je da prekine pokretanje porukom `ValueError: [common libcrypto routines] malloc failure`. U lokalnom okruženju greška je ponovljena uz ograničenu memoriju probnog procesa. Sa PBKDF2 pod istim ograničenjem aplikacija se pokrenula. 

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

`kreiraj_administratora()` u app.py koristi Click koji već dolazi uz Flask. Komanda prvo proverava SQLAlchemy i stvarnu konekciju funkcijom `proveri_vezu`. Očekivana baza se bira prema parametru fabrike aplikacije. `upit` bira samo identifikator reda sa ulogom ADMINISTRATOR. Postojanje takvog reda prekida unos. Petlja čita četiri polja, a `prompt` sa `hide_input=True` skriva lozinku i potvrdu. `greske` iz iste validacije se spajaju u poruku. Posle unosa sacuvaj_nalog ponavlja proveru prvog administratora pod BEGIN IMMEDIATE. Zauzeta adresa nikada se ne pretvara u administratorski nalog. `ClickException` javlja neuspeh u terminalu bez prikazivanja SQL detalja.

U base.html grananje prema `g.korisnik` i ulozi bira veze i POST obrazac za odjavu. `vrsta` i `poruka` dolaze iz jednokratnih poruka. Jinja2 podrazumevano štiti HTML prikaz unetog teksta. U registraciji `polje`, `naziv`, `tip`, `unos` i `duzina` određuju ime, oznaku, HTML tip, automatsko popunjavanje i maksimalnu dužinu. Greške su povezane sa poljima preko aria-describedby. Na tablama `naslov`, `stavke`, `stavka` i `loop.index` grade numerisane kartice. CSS koristi mrežu za kolone, fleksibilan raspored navigacije i medijske upite za uske ekrane. Kartice „U pripremi“ su informativne. Samo administrator ima predviđeno pokretanje sporova. On prati primopredaju, a dogovor i potvrda pripadaju korisnicima.

**Primer za usmenu odbranu.** Ana registruje izmišljeni nalog. Neispravna potvrda ostavlja kontaktna polja u obrascu bez upisa i bez prikaza lozinki. Sa ispravnom potvrdom nastaje jedan red KORISNIK. Posle prijave pregledač dobija potpisanu sesiju. Zahtev za /korisnik čita Anin red i vraća 200. Direktan zahtev za /administrator vraća 403. Posle odjave ili isteka sesije zahtev za tablu vodi na prijavljivanje.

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

**Izmena i brisanje.** `ucitaj_prijavu(broj, osvezi)` vraća objekat `p` i logičku vrednost `dozvoljeno`. Za nepostojeći broj sledi 404, za tuđu prijavu običnog korisnika 403. Administrator može da čita detalje. Rute za upis prethodno zahtevaju ulogu KORISNIK. GET otvara obrazac bez zaključavanja. U `promeni_prijavu` promenljiva `upis` je tačna za POST. Tada BEGIN IMMEDIATE rezerviše pravo upisa do završetka transakcije. Posle provere vlasnika i aktivnog statusa drugi upit traži prvu vezu po bilo kom ključu. Dovoljna je jedna, uključujući odbijenu. PODUDARNOST je jedina direktna zavisnost prijave u sadašnjem modelu. Ostale poslovne veze prolaze kroz nju.

Ako je Ana otvorila obrazac pre evidentiranja podudarnosti, novi POST čita trenutno stanje pod zaključavanjem. Kada veza već postoji, rollback oslobađa zaključavanje i detalji objašnjavaju zabranu uz 409. Ako je promena dozvoljena, izmena dodeljuje samo pet proverenih vrednosti. Brisanje zahteva dugme koje šalje potvrda=da. Delete fizički uklanja samo tu prijavu pri commit-u. Neispravan unos ili izostanak potvrde oslobađa zaključavanje uz rollback i vraća 422. Postojeći rukovalac SQLAlchemyError u app.py poništava neuspešan upis i vraća 503. Prekinut zahtev bez potvrde završava se uklanjanjem sesije baze i oslobađanjem zaključavanja.



**Prikaz.** Funkcija `oznake` preko context_processor daje šablonima rečnike tipova i statusa. U templates/prijave zajednički obrazac koristi unete vrednosti ili objekat prijave. Lista koristi grananje po ulozi i for/else za prazan pregled. Detalji prikazuju broj, opis i datume. Zaseban šablon potvrde štiti od slučajnog brisanja. Jinja automatski prikazuje korisnički unos kao tekst. Veze u base.html i panelima zavise od uloge. CSS na užem ekranu slaže polja i ćelije tabele jedno ispod drugog.

### Rute i tok izvršavanja

| Metoda i putanja | Funkcija i rezultat |
| --- | --- |
| GET /prijave/pretraga | pretraga_prijava prikazuje aktivne prijave korisniku |
| GET /administrator/prijave | sve_prijave omogućava administratoru filtriranje svih statusa |
| GET /administrator/prijave/42/kandidati | kandidati polazi od aktivne prijave broj 42 |
| GET /administrator/podudarnosti/poredjenje?prva=42&druga=57 | poredjenje_prijava prikazuje obe prijave |
| POST /administrator/podudarnosti/kreiranje | evidentiraj_podudarnost čuva dozvoljeni par |
| GET /administrator/podudarnosti | sve_podudarnosti prikazuje sve parove |
| GET /administrator/podudarnosti/11 | admin_detalji prikazuje oba predmeta sa opisima |
| GET i POST /administrator/podudarnosti/11/odbijanje | odbij_podudarnost traži potvrdu pa obrađuje odluku |
| GET /podudarnosti/moje | moje_podudarnosti prikazuje korisnikove parove svih statusa |
| GET /podudarnosti/11 | detalji_podudarnosti prikazuje ograničene podatke učesniku |

Brojevi u tabeli su primeri. U app.py je registrovan Blueprint podudarnosti, a u routes/autentifikacija.py obuhvaćen je postojećom proverom konfiguracije. Pre ulaska u POST rutu Flask-WTF proverava token. Funkcija proveri_pristup proverava ulogu na serveru. Gost se na GET preusmerava na prijavljivanje, a pogrešna uloga dobija 403. Uspešna promena završava se porukom i odgovorom 303. Neuspešni zahtevi ne obnavljaju aktivnost. Neispravan CSRF dobija 400, nedostupna baza 503.

### Pretraga, prikaz i granice privatnosti

U routes/prijave.py funkcija `procitaj_filtere` čita samo dozvoljene GET parametre. Rečnik `f` čuva vrednosti za obrazac i linkove. Lista `greske` zaustavlja pretragu uz 422. Parametar admin dozvoljava status, a kandidat izostavlja tip i status zato što ih server određuje iz polazne prijave. Funkcija `pozitivan_broj` vraća ceo broj u opsegu 1–2147483647 ili None. Kod pretrage broja uklanja se najviše jedan početni znak #. Naziv je ograničen na 150, a mesto na 200 znakova. Datumi moraju biti ispravni, od 01.01.1000. do danas i hronološki uređeni.

`primeni_filtere(upit, f, javno)` dodaje po jedan WHERE uslov za svaki popunjen filter. Svi moraju važiti zajedno. Broj, kategorija, tip i status traže se tačno. Naziv i mesto koriste instr nad normalizovanim tekstom. Znakovi % i _ se traže doslovno. Granice datuma uključuju oba kraja. SQLAlchemy prosleđuje vrednosti kao parametre. Rezultati su sortirani po datumu prijave pa po broju, opadajuće. Podudarnosti se sortiraju po broju jer nemaju datum.

`podeli` proverava parametar strana i poziva db.paginate. Stavke tekuće stranice su u items, ukupan broj u total. Neispravan format broja strane daje 400, nepostojeća naredna stranica 404. Prva može biti prazna. Kartice imaju do 12 stavki, administratorski spiskovi po 15. Šablon delovi/paginacija.html koristi iter_pages za brojeve i čuva odobrene filtere i argumente putanje. U delovi/filteri_prijava.html novi GET obrazac ne prenosi staru stranicu.

Korisnička pretraga prvo bira samo brojeve aktivnih prijava. `javne_prijave` za te brojeve ili za parove učesnika čita samo broj, tip, kategoriju, datum događaja, naziv i mesto. Rečnik po broju omogućava spajanje sa parovima bez pojedinačnog upita za svaku karticu. Isti ograničeni prikaz važi i za sopstveni predmet na tim stranicama. Privatni detalji su i dalje dostupni vlasniku iz njegovih prijava. Adresa e-pošte, telefon, opis, ime i identifikator drugog korisnika nisu deo javnih rezultata.

`javni_tekst` u SQL CASE vraća NULL za sumnjiva polja. REGEXP prepoznaje @, uobičajene adrese sajtova i nizove sa najmanje šest cifara čak i sa separatorima. instr uz EXISTS proverava i puno ime podnosioca u oba redosleda. `javna_kategorija` nepoznate kategorije svrstava u Ostalo. Isti izrazi se primenjuju **pre brojanja i paginacije** u WHERE uslovima. Zato skriveni deo naziva ili mesta ne utiče na pogotke. Opis i identitet nemaju korisnički filter. U obrascu prijave Python re odbija očigledne kontakte u nazivu i mestu, a SQL zaštita pokriva i ranije zapise.

Ovo je ograničena provera slobodnog teksta. Nadimci, sama imena, privatne adrese, drugačije napisani kontakti i informacije podeljene između polja mogu ostati prepoznatljivi. Dugački brojevi modela mogu biti sakriveni i kada su bezazleni. Ne unosite poverljive podatke ni u pretragu jer GET parametri ostaju u adresi i istoriji pregledača. Kod velikog broja prijava pretraga dela teksta i regularni izrazi mogu biti sporiji.

### Podudarnosti i ponovna provera para

U routes/podudarnosti.py `oznake` prosleđuje šablonima srpske nazive. `moje_veze` izdvaja brojeve prijava prijavljenog korisnika. Uslov OR proverava oba strana ključa para. Funkcija `broj_potencijalnih` koristi COUNT samo za POTENCIJALNA. U routes/paneli.py korisnicki_panel poziva je pri otvaranju table. Nema periodičnog osvežavanja ni slanja poruka.

`pregled(admin, broj)` koristi ulogu koju bira sama ruta. Kada broj nedostaje, dobija se lista. Kada postoji, uslov se dodaje istom upitu pa je tuđa veza korisniku jednako nedostupna kao nepostojeća (404). Administrator koristi joinedload za obe prijave. Korisniku se prosleđuju ograničene vrednosti iz javne_prijave, a skup moje služi za označavanje sopstvene strane. Šablon par.html se koristi i za poređenje i za detalje. Samo administratorski prikaz čita opise. CSS slaže predmete jedan ispod drugog na uskim ekranima.

`par(gubitak, pronalazak)` sastavlja upit po tačnoj kombinaciji ključeva. Funkcija `kandidati` koristi NOT EXISTS da isključi svaki raniji par, čak i odbijen. Uzima aktivne prijave suprotnog tipa drugog korisnika. Kategorija je početni filter. Prazna vrednost ga uklanja. Administrator sam procenjuje sličnost, a redosled datuma služi za upozorenje.

`proveri_par(unos, upis)` čita dva različita pozitivna broja iz URL-a ili obrasca. Pri pregledu ih učitava bez zaključavanja. Pri upisu poziva zapocni_promenu pa ucitaj_par. Proverava aktivnost, različite tipove i različite vlasnike, prvo vraća gubitak pa pronalazak i odbija duplikat. Jedna prijava može učestvovati u više različitih parova.

Obrazac šalje identifikatore dve prijave i CSRF token. Pri POST-u `proveri_par` poziva `zapocni_promenu`, ponovo učitava obe prijave i proverava da i dalje postoje, da su aktivne, različitog tipa i različitih vlasnika, i da par nije već evidentiran. SQLite transakcija sprečava da drugi upis promeni stanje između ove provere i čuvanja para. Nema HMAC potpisa ni podatka o verziji prijave. Ako se opis promeni nakon što administrator otvori poređenje, POST i dalje može da evidentira par koji zadovoljava navedene uslove. Administrator treba ponovo da pregleda stranicu pre slanja kada sumnja da su podaci promenjeni.

`evidentiraj_podudarnost` uzima administratora iz g.korisnik. Baza dodeljuje početni status. Postojeći jedinstveni ključ ostaje poslednja provera duplikata. Greška SQLITE_CONSTRAINT_UNIQUE i poslovni konflikti pozivaju `konflikt` koji radi rollback i vraća šablon errors/409.html sa objašnjenjem. Druge greške baze obrađuje postojeći rukovalac SQLAlchemyError. `odbij_podudarnost` na GET prikazuje upozorenje. Na POST proverava potvrdu, ponovo čita par pod BEGIN IMMEDIATE i proverava da nijedan povezani zahtev nema status različit od ODBIJEN. Menja samo status veze. Model nema poseban datum, razlog odbijanja ili polje za drugog administratora.



## Registracija administratora preko obrasca

### Konfiguracija i prikaz

U app.py create_app poziva podesi_kljuceve(app) kada je folder instance spreman. Funkcije su u konfiguracija.py.

1. nove_vrednosti() vraća rečnik sa dve nezavisne tajne. secrets.token_hex(32) predstavlja 32 nasumična bajta kroz 64 heksadecimalna znaka. znaci sadrži 52 ASCII slova i deset cifara. secrets.choice bira jedan znak pri svakom od 16 prolaza kroz range, a join ih spaja. Različite dužine garantuju da generisane vrednosti nisu jednake.
2. lokalne_vrednosti(folder) sastavlja putanju pomoću Path. Odbija simboličke veze i junction. Samo FileNotFoundError pri proveri postojanja pokreće prvo kreiranje. json.loads čita sadržaj u podaci. Provera tipova, dužine, razmaka, štampivosti i različitosti sprečava upotrebu oštećenih vrednosti. Ako čitanje ili struktura zakažu, ClickException sa from None daje kratku poruku bez tajni ili sadržaja izvornog izuzetka. Stari fajl ostaje sačuvan.
3. sacuvaj_prvi_put(putanja) prvo otvara jedinstveni NamedTemporaryFile u istom direktorijumu. json.dump upisuje rečnik, close završava pisanje. delete_on_close=False u Pythonu 3.12+ omogućava da ime privremenog fajla ostane dostupno do izlaska iz with bloka. os.link dodaje konačno ime za već dovršen fajl bez prepisivanja. Kada dva procesa počnu istovremeno, jedan uspeva, a drugi dobija FileExistsError. Oba na kraju čitaju konačni fajl. Izlaskom iz bloka briše se samo privremeno ime. Potreban je lokalni sistem fajlova sa podrškom za čvrste veze, poput NTFS.
4. podesi_kljuceve(app) pri testiranju odmah postavlja nezavisne vrednosti u memoriji i vraća se pre čitanja fajla ili okruženja. Pri redovnom radu za svako ime os.getenv bira eksplicitnu vrednost iz okruženja ili lokalno[ime]. Zamene ostaju u memoriji. Za ADMIN_REGISTRATION_ENABLED podrazumeva se 1. Svaka druga vrednost uklanja kod iz aktivne konfiguracije. Postojeće naloge ova funkcija ne čita niti menja. Nakon promene podešavanja ponovo pokrenuti proces.

Primer za odbranu. Matija prvi put pokrene init-db. Nastanu privatni fajl i tabele. Naredni flask run učitava isti ključ za sesije i CSRF tokene. Tara u svom folderu dobija drugi par vrednosti. Ako nedostaje ceo fajl, to se smatra prvim pokretanjem. Ako postoji ali je neispravan, pokretanje se prekida.

 SECRET_KEY ostaje ključ za Flask sesije i CSRF tokene. Registracioni kod dopušta kreiranje naloga i ne služi za kasnije prijavljivanje. Nova instanca aplikacije u app.extensions dobija prazan rečnik pokusaji_registracije i svoju bravu brava_registracije. Lock iz threading omogućava samo jednoj niti pristup zaštićenom delu. Testovi tako mogu imati odvojene evidencije.

U routes/autentifikacija.py administratorska_registracija_dostupna() nema parametre. current_app je aplikacija koja upravo obrađuje zahtev. kod je njena konfiguracija. isinstance prvo proverava da se radi o tekstu, len zahteva najmanje 16 znakova, isprintable isključuje kontrolne znakove. Poređenje sa strip() isključuje rubne razmake i kod sastavljen od samih razmaka. Poslednji uslov zabranjuje korišćenje ključa sesije kao koda. Rezultat je logička vrednost dostupno. Neispravno podešavanje ne utiče na druge naloge.

U registracija.html fieldset i legend grupišu dve radio opcije istog imena. Atribut for povezuje oznaku sa odgovarajućim id. Jinja označava prethodno izabranu dozvoljenu ulogu i isključuje administratorsku opciju kada nije dostupna. U style.css :checked + label ističe susednu oznaku, a #admin:checked ~ .kod prikazuje kasnije polje unutar iste grupe. :focus-visible označava izbor tastaturom. Na uskim ekranima opcije zauzimaju punu širinu. Polje tipa password nema vraćenu vrednost. Server proverava obaveznost samo kada korisnik bira administratora.

### POST i bezbednost

Flask-WTF proverava CSRF pre ulaska u rutu. Flaskov request.form može za jedno ime primiti više vrednosti. getlist vraća sve, pa uloge može biti prazna lista (podrazumevana obična registracija), lista sa tačno jednom dozvoljenom vrednošću ili neispravan unos. Dve uloge su greška čak i kada su iste. kodovi su odvojeni od podaci, koji se vraćaju šablonu. Jedan kod uz običnu ulogu se zanemaruje, višestruke vrednosti se odbijaju. greske je rečnik poruka uz polja. Uloga se prosleđuje upisu samo kada je taj rečnik prazan.

proveri_administratorski_kod(kodovi) prima listu vrednosti iz obrasca. Vraća par poruka i cekanje u sekundama. None i 0 označavaju uspeh. Nedostupna konfiguracija vraća poruku bez povećanja brojača. adresa dolazi iz request.remote_addr, evidencija povezuje adrese sa listama vremena, tajna je konfigurisan kod, a blokada je tekst poruke za ograničen pristup.

1. Blok with pribavlja bravu i automatski je oslobađa na return i pri izuzetku. Pod istom bravom čitamo vreme, proveravamo blokadu, poredimo kod i menjamo brojač. Tako dva paralelna zahteva ne mogu istovremeno potrošiti isti preostali pokušaj. Brava se oslobađa pre heširanja lozinke i rada sa bazom.
2. sada = time.monotonic() meri proteklo vreme u sekundama bez oslanjanja na kalendarski sat. list(evidencija.items()) pravi snimak parova ip i vremena da bi petlja mogla da ukloni prazne ili istekle stavke. Za manje od pet pokušaja pop(0) uklanja najstariji pokušaj čim dostigne PERIOD_POKUSAJA od 900 sekundi.
3. Pet vremena znači blokadu. Za takvu listu važan je poslednji element vremena[-1]. Cela lista se uklanja kada od petog pokušaja protekne TRAJANJE_BLOKADE od 900 sekundi. Pokusaji tokom blokade ne produžavaju rok. math.ceil zaokružuje preostale sekunde naviše. Na primer, 0,5 sekundi postaje 1. Ruta uz html vraća HTTP 429 i Retry-After u sekundama.
4. pokusaji je lista za trenutnu adresu ili nova prazna lista. Samo jedno poslato polje daje kandidata kod. Nula ili više vrednosti daju prazan tekst i neuspeh. Kod jednake dužine koristi se hmac.compare_digest nad UTF-8 bajtovima dobijenim metodom encode(). Funkcija poredi sadržaj bez prekidanja na prvom različitom znaku. Dužina može biti uočljiva. Nema pretvaranja veličine slova ili uklanjanja razmaka. Kod se ne beleži.
5. Uspeh uklanja stavku preko pop(adresa, None) čak i ako nije postojala. Neuspeh dodaje vreme metodom append. Peti neuspeh odmah vraća 429. Novi pregledač sa iste IP adrese deli brojač. Više procesa, promena IP adrese i ponovno pokretanje ograničavaju efikasnost ove zaštite. Zajednička adresa može privremeno blokirati druge osobe. Ograničenje pokriva samo administratorsku registraciju.

### Upis i primer za usmenu odbranu

Mira izabere administratora. Ako pogreši kod, dobija prazan unos koda i poruku. Upis se ne pokreće. Uz ispravan kod i validne podatke sacuvaj_nalog pravi heš lozinke i poziva zapocni_upis. Samo CLI postavlja samo_prvi_admin=True. Tada SELECT identifikatora korisnika sa ulogom ADMINISTRATOR pod BEGIN IMMEDIATE sprečava kreiranje drugog prvog naloga. Veb registracija preskače samo tu proveru. SELECT po email adresi sprečava zauzimanje postojećeg naloga. Ako je adresa slobodna, INSERT i commit čuvaju novi nalog. Konflikt zahteva rollback. Ostale greške baze daju 503. Uspeh vodi na prijavljivanje preko 303. Server pri prijavi čita ulogu iz baze. Podudarnost dobija identifikator prijavljenog administratora. U kasnijim fazama koristiti administratora konkretnog zahteva ili spora prema relacionom modelu.

### Provera

Testovi koriste nasumične kodove nezavisne od stvarnog okruženja. patch privremeno zamenjuje sat kako bi se proverili granica perioda i istek blokade. ThreadPoolExecutor pokreće nezavisne klijente. Barrier ih zadržava dok svi ne pribave sopstvene CSRF tokene. Poređenje broja odgovora proverava ishod bez pretpostavke koja je nit stigla prva. Pri deset pogrešnih kodova očekuju se četiri odgovora 200 i šest odgovora 429.

## Evidencija korišćenja veštačke inteligencije

Istorijski pregled pre prelaska na SQLite. Aktuelno uputstvo je u README.md.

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

## Faza 8 – od odobrenja do zatvaranja prijava

### app.py i routes/zahtevi.py

Funkcija create_app registruje Blueprint primopredaje, pa testna i lokalna aplikacija imaju iste putanje. Funkcija stanje_primopredaje prima broj zahteva i brojeve oba učesnika. Za svakog čita SAGLASNOST po složenom ključu. Rečnik odluke povezuje broj učesnika sa None (još nema odluke), False (odbijena ili povučena saglasnost) ili True (prihvaćena). Upit po jedinstvenom zahtev_id vraća jednu primopredaju ili None. Funkcija vraća rečnik i zapis. admin_detalj prosleđuje samo vrednosti odluka redom za vlasnika i pronalazača i naziv statusa primopredaje. Administrator iz zahteva ostaje evidentiran u PRIMOPREDAJA.korisnik_id.

### routes/primopredaje.py

1. lista iz sesije dobija broj korisnika. Podupit moje bira brojeve njegovih prijava. Spajanje ZAHTEV i PODUDARNOST pronalazi odobrene zahteve čija je izgubljena ili pronađena prijava u tom skupu. Rezultat se prikazuje po opadajućem broju zahteva. Tako i pronalazač vidi predmet bez pristupa tuđim dokazima.
2. detalji prima zahtev_id iz putanje. Za POST poziva zapocni_promenu koja završava prethodno čitanje, pokreće BEGIN IMMEDIATE i ponovo proverava nalog. SQLite dozvoljava jednog pisca u datom trenutku. Drugi pisac čeka pa čita potvrđene izmene prvog. Tokom popunjavanja obrasca nema otvorene transakcije upisa. ucitaj_zahtev po ključevima čita zahtev, podudarnost i obe prijave. Broj iz sesije mora odgovarati jednom od podnosilaca, inače sledi 403. Nepostojeći zahtev daje 404.
3. proveri_proces proverava odobrenje, administratora, potvrđenu vezu, različite učesnike i statuse prijava. Za završen zapis očekuje zatvorene prijave. povezani_zahtevi bira sve zahteve koji dele jednu od prijava. Svaki drugi mora biti odbijen. Upit nad SPOR traži prvi otvoreni spor za bilo koji od tih zahteva. Konflikt poništava transakciju i vraća 409. Rešen spor vraća zahtev u obradu, pa je i dalje potrebno zasebno odobrenje.
4. GET vraća HTML. Samo kada su obe odluke potvrdne, preko veze druge prijave sa KORISNIK učitava se kontakt za prikaz. Zaglavlje Cache-Control sa vrednošću no-store sprečava keširanje odgovora. Povlačenje važi pri sledećem čitanju. Već prikazane podatke aplikacija ne može opozvati.
5. saglasnost prevodi da ili ne u logičku vrednost. Nepoznat izbor daje 400. Za postojeći ključ menja odluku, a za novi dodaje red. Model vodi vreme odluke. Kada su obe vrednosti True i nema zapisa predaje, dodaje se jedna primopredaja. Složeni primarni ključ i jedinstvenost zahtev_id u tabeli primopredaje dodatno sprečavaju duplikate.
6. Grana dogovor proverava obe saglasnosti i odsustvo potvrda. Uklanja rubne razmake mesta, proverava dužinu od 1 do 200 štampivih znakova i pretvara lokalni datum i vreme iz obrasca u datetime. Greška vraća obrazac sa statusom 422. Uspeh menja mesto, termin i status u DOGOVORENA. Prošli termin se može menjati do prve potvrde.
7. potvrdi poredi trenutak na serveru sa terminom. Nedostajući dogovor, ranija ili ponovljena potvrda daju 409. Identitet iz sesije određuje koju potvrdu upisati. Prva zaključava dogovor i postavlja CEKA_POTVRDU. Druga postavlja ZAVRSENA, vreme zatvaranja i ZATVORENA na obe prijave. Funkcije potvrdi i saglasnost vraćaju poruku. detalji potvrđuje sve izmene jednim commit-om i vraća 303 ka osveženom prikazu. SQLAlchemyError pokreće rollback i postojeći obrađivač vraća 503.

### Šabloni i primer

base.html i paneli/korisnik.html vode na primopredaje/lista.html. zahtevi/lista.html povezuje odobreni zahtev sa primopredaje/detalji.html. Uslovi za prikaz koriste moja, obe, vlasnik i kraj. Makro u primopredaje/dogovor.html koristi isti obrazac pri unosu i ispravci greške. Svaki POST šalje CSRF token. zahtevi/admin_detalji.html prikazuje statuse bez komandi za učesnike.

Ana je izgubila sat, a Iva ga je pronašla. Za odobren zahtev 12 Ana prihvata razmenu, Iva odbija i kontakti su skriveni. Kada Iva prihvati, nastaje jedna primopredaja. Ana unosi hol fakulteta i 14 časova. U 13.59 server odbija potvrdu. U 14 časova Iva potvrđuje pa povlači saglasnost. Ana ne može završiti predaju. Posle ponovnog pristanka Ive nastavlja se isti zapis sa zaključanim dogovorom. Anina potvrda zatvara obe prijave. Zahtev ostaje odobren, veza potvrđena, a prethodno odbijeni zahtevi i veze ostaju odbijeni.

### Testovi i provera na odbrani

tests/test_obrada_zahteva.py izdvaja zajedničku pripremu u PodaciZahteva. tests/test_primopredaje.py koristi izolovanu testnu bazu i dva klijenta sa zasebnim sesijama. ThreadPoolExecutor pokreće dve niti, a Barrier ih zadržava dok obe ne budu spremne za slanje. Tako se proverava da posle konkurentnih upisa postoje dve odluke, jedna primopredaja i obe potvrde. Test greške zamenjuje commit funkcijom koja izvrši flush i izazove izuzetak. Baza posle rollback-a mora sadržati samo prvu potvrdu i obe otvorene prijave u procesu preuzimanja.

Svih osam testova faze dalo je očekivane rezultate. Provereni su i pristup direktnom putanjom, CSRF, privatnost, odbijanje i promena odluke, neispravni datumi, dužina mesta, povlačenje posle prve potvrde, zabrana naknadnih promena, obrada spora i očuvanje nepovezane prijave. Nastavni materijali nisu bili dostupni za poređenje upotrebe niti i simulacije greške sa vežbama.

## Vodič za odbranu po odgovornostima

Redosled izlaganja prati [demonstraciju](demonstracija.md). Podela odgovornosti potiče iz plana tima. Za pojedinačne upite i grananja pogledajte i objašnjenja po fazama u ovom dokumentu.

### Zajednički deo – od HTTP zahteva do baze

U app.py poziv create_app(testiranje=False) vraća Flask aplikaciju. Pre registracije ruta bira režim rada, inicijalizuje bazu, ključeve i CSRFProtect. Blueprint okuplja rute za jednu funkcionalnost. GET čita podatke i render_template spaja Jinja šablon sa vrednostima. POST šalje obrazac sa tokenom. Posle uspešnog upisa odgovor 303 upućuje pregledač na GET, pa osvežavanje stranice ne ponavlja upis.

U routes/autentifikacija.py proveravamo lozinku prema hešu. U sesiji su identifikator i vreme aktivnosti. ucitaj_korisnika po ključu čita nalog u g.korisnik, a posle 3.600 sekundi neaktivnosti čisti sesiju. proveri_pristup poredi ulogu. Vlasništvo nad konkretnim zapisom proverava sama ruta. Primer za odbranu je izmena sopstvene prijave u poređenju sa pristupom tuđoj prijavi sa istom korisničkom ulogom.

**Zašto ponovo čitamo podatke?** Dok je obrazac otvoren, drugi učesnik može promeniti stanje. zapocni_promenu završava ranije čitanje, preko baza.py traži BEGIN IMMEDIATE i učitava nalog ponovo. Tek tada proveravamo povezane zapise. commit potvrđuje celinu, rollback poništava nepotvrđene izmene. SQLite aktivira strane ključeve za svaku novu konekciju u pripremi_vezu. CHECK proverava dozvoljene vrednosti. Probajte da objasnite razliku između pogrešnog stranog ključa i pogrešnog statusa.

### Matijin deo – prijave i podudarnosti

U routes/prijave.py kreiraj_prijavu(tip) dobija tip iz rute. procitaj_obrazac proverava unos. U novom redu korisnik_id dolazi iz naloga. Za javnu pretragu procitaj_filtere čita GET parametre, primeni_filtere sužava upit, a podeli izdvaja stranicu rezultata. javne_prijave vraća dozvoljena polja za izabrane brojeve. Pokažite da detalji iz „Moje prijave“ sadrže privatni opis koji nije dostupan u javnom rezultatu.

promeni_prijavu(prijava_id, brisanje) razlikuje izmenu od fizičkog brisanja. Ana može obrisati probni duplikat dok je aktivan i nema zavisne zapise. Kada administrator poveže prijavu, ona ostaje u bazi. Zatvaranje prilikom predaje samo menja status.

**Zašto dva strana ključa prema PRIJAVA?** U routes/podudarnosti.py kandidati polaze od jedne prijave i nude odgovarajuće prijave suprotnog tipa. Prilikom slanja server ponovo proverava aktivnost, tip i vlasnika obe prijave i odsustvo duplikata. Jedan ključ označava gubitak, drugi pronalazak. Podnosioci se čitaju iz te dve prijave. Korisnik evidentiran na samoj podudarnosti je administrator. Opis se može promeniti između prikaza i slanja; tabela PRIJAVA nema kolonu za verziju ili vreme poslednje izmene.

### Tarin deo – od zahteva do dve potvrde

U routes/zahtevi.py podneti_zahtev(podudarnost_id) proverava vlasnika gubitka, dostupnost para i dokaz. flush dodeljuje broj zahteva za DOKAZ pre zajedničkog commit-a. U slučaju greške ne ostaje zahtev bez početnog dokaza. Administrator preuzima zahtev. povezani_zahtevi pronalazi sve zahteve čije veze dele makar jednu prijavu. Zato u primeru sa dva gubitka i jednim pronalaskom ne mogu biti odobrena oba zahteva.

**Da li rešen spor znači odobren zahtev?** Rešenje vraća zahtev u obradu. Administrator obrazlaže odluku zasebno. Posle odobrenja korisnik_id zahteva označava administratora. U SAGLASNOST isti naziv označava učesnika. Par ključeva zahtev_id i korisnik_id čuva po jednu odluku svakog učesnika. U PRIMOPREDAJA jedinstveni zahtev_id sprečava dupliranje predaje.

U routes/primopredaje.py detalji proverava učesnike i stanje pre prikaza kontakta ili upisa. potvrdi utvrđuje ulogu u predaji preko vlasništva prijave. Ako Iva potvrdi pa Ana povuče saglasnost, prva potvrda se čuva. Posle ponovnog pristanka Anina potvrda završava primopredaju i zatvara obe prijave. Objasnite šta bi se dogodilo kada bi svaka prijava imala zaseban commit.

### Kako pokazati proveru Faze 9

U tests/test_integracija.py setUp usmerava Flask u privremeni folder. patch privremeno zamenjuje samo izbor putanje radi izolacije. addCleanup zatvara konekcije pre uklanjanja tog privremenog foldera. nalog vraća zaseban testni klijent za svaku osobu. posalji učitava stranicu, proverava cilj obrasca ako je posebno naveden, čita CSRF token i vraća putanju preusmerenja. Iz putanja dobijamo stvarne brojeve prijava, para i zahteva. Završni SELECT čita statuse obe prijave i jedini zapis primopredaje radi provere datuma. Drugi test prolazi kroz url_map i očekuje HTTP 400 za svaki POST bez tokena.

U static/css/style.css telo stranice je kontejner za merenje širine. Jedinica cqw predstavlja jedan procenat širine tog kontejnera. Uvodna sekcija zauzima 100cqw, pa u širinu ne uključuje klizač. Cilj je prikaz pune pozadine bez vodoravnog pomeranja.
