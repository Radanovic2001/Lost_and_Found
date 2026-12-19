from unittest.mock import patch

from sqlalchemy.exc import SQLAlchemyError

from models import Dokaz, Podudarnost, Prijava, Spor, Zahtev, db
from test_pretraga import ProbniPodaci


class PodaciZahteva(ProbniPodaci):
    def setUp(self):
        super().setUp()
        self.podudarnost_id = self.napravi_podudarnost(self.a, self.b)
        odgovor = self.korisnik.post(
            f"/zahtevi/novi/{self.podudarnost_id}", data={
                "csrf_token": self.token,
                "opis_zahteva": "Predmet ima oznaku koju sam uneo pre gubitka.",
                "vrsta_dokaza": "Ugravirana oznaka",
                "opis_dokaza": "Na unutrašnjem delu nalazi se moja oznaka.",
            })
        self.assertEqual(odgovor.status_code, 303)
        with self.app.app_context():
            self.zahtev_id = db.session.scalar(db.select(Zahtev.zahtev_id).where(
                Zahtev.podudarnost_id == self.podudarnost_id))
        self.addCleanup(self.ocisti_fazu)

    def napravi_podudarnost(self, gubitak, pronalazak):
        with self.app.app_context():
            veza = Podudarnost(izgubljena_prijava_id=gubitak,
                               pronadjena_prijava_id=pronalazak,
                               korisnik_id=self.admin)
            db.session.add(veza)
            db.session.commit()
            return veza.podudarnost_id

    def ocisti_fazu(self):
        with self.app.app_context():
            zahtevi = db.select(Zahtev.zahtev_id).where(
                Zahtev.podudarnost_id.in_(db.select(Podudarnost.podudarnost_id).where(
                    Podudarnost.korisnik_id.in_((self.admin, self.drugi)))))
            db.session.execute(db.delete(Spor).where(Spor.zahtev_id.in_(zahtevi)))
            db.session.execute(db.delete(Dokaz).where(Dokaz.zahtev_id.in_(zahtevi)))
            db.session.commit()

    def u_bazi(self, model, broj):
        with self.app.app_context():
            return db.session.get(model, broj)

    def post_admin(self, putanja, **polja):
        return self.upravnik.post(putanja, data={"csrf_token": self.csrf, **polja})

    def preuzmi(self):
        return self.post_admin(f"/administrator/zahtevi/{self.zahtev_id}/obrada")

    def odluka(self, vrednost="ODBIJEN", tekst="Dokazi nisu dovoljni za potvrdu vlasništva.", broj=None):
        return self.post_admin(f"/administrator/zahtevi/{broj or self.zahtev_id}/odluka",
                               odluka=vrednost, opis_odluke=tekst)


