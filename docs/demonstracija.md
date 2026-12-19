# Demonstracija aplikacije Lost & Found

Predloženi raspored izlaganja prati plan rada. Vreme je procena za vežbu. Pre odbrane proverite dozvoljeno trajanje.

## Priprema

Pratite [README](../README.md) u zasebnom folderu bez razvojne baze. Pokrenite init-db i Flask. Koristite odvojene profile pregledača za različite naloge ili se odjavite pri promeni uloge. Obični tabovi istog profila dele sesiju. Pre prikazivanja ekrana pripremite administratorski nalog Mira Primer prema README-u. Ne prikazujte konfiguraciju, kod ni lozinke.

Koristite Anu, Ivu i Miru iz tabele u README-u. Za konkurentski zahtev dodajte običnog korisnika Mila Primer, mila.demo@example.org, 0600000004. Za ponavljanje birajte nove adrese i novu oznaku predmeta. Zapišite brojeve koje dodeli aplikacija.

## Detaljna demonstracija za oko 15 minuta

### Zajednički uvod

1. Pokažite ER model. Pratite dve prijave kroz jednu podudarnost do zahteva. Objasnite da obe uloge koriste KORISNIK.
2. Pri registraciji Ane unesite dve različite lozinke. Očekujte grešku i prazna polja lozinki. Ispravite unos i prijavite se. Pokažite razliku između običnog i administratorskog menija.

### Matija prikazuje prijave, CRUD i pretragu

3. Ana prijavljuje gubitak. Unesite „Nakit i satovi“, „Plavi časovnik“, „Plavi kaiš i okruglo kućište“, „Čitaonica“ i današnji datum. Otvorite detalje iz „Moje prijave“. Izmenite naziv u „Plavi ručni sat“. Kreirajte dodatnu probnu prijavu bez veza i potvrdite brisanje samo tog duplikata. Time su pokazani unos, čitanje, izmena i brisanje.
4. Iva prijavljuje pronalazak u istoj kategoriji, na istom mestu i istog dana. Unesite „Ručni sat“ i „Okrugli sat sa plavim kaišem“. Ana pretražuje po broju Ivine prijave, reči „sat“ i kategoriji. Pokažite da rezultat ne otkriva privatni opis ili kontakt. Promenite naziv u „kišobran“ da prikažete prazan rezultat i poništite filtere.
5. Mila prijavljuje gubitak drugog sličnog sata u istoj kategoriji. Mira otvara „Sve prijave“, Aninu prijavu, kandidate, poređenje sa Ivinom prijavom i evidentira par. Ponovite za Milu i isti pronalazak. Pokažite obe potencijalne veze. Ana više ne može da menja niti briše povezanu prijavu.
6. U Aninom profilu otvorite „Podudarnosti“ i detalje odgovarajućeg para. Objasnite da podudarnost predstavlja mogućnost koju treba proveriti dokazima.

### Tara prikazuje odluke, sporove i predaju

7. Ana podnosi zahtev uz opis „Prepoznajem svoj sat po gravuri na poleđini“, vrstu dokaza „Gravura“ i opis „Ispod kopče je urezana mala zvezda“. Mila iz sopstvenog para podnosi drugi zahtev sa dokazom „Fotografija“ i opisom „Na fotografiji se vidi plavi kaiš sata“.
8. Mira otvara oba zahteva i preuzima ih u obradu. Pokuša da odobri Anin zahtev uz obrazloženje „Gravura odgovara opisu vlasnice“. Sistem sprečava odobrenje uz aktivnog konkurenta. Vratite se kroz „Zahtevi“.
9. Mira na Aninom zahtevu pokreće spor uz razlog „Dve osobe traže isti pronađeni sat“. Ana iz „Moji zahtevi“ prilaže dodatni dokaz „Račun“ sa opisom „Na računu je naveden isti serijski broj“. Mira rešava spor uz obrazloženje „Dodatni dokaz potvrđuje podatke o kupovini“. Zahtev je ponovo u obradi.
10. Mira odbija Milin zahtev uz obrazloženje „Boja kaiša ne potvrđuje vlasništvo“ i odobrava Anin uz prethodno obrazloženje. Pokažite potvrđeni par i odbijenu drugu vezu. Milina prijava gubitka ostaje aktivna.
11. Ana i Iva otvaraju „Primopredaje“. Ana prihvata, Iva odbija. Osvežite obe stranice. Kontakti su skriveni. Iva prihvata i Ana osvežava prikaz. Sada obe vide kontakt druge strane.
12. Iva unosi „Hol fakulteta“ i termin za sutra. Potvrda nije dostupna. Pre prve potvrde Ana menja termin na tekući minut prema satu servera. Osvežite Ivin prikaz. U simulaciji predajte probni predmet i potvrdite sa Ivinog naloga.
13. Iva povlači saglasnost. Posle osvežavanja Ana ne vidi kontakt i ne može da potvrdi. Iva ponovo prihvata. Prva potvrda je očuvana i dogovor je zaključan. Ana potvrđuje predaju.
14. Pokažite zatvorene prijave u oba profila i završenu primopredaju u detaljima administratorskog zahteva. Pokušaj naknadne izmene više nije ponuđen. Objasnite kako jedna transakcija sprečava delimično zatvaranje.

### Zajednički zaključak

Pokažite rezultat testova i primer testa sa simuliranom greškom. Objasnite da se testni podaci odvajaju od razvojne baze. Otvorite [izveštaj o proverama](testiranje.md) i navedite ograničenja. Ako se prethodna proba završila, koristite nove prijave i parove umesto vraćanja statusa ručno.

## Skraćena demonstracija za oko 5 minuta

1. **Pre izlaganja** pripremite naloge i dva nepovezana primera za izmenu i brisanje. Za glavni tok pripremite Anin gubitak i Ivin pronalazak bez konkurentskog zahteva.
2. **Matija** prikazuje pretragu, detalje, izmenu i brisanje probnog duplikata. Mira povezuje glavni par. Objasnite zašto se povezani predmet više ne briše.
3. **Tara** šalje Anin zahtev sa gravurom. Mira preuzima zahtev i odobrava ga. Objasnite da bi otvoreni spor sprečio odobrenje.
4. **Tara** pokazuje da jedna saglasnost nije dovoljna. Drugi učesnik prihvata. Unesite hol i tekući minut. Potvrdite pojedinačno sa oba naloga.
5. **Zajedno** pokažite zatvorene prijave, administratorski status i rezultat testova. Za pitanja o sporovima i konkurentima koristite korake 7–10 detaljne verzije.
