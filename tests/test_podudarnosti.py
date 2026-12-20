from concurrent.futures import ThreadPoolExecutor, TimeoutError
from threading import Event, current_thread
from unittest.mock import patch

from sqlalchemy import event
from sqlalchemy.exc import SQLAlchemyError

from baza import TESTNA, proveri_vezu
from models import Korisnik, Podudarnost, Prijava, Zahtev, db
from routes.podudarnosti import ucitaj_par
from routes.prijave import ucitaj_prijavu
from test_pretraga import ProbniPodaci

ADMIN = "/administrator/podudarnosti"
POREDJENJE = ADMIN + "/poredjenje"
KREIRANJE = ADMIN + "/kreiranje"
MOJE = "/podudarnosti/moje"


class TestPodudarnosti(ProbniPodaci):
    def setUp(self):
        super().setUp()
        self.kandidati = f"/administrator/prijave/{self.a}/kandidati"
        self.izmena = f"/prijave/{self.a}/izmena"
        self.brisanje = f"/prijave/{self.a}/brisanje"
        self.unos = dict(naziv_predmeta="Drugi sat", opis_predmeta="Novi opis sata",
                         mesto_dogadjaja="Park", datum_dogadjaja="2024-02-29",
                         vrsta_predmeta="Nakit i satovi", csrf_token=self.token, potvrda="da")

    def obrazac(self, a=None, b=None, klijent=None, token=None):
        podaci = dict(prva=a or self.a, druga=b or self.b)
        odgovor = (klijent or self.upravnik).get(POREDJENJE, query_string=podaci)
        self.assertEqual(odgovor.status_code, 200)
        return dict(podaci, csrf_token=token or self.csrf)

    def kreiraj(self, b=None):
        odgovor = self.upravnik.post(KREIRANJE, data=self.obrazac(b=b))
        self.assertEqual(odgovor.status_code, 303)
        return int(odgovor.location.split("/")[-1])

    def odbij(self, broj):
        return self.upravnik.post(f"{ADMIN}/{broj}/odbijanje", data=dict(csrf_token=self.csrf, potvrda="da"))

    def veze(self):
        with self.app.app_context():
            return db.session.scalars(db.select(Podudarnost).where(
                Podudarnost.izgubljena_prijava_id == self.a)).all()

    def test_kandidati(self):
        isti = self.nova(self.ana, "PRONALAZAK")
        drugi = self.nova(self.iva, "PRONALAZAK", vrsta_predmeta="Ostalo")
        zatvorena = self.nova(self.iva, "PRONALAZAK", status_prijave="ZATVORENA")
        html = self.upravnik.get(self.kandidati, query_string=dict(naziv=self.oznaka)).text
        self.assertIn(f"druga={self.b}\"", html)
        for broj in (isti, drugi, zatvorena, self.a):
            self.assertNotIn(f"druga={broj}\"", html)
        html = self.upravnik.get(self.kandidati, query_string=dict(kategorija="", broj=drugi)).text
        self.assertIn(f"druga={drugi}\"", html)
        self.assertEqual(self.upravnik.get(self.kandidati+"?od=x").status_code, 422)

    def test_stranice_kandidata_i_veza(self):
        brojevi = [self.nova(self.iva, "PRONALAZAK") for _ in range(15)]
        odgovor = self.upravnik.get(self.kandidati, query_string=dict(naziv=self.oznaka, strana=2))
        self.assertEqual(odgovor.status_code, 200)
        self.assertIn(self.kandidati + "?", odgovor.text)
        self.assertEqual(odgovor.text.count("Uporedi prijave"), 4)
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            for broj in [self.b] + brojevi:
                db.session.add(Podudarnost(izgubljena_prijava_id=self.a, pronadjena_prijava_id=broj,
                                           korisnik_id=self.admin))
            db.session.commit()
        self.assertEqual(self.korisnik.get(MOJE+"?strana=2").text.count("Podudarnost #"), 4)
        self.assertEqual(self.upravnik.get(ADMIN+"?strana=2").status_code, 200)
        tabla = self.korisnik.get("/korisnik").text
        self.assertIn("Moje podudarnosti", tabla)
        self.assertNotIn("panel-link-broj", tabla)

    def test_obrnuti_redosled(self):
        obrazac = self.obrazac(self.b, self.a)
        obrazac.update(korisnik_id=self.ana, status_podudarnosti="POTVRDJENA")
        self.assertEqual(self.upravnik.post(KREIRANJE, data=obrazac).status_code, 303)
        v, = self.veze()
        self.assertEqual((v.pronadjena_prijava_id, v.korisnik_id, v.status_podudarnosti),
                         (self.b, self.admin, "POTENCIJALNA"))

    def test_isti_vlasnik(self):
        broj = self.nova(self.ana, "PRONALAZAK")
        self.assertEqual(self.upravnik.post(KREIRANJE, data=dict(self.obrazac(), druga=broj)).status_code, 409)
        self.assertEqual(self.veze(), [])

    def test_isti_tip(self):
        for a, tip in ((self.a, "GUBITAK"), (self.b, "PRONALAZAK")):
            b = self.nova(self.mila, tip)
            self.assertEqual(self.upravnik.get(POREDJENJE, query_string=dict(prva=a, druga=b)).status_code, 409)
            self.assertEqual(self.upravnik.post(KREIRANJE, data=dict(self.obrazac(), prva=a, druga=b)).status_code, 409)

    def test_neispravni_brojevi(self):
        for b in (self.a, 0, -2, "x", ""):
            self.assertEqual(self.upravnik.post(KREIRANJE, data=dict(self.obrazac(), druga=b)).status_code, 400)
        self.assertEqual(self.upravnik.get(POREDJENJE+"?prva=1").status_code, 400)

    def test_nestala_prijava(self):
        podaci = self.obrazac()
        self.assertEqual(self.korisnik.post(self.brisanje, data=self.unos).status_code, 303)
        self.assertEqual(self.upravnik.post(KREIRANJE, data=podaci).status_code, 404)
        self.assertEqual(self.veze(), [])

    def test_neaktivne(self):
        for status in ("U_PROCESU_PREUZIMANJA", "ZATVORENA"):
            b = self.nova(self.iva, "PRONALAZAK", status_prijave=status)
            self.assertEqual(self.upravnik.post(KREIRANJE, data=dict(self.obrazac(), druga=b)).status_code, 409)
            self.assertEqual(self.upravnik.get(f"/administrator/prijave/{b}/kandidati").status_code, 409)

    def test_duplikat(self):
        podaci = self.obrazac()
        broj = self.kreiraj()
        for _ in range(2):
            self.assertEqual(self.upravnik.post(KREIRANJE, data=podaci).status_code, 409)
            self.assertNotIn(f"druga={self.b}\"", self.upravnik.get(self.kandidati).text)
            if self.veze()[0].status_podudarnosti == "POTENCIJALNA":
                self.odbij(broj)
        self.assertEqual(len(self.veze()), 1)

    def test_moje_podudarnosti_na_kontrolnoj_tabli(self):
        iva, _ = self.pristup(self.iva)
        mila, _ = self.pristup(self.mila)
        self.assertIn('aria-hidden="true">→</span>', self.korisnik.get("/korisnik").text)
        broj = self.kreiraj()
        self.assertIn('aria-hidden="true">→</span>', iva.get("/korisnik").text)
        self.assertIn('aria-hidden="true">→</span>', mila.get("/korisnik").text)
        self.kreiraj(self.nova(self.mila, "PRONALAZAK"))
        self.assertIn('aria-hidden="true">→</span>', self.korisnik.get("/korisnik").text)
        self.odbij(broj)
        self.assertIn('aria-hidden="true">→</span>', iva.get("/korisnik").text)
        pronalazac, _ = self.pristup(self.iva)
        detalji = pronalazac.get(f"/podudarnosti/{broj}")
        self.assertIn("nije potvrđena", detalji.text)
        self.assertIn("ostaje aktivna", detalji.text)
        self.assertIn("Odbijena", pronalazac.get(MOJE).text)
        with self.app.app_context():
            self.assertEqual(db.session.get(Prijava, self.b).status_prijave, "AKTIVNA")

        drugi_gubitak = self.nova(self.mila, "GUBITAK")
        obrazac = self.obrazac(drugi_gubitak, self.b)
        self.assertEqual(self.upravnik.post(KREIRANJE, data=obrazac).status_code, 303)

    def test_privatnost(self):
        b = self.nova(self.iva, "PRONALAZAK", naziv_predmeta="tajno@example.org",
                      mesto_dogadjaja="Iva Probno 0601119988")
        broj = self.kreiraj(b)
        iva, _ = self.pristup(self.iva)
        for klijent in (self.korisnik, iva):
            for ruta in (MOJE, f"/podudarnosti/{broj}"):
                html = klijent.get(ruta).text
                self.assertIn(f"Podudarnost #{broj}", html)
                for podatak in ("tajno", "@example.org", "0601119988", "Iva Probno", "Skriveni detalj"):
                    self.assertNotIn(podatak, html)
        self.assertIn("Skriveni detalj", self.upravnik.get(f"{ADMIN}/{broj}").text)

    def test_tudja_veza(self):
        broj = self.kreiraj()
        mila, _ = self.pristup(self.mila)
        self.assertEqual(mila.get(f"/podudarnosti/{broj}").status_code, 404)
        self.assertNotIn(f"Podudarnost #{broj}", mila.get(MOJE).text)

    def test_ovlascenja(self):
        broj = self.kreiraj()
        for ruta in (ADMIN, POREDJENJE, self.kandidati, f"{ADMIN}/{broj}", f"{ADMIN}/{broj}/odbijanje"):
            self.assertEqual(self.korisnik.get(ruta).status_code, 403)
            self.assertEqual(self.app.test_client().get(ruta).location, "/prijavljivanje")
        for ruta in (KREIRANJE, f"{ADMIN}/{broj}/odbijanje"):
            self.assertEqual(self.korisnik.post(ruta, data=dict(csrf_token=self.token, potvrda="da")).status_code, 403)
        self.assertEqual(self.upravnik.get(MOJE).status_code, 403)
        self.assertEqual(self.upravnik.get(KREIRANJE).status_code, 405)

    def test_csrf(self):
        podaci = self.obrazac()
        broj = self.kreiraj()
        for ruta in (KREIRANJE, f"{ADMIN}/{broj}/odbijanje"):
            for token in ("", "x", self.token):
                self.assertEqual(self.upravnik.post(ruta, data=dict(podaci, csrf_token=token, potvrda="da")).status_code, 400)
        self.assertEqual(self.veze()[0].status_podudarnosti, "POTENCIJALNA")

    def test_aktivnost(self):
        with self.korisnik.session_transaction() as s:
            s["aktivnost"] -= 100
            pocetak = s["aktivnost"]
        self.assertEqual(self.korisnik.get(ADMIN).status_code, 403)
        with self.korisnik.session_transaction() as s:
            self.assertEqual(s["aktivnost"], pocetak)
            s["aktivnost"] -= 3600
        self.assertEqual(self.korisnik.get(MOJE).location, "/prijavljivanje")

    def test_ponovna_provera_para_pri_upisu(self):
        podaci = self.obrazac()
        neaktivna = self.nova(self.mila, "PRONALAZAK", status_prijave="ZATVORENA")
        isti_tip = self.nova(self.mila, "GUBITAK")
        isti_vlasnik = self.nova(self.ana, "PRONALAZAK")
        nepostojeci = max(self.a, self.b, neaktivna, isti_tip, isti_vlasnik) + 100

        for promena in (dict(prva=nepostojeci), dict(druga=neaktivna), dict(druga=isti_tip),
                        dict(druga=isti_vlasnik)):
            odgovor = self.upravnik.post(KREIRANJE, data=dict(podaci, **promena))
            self.assertIn(odgovor.status_code, (400, 404, 409))
        self.assertEqual(self.veze(), [])

        odgovor = self.korisnik.post(KREIRANJE, data=dict(podaci, csrf_token=self.token))
        self.assertEqual(odgovor.status_code, 403)
        self.assertEqual(self.veze(), [])

        # Obrnut redosled je dozvoljen; server normalizuje gubitak/pronalazak.
        odgovor = self.upravnik.post(KREIRANJE, data=self.obrazac(self.b, self.a))
        self.assertEqual(odgovor.status_code, 303)
        self.assertEqual(len(self.veze()), 1)

    def test_promena_opisa_ne_sprecava_ponovnu_proveru_para(self):
        podaci = self.obrazac()
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            db.session.get(Prijava, self.b).opis_predmeta = "Potpuno nov opis"
            db.session.commit()
        odgovor = self.upravnik.post(KREIRANJE, data=podaci)
        self.assertEqual(odgovor.status_code, 303)
        self.assertEqual(len(self.veze()), 1)

    def test_odbijanje(self):
        broj = self.kreiraj()
        putanja = f"{ADMIN}/{broj}/odbijanje"
        self.assertEqual(self.upravnik.get(putanja).status_code, 200)
        self.assertEqual(self.upravnik.post(putanja, data=dict(csrf_token=self.csrf)).status_code, 400)
        self.assertEqual(self.odbij(broj).status_code, 303)
        self.assertEqual(self.odbij(broj).status_code, 409)
        self.assertIn("Odbijena", self.korisnik.get(MOJE).text)
        self.assertEqual(self.veze()[0].status_podudarnosti, "ODBIJENA")
        for ruta in (self.izmena, self.brisanje):
            self.assertEqual(self.korisnik.post(ruta, data=self.unos).status_code, 409)
        with self.app.app_context():
            for p in (self.a, self.b):
                self.assertEqual(db.session.get(Prijava, p).status_prijave, "AKTIVNA")

    def test_potvrdjena(self):
        broj = self.kreiraj()
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            db.session.get(Podudarnost, broj).status_podudarnosti = "POTVRDJENA"
            db.session.commit()
        self.assertEqual(self.odbij(broj).status_code, 409)
        self.assertIn("Potvrđena", self.korisnik.get(MOJE).text)

    def test_zahtevi(self):
        for status in ("NA_CEKANJU", "U_OBRADI", "U_SPORU", "ODOBREN", "ODBIJEN"):
            broj = self.kreiraj(self.nova(self.iva, "PRONALAZAK"))
            with self.app.app_context():
                proveri_vezu(db.session.connection(), TESTNA)
                db.session.add(Zahtev(podudarnost_id=broj, opis_zahteva="Probni zahtev", status_zahteva=status))
                db.session.commit()
            self.assertEqual(self.odbij(broj).status_code, 303 if status == "ODBIJEN" else 409)

    def test_greska_upisa(self):
        podaci = self.obrazac()
        with patch.object(db.session, "commit", side_effect=SQLAlchemyError()):
            self.assertEqual(self.upravnik.post(KREIRANJE, data=podaci).status_code, 503)
        self.assertEqual(self.veze(), [])
        broj = self.kreiraj()
        with patch.object(db.session, "commit", side_effect=SQLAlchemyError()):
            self.assertEqual(self.odbij(broj).status_code, 503)
        self.assertEqual(self.veze()[0].status_podudarnosti, "POTENCIJALNA")

    def test_osvezavanje_objekata(self):
        with self.app.test_request_context():
            from flask import g
            proveri_vezu(db.session.connection(), TESTNA)
            g.korisnik = db.session.get(Korisnik, self.ana)
            a = db.session.get(Prijava, self.a)
            b = db.session.get(Prijava, self.b)
            # Oslobodi čitanje, ali zadrži stare objekte u memoriji.
            db.session().expire_on_commit = False
            db.session.commit()
            with self.app.app_context():
                proveri_vezu(db.session.connection(), TESTNA)
                for broj in (self.a, self.b):
                    db.session.get(Prijava, broj).naziv_predmeta = "Izmenjeno"
                db.session.commit()
            ucitaj_prijavu(self.a, osvezi=True)
            self.assertEqual(a.naziv_predmeta, "Izmenjeno")
            ucitaj_par(self.b, self.a)
            self.assertEqual(b.naziv_predmeta, "Izmenjeno")
            db.session.rollback()

    def paralelno(self, prvi, drugi, ponisti=False, istek=False):
        # Prva konekcija čeka posle stvarnog upisa, pre potvrde transakcije.
        upisano = Event()
        pokusaj = Event()
        pusti = Event()
        konekcije = {}
        with self.app.app_context():
            proveri_vezu(db.session.connection(), TESTNA)
            motor = db.engine

        def pre_sql(veza, kursor, sql, parametri, kontekst, vise):
            ime = current_thread().name
            if ime == "drugi" and "BEGIN IMMEDIATE" in sql.upper() and not pokusaj.is_set():
                konekcije[ime] = veza.connection.driver_connection
                if istek:
                    kursor.execute("PRAGMA busy_timeout = 350")
                pokusaj.set()

        def posle_sql(veza, kursor, sql, parametri, kontekst, vise):
            if current_thread().name == "prvi" and sql.upper().startswith(("INSERT", "DELETE", "UPDATE")):
                konekcije["prvi"] = veza.connection.driver_connection
                upisano.set()
                self.assertTrue(pusti.wait(12))
                if ponisti:
                    raise SQLAlchemyError("Probni prekid pre potvrde transakcije")

        def zahtev(ime, radnja):
            current_thread().name = ime
            klijent, ruta, podaci = radnja
            return klijent.post(ruta, data=podaci).status_code

        event.listen(motor, "before_cursor_execute", pre_sql)
        event.listen(motor, "after_cursor_execute", posle_sql)
        try:
            with ThreadPoolExecutor(max_workers=2) as niti:
                prvi_odgovor = niti.submit(zahtev, "prvi", prvi)
                try:
                    self.assertTrue(upisano.wait(5))
                    drugi_odgovor = niti.submit(zahtev, "drugi", drugi)
                    self.assertTrue(pokusaj.wait(5))
                    self.assertIsNot(konekcije["prvi"], konekcije["drugi"])
                    if istek:
                        self.assertEqual(drugi_odgovor.result(timeout=7), 503)
                    else:
                        # Drugi zahtev ne sme da završi dok prvi drži zaključavanje.
                        with self.assertRaises(TimeoutError):
                            drugi_odgovor.result(timeout=0.15)
                finally:
                    pusti.set()
                return prvi_odgovor.result(timeout=5), drugi_odgovor.result(timeout=5)
        finally:
            event.remove(motor, "before_cursor_execute", pre_sql)
            event.remove(motor, "after_cursor_execute", posle_sql)
            if istek:
                # Odbacujemo testne konekcije sa privremenim ograničenjem čekanja.
                motor.dispose()

    def upis_para(self):
        return self.upravnik, KREIRANJE, self.obrazac()

    def test_par_pa_izmena(self):
        ishodi = self.paralelno(self.upis_para(), (self.korisnik, self.izmena, self.unos))
        self.assertEqual(ishodi, (303, 409))
        self.assertEqual(len(self.veze()), 1)

    def test_izmena_pa_par(self):
        ishodi = self.paralelno((self.korisnik, self.izmena, self.unos), self.upis_para())
        self.assertEqual(ishodi, (303, 303))
        self.assertEqual(len(self.veze()), 1)

    def test_par_pa_brisanje(self):
        ishodi = self.paralelno(self.upis_para(), (self.korisnik, self.brisanje, self.unos))
        self.assertEqual(ishodi, (303, 409))
        self.assertEqual(len(self.veze()), 1)

    def test_brisanje_pa_par(self):
        ishodi = self.paralelno((self.korisnik, self.brisanje, self.unos), self.upis_para())
        self.assertEqual(ishodi, (303, 404))
        self.assertEqual(self.veze(), [])

    def test_dva_administratora(self):
        drugi, token = self.pristup(self.drugi)
        upis = drugi, KREIRANJE, self.obrazac(self.b, self.a, drugi, token)
        self.assertEqual(self.paralelno(self.upis_para(), upis), (303, 409))
        self.assertEqual(len(self.veze()), 1)

    def test_razliciti_parovi(self):
        drugi, token = self.pristup(self.drugi)
        b = self.nova(self.mila, "PRONALAZAK")
        upis = drugi, KREIRANJE, self.obrazac(self.a, b, drugi, token)
        self.assertEqual(self.paralelno(self.upis_para(), upis), (303, 303))
        self.assertEqual(len(self.veze()), 2)

    def test_rollback_oslobadja_red(self):
        izmena = self.korisnik, self.izmena, self.unos
        self.assertEqual(self.paralelno(self.upis_para(), izmena, ponisti=True), (503, 303))
        self.assertEqual(self.veze(), [])
        self.assertIn("Drugi sat", self.korisnik.get(self.izmena).text)
        self.kreiraj()

    def test_istek_cekanja(self):
        izmena = self.korisnik, self.izmena, self.unos
        self.assertEqual(self.paralelno(izmena, self.upis_para(), istek=True), (303, 503))
        self.assertEqual(self.veze(), [])
        self.kreiraj()
