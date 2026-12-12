# Lost & Found – Relacioni model baze podataka

## 1. Opis baze podataka

Baza podataka aplikacije Lost & Found zasniva se na prethodno izrađenom ER modelu i sadrži osam međusobno povezanih tabela.

Od Faze 2 koristiće se MariaDB uz Flask-SQLAlchemy i PyMySQL. Sledeći koraci su plan povezivanja. U Fazi 1 aplikacija nema vezu sa bazom.

### Plan rada sa bazom

1. Svaki član u XAMPP-u pokreće lokalni MariaDB servis i kroz phpMyAdmin priprema praznu bazu sa skupom znakova `utf8mb4` i zasebnim lokalnim nalogom. Tabele oba člana nastaju iz istih modela i koriste InnoDB radi transakcija i stranih ključeva.
2. U `models.py` koristiti `from flask_sqlalchemy import SQLAlchemy` i `db = SQLAlchemy()`. U `create_app()` učitati lokalne vrednosti `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` i `DB_PASSWORD`. Port pretvoriti u ceo broj. Pomoću `URL.create()` iz paketa `sqlalchemy` zadati drajver `mysql+pymysql`, odvojene parametre veze i `query={"charset": "utf8mb4"}`. Rezultat postaviti u `SQLALCHEMY_DATABASE_URI` pre `db.init_app(app)`.
3. Klase nasleđuju `db.Model`. Eksplicitno navesti `__tablename__`, `db.Column()`, `primary_key`, `db.ForeignKey()`, `nullable` i `unique` prema tabelama. Za jedinstven par prijava koristiti zajedničko ograničenje. Za SAGLASNOST oba ključa nose `primary_key=True`. Koristiti `db.relationship()` gde pojednostavljuje čitanje, uz izričit izbor stranog ključa za svaku od dve veze ka PRIJAVA.
4. U narednim poslovnim modulima za liste koristiti `db.select()`, `where()`, `order_by()` i `db.session.scalars()`. Za pojedinačni zapis koristiti `db.get_or_404()` i zasebno proveriti ovlašćenje.
5. Za unos koristiti `db.session.add()`, za izmenu ažurirati učitani objekat, a za dozvoljeno fizičko brisanje prijave `db.session.delete()`. Povezane promene završiti jednim `db.session.commit()`. Pri grešci izvršiti `db.session.rollback()`. Ne brisati zavisne zapise kaskadno da bi se zaobišla zabrana brisanja.

Tabele su podeljene prema poslovnim procesima:

**Proces prijave predmeta:**

- KORISNIK
- PRIJAVA
- PODUDARNOST

**Proces preuzimanja predmeta:**

- ZAHTEV
- DOKAZ
- SPOR
- SAGLASNOST
- PRIMOPREDAJA

## 2. Oznake i tipovi podataka

- PK – primarni ključ.
- FK – strani ključ.
- NOT NULL – obavezna vrednost.
- NULL – vrednost nije obavezna.
- UNIQUE – jedinstvena vrednost.
- INTEGER – ceo broj.
- STRING – tekst ograničene dužine.
- TEXT – tekst veće dužine.
- DATE – datum.
- DATETIME – datum i vreme.
- BOOLEAN – logička vrednost.

## 3. Tabela KORISNIK

Tabela sadrži podatke o običnim korisnicima i administratorima aplikacije.

| Atribut | Tip | Ograničenje |
|---|---|---|
| korisnik_id | INTEGER | PK |
| ime | STRING(50) | NOT NULL |
| prezime | STRING(50) | NOT NULL |
| email | STRING(150) | UNIQUE, NOT NULL |
| telefon | STRING(30) | NOT NULL |
| lozinka_hash | STRING(255) | NOT NULL |
| uloga | STRING(20) | NOT NULL |

### Pravila

- Primarni ključ generiše se automatski.
- E-mail adresa mora biti jedinstvena.
- Lozinka se čuva u heširanom obliku.
- Dozvoljene vrednosti atributa uloga su KORISNIK i ADMINISTRATOR.
- Podrazumevana uloga novoregistrovanog korisnika je KORISNIK.
- Administrator nije posebna tabela, već korisnik sa odgovarajućom ulogom.

## 4. Tabela PRIJAVA

Tabela sadrži podatke o prijavljenim izgubljenim i pronađenim predmetima.

