# Faza 9 – evidencija provera

Polazna verzija je lokalni commit `b5e0d70` na grani `tara-redizajn`. Pre izmena prošlo je 188 od 188 testova za 37,352 s. Posle ispravki u proveri sa snimanjem HTML odgovora prošlo je 190 od 190 testova za 33,557 s. Izvršavanje u CMD-u iz aktiviranog okruženja koristi `python -m unittest discover -s tests -v`. Za podatke koristite testnu bazu. Za ručnu probu pratite [ponovljivu demonstraciju u README-u](../README.md#ponovljiva-demonstracija) u zasebnom folderu.

Studentska varijanta na grani `tara-studentski` zadržava 190 testova. Poslednji puni prolaz: `python -m unittest discover -s tests` — 189 uspešno, jedan preskočen. `test_simbolicka_veza` je preskočen jer Windows okruženje ne dozvoljava kreiranje symlink-a bez dodatne privilegije; test hard link izolacije i provera putanje prolaze. Testovi poređenja sada proveravaju ponovnu proveru statusa, vlasnika, tipa i duplikata pri POST-u. Izmena opisa nakon GET-a više nije razlog za odbijanje, jer je uklonjen HMAC potpis poređenja. Direktni SQL test potvrđuje da dužine i format datuma proveravaju aplikacione forme, dok poslovni CHECK ostaje aktivan.

## Očekivani i stvarni rezultati

| Provera | Očekivanje | Stvarni ishod |
|---|---|---|
| Registracija, neuspešna prijava, sesija | Generička poruka bez prijave korisnika, ispravna lozinka vodi na odgovarajuću tablu | Prošli testovi autentifikacije za obe uloge |
| CSRF | Svaka POST ruta bez tokena vraća 400 | 16 od 16 odbijeno u test_integracija |
| Prijave | Dozvoljene izmene i brisanje samo za sopstvenu aktivnu prijavu bez veza | Testovi dozvoljenih i zabranjenih radnji prošli |
| Pretraga | Filteri rade bez prikaza tuđih privatnih podataka | Prošli testovi filtera, normalizacije, straničenja i privatnosti |
| Podudarnost | Par različitih tipova i korisnika, bez duplikata | Prošle pozitivne i negativne provere para |
| Spor i konkurent | Odobrenje čeka rešavanje i zasebnu odluku o konkurentu | Testovi obrade i primopredaje prošli |
| Saglasnost | Odbijanje ili povlačenje skriva kontakte i čuva prethodnu potvrdu | Prošli testovi kontakata i nastavka procesa |
| Granice dogovora | Mesto do 200 znakova, nema potvrde pre termina | 200 prihvaćeno, 201 odbijeno, prevremena potvrda blokirana |
| Greška posle flush | Druga potvrda i obe promene statusa se poništavaju | Obe prijave ostale u procesu, bez druge potvrde |
| Paralelne odluke | Jedna predaja, dve saglasnosti i dve potvrde | Test sa dva klijenta i dve niti prošao |
| Integracija | Od tri registracije preko prijava, para, dokaza i odobrenja do predaje | Dve zatvorene prijave, jedna završena primopredaja sa datumom |
| SQLite | Strani ključevi uključeni i CHECK aktivan u oba režima | Na po dve istovremene konekcije u privremenom folderu foreign_keys = 1, ignore_check_constraints = 0 |

## Obuhvat i nalazi

Mapa Flask aplikacije sadrži 33 poslovne rute. Po modulima to su početna 1, autentifikacija 3, paneli 2, prijave 8, podudarnosti 8, zahtevi 9 i primopredaje 2. Svaka ima referencu u šablonima. Integracioni test proverava ključne veze i ciljeve obrazaca, dok zasebni testovi proveravaju uloge i direktne zahteve. Komanda za prvog administratora je rezervna lokalna opcija. Registracija uz kod dostupna je kroz interfejs.

Sva 32 šablona uspešno se kompajliraju. U Edge-u su proverena 28 različita renderovana odgovora na širinama 360, 390, 768, 1366 i 1920 px. Preostala četiri šablona su osnova i delovi stranica. Posle ispravke merenje scrollWidth u odnosu na clientWidth nije otkrilo prekoračenje veće od 1 px ni u jednoj od 140 provera. Vizuelno su pregledani snimci početne i administratorske table na 1366 px, korisničke table i detalja primopredaje na 390 px. Ovo je pregled lokalnih prikaza dobijenih iz testova. Sve kombinacije podataka i klikova nisu ručno ponovljene u pregledaču.

| Ozbiljnost | Nalaz i postupak |
|---|---|
| Kritična | Nema potvrđenih nalaza u izvršenim proverama |
| Visoka | Nema potvrđenih nalaza u izvršenim proverama |
| Srednja | Nedostajala je objedinjena provera toka od registracije do zatvaranja i sistematska provera svih POST ruta bez tokena. Dodata dva testa |
| Niska | Početna stranica je prelazila raspoloživu širinu za 8 px sa klizačem. Ispravljeno merenje širine |
| Niska | Zastareli opisi Faze 8, različito obraćanje na 404 i 500 i neujednačen naziv adrese e-pošte. Usklađen tekst |
| Niska | Lokalni nepraćeni .bat sadrži spisak Git grana. Izostaviti ga iz predaje. Za ilustracija.svg nije nađena referenca u HTML-u ili CSS-u. Ostavljen je u projektu |

Jedina izmena postojećeg testa odnosi se na poruku neuspešne prijave. Zbog slova š u „e-pošte“ sada se upoređuje tekst odgovora. Zadržane su provere svih pogrešnih unosa i odsustva identiteta u sesiji.

## Granice zaključka

Provera ne predstavlja potvrdu profesora. Nisu priloženi originalni kriterijumi ocenjivanja, dozvoljena lista tehnologija, nastavni primeri, propisano trajanje demonstracije ni obrazac izjave o AI. Iz repozitorijuma se ne može potvrditi zahtev za konkretnim sistemom baze, formalno odobrenje migracije ili pojedinačno autorstvo svakog dela koda. Evidencija u projektu pokriva razvojne aktivnosti. Konačnu izjavu i doprinose proveravaju oba člana.
