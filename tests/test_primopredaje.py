from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from sqlalchemy.exc import SQLAlchemyError

from models import Korisnik, Podudarnost, Prijava, Primopredaja, Saglasnost, Spor, Zahtev, db
from test_obrada_zahteva import PodaciZahteva


class TestPrimopredaje(PodaciZahteva):
    def setUp(self):
        super().setUp()
        self.ruta = f"/primopredaje/{self.zahtev_id}"
        self.par = [(self.korisnik, self.token), self.pristup(self.iva)]
        self.addCleanup(self.ukloni_predaju)
        self.assertEqual(self.preuzmi().status_code, 303)

    def ukloni_predaju(self):
        with self.app.app_context():
            for tabela in (Primopredaja, Saglasnost):
                db.session.execute(db.delete(tabela).where(tabela.zahtev_id == self.zahtev_id))
            db.session.commit()

    def posalji(self, ko, radnja="saglasnost", odluka="da", **polja):
        klijent, token = self.par[ko]
        return klijent.post(self.ruta, data=dict(csrf_token=token, radnja=radnja,
                                                 odluka=odluka, **polja)).status_code

    def odobri(self):
        self.assertEqual(self.odluka("ODOBREN", "Vlasništvo je dokazano.").status_code, 303)

    def predaja(self):
        with self.app.app_context():
            return db.session.scalars(db.select(Primopredaja).where(
                Primopredaja.zahtev_id == self.zahtev_id)).one_or_none()

    def dogovor(self):
        self.odobri()
        for ko in (0, 1):
            self.assertEqual(self.posalji(ko), 303)
        self.assertEqual(self.posalji(1, "dogovor", mesto="Hol", termin="2020-01-01T10:00"), 303)

    def test_pristup(self):
        self.assertEqual(self.posalji(0), 409)
        self.odobri()
        self.assertEqual(self.korisnik.post(self.ruta).status_code, 400)
        self.assertEqual(self.app.test_client().get(self.ruta).status_code, 303)
        for klijent, token in (self.pristup(self.mila), (self.upravnik, self.csrf)):
            self.assertEqual(klijent.get(self.ruta).status_code, 403)
            self.assertEqual(klijent.post(self.ruta, data=dict(csrf_token=token,
                             radnja="saglasnost", odluka="da")).status_code, 403)
        for klijent, _ in self.par:
            self.assertIn(self.ruta, klijent.get("/primopredaje").text)
        self.assertEqual(self.posalji(0, odluka="x"), 400)

    def test_kontakti(self):
        self.odobri()
        self.assertEqual(self.posalji(0), 303)
        self.assertEqual(self.posalji(1, odluka="ne"), 303)
        self.assertIsNone(self.predaja())
        self.assertEqual(self.posalji(0, "dogovor"), 409)
        for klijent, _ in self.par:
            self.assertNotIn("@example.org", klijent.get(self.ruta).text)
        self.assertEqual(self.posalji(1), 303)
        self.assertEqual(self.posalji(1), 303)
        self.assertEqual(self.predaja().korisnik_id, self.admin)
        for (klijent, _), drugi in zip(self.par, (self.iva, self.ana)):
            odgovor = klijent.get(self.ruta)
            self.assertIn(self.u_bazi(Korisnik, drugi).email, odgovor.text)
            self.assertIn("no-store", odgovor.headers["Cache-Control"])
        html = self.upravnik.get(f"/administrator/zahtevi/{self.zahtev_id}").text
        self.assertIn("U dogovoru", html)
        self.assertNotIn("@example.org", html)

    def test_granice(self):
        self.odobri()
        self.posalji(0)
        self.posalji(1)
        self.assertEqual(self.posalji(0, "potvrda"), 409)
        for mesto, termin in ((" ", "2026-01-01T12:00"), ("Hol", "2026-02-30T10:00"),
                              ("x" * 201, "2026-01-01T10:00")):
            self.assertEqual(self.posalji(0, "dogovor", mesto=mesto, termin=termin), 422)
        self.assertEqual(self.posalji(0, "dogovor", mesto="x"*200, termin="2999-01-01T12:00"), 303)
        self.assertEqual(self.posalji(1, "potvrda"), 409)
        self.assertEqual(self.posalji(1, "dogovor", mesto="Hol", termin="2020-01-01T10:00"), 303)

    def test_povlacenje_i_zavrsetak(self):
        self.dogovor()
        broj = self.predaja().primopredaja_id
        self.assertEqual(self.posalji(1, "potvrda"), 303)
        self.assertEqual(self.posalji(1, "potvrda"), 409)
        self.assertEqual(self.posalji(1, odluka="ne"), 303)
        for klijent, _ in self.par:
            self.assertNotIn("@example.org", klijent.get(self.ruta).text)
        self.assertEqual(self.posalji(0, "potvrda"), 409)
        self.assertEqual(self.posalji(0, "dogovor"), 409)
        self.assertEqual(self.posalji(1), 303)
        p = self.predaja()
        self.assertEqual((p.primopredaja_id, p.mesto_predaje, p.status_primopredaje),
                         (broj, "Hol", "CEKA_POTVRDU"))
        self.assertTrue(p.potvrda_pronalazaca)
        self.assertEqual(self.posalji(0, "dogovor"), 409)
        self.assertEqual(self.posalji(0, "potvrda"), 303)
        self.assertIn("Završena", self.korisnik.get(self.ruta).text)
        for radnja in ("saglasnost", "potvrda", "dogovor"):
            self.assertEqual(self.posalji(0, radnja, odluka="ne"), 409)
        self.assertIsNotNone(self.predaja().datum_zatvaranja)
        for broj in (self.a, self.b):
            self.assertEqual(self.u_bazi(Prijava, broj).status_prijave, "ZATVORENA")
        self.assertEqual(self.u_bazi(Zahtev, self.zahtev_id).status_zahteva, "ODOBREN")
        self.assertEqual(self.u_bazi(Podudarnost, self.podudarnost_id).status_podudarnosti, "POTVRDJENA")

    def test_spor(self):
        ruta = f"/administrator/zahtevi/{self.zahtev_id}/sporovi"
        self.assertEqual(self.post_admin(ruta, razlog_spora="Potrebna je dodatna provera.").status_code, 303)
        self.assertEqual(self.posalji(0), 409)
        with self.app.app_context():
            broj = db.session.scalar(db.select(Spor.spor_id).where(Spor.zahtev_id == self.zahtev_id))
        self.assertEqual(self.post_admin(f"/administrator/sporovi/{broj}/resenje",
                         resenje_spora="Dokazi su ponovo provereni.").status_code, 303)
        self.assertEqual(self.posalji(0), 409)
        self.dogovor()
        self.assertEqual(self.posalji(0, "potvrda"), 303)

    def test_povezani_zahtev_i_spor(self):
        drugi = self.nova(self.mila, "PRONALAZAK")
        veza = self.napravi_podudarnost(self.a, drugi)
        odgovor = self.korisnik.post(f"/zahtevi/novi/{veza}", data=dict(
            csrf_token=self.token, opis_zahteva="Predmet ima prepoznatljiv trag.",
            vrsta_dokaza="Oznaka", opis_dokaza="Na poleđini su urezana tri slova."))
        self.assertEqual(odgovor.status_code, 303)
        with self.app.app_context():
            broj = db.session.scalar(db.select(Zahtev.zahtev_id).where(Zahtev.podudarnost_id == veza))
        self.assertEqual(self.post_admin(f"/administrator/zahtevi/{broj}/obrada").status_code, 303)
        self.assertEqual(self.odluka(broj=broj).status_code, 303)
        self.dogovor()
        self.posalji(0, "potvrda")
        # Simulacija nedoslednog zapisa izvan redovnog toka aplikacije.
        with self.app.app_context():
            spor = Spor(zahtev_id=broj, korisnik_id=self.admin, razlog_spora="Provera veze prijava.")
            db.session.add(spor)
            db.session.commit()
            self.assertEqual(self.posalji(1, "potvrda"), 409)
            db.session.delete(spor)
            db.session.commit()
        self.assertEqual(self.posalji(1, "potvrda"), 303)
        self.assertEqual(self.u_bazi(Zahtev, broj).status_zahteva, "ODBIJEN")
        self.assertEqual(self.u_bazi(Podudarnost, veza).status_podudarnosti, "ODBIJENA")
        self.assertEqual(self.u_bazi(Prijava, drugi).status_prijave, "AKTIVNA")

    def test_rollback(self):
        self.dogovor()
        self.posalji(0, "potvrda")

        def prekid():
            db.session.flush()
            raise SQLAlchemyError()

        with patch.object(db.session, "commit", side_effect=prekid):
            self.assertEqual(self.posalji(1, "potvrda"), 503)
        self.assertFalse(self.predaja().potvrda_pronalazaca)
        self.assertIsNone(self.predaja().datum_zatvaranja)
        for broj in (self.a, self.b):
            self.assertEqual(self.u_bazi(Prijava, broj).status_prijave, "U_PROCESU_PREUZIMANJA")

    def test_istovremeni_upisi(self):
        self.odobri()

        def upisi(ko):
            pocetak.wait(timeout=10)
            return self.posalji(ko, radnja)

        for radnja in ("saglasnost", "potvrda"):
            pocetak = Barrier(2)
            with ThreadPoolExecutor(max_workers=2) as niti:
                self.assertEqual(list(niti.map(upisi, [0, 1])), [303, 303])
            if radnja == "saglasnost":
                self.assertEqual(self.predaja().status_primopredaje, "U_DOGOVORU")
                self.assertEqual(self.posalji(0, "dogovor", mesto="Hol", termin="2020-01-01T10:00"), 303)
        self.assertEqual(self.predaja().status_primopredaje, "ZAVRSENA")
        with self.app.app_context():
            self.assertEqual(len(db.session.scalars(db.select(Saglasnost).where(
                Saglasnost.zahtev_id == self.zahtev_id)).all()), 2)
