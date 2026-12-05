# Test di integrazione dei servizi applicativi su ArchivioSQLite temporaneo (Cap. 6.3).

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from app.amministrazione.models import StatoAbbonamento, StatoPagamento
from app.attivita.models import Corso, GiornoSettimana, Lezione, StatoPrenotazione, Turno
from app.persistence.archivio_sqlite import ArchivioSQLite
from app.utente.models import Allenatore, Amministratore, Cliente, DocumentoCliente
from main import costruisciServizi


class TestIntegrazioneSQLite(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self._tmp_dir.name, "palestra_test.sqlite")
        self.backup_dir = os.path.join(self._tmp_dir.name, "backups")
        self.archivio = ArchivioSQLite(self.db_path)
        self.servizi = costruisciServizi(self.archivio, self.backup_dir)

    def tearDown(self) -> None:
        self.archivio.chiudi()
        self._tmp_dir.cleanup()

    def _setup_admin_e_utenti(self) -> tuple[Cliente, Allenatore]:
        admin = Amministratore("Admin", "Sistema", "admin@palestra.it", "3330000001")
        self.servizi.autenticazione.configuraAmministratoreIniziale(admin, "admin", "AdminPass123!")
        self.servizi.autenticazione.autentica("admin", "AdminPass123!")

        cliente = self.servizi.anagrafica.salvaCliente(
            Cliente("Mario", "Rossi", "mario@palestra.it", "3331112222")
        )
        self.servizi.anagrafica.creaOAggiornaAccount(cliente.getId(), "mario", "MarioPass1!")

        allenatore = self.servizi.anagrafica.salvaAllenatore(
            Allenatore("Luca", "Bianchi", "luca@palestra.it", "3334445555", "Sala Pesi e Funzionale")
        )
        self.servizi.anagrafica.creaOAggiornaAccount(allenatore.getId(), "luca", "LucaPass1!")
        return cliente, allenatore

    def test_autenticazione_primo_avvio_e_permessi_ruolo_rf1_rnf4(self) -> None:
        self.assertTrue(self.servizi.autenticazione.verificaPrimoAvvio())
        cliente, _ = self._setup_admin_e_utenti()
        self.assertFalse(self.servizi.autenticazione.verificaPrimoAvvio())

        with self.assertRaises(ValueError):
            self.servizi.autenticazione.autentica("mario", "PasswordErrata")

        # Login come cliente: non puo' creare tipologie di abbonamento (solo Amministratore)
        self.servizi.autenticazione.chiudiSessione()
        self.servizi.autenticazione.autentica("mario", "MarioPass1!")
        with self.assertRaises(PermissionError):
            self.servizi.abbonamenti.creaTipologiaAbbonamento("Mensile", 30, 50.0)

        # Il cliente puo' consultare il proprio profilo
        letto = self.servizi.anagrafica.consultaCliente(cliente.getId())
        self.assertEqual(letto.getEmail(), "mario@palestra.it")

    def test_abbonamenti_sospensione_e_ricalcolo_scadenze_rf9_rf10(self) -> None:
        cliente, _ = self._setup_admin_e_utenti()
        mensile = self.servizi.abbonamenti.creaTipologiaAbbonamento("Mensile", 30, 49.90)
        annuale = self.servizi.abbonamenti.creaTipologiaAbbonamento("Annuale", 365, 450.0)

        inizio = date(2026, 1, 1)
        abb = self.servizi.abbonamenti.attivaAbbonamento(cliente.getId(), mensile.getId(), inizio)
        self.assertEqual(abb.getDataScadenza(), date(2026, 1, 31))

        # Proroga di 1 mese
        abb = self.servizi.abbonamenti.prorogaAbbonamento(abb.getId(), 1)
        self.assertEqual(abb.getDataScadenza(), date(2026, 2, 28))

        # Sospensione manuale di 10 giorni (inclusivi -> 10 giorni aggiunti)
        sosp = self.servizi.abbonamenti.sospendi(
            abb.getId(), date(2026, 2, 1), date(2026, 2, 10), "Infortunio"
        )
        self.assertEqual(sosp.durataGiorni(), 10)
        abb_letto = self.servizi.abbonamenti.consultaAbbonamento(abb.getId())
        assert abb_letto is not None
        self.assertEqual(abb_letto.getStato(), StatoAbbonamento.SOSPESO)
        self.assertEqual(abb_letto.getDataScadenza(), date(2026, 3, 10))

        # Cambio tipologia su nuovo abbonamento attivo
        abb2 = self.servizi.abbonamenti.attivaAbbonamento(cliente.getId(), mensile.getId(), date(2026, 3, 1))
        abb2 = self.servizi.abbonamenti.cambiaTipologiaAbbonamento(abb2.getId(), annuale.getId())
        self.assertEqual(abb2.getDataScadenza(), date(2026, 3, 1) + timedelta(days=365))

    def test_verifica_scadenze_sospensione_medica_e_avvisi_rf21_rf22(self) -> None:
        cliente, _ = self._setup_admin_e_utenti()
        annuale = self.servizi.abbonamenti.creaTipologiaAbbonamento("Annuale", 365, 400.0)
        oggi = date.today()
        abb = self.servizi.abbonamenti.attivaAbbonamento(cliente.getId(), annuale.getId(), oggi - timedelta(days=20))

        # Certificato scaduto da 7 giorni -> sospensione automatica e avviso di scadenza
        cert_vecchio = DocumentoCliente(
            cliente=cliente,
            tipo="Certificato Medico",
            contenuto=b"%PDF-1.4 cert",
            dataScadenza=oggi - timedelta(days=7),
        )
        self.archivio.salvaDocumentoCliente(cliente.getId(), cert_vecchio)
        self.servizi.scadenze.verificaScadenze(oggi)

        abb_sospeso = self.servizi.abbonamenti.consultaAbbonamento(abb.getId())
        assert abb_sospeso is not None
        self.assertEqual(abb_sospeso.getStato(), StatoAbbonamento.SOSPESO)
        avvisi = self.servizi.scadenze.elencaAvvisiCliente(cliente.getId())
        self.assertTrue(any("Certificato medico scaduto" in a.getOggetto() for a in avvisi))

        # Registrazione nuovo certificato valido -> rimozione automatica sospensione medica
        cert_nuovo = DocumentoCliente(
            cliente=cliente,
            tipo="Certificato Medico",
            contenuto=b"%PDF-1.4 nuovo",
            dataScadenza=oggi + timedelta(days=365),
        )
        self.servizi.anagrafica.registraCertificato(cliente.getId(), cert_nuovo)
        abb_riattivato = self.servizi.abbonamenti.consultaAbbonamento(abb.getId())
        assert abb_riattivato is not None
        self.assertEqual(abb_riattivato.getStato(), StatoAbbonamento.ATTIVO)

    def test_prenotazioni_capienza_e_disdetta_rf14_rf15(self) -> None:
        cliente1, allenatore = self._setup_admin_e_utenti()
        cliente2 = self.servizi.anagrafica.salvaCliente(
            Cliente("Giulia", "Verdi", "giulia@palestra.it", "3339998888")
        )
        corso = self.servizi.corsiTurni.salvaCorso(
            Corso(allenatore, "Pilates", "Posturale", 1),
            allenatore.getId(),
        )
        lezione = self.servizi.corsiTurni.salvaLezione(
            Lezione(corso, datetime.now() + timedelta(days=1))
        )

        pren1 = self.servizi.prenotazioni.prenotaLezione(cliente1.getId(), lezione.getId())
        self.assertEqual(pren1.getStato(), StatoPrenotazione.CONFERMATA)

        # Capienza esaurita -> rifiuto transazionale
        with self.assertRaises(ValueError):
            self.servizi.prenotazioni.prenotaLezione(cliente2.getId(), lezione.getId())

        # Disdetta -> libera il posto per cliente2
        self.servizi.prenotazioni.disdiciPrenotazione(pren1.getId())
        pren2 = self.servizi.prenotazioni.prenotaLezione(cliente2.getId(), lezione.getId())
        self.assertEqual(pren2.getStato(), StatoPrenotazione.CONFERMATA)

    def test_pagamenti_ricevuta_e_statistiche_rf8_rf12_rf20(self) -> None:
        cliente, _ = self._setup_admin_e_utenti()
        oggi = date.today()
        pag = self.servizi.pagamenti.registraPagamento({
            "idCliente": cliente.getId(),
            "importo": 65.50,
            "metodoPagamento": "Carta",
            "causale": "Rinnovo mensile",
            "dataPagamento": oggi,
            "esito": StatoPagamento.COMPLETATO,
        })
        ricevuta = self.servizi.pagamenti.componiRicevuta(pag.getId())
        self.assertIn("65.50", ricevuta.testoHtml)
        self.assertTrue(ricevuta.contenuto.startswith(b"%PDF-"))

        totale = self.servizi.statistiche.reportIncassiMensili(oggi.year, oggi.month)
        self.assertEqual(totale, Decimal("65.50"))

    def test_turni_schede_e_backup_ripristino_rf7_rf16_rf23(self) -> None:
        cliente, allenatore = self._setup_admin_e_utenti()
        turno = self.servizi.corsiTurni.salvaTurno(
            allenatore.getId(),
            Turno(allenatore, GiornoSettimana.LUNEDI, time(9, 0), time(13, 0), "Sala Pesi"),
        )
        self.assertGreater(turno.getId(), 0)

        scheda = self.servizi.schede.creaOAggiornaScheda(
            cliente.getId(), "Squat 4x8\nPanca piana 4x8", 6, allenatore.getId()
        )
        self.assertEqual(scheda.getDurataSettimane(), 6)

        # Esecuzione backup, modifica successiva e ripristino
        copia = self.servizi.backup.eseguiBackupPianificato(datetime.now())
        self.assertGreater(copia.getDimensione(), 0)

        cliente_extra = self.servizi.anagrafica.salvaCliente(
            Cliente("Extra", "DopoBackup", "extra@palestra.it", "3330009999")
        )
        self.assertIsNotNone(self.archivio.trovaCliente(cliente_extra.getId()))

        self.servizi.backup.ripristinaCopia(copia)
        self.assertIsNone(self.archivio.trovaCliente(cliente_extra.getId()))
        self.assertIsNotNone(self.archivio.trovaCliente(cliente.getId()))
