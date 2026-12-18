# Lost & Found – Poslovna pravila

## 1. KORISNIK

- Svaki korisnik mora imati jedinstveni identifikator.
- Korisnik se mora registrovati i prijaviti kako bi koristio funkcionalnosti aplikacije.
- Dva korisnika ne mogu imati istu e-mail adresu.
- Lozinke se čuvaju u heširanom obliku.
- Postoje dve korisničke uloge: običan korisnik i administrator.
- Podrazumevana uloga je običan korisnik. Dozvoljeno je registrovati više administratora uz uspešnu serversku proveru posebnog administratorskog koda. Ako kod nije ispravno podešen, dostupna je samo obična registracija. Postojeći nalozi se ne menjaju.
- Običan korisnik ne može samostalno promeniti svoju ulogu u administratorsku.
- Prvi administratorski nalog može se opciono kreirati i kontrolisanom lokalnom Flask komandom. Lozinka se ne čuva u izvornom kodu.
- Isti korisnik može prijavljivati izgubljene i pronađene predmete.
- Korisnik može pregledati i menjati sopstvene profilne podatke.
- Administrator ima posebna ovlašćenja za obradu prijava, podudarnosti, zahteva i sporova.
- Kontakt podaci korisnika nisu javno dostupni.

## 2. PRIJAVA

- Svaka prijava pripada jednom korisniku.
- Jedan korisnik može evidentirati više prijava.
- Prijava može biti tipa GUBITAK ili PRONALAZAK.
- Korisnik mora popuniti sva obavezna polja prilikom evidentiranja prijave.
- Datum gubitka ili pronalaska ne može biti u budućnosti.
- Datum evidentiranja prijave sistem automatski beleži.
- Nova prijava dobija status AKTIVNA.
- Odobrenjem zahteva obe povezane prijave prelaze iz statusa AKTIVNA u U_PROCESU_PREUZIMANJA.
- Korisnik može pregledati i pretraživati aktivne prijave.
- Korisnik može menjati ili brisati samo sopstvenu aktivnu prijavu bez ijedne podudarnosti ili drugog zavisnog zapisa. Od prve podudarnosti obe radnje su zabranjene, čak i ako su kasnije odbijeni svi zahtevi ili sama podudarnost.
- Dozvoljeno brisanje fizički uklanja red iz PRIJAVA, na primer kada korisnik greškom dva puta unese isti predmet. Server proverava vlasništvo, status i zavisnosti pre brisanja. Zatvaranje prijava posle primopredaje čuva oba reda.
- Nakon uspešne primopredaje odgovarajuće prijave dobijaju status ZATVORENA.
- Zatvorene prijave ostaju evidentirane u bazi podataka.

## 3. PODUDARNOST

- Podudarnost povezuje jednu prijavu izgubljenog predmeta i jednu prijavu pronađenog predmeta.
- Nije dozvoljeno povezivanje dve prijave gubitka ili dve prijave pronalaska.
- Nije dozvoljeno povezivanje dve prijave istog korisnika.
- Nova podudarnost je potencijalna. Odobrenjem povezanog zahteva postaje potvrđena.
- Podudarnost mogu evidentirati isključivo administratori.
- Administrator utvrđuje podudarnost na osnovu vrste, naziva, opisa, mesta i datuma događaja.
- Ista kombinacija prijave gubitka i prijave pronalaska ne može biti evidentirana više puta.
- Jedna prijava može imati više potencijalnih podudarnosti.
- Korisnici mogu pregledati podudarnosti koje se odnose na njihove prijave.
- Podudarnost ne predstavlja automatsku potvrdu vlasništva.
- Administrator može odbiti potencijalnu podudarnost ako utvrdi da prijave opisuju različite predmete. Pre toga mora pojedinačno rešiti aktivne zahteve za tu podudarnost.
- Odbijanje zahteva zbog nedovoljnih dokaza samo po sebi ne odbija podudarnost. Odbijena podudarnost ne dopušta nove zahteve.
- Nakon odobrenja zahteva sistem odbija sve ostale potencijalne podudarnosti koje sadrže bilo koju od dve zauzete prijave.

## 4. ZAHTEV

