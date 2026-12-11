# Lost & Found – Relacioni model baze podataka

## 1. Opis baze podataka

Baza podataka aplikacije Lost & Found zasniva se na prethodno izrađenom ER modelu i sadrži osam međusobno povezanih tabela.

Za implementaciju baze podataka koristiće se SQLite i SQLAlchemy.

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
- Korisnik_id označava administratora koji obrađuje podudarnost.
- Jedna prijava može učestvovati u više podudarnosti.
- Kombinacija izgubljena_prijava_id i pronadjena_prijava_id mora biti jedinstvena.
- Podudarnost ne predstavlja automatsku potvrdu vlasništva.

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
- Za isti pronađeni predmet ne može postojati više istovremeno odobrenih zahteva.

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

## 10. Tabela PRIMOPREDAJA

Tabela sadrži podatke