| Atribut | Tip | Ograničenje |
|---|---|---|
| prijava_id | INTEGER | PK |
| korisnik_id | INTEGER | FK, NOT NULL |
| tip_prijave | STRING(20) | NOT NULL |
| vrsta_predmeta | STRING(100) | NOT NULL |
| naziv_predmeta | STRING(150) | NOT NULL |
| opis_predmeta | TEXT | NOT NULL |
| mesto_dogadjaja | STRING(200) | NOT NULL |
| datum_dogadjaja | DATE | NOT NULL |
| datum_prijave | DATETIME | NOT NULL |
| status_prijave | STRING(30) | NOT NULL |

### Strani ključ

- korisnik_id → KORISNIK.korisnik_id

### Pravila

- Korisnik_id označava korisnika koji je podneo prijavu.
- Jedan korisnik može evidentirati više prijava.
- Tip prijave može biti GUBITAK ili PRONALAZAK.
- Datum prijave sistem automatski evidentira.
- Datum događaja ne može biti u budućnosti.
- Početni status prijave je AKTIVNA.
- Samo podnosilac može menjati ili brisati aktivnu prijavu bez zavisnih zapisa. Proveravaju se oba strana ključa prema PRIJAVA u tabeli PODUDARNOST. Čak i odbijena podudarnost trajno sprečava obe radnje.
- Odobrenjem zahteva obe povezane prijave prelaze iz AKTIVNA u U_PROCESU_PREUZIMANJA. Nakon obe potvrde primopredaje prelaze u ZATVORENA.

### Dozvoljeni statusi

- AKTIVNA
- U_PROCESU_PREUZIMANJA
- ZATVORENA

## 5. Tabela PODUDARNOST

Tabela povezuje prijave izgubljenih i pronađenih predmeta za koje je administrator utvrdio potencijalnu podudarnost.

| Atribut | Tip | Ograničenje |
|---|---|---|
| podudarnost_id | INTEGER | PK |
| izgubljena_prijava_id | INTEGER | FK, NOT NULL |
| pronadjena_prijava_id | INTEGER | FK, NOT NULL |
| korisnik_id | INTEGER | FK, NOT NULL |
| status_podudarnosti | STRING(30) | NOT NULL |

### Strani ključevi

- izgubljena_prijava_id → PRIJAVA.prijava_id
- pronadjena_prijava_id → PRIJAVA.prijava_id
- korisnik_id → KORISNIK.korisnik_id

### Pravila

- Izgubljena prijava mora biti tipa GUBITAK.
- Pronađena prijava mora biti tipa PRONALAZAK.
- Prijave moraju pripadati različitim korisnicima.
- Korisnik_id označava administratora koji obrađuje podudarnost.
- Jedna prijava može učestvovati u više podudarnosti.
- Kombinacija izgubljena_prijava_id i pronadjena_prijava_id mora biti jedinstvena.
- Podudarnost ne predstavlja automatsku potvrdu vlasništva.
- Odbijanje zahteva samo po sebi ne menja status podudarnosti. Ako su predmeti različiti, administrator može postaviti ODBIJENA tek po rešavanju aktivnih zahteva za tu podudarnost.

### Dozvoljeni statusi

- POTENCIJALNA
- POTVRDJENA
- ODBIJENA

Početni status je POTENCIJALNA. Podudarnost dobija status POTVRDJENA kada je odgovarajući zahtev za preuzimanje odobren.

## 6. Tabela ZAHTEV

Tabela sadrži podatke o zahtevima za preuzimanje predmeta i odlukama administratora.

| Atribut | Tip | Ograničenje |
|---|---|---|
| zahtev_id | INTEGER | PK |
| podudarnost_id | INTEGER | FK, NOT NULL |
| korisnik_id | INTEGER | FK, NULL |
| datum_zahteva | DATETIME | NOT NULL |
| opis_zahteva | TEXT | NOT NULL |
| status_zahteva | STRING(30) | NOT NULL |
| datum_odluke | DATETIME | NULL |
| opis_odluke | TEXT | NULL |

### Strani ključevi

- podudarnost_id → PODUDARNOST.podudarnost_id
- korisnik_id → KORISNIK.korisnik_id

### Pravila