- Zahtev se podnosi za potencijalnu podudarnost dve aktivne prijave.
- Zahtev može podneti isključivo korisnik koji je evidentirao povezanu prijavu izgubljenog predmeta.
- Identitet podnosioca zahteva utvrđuje se preko povezane podudarnosti i prijave gubitka.
- Novi zahtev počinje u statusu NA_CEKANJU. Kada ga administrator preuzme, prelazi u U_OBRADI. Aktivni statusi su NA_CEKANJU, U_OBRADI i U_SPORU.
- Aktivan ili odobren zahtev sprečava podnošenje drugog zahteva za istu podudarnost.
- Posle odbijanja korisnik može podneti novi zahtev pod istim uslovima, uz novo obrazloženje i najmanje jedan novi dokaz. Prethodni zahtev, dokazi i odluka ostaju sačuvani.
- Pri podnošenju korisnik mora obrazložiti zahtev i dostaviti najmanje jedan dokaz o vlasništvu.
- Zahtev obrađuje administrator.
- Administrator iz statusa U_OBRADI donosi odluku ODOBREN ili ODBIJEN.
- Prilikom donošenja odluke evidentiraju se datum i obrazloženje odluke.
- Pre odobravanja jednog zahteva administrator rešava sve relevantne sporove i pojedinačno odbija ostale aktivne konkurentske zahteve uz obrazloženje za svaki. Ako niko ne dokaže vlasništvo, može odbiti sve zahteve.
- Administrator zajedno pregleda konkurentske zahteve koji dele prijavu pronalaska ili prijavu gubitka i pojedinačno obrazlaže svaku odluku.
- Za istu prijavu pronalaska može postojati najviše jedan odobren zahtev. Isto ograničenje važi zasebno za prijavu gubitka, čak i kada su podudarnosti različite.
- Odbijen zahtev ne omogućava razmenu kontakata niti primopredaju.
- Odobren zahtev omogućava prelazak na proces davanja saglasnosti.
- Korisnik može pratiti status sopstvenih zahteva.

## 5. DOKAZ

- Svaki dokaz mora biti povezan sa konkretnim zahtevom za preuzimanje.
- Jedan zahtev može sadržati više dokaza.
- Dokaze dostavlja korisnik koji je podneo zahtev.
- Dokaz mora sadržati vrstu i opis dokaza.
- Dokaz može predstavljati opis karakterističnih osobina predmeta, serijski broj, opis sadržaja predmeta ili podatke o kupovini.
- Korisnik može dostaviti dodatne dokaze dok je zahtev u obradi ili dok traje spor.
- Dokazi nisu javno dostupni drugim korisnicima.
- Dokaze mogu pregledati njihov podnosilac i ovlašćeni administrator.
- Administrator procenjuje da li dostavljeni dokazi dovoljno potvrđuju vlasništvo.
- Samo postojanje dokaza ne znači da je vlasništvo potvrđeno.

## 6. SPOR

- Spor može pokrenuti isključivo administrator.
- Običan korisnik ne može samostalno pokrenuti niti rešiti spor.
- Svaki spor mora biti povezan sa konkretnim zahtevom.
- Administrator može pokrenuti spor ukoliko postoje konkurentski zahtevi, protivrečni dokazi ili nejasnoće u vezi sa vlasništvom.
- Prilikom pokretanja spora administrator mora evidentirati razlog pokretanja.
- Za svaki sporni zahtev administrator otvara zaseban spor. Jedan zahtev može imati najviše jedan otvoren spor u datom trenutku. Spor dobija status OTVOREN, a zahtev prelazi iz U_OBRADI u U_SPORU.
- Korisnik može pregledati status spora koji se odnosi na njegov zahtev.
- Korisnik može dostaviti dodatne dokaze tokom trajanja spora.
- Administrator pregleda raspoložive dokaze i donosi odluku.
- Administrator obrazlaže rešenje spora. Spor prelazi u RESEN, a zahtev se vraća u U_OBRADI radi zasebne odluke o zahtevu.
- Primopredaja nije dozvoljena dok postoji nerešen spor koji utiče na odgovarajući zahtev.

## 7. SAGLASNOST

- Davanje saglasnosti omogućeno je tek nakon odobravanja zahteva za preuzimanje.
- Saglasnost daju korisnik koji je izgubio predmet i korisnik koji ga je pronašao.
- Svaki učesnik pojedinačno odlučuje da li pristaje na razmenu kontakt podataka.
- Za isti zahtev i istog korisnika može postojati samo jedan zapis saglasnosti.
- Administrator ne može dati saglasnost umesto korisnika.
- Izostanak saglasnosti ne smatra se prihvatanjem.
- Kontakt podaci postaju dostupni učesnicima tek nakon obostrane saglasnosti.
- Ukoliko jedan korisnik odbije saglasnost, kontakt podaci ostaju zaštićeni.
- Proces dogovaranja primopredaje preko aplikacije ne može se nastaviti bez obostrane saglasnosti.
- Korisnik može promeniti odluku o saglasnosti pre završetka primopredaje.
- Kada bilo koji učesnik povuče saglasnost, aplikacija prestaje da prikazuje kontakte obema stranama. Podatke koje je korisnik već video nije moguće naknadno povući.
- Dogovor, status i eventualna prva potvrda ostaju sačuvani. Sve dalje aktivnosti primopredaje blokirane su do ponovne obostrane saglasnosti. Tada se nastavlja isti zapis iz sačuvanog stanja.

## 8. PRIMOPREDAJA

