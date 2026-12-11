# Lost & Found – Poslovna pravila

## 1. KORISNIK

- Svaki korisnik mora imati jedinstveni identifikator.
- Korisnik se mora registrovati i prijaviti kako bi koristio funkcionalnosti aplikacije.
- Dva korisnika ne mogu imati istu e-mail adresu.
- Lozinke se čuvaju u heširanom obliku.
- Postoje dve korisničke uloge: običan korisnik i administrator.
- Prilikom registracije korisniku se automatski dodeljuje uloga običnog korisnika.
- Običan korisnik ne može samostalno promeniti svoju ulogu u administratorsku.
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
- Korisnik može pregledati i pretraživati aktivne prijave.
- Korisnik može menjati isključivo sopstvene prijave, ukoliko nisu uključene u aktivan proces preuzimanja.
- Brisanje prijave dozvoljeno je samo ako ona nije povezana sa podudarnošću ili drugim poslovnim zapisima.
- Prijava se ne može brisati ako bi time bio narušen integritet baze podataka.
- Nakon uspešne primopredaje odgovarajuće prijave dobijaju status ZATVORENA.
- Zatvorene prijave ostaju evidentirane u bazi podataka.

## 3. PODUDARNOST

- Podudarnost povezuje jednu prijavu izgubljenog predmeta i jednu prijavu pronađenog predmeta.
- Nije dozvoljeno povezivanje dve prijave gubitka ili dve prijave pronalaska.
- Podudarnost mogu evidentirati isključivo administratori.
- Administrator utvrđuje podudarnost na osnovu vrste, naziva, opisa, mesta i datuma događaja.
- Ista kombinacija prijave gubitka i prijave pronalaska ne može biti evidentirana više puta.
- Jedna prijava može imati više potencijalnih podudarnosti.
- Korisnici mogu pregledati podudarnosti koje se odnose na njihove prijave.
- Podudarnost ne predstavlja automatsku potvrdu vlasništva.
- Utvrđena podudarnost predstavlja osnov za podnošenje zahteva za preuzimanje.

## 4. ZAHTEV

- Zahtev za preuzimanje mora biti povezan sa prethodno evidentiranom podudarnošću.
- Zahtev može podneti isključivo korisnik koji je evidentirao povezanu prijavu izgubljenog predmeta.
- Identitet podnosioca zahteva utvrđuje se preko povezane podudarnosti i prijave gubitka.
- Za istu podudarnost ne može postojati više istovremenih aktivnih zahteva.
- Novi zahtev dobija status NA ČEKANJU.
- Korisnik mora obrazložiti zahtev i dostaviti najmanje jedan dokaz o vlasništvu pre donošenja odluke.
- Zahtev obrađuje administrator.
- Administrator može odobriti ili odbiti zahtev.
- Prilikom donošenja odluke evidentiraju se datum i obrazloženje odluke.
- Zahtev se ne može odobriti dok postoji nerešen spor koji utiče na utvrđivanje vlasništva.
- Za isti pronađeni predmet ne može postojati više istovremeno odobrenih zahteva.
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
- Novi spor dobija status OTVOREN.
- Korisnik može pregledati status spora koji se odnosi na njegov zahtev.
- Korisnik može dostaviti dodatne dokaze tokom trajanja spora.
- Administrator pregleda raspoložive dokaze i donosi odluku.
- Ukoliko više zahteva postoji za isti pronađeni predmet, administrator ih razmatra zajedno preko povezanih podudarnosti.
- Prilikom rešavanja spora administrator mora evidentirati obrazloženje rešenja.
- Nakon donošenja odluke spor dobija status REŠEN.
- Administrator može odbiti sve konkurentske zahteve ukoliko nijedan korisnik nije dovoljno dokazao vlasništvo.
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
- Povlačenjem saglasnosti aplikacija prestaje da prikazuje kontakt podatke drugoj strani.

## 8. PRIMOPREDAJA

- Primopredaja mora biti povezana sa odobrenim zahtevom za preuzimanje.
- Primopredaja se može organizovati nakon obostrane saglasnosti za razmenu kontakt podataka.
- Korisnik koji je izgubio predmet i korisnik koji ga je pronašao samostalno dogovaraju mesto i termin predaje.
- Administrator ne organizuje primopredaju i ne određuje mesto niti termin predaje.
- Jedan od učesnika evidentira dogovoreno mesto i termin predaje u aplikaciji.
- Oba učesnika imaju uvid u dogovorene podatke.
- Podaci o mestu i terminu predaje mogu se menjati pre izvršene primopredaje.
- Za jedan zahtev može postojati najviše jedna evidencija primopredaje.
- Vlasnik i pronalazač pojedinačno potvrđuju izvršenu primopredaju.
- Nijedan korisnik ne može potvrditi primopredaju umesto drugog korisnika.
- Administrator ne može potvrditi primopredaju umesto učesnika.
- Primopredaja se smatra uspešno izvršenom tek nakon potvrde obe strane.
- Ukoliko jedna strana nije potvrdila primopredaju, proces ostaje nezavršen.
- Nakon obe potvrde sistem automatski evidentira datum zatvaranja i zatvara povezane prijave.
- Završena primopredaja ostaje evidentirana u bazi podataka.
- Administrator ima mogućnost pregleda statusa primopredaje.

## 9. Statusi poslovnih procesa

### Prijava

- AKTIVNA
- U PROCESU PREUZIMANJA
- ZATVORENA

### Zahtev

- NA ČEKANJU
- U OBRADI
- U SPORU
- ODOBREN
- ODBIJEN

### Spor

- OTVOREN
- REŠEN

### Saglasnost

- NIJE DATA
- PRIHVAĆENA
- ODBIJENA

### Primopredaja

- U DOGOVORU
- DOGOVORENA
- ČEKA POTVRDU
- ZAVRŠENA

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