- Zahtev mora biti povezan sa postojećom podudarnošću.
- Zahtev podnosi korisnik koji je evidentirao povezanu prijavu gubitka.
- Identitet podnosioca utvrđuje se preko podudarnosti i prijave gubitka.
- Korisnik_id označava administratora koji obrađuje zahtev, a ne podnosioca zahteva.
- Korisnik_id može biti prazan dok administrator ne preuzme zahtev na obradu.
- Datum zahteva sistem automatski evidentira.
- Datum i opis odluke popunjavaju se prilikom donošenja odluke.
- Zahtev i najmanje jedan dokaz čuvaju se u istoj transakciji. Dodatni dokazi dozvoljeni su tokom obrade ili spora.
- Novi zahtev zahteva status POTENCIJALNA i dve aktivne prijave. Za isti podudarnost_id novi unos blokira svaki aktivan zahtev (NA_CEKANJU, U_OBRADI, U_SPORU) ili zahtev u statusu ODOBREN.
- Posle odbijanja ponovni unos pod istim uslovima dobija novi zahtev_id, novo obrazloženje i najmanje jedan novi dokaz. Raniji zahtevi, dokazi i odluke ostaju sačuvani.
- Preuzimanjem na obradu zahtev prelazi iz NA_CEKANJU u U_OBRADI. Iz U_OBRADI administrator pojedinačno obrazlaže svaku odluku. Pre odobrenja moraju biti rešeni svi relevantni sporovi i pojedinačno odbijeni svi drugi aktivni konkurentski zahtevi.
- Za svaku prijavu gubitka i za svaku prijavu pronalaska dozvoljen je najviše jedan odobren zahtev. Preko PODUDARNOST proveravaju se zasebno izgubljena_prijava_id i pronadjena_prijava_id u svim podudarnostima. Jedinstvenost para sama ne obezbeđuje ovo pravilo.
- Provere i upis odluke moraju sprečiti dvostruko odobrenje i pri istovremenoj obradi. Pri odobrenju se u istoj transakciji beleže administrator, datum i obrazloženje odluke i ažuriraju statusi zahteva, podudarnosti i obe prijave.
- U toj transakciji nakon odobrenja sve ostale potencijalne podudarnosti koje dele izgubljena_prijava_id ili pronadjena_prijava_id sa potvrđenom podudarnošću dobijaju status ODBIJENA.

### Dozvoljeni statusi

- NA_CEKANJU
- U_OBRADI
- U_SPORU
- ODOBREN
- ODBIJEN

Početni status zahteva je NA_CEKANJU.

## 7. Tabela DOKAZ

Tabela sadrži dokaze kojima korisnik pokušava da potvrdi vlasništvo nad predmetom.

| Atribut | Tip | Ograničenje |
|---|---|---|
| dokaz_id | INTEGER | PK |
| zahtev_id | INTEGER | FK, NOT NULL |
| vrsta_dokaza | STRING(100) | NOT NULL |
| opis_dokaza | TEXT | NOT NULL |

### Strani ključ

- zahtev_id → ZAHTEV.zahtev_id

### Pravila

- Svaki dokaz pripada jednom zahtevu.
- Jedan zahtev može sadržati više dokaza.
- Dokaze dostavlja podnosilac zahteva.
- Dokaze mogu pregledati podnosilac zahteva i ovlašćeni administrator.
- Administrator procenjuje ispravnost i dovoljnost dostavljenih dokaza.
- Dokazi se evidentiraju u tekstualnom obliku.

Primeri dokaza:

- Serijski broj predmeta.
- Opis karakterističnog oštećenja.
- Opis sadržaja novčanika ili torbe.
- Podaci o kupovini predmeta.
- Druge informacije poznate vlasniku.

## 8. Tabela SPOR

Tabela sadrži podatke o sporovima koji nastaju prilikom utvrđivanja vlasništva nad predmetom.

| Atribut | Tip | Ograničenje |
|---|---|---|
| spor_id | INTEGER | PK |
| zahtev_id | INTEGER | FK, NOT NULL |
| korisnik_id | INTEGER | FK, NOT NULL |
| razlog_spora | TEXT | NOT NULL |
| status_spora | STRING(20) | NOT NULL |
| resenje_spora | TEXT | NULL |

### Strani ključevi

- zahtev_id → ZAHTEV.zahtev_id
- korisnik_id → KORISNIK.korisnik_id

### Pravila

- Spor može pokrenuti isključivo administrator.
- Korisnik_id označava administratora koji obrađuje spor.
- Svaki spor mora biti povezan sa konkretnim zahtevom.
- Svaki sporni zahtev ima zaseban spor. Za isti zahtev_id može postojati najviše jedan spor sa statusom OTVOREN. Otvaranje menja status zahteva iz U_OBRADI u U_SPORU. Upis obrazloženog rešenja i statusa RESEN vraća zahtev u U_OBRADI.
- Administrator mora evidentirati razlog pokretanja spora.
- Običan korisnik može pratiti status spora i dostavljati dodatne dokaze.
- Administrator donosi konačnu odluku.
- Resenje_spora popunjava se prilikom rešavanja spora.
- Nerešen spor sprečava odobravanje zahteva na koji utiče.

### Dozvoljeni statusi

- OTVOREN
- RESEN

Početni status spora je OTVOREN.

## 9. Tabela SAGLASNOST