- Primopredaja mora biti povezana sa odobrenim zahtevom za preuzimanje.
- Nakon prve obostrane saglasnosti za razmenu kontakata sistem kreira zapis primopredaje u statusu „U dogovoru“. Mesto i termin mogu biti prazni do evidentiranja dogovora. Obe potvrde inicijalno imaju vrednost FALSE.
- Sistem preuzima PRIMOPREDAJA.korisnik_id iz odobrenog zahteva. Ovaj atribut označava administratora koji je obrađivao predmet.
- Korisnik koji je izgubio predmet i korisnik koji ga je pronašao samostalno dogovaraju mesto i termin predaje.
- Administrator ne organizuje primopredaju i ne određuje mesto niti termin predaje.
- Bilo koji učesnik može evidentirati dogovoreno mesto i termin. Unos oba podatka menja status iz U_DOGOVORU u DOGOVORENA.
- Oba učesnika imaju uvid u dogovorene podatke.
- Oba učesnika mogu menjati dogovor do prve potvrde, čak i ako je termin prošao. Posle prve potvrde mesto i termin su zaključani.
- Za jedan zahtev može postojati najviše jedna evidencija primopredaje.
- Vlasnik i pronalazač pojedinačno potvrđuju izvršenu primopredaju samo uz evidentirano mesto i termin. Server odbija svaku potvrdu pre dogovorenog termina. Sam protok vremena ne menja status.
- Prva potvrda bilo kog učesnika menja status iz DOGOVORENA u CEKA_POTVRDU. Tek potvrda drugog učesnika menja status u ZAVRSENA.
- Nijedan korisnik ne može potvrditi primopredaju umesto drugog korisnika.
- Administrator ne može potvrditi primopredaju umesto učesnika.
- Primopredaja se smatra uspešno izvršenom tek nakon potvrde obe strane.
- Ukoliko jedna strana nije potvrdila primopredaju, proces ostaje nezavršen.
- Nakon obe potvrde sistem automatski evidentira datum zatvaranja, završava primopredaju i menja status obe povezane prijave iz U_PROCESU_PREUZIMANJA u ZATVORENA.
- Završena primopredaja ostaje evidentirana u bazi podataka.
- Administrator ima mogućnost pregleda statusa primopredaje.

### Ograničenje nezavršenih procesa

Sistem ne otkazuje automatski zahtev ili primopredaju. Ako saglasnost izostane, dogovor se ne postigne ili nedostaje potvrda, proces čeka ispunjenje uslova. Posle odobrenja obe prijave mogu neograničeno ostati u statusu U_PROCESU_PREUZIMANJA. Ne vraćaju se automatski u aktivnu pretragu i za njih se ne može odobriti drugi zahtev.

## 9. Statusi poslovnih procesa

U bazi se koriste tehničke oznake. Korisnički interfejs prikazuje srpske nazive iz iste vrste tabele, odgovarajućim redom.

| Entitet | Vrednosti u bazi | Prikaz korisniku |
|---|---|---|
| PRIJAVA | AKTIVNA, U_PROCESU_PREUZIMANJA, ZATVORENA | Aktivna, U procesu preuzimanja, Zatvorena |
| PODUDARNOST | POTENCIJALNA, POTVRDJENA, ODBIJENA | Potencijalna, Potvrđena, Odbijena |
| ZAHTEV | NA_CEKANJU, U_OBRADI, U_SPORU, ODOBREN, ODBIJEN | Na čekanju, U obradi, U sporu, Odobren, Odbijen |
| SPOR | OTVOREN, RESEN | Otvoren, Rešen |
| SAGLASNOST | Nema zapisa, TRUE, FALSE | Nije data, Prihvaćena, Odbijena |
| PRIMOPREDAJA | U_DOGOVORU, DOGOVORENA, CEKA_POTVRDU, ZAVRSENA | U dogovoru, Dogovorena, Čeka potvrdu, Završena |

Prikaz saglasnosti izvodi se iz postojanja zapisa i vrednosti atributa saglasnost_za_kontakt.

Promene statusa moraju pratiti dozvoljeni redosled poslovnih aktivnosti.

## 10. Opšta pravila sistema

- Sve poslovne aktivnosti moraju biti povezane sa odgovarajućim zapisima u bazi podataka.
- Sistem mora proveravati ispravnost podataka na serverskoj strani.
- Sistem mora proveravati ovlašćenja korisnika prilikom svake zaštićene operacije.
- Skrivanje dugmeta u korisničkom interfejsu nije dovoljna zaštita od neovlašćenog pristupa.
- Korisnik ne sme imati pristup privatnim podacima drugih korisnika bez odgovarajućeg ovlašćenja.
- Sistem mora sprečiti neovlašćene izmene podataka i statusa.
- Sistem mora sprečiti nastanak zapisa koji narušavaju veze između entiteta.
- Korisniku se prikazuje odgovarajuća poruka nakon uspešno ili neuspešno izvršene aktivnosti.
- Podaci se trajno čuvaju u relacionoj bazi podataka.
- Sve funkcionalnosti moraju biti testirane kroz ispravne i neispravne scenarije.
- Stvarni lični podaci, lozinke i poverljivi podaci ne smeju se objavljivati na GitHub repozitorijumu.