class TestObradaZahteva(PodaciZahteva):
    def test_admin_pregled_i_detalji_dokaza(self):
        lista = self.upravnik.get("/administrator/zahtevi")
        detalji = self.upravnik.get(f"/administrator/zahtevi/{self.zahtev_id}")
        self.assertEqual(lista.status_code, 200)
        self.assertIn(f"Zahtev #{self.zahtev_id}", lista.text)
        self.assertEqual(detalji.status_code, 200)
        self.assertIn("Ugravirana oznaka", detalji.text)
        self.assertIn("moja oznaka", detalji.text)
        self.assertNotIn("@example.org", detalji.text)

    def test_ovlascenja_i_csrf(self):
        self.assertEqual(self.korisnik.get("/administrator/zahtevi").status_code, 403)
        self.assertEqual(self.korisnik.get(f"/administrator/zahtevi/{self.zahtev_id}").status_code, 403)
        self.assertEqual(self.korisnik.post(
            f"/administrator/zahtevi/{self.zahtev_id}/obrada").status_code, 400)
        self.assertEqual(self.upravnik.post(
            f"/administrator/zahtevi/{self.zahtev_id}/obrada").status_code, 400)
        self.assertEqual(self.u_bazi(Zahtev, self.zahtev_id).status_zahteva, "NA_CEKANJU")

    def test_preuzimanje_i_nedozvoljen_ponovni_prelaz(self):
        self.assertEqual(self.preuzmi().status_code, 303)
        zahtev = self.u_bazi(Zahtev, self.zahtev_id)
        self.assertEqual(zahtev.status_zahteva, "U_OBRADI")
        self.assertEqual(zahtev.korisnik_id, self.admin)
        self.assertEqual(self.preuzmi().status_code, 409)

    def test_odbijanje_validacija_i_status_korisniku(self):
        self.preuzmi()
        self.assertEqual(self.odluka("NEPOZNATO").status_code, 422)
        self.assertEqual(self.odluka("ODBIJEN", "kratko").status_code, 422)
        odgovor = self.odluka()
        self.assertEqual(odgovor.status_code, 303)
        zahtev = self.u_bazi(Zahtev, self.zahtev_id)
        self.assertEqual(zahtev.status_zahteva, "ODBIJEN")
        self.assertIsNotNone(zahtev.datum_odluke)
        self.assertIn("Odbijen", self.korisnik.get("/zahtevi/moji").text)
        self.assertEqual(self.odluka().status_code, 409)

    def test_dopunski_dokaz_samo_u_obradi_ili_sporu(self):
        podaci = {"csrf_token": self.token, "vrsta_dokaza": "Dodatna oznaka",
                  "opis_dokaza": "Postoji još jedan detalj poznat vlasniku."}
        self.assertEqual(self.korisnik.post(f"/zahtevi/{self.zahtev_id}/dokazi", data=podaci).status_code, 409)
        self.preuzmi()
        self.assertEqual(self.korisnik.post(f"/zahtevi/{self.zahtev_id}/dokazi", data=podaci).status_code, 303)
        self.assertIn("Dodatna oznaka", self.upravnik.get(
            f"/administrator/zahtevi/{self.zahtev_id}").text)
        self.assertEqual(self.korisnik.post(f"/zahtevi/{self.zahtev_id}/dokazi",
                                            data={**podaci, "opis_dokaza": "\x00"}).status_code, 400)

    def test_drugi_korisnik_ne_moze_da_dostavi_dokaz(self):
        pronalazac, token = self.pristup(self.iva)
        odgovor = pronalazac.post(f"/zahtevi/{self.zahtev_id}/dokazi", data={
            "csrf_token": token, "vrsta_dokaza": "Dodatna tvrdnja",
            "opis_dokaza": "Ovaj zahtev pripada drugom podnosiocu."})
        self.assertEqual(odgovor.status_code, 404)
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Dokaz.dokaz_id)).where(
                Dokaz.zahtev_id == self.zahtev_id)), 1)

    def test_spor_pokretanje_resenje_i_pregled_korisniku(self):
        self.preuzmi()
        ruta = f"/administrator/zahtevi/{self.zahtev_id}/sporovi"
        self.assertEqual(self.post_admin(ruta, razlog_spora="Postoje suprotne tvrdnje o vlasništvu.").status_code, 303)
        self.assertEqual(self.post_admin(ruta, razlog_spora="Još jedan pokušaj pokretanja spora.").status_code, 409)
        zahtev = self.u_bazi(Zahtev, self.zahtev_id)
        self.assertEqual(zahtev.status_zahteva, "U_SPORU")
        pregled = self.korisnik.get("/zahtevi/moji")
        self.assertIn("Otvoren spor", pregled.text)
        with self.app.app_context():
            spor_id = db.session.scalar(db.select(Spor.spor_id).where(Spor.zahtev_id == self.zahtev_id))
        self.assertEqual(self.post_admin(f"/administrator/sporovi/{spor_id}/resenje",
                                         resenje_spora="Provereni su dokazi i razjašnjena tvrdnja.").status_code, 303)
        self.assertEqual(self.u_bazi(Zahtev, self.zahtev_id).status_zahteva, "U_OBRADI")
        self.assertIn("Rešen spor", self.korisnik.get("/zahtevi/moji").text)
        self.assertEqual(self.post_admin(f"/administrator/sporovi/{spor_id}/resenje",
                                         resenje_spora="Ponovljeno rešenje spora.").status_code, 409)

    def test_spor_validacija_i_nedozvoljeno_pokretanje(self):
        self.assertEqual(self.post_admin(f"/administrator/zahtevi/{self.zahtev_id}/sporovi",
                                         razlog_spora="kratko").status_code, 422)
        self.preuzmi()
        self.assertEqual(self.post_admin(f"/administrator/zahtevi/{self.zahtev_id}/sporovi",
                                         razlog_spora="\x00 neispravan razlog spora").status_code, 422)

    def test_odbijanje_konkurentskog_zahteva_pa_odobrenje(self):
        drugi_pronalazak = self.nova(self.mila, "PRONALAZAK")
        druga_veza = self.napravi_podudarnost(self.a, drugi_pronalazak)
        with self.app.app_context():
            drugi_zahtev = Zahtev(podudarnost_id=druga_veza,
                                  opis_zahteva="Drugi podnosilac tvrdi da je vlasnik predmeta.")
            db.session.add(drugi_zahtev)
            db.session.flush()
            db.session.add(Dokaz(zahtev_id=drugi_zahtev.zahtev_id,
                                 vrsta_dokaza="Serijski broj",
                                 opis_dokaza="Serijski broj je zapisan na računu kupovine."))
            db.session.commit()
            drugi_broj = drugi_zahtev.zahtev_id
        self.preuzmi()
        self.assertEqual(self.odluka("ODOBREN", broj=self.zahtev_id).status_code, 409)
        self.assertEqual(self.upravnik.post(f"/administrator/zahtevi/{drugi_broj}/obrada",
                                            data={"csrf_token": self.csrf}).status_code, 303)
        self.assertEqual(self.odluka("ODBIJEN", broj=drugi_broj).status_code, 303)
        self.assertEqual(self.odluka("ODOBREN").status_code, 303)
        zahtev = self.u_bazi(Zahtev, self.zahtev_id)
        self.assertEqual(zahtev.status_zahteva, "ODOBREN")
        self.assertEqual(self.u_bazi(Podudarnost, self.podudarnost_id).status_podudarnosti, "POTVRDJENA")
        self.assertEqual(self.u_bazi(Prijava, self.a).status_prijave, "U_PROCESU_PREUZIMANJA")
        self.assertEqual(self.u_bazi(Prijava, self.b).status_prijave, "U_PROCESU_PREUZIMANJA")
        self.assertEqual(self.u_bazi(Podudarnost, druga_veza).status_podudarnosti, "ODBIJENA")

    def test_greska_commit_ponistava_odluku_i_povezane_statuse(self):
        self.preuzmi()
        with patch.object(db.session, "commit", side_effect=SQLAlchemyError()):
            odgovor = self.odluka("ODOBREN")
        self.assertEqual(odgovor.status_code, 503)
        self.assertEqual(self.u_bazi(Zahtev, self.zahtev_id).status_zahteva, "U_OBRADI")
        self.assertEqual(self.u_bazi(Podudarnost, self.podudarnost_id).status_podudarnosti, "POTENCIJALNA")
        self.assertEqual(self.u_bazi(Prijava, self.a).status_prijave, "AKTIVNA")

    def test_greska_commit_pri_sporu_ponistava_povezane_promene(self):
        self.preuzmi()
        with patch.object(db.session, "commit", side_effect=SQLAlchemyError()):
            odgovor = self.post_admin(f"/administrator/zahtevi/{self.zahtev_id}/sporovi",
                                      razlog_spora="Potrebna je dodatna provera vlasništva.")
        self.assertEqual(odgovor.status_code, 503)
        self.assertEqual(self.u_bazi(Zahtev, self.zahtev_id).status_zahteva, "U_OBRADI")
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Spor.spor_id)).where(
                Spor.zahtev_id == self.zahtev_id)), 0)

    def test_otvoren_spor_bilo_kog_povezanog_zahteva_blokira_odobrenje(self):
        self.preuzmi()
        self.post_admin(f"/administrator/zahtevi/{self.zahtev_id}/sporovi",
                        razlog_spora="Potrebno je razjasniti detalje vlasništva.")
        self.assertEqual(self.odluka("ODOBREN").status_code, 409)

    def test_neispravan_filter_i_nedostajuci_zahtev(self):
        self.assertEqual(self.upravnik.get("/administrator/zahtevi?status=NEPOSTOJI").status_code, 400)
        self.assertEqual(self.upravnik.get("/administrator/zahtevi/99999999").status_code, 404)