Tabela evidentira pojedinačne saglasnosti korisnika za razmenu kontakt podataka.

| Atribut | Tip | Ograničenje |
|---|---|---|
| zahtev_id | INTEGER | PK, FK |
| korisnik_id | INTEGER | PK, FK |
| saglasnost_za_kontakt | BOOLEAN | NOT NULL |
| datum_saglasnosti | DATETIME | NOT NULL |

### Složeni primarni ključ

- (zahtev_id, korisnik_id)

### Strani ključevi

- zahtev_id → ZAHTEV.zahtev_id
- korisnik_id → KORISNIK.korisnik_id

### Pravila

- Tabela koristi složeni primarni ključ.
- Za isti zahtev i istog korisnika može postojati samo jedan zapis.
- Saglasnost mogu dati isključivo korisnik koji je izgubio predmet i korisnik koji ga je pronašao.
- Saglasnost se evidentira nakon odobravanja zahteva.
- Vrednost TRUE označava prihvaćenu saglasnost.
- Vrednost FALSE označava odbijenu saglasnost.
- Ukoliko zapis ne postoji, korisnik još nije dao saglasnost.
- Kontakt podaci postaju dostupni tek kada oba korisnika daju saglasnost.
- Administrator ne može dati saglasnost umesto korisnika.
- Datum saglasnosti predstavlja datum i vreme poslednje evidentirane odluke korisnika.
- Promena odluke ažurira postojeći zapis. Povlačenje saglasnosti pre završetka skriva kontakte i blokira dalje aktivnosti primopredaje do ponovne obostrane saglasnosti. Dogovor ostaje sačuvan.

## 10. Tabela PRIMOPREDAJA

Tabela čuva dogovor učesnika, njihove pojedinačne potvrde i završetak primopredaje.

| Atribut | Tip | Ograničenje |
|---|---|---|
| primopredaja_id | INTEGER | PK |
| zahtev_id | INTEGER | FK, UNIQUE, NOT NULL |
| korisnik_id | INTEGER | FK, NOT NULL |
| mesto_predaje | STRING(200) | NULL |
| termin_predaje | DATETIME | NULL |
| potvrda_vlasnika | BOOLEAN | NOT NULL, DEFAULT FALSE |
| potvrda_pronalazaca | BOOLEAN | NOT NULL, DEFAULT FALSE |
| status_primopredaje | STRING(30) | NOT NULL |
| datum_zatvaranja | DATETIME | NULL |

### Strani ključevi

- zahtev_id → ZAHTEV.zahtev_id
- korisnik_id → KORISNIK.korisnik_id

### Pravila

- Kada oba učesnika prvi put prihvate razmenu kontakata za odobren zahtev, sistem kreira jedan zapis sa statusom U_DOGOVORU. Ponovna obostrana saglasnost omogućava nastavak istog zapisa.
- Sistem preuzima korisnik_id iz ZAHTEV.korisnik_id odobrenog zahteva. To je administrator koji je obrađivao predmet. On prati status i ne organizuje niti potvrđuje primopredaju.
- Učesnici se utvrđuju preko obe prijave iz povezane podudarnosti. Sami dogovaraju mesto i termin. Oba polja mogu ostati prazna dok jedan učesnik ne evidentira dogovor.
- Obe potvrde su početno FALSE. Svaki učesnik može dati samo svoju potvrdu. Bez obostrane saglasnosti ili uz relevantan nerešen spor primopredaja je blokirana.
- Unos mesta i termina postavlja DOGOVORENA. Oba učesnika mogu menjati dogovor dok su obe potvrde FALSE, uključujući period nakon isteka termina.
- Server dopušta potvrdu izvršene primopredaje samo ako su oba podatka upisana i trenutak potvrde je jednak ili kasniji od termin_predaje. Prva potvrda postavlja CEKA_POTVRDU i zaključava dogovor. Povlačenje saglasnosti čuva status i već datu potvrdu.
- Nema automatskog otkazivanja zahteva ili primopredaje. Bez druge potvrde obe prijave mogu trajno ostati u U_PROCESU_PREUZIMANJA.
- Datum zatvaranja ostaje prazan do druge potvrde. Sistem u jednoj transakciji beleži drugu potvrdu i datum zatvaranja, postavlja status ZAVRSENA i zatvara obe povezane prijave. Zapis ostaje sačuvan.

### Dozvoljeni statusi

- U_DOGOVORU
- DOGOVORENA
- CEKA_POTVRDU
- ZAVRSENA

Oznake za prikaz korisnicima definisane su u [poslovnim pravilima](poslovna-pravila.md#9-statusi-poslovnih-procesa).
