from unittest.mock import patch

from sqlalchemy.exc import SQLAlchemyError

from baza import TESTNA, proveri_vezu
from models import Dokaz, Podudarnost, Prijava, Zahtev, db
from test_pretraga import ProbniPodaci


class TestZahtevi(ProbniPodaci):
    def setUp(self):
        super().setUp()
        self.podudarnost_id = self.napravi_podudarnost(self.a, self.b)
        self.ruta = f"/zahtevi/novi/{self.podudarnost_id}"
        self.podaci = {
            "opis_zahteva": "Na privjesku je urezan moj nadimak.",
            "vrsta_dokaza": "Karakteristična osobina",
            "opis_dokaza": "Urez je sa unutrašnje strane plave trake.",
        }

    def ocisti(self):
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            parovi = db.select(Podudarnost.podudarnost_id).where(
                Podudarnost.korisnik_id.in_((self.admin, self.drugi)))
            zahtevi = db.select(Zahtev.zahtev_id).where(Zahtev.podudarnost_id.in_(parovi))
            db.session.execute(db.delete(Dokaz).where(Dokaz.zahtev_id.in_(zahtevi)))
            db.session.commit()
        super().ocisti()

    def napravi_podudarnost(self, gubitak, pronalazak):
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            veza = Podudarnost(izgubljena_prijava_id=gubitak,
                               pronadjena_prijava_id=pronalazak,
                               korisnik_id=self.admin)
            db.session.add(veza)
            db.session.commit()
            return veza.podudarnost_id

    def posalji(self, klijent=None, ruta=None, **podaci):
        return (klijent or self.korisnik).post(
            ruta or self.ruta,
            data={**self.podaci, **podaci, "csrf_token": self.token},
        )

    def procitaj_zahteve(self, podudarnost_id=None):
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            upit = db.select(Zahtev)
            if podudarnost_id is not None:
                upit = upit.where(Zahtev.podudarnost_id == podudarnost_id)
            return db.session.scalars(upit.order_by(Zahtev.zahtev_id)).all()

    def test_uspesno_podnosenje_i_pocetni_status(self):
        odgovor = self.korisnik.get(f"/podudarnosti/{self.podudarnost_id}")
        self.assertIn("Podnesi zahtev za preuzimanje", odgovor.text)
        odgovor = self.korisnik.post(self.ruta, data={
            **self.podaci, "csrf_token": self.token,
            "korisnik_id": self.admin, "status_zahteva": "ODOBREN",
        })
        self.assertEqual((odgovor.status_code, odgovor.location), (303, "/zahtevi/moji"))
        zahtev, = self.procitaj_zahteve(self.podudarnost_id)
        self.assertEqual((zahtev.korisnik_id, zahtev.status_zahteva), (None, "NA_CEKANJU"))
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            dokazi = db.session.scalars(db.select(Dokaz).where(
                Dokaz.zahtev_id == zahtev.zahtev_id)).all()
            self.assertEqual(len(dokazi), 1)
            self.assertEqual(dokazi[0].vrsta_dokaza, self.podaci["vrsta_dokaza"])
            self.assertIn(self.podaci["opis_dokaza"], self.korisnik.get("/zahtevi/moji").text)

    def test_obavezno_obrazlozenje_i_sva_polja_dokaza(self):
        for polje in ("opis_zahteva", "vrsta_dokaza", "opis_dokaza"):
            with self.subTest(polje=polje):
                odgovor = self.posalji(**{polje: "   "})
                self.assertEqual(odgovor.status_code, 422)
                self.assertIn("csrf_token", odgovor.text)
                self.assertEqual(self.procitaj_zahteve(self.podudarnost_id), [])

    def test_nulti_znak_u_polju_se_odbija_pre_upisa(self):
        for polje in ("opis_zahteva", "vrsta_dokaza", "opis_dokaza"):
            with self.subTest(polje=polje):
                odgovor = self.posalji(**{polje: self.podaci[polje] + "\x00"})
                self.assertEqual(odgovor.status_code, 422)
                self.assertIn("nulti znak", odgovor.text)
                self.assertEqual(self.procitaj_zahteve(self.podudarnost_id), [])

    def test_privatan_sadrzaj_pronalaska_se_ne_prikazuje_u_zahtevu(self):
        tajni_naziv = "Iva Probno skriveni predmet 7f31"
        tajni_opis = "TAJNI_OPIS_PRONALASKA_7f31"
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            pronalazak = db.session.get(Prijava, self.b)
            pronalazak.naziv_predmeta = tajni_naziv
            pronalazak.opis_predmeta = tajni_opis
            db.session.commit()

        obrazac = self.korisnik.get(self.ruta)
        self.assertEqual(obrazac.status_code, 200)
        self.assertNotIn(tajni_naziv, obrazac.text)
        self.assertNotIn(tajni_opis, obrazac.text)
        self.assertIn("Naziv je skriven radi privatnosti.", obrazac.text)

        self.assertEqual(self.posalji().status_code, 303)
        spisak = self.korisnik.get("/zahtevi/moji")
        self.assertEqual(spisak.status_code, 200)
        self.assertNotIn(tajni_naziv, spisak.text)
        self.assertNotIn(tajni_opis, spisak.text)
        self.assertIn("Naziv je skriven radi privatnosti.", spisak.text)

    def test_neovlasceni_korisnik_ne_moze_da_podnese(self):
        drugi_klijent, drugi_token = self.pristup(self.mila)
        self.assertEqual(drugi_klijent.get(self.ruta).status_code, 404)
        odgovor = drugi_klijent.post(self.ruta, data={
            **self.podaci, "csrf_token": drugi_token,
        })
        self.assertEqual(odgovor.status_code, 404)
        self.assertEqual(self.procitaj_zahteve(self.podudarnost_id), [])

    def test_ne_moze_da_pristupi_tudjim_dokazima(self):
        moj_zahtev = self.posalji()
        self.assertEqual(moj_zahtev.status_code, 303)
        gubitak_mile = self.nova(self.mila, "GUBITAK")
        druga_veza = self.napravi_podudarnost(gubitak_mile, self.b)
        drugi_klijent, drugi_token = self.pristup(self.mila)
        odgovor = drugi_klijent.post(
            f"/zahtevi/novi/{druga_veza}",
            data={**self.podaci, "csrf_token": drugi_token,
                  "opis_dokaza": "Opis dokaza koji pripada drugom korisniku."},
        )
        self.assertEqual(odgovor.status_code, 303)
        moj_spisak = self.korisnik.get("/zahtevi/moji").text
        tudji_spisak = drugi_klijent.get("/zahtevi/moji").text
        self.assertIn(self.podaci["opis_dokaza"], moj_spisak)
        self.assertNotIn(self.podaci["opis_dokaza"], tudji_spisak)
        self.assertIn("Opis dokaza koji pripada drugom korisniku.", tudji_spisak)

    def test_dupli_aktivan_zahtev_je_blokiran(self):
        self.assertEqual(self.posalji().status_code, 303)
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            zahtev = db.session.scalar(db.select(Zahtev).where(
                Zahtev.podudarnost_id == self.podudarnost_id))
            broj = zahtev.zahtev_id
        for status in ("NA_CEKANJU", "U_OBRADI", "U_SPORU", "ODOBREN"):
            with self.subTest(status=status):
                with self.app.app_context():
                    proveri_vezu(db.session.connection(), TESTNA)
                    db.session.get(Zahtev, broj).status_zahteva = status
                    db.session.commit()
                self.assertEqual(self.posalji().status_code, 409)
        self.assertEqual(len(self.procitaj_zahteve(self.podudarnost_id)), 1)

    def test_detalji_podudarnosti_prikazuju_radnju_po_statusu(self):
        self.assertEqual(self.posalji().status_code, 303)
        zahtev = self.procitaj_zahteve(self.podudarnost_id)[0]
        for status in ("NA_CEKANJU", "U_OBRADI", "U_SPORU"):
            with self.subTest(status=status):
                with self.app.app_context():
                    proveri_vezu(db.session.connection(), TESTNA)
                    db.session.get(Zahtev, zahtev.zahtev_id).status_zahteva = status
                    db.session.commit()
                detalji = self.korisnik.get(f"/podudarnosti/{self.podudarnost_id}")
                self.assertIn("Za ovu podudarnost već imate aktivan zahtev.", detalji.text)
                self.assertIn('href="/zahtevi/moji"', detalji.text)
                self.assertNotIn(f'href="{self.ruta}"', detalji.text)

        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            db.session.get(Zahtev, zahtev.zahtev_id).status_zahteva = "ODOBREN"
            db.session.commit()
        detalji = self.korisnik.get(f"/podudarnosti/{self.podudarnost_id}")
        self.assertIn("Vaš zahtev je odobren. Predmet je u procesu preuzimanja.", detalji.text)
        self.assertNotIn(f'href="{self.ruta}"', detalji.text)
        odbijen = self.korisnik.get(self.ruta)
        self.assertEqual(odbijen.status_code, 409)
        self.assertNotIn("Sve prijave", odbijen.text)

    def test_odbijen_zahtev_omogucava_novi_pokusaj_sa_obavestenjem(self):
        self.assertEqual(self.posalji().status_code, 303)
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            zahtev = db.session.scalar(db.select(Zahtev).where(
                Zahtev.podudarnost_id == self.podudarnost_id))
            zahtev.status_zahteva = "ODBIJEN"
            db.session.commit()
        detalji = self.korisnik.get(f"/podudarnosti/{self.podudarnost_id}")
        self.assertIn("Prethodni zahtev je odbijen. Novi zahtev možete podneti uz novo obrazloženje i najmanje jedan novi dokaz.", detalji.text)
        self.assertIn(f'href="{self.ruta}"', detalji.text)
        odgovor = self.posalji(
            opis_zahteva="Dodatno obrazloženje sa novim podatkom.",
            vrsta_dokaza="Oznaka na poleđini",
            opis_dokaza="Na poleđini se nalazi ugraviran dodatni broj.",
        )
        self.assertEqual(odgovor.status_code, 303)

    def test_korisnik_moze_da_podnese_zahteve_za_razlicite_podudarnosti(self):
        self.assertEqual(self.posalji().status_code, 303)
        drugi_gubitak = self.nova(self.ana, naziv_predmeta="Drugi izgubljeni predmet")
        druga_podudarnost = self.napravi_podudarnost(drugi_gubitak, self.b)
        odgovor = self.posalji(
            ruta=f"/zahtevi/novi/{druga_podudarnost}",
            opis_zahteva="Ovo je drugi predmet koji sam izgubio.",
            vrsta_dokaza="Jedinstveni detalj",
            opis_dokaza="Na njemu se nalazi još jedan prepoznatljiv detalj.",
        )
        self.assertEqual(odgovor.status_code, 303)
        self.assertEqual(len(self.procitaj_zahteve()), 2)

    def test_409_aktivnog_zahteva_nudi_samo_bezbedne_navigacione_linkove(self):
        self.assertEqual(self.posalji().status_code, 303)
        odgovor = self.korisnik.get(self.ruta)
        self.assertEqual(odgovor.status_code, 409)
        self.assertIn("Podnošenje novog zahteva za istu podudarnost nije moguće.", odgovor.text)
        self.assertIn("Za ovu podudarnost već imate aktivan zahtev. Za druge odgovarajuće podudarnosti možete podneti novi zahtev.", odgovor.text)
        self.assertIn('href="/zahtevi/moji"', odgovor.text)
        self.assertIn('href="/podudarnosti/moje"', odgovor.text)
        self.assertNotIn("Sve prijave", odgovor.text)

    def test_korisnicka_tabla_linkuje_moje_zahteve(self):
        tabla = self.korisnik.get("/korisnik")
        self.assertIn('href="/zahtevi/moji"', tabla.text)
        self.assertIn("Dokazi o vlasništvu", tabla.text)
        self.assertIn("U pripremi", tabla.text)

    def test_neaktivna_prijava_ili_nepotencijalna_podudarnost(self):
        for prijava_id in (self.a, self.b):
            for status in ("U_PROCESU_PREUZIMANJA", "ZATVORENA"):
                with self.subTest(prijava_id=prijava_id, status=status):
                    with self.app.app_context():
                        proveri_vezu(db.session.connection(), TESTNA)
                        db.session.get(Prijava, prijava_id).status_prijave = status
                        db.session.commit()
                    self.assertEqual(self.korisnik.get(self.ruta).status_code, 409)
                    self.assertEqual(self.posalji().status_code, 409)
                    with self.app.app_context():
                        proveri_vezu(db.session.connection(), TESTNA)
                        db.session.get(Prijava, prijava_id).status_prijave = "AKTIVNA"
                        db.session.commit()

        for status in ("ODBIJENA", "POTVRDJENA"):
            with self.subTest(status=status):
                with self.app.app_context():
                    proveri_vezu(db.session.connection(), TESTNA)
                    db.session.get(Podudarnost, self.podudarnost_id).status_podudarnosti = status
                    db.session.commit()
                self.assertEqual(self.korisnik.get(self.ruta).status_code, 409)
                self.assertEqual(self.posalji().status_code, 409)
                with self.app.app_context():
                    proveri_vezu(db.session.connection(), TESTNA)
                    db.session.get(Podudarnost, self.podudarnost_id).status_podudarnosti = "POTENCIJALNA"
                    db.session.commit()

    def test_ponovno_podnosenje_trazi_novo_obrazlozenje_i_dokaz(self):
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            stari = Zahtev(podudarnost_id=self.podudarnost_id,
                           opis_zahteva="Staro obrazlozenje sa dovoljno znakova.",
                           status_zahteva="ODBIJEN")
            db.session.add(stari)
            db.session.flush()
            db.session.add(Dokaz(zahtev_id=stari.zahtev_id,
                                 vrsta_dokaza="Serijski broj",
                                 opis_dokaza="Prethodno evidentirani serijski broj."))
            db.session.commit()

        odgovor = self.posalji(opis_zahteva="Staro obrazlozenje sa dovoljno znakova.",
                               vrsta_dokaza="Serijski broj",
                               opis_dokaza="Prethodno evidentirani serijski broj.")
        self.assertEqual(odgovor.status_code, 422)
        self.assertIn("novo obrazloženje", odgovor.text)
        self.assertIn("nov dokaz", odgovor.text)
        odgovor = self.posalji(opis_zahteva="Novo obrazlozenje sa dodatnim podatkom.",
                               vrsta_dokaza="Serijski broj",
                               opis_dokaza="Prethodno evidentirani serijski broj.")
        self.assertEqual(odgovor.status_code, 422)
        odgovor = self.posalji(opis_zahteva="Staro obrazlozenje sa dovoljno znakova.",
                               vrsta_dokaza="Serijski broj",
                               opis_dokaza="Drugi dokaz sa dodatnim podatkom.")
        self.assertEqual(odgovor.status_code, 422)
        odgovor = self.posalji(opis_zahteva="Novo obrazlozenje sa dodatnim podatkom.",
                               vrsta_dokaza="Sadržaj predmeta",
                               opis_dokaza="Unutra se nalazi fotografija planine.")
        self.assertEqual(odgovor.status_code, 303)
        zahtevi = self.procitaj_zahteve(self.podudarnost_id)
        self.assertEqual([z.status_zahteva for z in zahtevi], ["ODBIJEN", "NA_CEKANJU"])

    def test_post_zahteva_csrf_token(self):
        odgovor = self.korisnik.post(self.ruta, data=self.podaci)
        self.assertEqual(odgovor.status_code, 400)
        self.assertEqual(self.procitaj_zahteve(self.podudarnost_id), [])

    def test_greska_upisa_ponistava_zahtev_i_dokaz(self):
        with patch.object(db.session, "commit", side_effect=SQLAlchemyError()):
            odgovor = self.posalji()
        self.assertEqual(odgovor.status_code, 503)
        self.assertEqual(self.procitaj_zahteve(self.podudarnost_id), [])
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            self.assertEqual(db.session.scalar(db.select(db.func.count(Dokaz.dokaz_id))), 0)
