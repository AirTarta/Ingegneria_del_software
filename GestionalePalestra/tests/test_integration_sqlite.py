# Test di integrazione dei servizi applicativi su ArchivioSQLite temporaneo (Cap. 6.3).

from __future__ import annotations

import os
import tempfile
import unittest
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from app.amministrazione.models import Sospensione, StatoAbbonamento, StatoPagamento
from app.attivita.models import Corso, GiornoSettimana, Lezione, StatoPrenotazione, Turno
from app.persistence.archivio_sqlite import ArchivioSQLite
from app.sistema.models import TipoAvviso
from app.utente.models import Account, Allenatore, Amministratore, Cliente, DocumentoCliente
from main import costruisciServizi


# Suite di test di integrazione end-to-end su database SQLite isolato per singolo caso di test.
class TestIntegrazioneSQLite(unittest.TestCase):
    # Prepara una directory temporanea, un archivio SQLite pulito e l'intero grafo di servizi.
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self._tmp_dir.name, "palestra_test.sqlite")
        self.backup_dir = os.path.join(self._tmp_dir.name, "backups")
        self.archivio = ArchivioSQLite(self.db_path)
        self.servizi = costruisciServizi(self.archivio, self.backup_dir)

    # Chiude la connessione SQLite e rimuove i file temporanei a fine test.
    def tearDown(self) -> None:
        self.archivio.chiudi()
        self._tmp_dir.cleanup()

    # Crea e autentica l'amministratore iniziale, piu' un cliente e un allenatore di base.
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

    # Verifica primo avvio (UC1), hashing password (RNF4), login e controllo permessi per ruolo.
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

    # Verifica attivazione, proroga, sospensione manuale e cambio tipologia abbonamenti (RF9, RF10).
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

    # Verifica sospensione medica automatica, avviso e riattivazione con nuovo certificato (RF21, RF22).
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
        self.servizi.autenticazione.chiudiSessione()
        self.servizi.autenticazione.autentica("mario", "MarioPass1!")
        avvisi = self.servizi.scadenze.elencaAvvisiCliente(cliente.getId())
        self.assertTrue(any("Certificato medico scaduto" in a.getOggetto() for a in avvisi))

        # Registrazione nuovo certificato valido -> rimozione automatica sospensione medica
        self.servizi.autenticazione.chiudiSessione()
        self.servizi.autenticazione.autentica("admin", "AdminPass123!")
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

    # Verifica prenotazione lezione, blocco per capienza piena e ripristino posto su disdetta (RF14, RF15).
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

    # Verifica registrazione pagamento, generazione ricevuta PDF e report incassi mensili (RF8, RF12, RF20).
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

    # Verifica turni allenatore, scheda allenamento e ciclo completo di backup/ripristino (RF7, RF16, RF23).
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

    # Regressione Bug 1: rinnovo su abbonamento SCADUTO deve aggiornare inizio/scadenza da oggi e tornare ATTIVO.
    def test_regressione_rinnovo_abbonamento_scaduto_bug1(self) -> None:
        cliente, _ = self._setup_admin_e_utenti()
        mensile = self.servizi.abbonamenti.creaTipologiaAbbonamento("Mensile", 30, 49.90)
        oggi = date.today()
        abb = self.servizi.abbonamenti.attivaAbbonamento(
            cliente.getId(), mensile.getId(), oggi - timedelta(days=90)
        )
        # Porta l'abbonamento in stato SCADUTO tramite verifica scadenze
        self.servizi.scadenze.verificaScadenze(oggi)
        abb_scaduto = self.servizi.abbonamenti.consultaAbbonamento(abb.getId())
        assert abb_scaduto is not None
        self.assertEqual(abb_scaduto.getStato(), StatoAbbonamento.SCADUTO)

        # Rinnovo dopo la vecchia scadenza (invariante dataInizio <= dataScadenza preservato)
        rinnovato = self.servizi.abbonamenti.rinnovaAbbonamento(abb.getId(), mensile.getId())
        self.assertEqual(rinnovato.getStato(), StatoAbbonamento.ATTIVO)
        self.assertEqual(rinnovato.getDataInizio(), oggi)
        self.assertEqual(rinnovato.getDataScadenza(), mensile.calcolaScadenza(oggi))

        # Verifica edge case trovaUltimoCertificatoMedico: un documento con scadenza valorizzata prevale su NULL
        cert_valido = DocumentoCliente(cliente, DocumentoCliente.TIPO_CERTIFICATO_MEDICO, b"%PDF-1.4", oggi + timedelta(days=60))
        self.archivio.salvaDocumentoCliente(cliente.getId(), cert_valido)
        self.archivio._conn.execute(
            "INSERT INTO DocumentoCliente (idCliente, tipo, contenuto, dataCaricamento, dataScadenza) VALUES (?, ?, ?, ?, NULL)",
            (cliente.getId(), DocumentoCliente.TIPO_CERTIFICATO_MEDICO, b"%PDF-null", oggi.isoformat()),
        )
        self.archivio._conn.commit()
        ultimo = self.archivio.trovaUltimoCertificatoMedico(cliente.getId())
        assert ultimo is not None
        self.assertEqual(ultimo.getDataScadenza(), oggi + timedelta(days=60))

    # Regressione Bug 2: periodo sospensione fuori validita' rifiutato e coesistenza sospensione manuale + medica.
    def test_regressione_sospensione_periodo_e_rimozione_medica_bug2(self) -> None:
        cliente, _ = self._setup_admin_e_utenti()
        annuale = self.servizi.abbonamenti.creaTipologiaAbbonamento("Annuale", 365, 400.0)
        oggi = date.today()
        abb = self.servizi.abbonamenti.attivaAbbonamento(cliente.getId(), annuale.getId(), oggi - timedelta(days=30))

        # Sospensione completamente fuori dal periodo di validita' deve fallire
        with self.assertRaises(ValueError):
            self.servizi.abbonamenti.sospendi(
                abb.getId(), oggi - timedelta(days=200), oggi - timedelta(days=190), "Fuori validita"
            )

        # Registra sospensione manuale attiva che copre la data odierna
        self.servizi.abbonamenti.sospendi(
            abb.getId(), oggi - timedelta(days=5), oggi + timedelta(days=10), "Viaggio"
        )
        # Certificato scaduto da oltre 7 giorni -> aggiunge anche sospensione medica
        cert_old = DocumentoCliente(cliente, "Certificato Medico", b"%PDF-1.4", oggi - timedelta(days=15))
        self.archivio.salvaDocumentoCliente(cliente.getId(), cert_old)
        self.servizi.abbonamenti.aggiornaPerScadenze(cliente.getId(), oggi, cert_old.getDataScadenza())

        # Rimozione sospensione medica mentre quella manuale e' ancora attiva -> stato resta SOSPESO
        self.servizi.abbonamenti.rimuoviSospensioneMedica(cliente.getId())
        abb_dopo = self.servizi.abbonamenti.consultaAbbonamento(abb.getId())
        assert abb_dopo is not None
        self.assertEqual(abb_dopo.getStato(), StatoAbbonamento.SOSPESO)

    # Regressione Bug 3 e Bug 4: riduzione capienza corso sotto posti prenotati bloccata e delete cliente libera posti.
    def test_regressione_capienza_corso_e_eliminazione_cliente_bug3_bug4(self) -> None:
        cliente1, allenatore = self._setup_admin_e_utenti()
        cliente2 = self.servizi.anagrafica.salvaCliente(
            Cliente("Giulia", "Verdi", "giulia@palestra.it", "3339998888")
        )
        corso = self.servizi.corsiTurni.salvaCorso(Corso(allenatore, "Crossfit", "Intenso", 3), allenatore.getId())
        lez = self.servizi.corsiTurni.salvaLezione(Lezione(corso, datetime.now() + timedelta(days=2)))
        self.servizi.prenotazioni.prenotaLezione(cliente1.getId(), lez.getId())
        self.servizi.prenotazioni.prenotaLezione(cliente2.getId(), lez.getId())

        # Ridurre capienza da 3 a 1 con 2 prenotazioni confermate deve fallire (Bug 3)
        corso_ridotto = Corso(allenatore, "Crossfit", "Intenso", 1)
        corso_ridotto.setId(corso.getId())
        with self.assertRaises(ValueError):
            self.servizi.corsiTurni.salvaCorso(corso_ridotto, allenatore.getId())

        # Eliminazione cliente1 deve decrementare postiPrenotati della lezione da 2 a 1 (Bug 4)
        self.servizi.anagrafica.eliminaProfilo(cliente1.getId())
        lez_agg = self.archivio.trovaLezione(lez.getId())
        assert lez_agg is not None
        self.assertEqual(lez_agg.getPostiPrenotati(), 1)

    # Regressione Bug 5: deduplicazione avvisi multi-giorno, promemoria lezioni e solleciti pagamenti (RF22).
    def test_regressione_avvisi_deduplicazione_promemoria_e_solleciti_bug5(self) -> None:
        cliente, allenatore = self._setup_admin_e_utenti()
        oggi = date.today() + timedelta(days=30)
        mensile = self.servizi.abbonamenti.creaTipologiaAbbonamento("Mensile", 30, 50.0)
        self.servizi.abbonamenti.attivaAbbonamento(cliente.getId(), mensile.getId(), oggi - timedelta(days=27))

        # Certificato in scadenza fra 10 giorni (emette PROMEMORIA)
        cert = DocumentoCliente(cliente, "Certificato Medico", b"%PDF-1.4", oggi + timedelta(days=10))
        self.archivio.salvaDocumentoCliente(cliente.getId(), cert)

        # Lezione prenotata per il giorno successivo -> promemoria lezione
        corso = self.servizi.corsiTurni.salvaCorso(Corso(allenatore, "Yoga", "Relax", 10), allenatore.getId())
        lez = self.servizi.corsiTurni.salvaLezione(
            Lezione(corso, datetime.combine(oggi + timedelta(days=1), time(18, 0)))
        )
        self.servizi.prenotazioni.prenotaLezione(cliente.getId(), lez.getId())

        # Pagamento in attesa -> sollecito di pagamento
        self.servizi.pagamenti.registraPagamento({
            "idCliente": cliente.getId(),
            "importo": 50.0,
            "metodoPagamento": "Bonifico",
            "causale": "Quota Mensile",
            "dataPagamento": oggi,
            "esito": StatoPagamento.IN_ATTESA,
        })

        creati_g1 = self.servizi.scadenze.generaAvvisi(cliente.getId(), oggi)
        self.assertGreaterEqual(creati_g1, 4)
        # Giorno successivo: nessun duplicato per gli stessi eventi
        creati_g2 = self.servizi.scadenze.generaAvvisi(cliente.getId(), oggi + timedelta(days=1))
        self.assertEqual(creati_g2, 0)

        # Dopo la scadenza dell'abbonamento/certificato viene emesso anche TipoAvviso.SCADENZA
        self.servizi.scadenze.verificaScadenze(oggi + timedelta(days=19))
        self.servizi.autenticazione.chiudiSessione()
        self.servizi.autenticazione.autentica("mario", "MarioPass1!")
        avvisi = self.servizi.scadenze.elencaAvvisiCliente(cliente.getId())
        tipi = {a.getTipo() for a in avvisi}
        self.assertIn(TipoAvviso.PROMEMORIA, tipi)
        self.assertIn(TipoAvviso.SCADENZA, tipi)
        self.assertTrue(any("Promemoria lezione" in a.getOggetto() for a in avvisi))
        self.assertTrue(any("Sollecito pagamento" in a.getOggetto() for a in avvisi))

    # Regressione Bug 6: dopo ripristinaCopia lo storico backup conserva la copia e ricarica ConfigurazioneBackup.
    def test_regressione_backup_storico_e_configurazione_bug6(self) -> None:
        self._setup_admin_e_utenti()
        self.servizi.backup.configuraOrario(time(3, 30))
        copia = self.servizi.backup.eseguiBackupPianificato(datetime(2026, 6, 1, 3, 30))

        # Cambia configurazione dopo il backup e poi ripristina
        self.servizi.backup.configuraOrario(time(22, 15))
        self.assertEqual(self.servizi.backup.getOrarioPianificato(), time(22, 15))

        self.servizi.backup.ripristinaCopia(copia)
        # L'orario in memoria torna a 03:30 e la copia ripristinata rimane visibile nello storico
        self.assertEqual(self.servizi.backup.getOrarioPianificato(), time(3, 30))
        copie = self.servizi.backup.elencaCopie()
        self.assertTrue(any(c.getNomeFile() == copia.getNomeFile() for c in copie))

    # Regressione Bug 7 (RNF5): violazioni SQLite tradotte in ValueError chiari in italiano.
    def test_regressione_errori_sqlite_in_italiano_bug7_rnf5(self) -> None:
        cliente, allenatore = self._setup_admin_e_utenti()
        # Username duplicato -> ValueError in italiano
        with self.assertRaises(ValueError) as ctx_user:
            self.servizi.anagrafica.creaOAggiornaAccount(allenatore.getId(), "mario", "AltraPass1!")
        self.assertIn("username", str(ctx_user.exception).lower())

        # Eliminazione tipologia referenziata da un abbonamento -> ValueError in italiano
        tip = self.servizi.abbonamenti.creaTipologiaAbbonamento("Mensile", 30, 50.0)
        self.servizi.abbonamenti.attivaAbbonamento(cliente.getId(), tip.getId(), date(2026, 6, 1))
        with self.assertRaises(ValueError) as ctx_tip:
            self.servizi.abbonamenti.eliminaTipologiaAbbonamento(tip.getId())
        self.assertIn("abbonamenti", str(ctx_tip.exception).lower())

        # Eliminazione allenatore titolare di un corso -> ValueError in italiano
        self.servizi.corsiTurni.salvaCorso(Corso(allenatore, "Boxe", "Base", 10), allenatore.getId())
        with self.assertRaises(ValueError) as ctx_all:
            self.servizi.anagrafica.eliminaProfilo(allenatore.getId())
        self.assertIn("corsi", str(ctx_all.exception).lower())

        # Account su profilo inesistente -> ValueError in italiano
        acc = Account.creaDaPasswordInChiaro("fantasma", "Pass1234!")
        with self.assertRaises(ValueError):
            self.archivio.salvaAccount(99999, acc)

    # Verifica unicita' email case-insensitive, tutela pagamenti storici e blocco eliminazione corso prenotato.
    def test_regressione_unicita_email_e_tutela_storico_pagamenti_corsi(self) -> None:
        cliente, allenatore = self._setup_admin_e_utenti()

        # Email duplicata (anche con maiuscole diverse) rifiutata con messaggio in italiano.
        with self.assertRaises(ValueError) as ctx_email:
            self.servizi.anagrafica.salvaCliente(
                Cliente("Altro", "Utente", "MARIO@PALESTRA.IT", "3337778888")
            )
        self.assertIn("email", str(ctx_email.exception).lower())

        # Eliminazione corso bloccata finche' esistono lezioni con prenotazioni confermate.
        corso = self.servizi.corsiTurni.salvaCorso(Corso(allenatore, "Pilates", "Posturale", 8), allenatore.getId())
        lez = self.servizi.corsiTurni.salvaLezione(Lezione(corso, datetime.now() + timedelta(days=5)))
        pren = self.servizi.prenotazioni.prenotaLezione(cliente.getId(), lez.getId())
        with self.assertRaises(ValueError) as ctx_corso:
            self.servizi.corsiTurni.eliminaCorso(corso.getId())
        self.assertIn("prenotazioni", str(ctx_corso.exception).lower())

        # Dopo la disdetta il corso puo' essere eliminato regolarmente.
        self.servizi.prenotazioni.disdiciPrenotazione(pren.getId())
        self.assertTrue(self.servizi.corsiTurni.eliminaCorso(corso.getId()))

        # Un cliente con pagamenti registrati non puo' essere eliminato per preservare lo storico contabile.
        self.servizi.pagamenti.registraPagamento({
            "idCliente": cliente.getId(),
            "importo": 60.0,
            "metodoPagamento": "Carta",
            "causale": "Abbonamento Luglio",
            "dataPagamento": date(2026, 7, 1),
            "esito": StatoPagamento.COMPLETATO,
        })
        with self.assertRaises(ValueError) as ctx_pag:
            self.servizi.anagrafica.eliminaProfilo(cliente.getId())
        self.assertIn("pagamenti", str(ctx_pag.exception).lower())

    # Verifica rifiuto sospensioni manuali sovrapposte e rimozione blocco medico anche con sospensioni piu' recenti.
    def test_regressione_sospensioni_sovrapposte_e_ripristino_blocco_medico(self) -> None:
        cliente, _ = self._setup_admin_e_utenti()
        oggi = date.today()
        annuale = self.servizi.abbonamenti.creaTipologiaAbbonamento("Annuale", 365, 450.0)
        abb = self.servizi.abbonamenti.attivaAbbonamento(cliente.getId(), annuale.getId(), oggi - timedelta(days=40))

        # Prima sospensione manuale ormai conclusa e riattivata da aggiornaPerScadenze.
        self.servizi.abbonamenti.sospendi(
            abb.getId(), oggi - timedelta(days=20), oggi - timedelta(days=15), "Infortunio lieve"
        )
        self.servizi.abbonamenti.aggiornaPerScadenze(cliente.getId(), oggi, None)
        abb_riattivato = self.servizi.abbonamenti.consultaAbbonamento(abb.getId())
        assert abb_riattivato is not None
        self.assertEqual(abb_riattivato.getStato(), StatoAbbonamento.ATTIVO)

        # Una seconda sospensione manuale sovrapposta alla precedente viene rifiutata.
        self.assertFalse(
            self.servizi.abbonamenti.valutaIdoneitaEPeriodo(
                abb.getId(), oggi - timedelta(days=18), oggi - timedelta(days=12)
            )
        )
        with self.assertRaises(ValueError):
            self.servizi.abbonamenti.sospendi(
                abb.getId(), oggi - timedelta(days=18), oggi - timedelta(days=12), "Duplicato"
            )

        # Sospensione medica con dataInizio antecedente alla sospensione manuale conclusa (non in posizione [0]).
        abb_sosp = self.servizi.abbonamenti.consultaAbbonamento(abb.getId())
        assert abb_sosp is not None
        abb_sosp.aggiornaStato(StatoAbbonamento.SOSPESO)
        self.archivio.salvaAbbonamento(abb_sosp)
        self.archivio.salvaSospensione(
            Sospensione(
                abbonamento=abb_sosp,
                dataInizio=oggi - timedelta(days=30),
                dataFine=oggi - timedelta(days=30),
                causale=Sospensione.CAUSALE_CERTIFICATO_SCADUTO,
            )
        )

        # Il caricamento di un nuovo certificato valido rimuove il blocco medico e riporta lo stato ad ATTIVO.
        cert_valido = DocumentoCliente(cliente, "Certificato Medico", b"%PDF-1.4", oggi + timedelta(days=300))
        self.servizi.anagrafica.registraCertificato(cliente.getId(), cert_valido)
        abb_finale = self.servizi.abbonamenti.consultaAbbonamento(abb.getId())
        assert abb_finale is not None
        self.assertEqual(abb_finale.getStato(), StatoAbbonamento.ATTIVO)

    # Verifica che il backup automatico (RF23) venga eseguito a prescindere dal ruolo loggato e senza duplicati giornalieri.
    def test_backup_automatico_indipendente_dal_ruolo_rf23(self) -> None:
        self._setup_admin_e_utenti()
        self.servizi.backup.configuraOrario(time(22, 0))

        # Accesso come Cliente: prima dell'orario non parte, all'orario configurato esegue il backup senza errori di permesso.
        self.servizi.autenticazione.chiudiSessione()
        self.servizi.autenticazione.autentica("mario", "MarioPass1!")
        self.assertIsNone(self.servizi.backup.eseguiBackupSeDovuto(datetime(2026, 7, 1, 21, 59)))
        copia = self.servizi.backup.eseguiBackupSeDovuto(datetime(2026, 7, 1, 22, 5))
        self.assertIsNotNone(copia)
        # Seconda chiamata nella stessa giornata (anche senza utente loggato): nessun duplicato.
        self.servizi.autenticazione.chiudiSessione()
        self.assertIsNone(self.servizi.backup.eseguiBackupSeDovuto(datetime(2026, 7, 1, 23, 0)))

    # Verifica che un abbonamento non possa essere saldato due volte, mentre tentativi falliti e altri servizi restano consentiti.
    def test_blocco_pagamento_duplicato_abbonamento(self) -> None:
        cliente, _ = self._setup_admin_e_utenti()
        annuale = self.servizi.abbonamenti.creaTipologiaAbbonamento("Annuale", 365, 450.0)
        abb = self.servizi.abbonamenti.attivaAbbonamento(cliente.getId(), annuale.getId(), date.today())

        def dati(esito: StatoPagamento, con_abb: bool = True) -> dict:
            d = {
                "idCliente": cliente.getId(),
                "importo": 450.0,
                "metodoPagamento": "Carta",
                "causale": "Quota annuale",
                "dataPagamento": date.today(),
                "esito": esito,
            }
            if con_abb:
                d["idAbbonamento"] = abb.getId()
            return d

        self.servizi.pagamenti.registraPagamento(dati(StatoPagamento.FALLITO))
        self.assertFalse(self.servizi.pagamenti.abbonamentoGiaSaldato(cliente.getId(), abb.getId()))

        # Il cliente salda l'abbonamento.
        self.servizi.autenticazione.chiudiSessione()
        self.servizi.autenticazione.autentica("mario", "MarioPass1!")
        self.servizi.pagamenti.registraPagamento(dati(StatoPagamento.COMPLETATO))
        self.assertTrue(self.servizi.pagamenti.abbonamentoGiaSaldato(cliente.getId(), abb.getId()))

        # Un secondo pagamento (anche da parte dell'altro ruolo) viene rifiutato.
        with self.assertRaises(ValueError) as ctx:
            self.servizi.pagamenti.registraPagamento(dati(StatoPagamento.COMPLETATO))
        self.assertIn("saldato", str(ctx.exception))

        # Un pagamento non collegato ad alcun abbonamento resta consentito.
        self.servizi.pagamenti.registraPagamento(dati(StatoPagamento.COMPLETATO, con_abb=False))

    # Verifica blocco prenotazione e disdetta su lezioni gia' iniziate (RF14, RF15).
    def test_blocco_prenotazione_e_disdetta_lezioni_gia_iniziate_rf14_rf15(self) -> None:
        cliente, allenatore = self._setup_admin_e_utenti()
        corso = self.servizi.corsiTurni.salvaCorso(Corso(allenatore, "Spinning", "Cardio", 5), allenatore.getId())

        # Prenotazione su lezione gia' iniziata -> rifiutata.
        lez_passata = self.servizi.corsiTurni.salvaLezione(Lezione(corso, datetime.now() - timedelta(minutes=10)))
        with self.assertRaises(ValueError):
            self.servizi.prenotazioni.prenotaLezione(cliente.getId(), lez_passata.getId())

        # Prenotazione su lezione futura che poi risulta iniziata -> disdetta tardiva rifiutata e posti invariati.
        lez_futura = self.servizi.corsiTurni.salvaLezione(Lezione(corso, datetime.now() + timedelta(hours=2)))
        pren = self.servizi.prenotazioni.prenotaLezione(cliente.getId(), lez_futura.getId())
        lez_aggiornata = self.archivio.trovaLezione(lez_futura.getId())
        assert lez_aggiornata is not None
        lez_aggiornata.setDataOra(datetime.now() - timedelta(minutes=5))
        self.archivio.salvaLezione(lez_aggiornata)
        with self.assertRaises(ValueError):
            self.servizi.prenotazioni.disdiciPrenotazione(pren.getId())
        lez_dopo = self.archivio.trovaLezione(lez_futura.getId())
        assert lez_dopo is not None
        self.assertEqual(lez_dopo.getPostiPrenotati(), 1)

    # Verifica filtro esclusivo CERTIFICATO_MEDICO, priorita' al caricamento piu' recente e permessi avvisi personali.
    def test_certificato_medico_piu_recente_e_permessi_avvisi_personali(self) -> None:
        cliente1, _ = self._setup_admin_e_utenti()
        cliente2 = self.servizi.anagrafica.salvaCliente(
            Cliente("Anna", "Bianchi", "anna@palestra.it", "3338887777")
        )
        self.servizi.anagrafica.creaOAggiornaAccount(cliente2.getId(), "anna", "AnnaPass1!")
        oggi = date.today()
        annuale = self.servizi.abbonamenti.creaTipologiaAbbonamento("Annuale", 365, 400.0)
        abb = self.servizi.abbonamenti.attivaAbbonamento(cliente1.getId(), annuale.getId(), oggi - timedelta(days=10))

        # Un documento generico contenente la parola "certificato" non viene trattato come certificato medico.
        doc_iscr = DocumentoCliente(cliente1, "Certificato di iscrizione", b"%PDF-iscr", oggi + timedelta(days=500))
        self.servizi.anagrafica.salvaDocumento(cliente1.getId(), doc_iscr)
        self.assertIsNone(self.archivio.trovaUltimoCertificatoMedico(cliente1.getId()))

        # Vecchio certificato medico con scadenza molto lontana, poi sostituito da uno piu' recente gia' scaduto da 8 gg.
        cert_errato = DocumentoCliente(
            cliente1, DocumentoCliente.TIPO_CERTIFICATO_MEDICO, b"%PDF-old", oggi + timedelta(days=700)
        )
        cert_errato.setDataCaricamento(oggi - timedelta(days=30))
        self.servizi.anagrafica.registraCertificato(cliente1.getId(), cert_errato)

        cert_recente_scad = DocumentoCliente(
            cliente1, DocumentoCliente.TIPO_CERTIFICATO_MEDICO, b"%PDF-new", oggi - timedelta(days=8)
        )
        cert_recente_scad.setDataCaricamento(oggi)
        self.servizi.anagrafica.registraCertificato(cliente1.getId(), cert_recente_scad)

        ultimo = self.archivio.trovaUltimoCertificatoMedico(cliente1.getId())
        assert ultimo is not None
        self.assertEqual(ultimo.getDataScadenza(), oggi - timedelta(days=8))

        # La verifica automatica giornaliera funziona anche prima del login (nessun utente in sessione).
        self.servizi.autenticazione.chiudiSessione()
        self.servizi.scadenze.verificaScadenze(oggi)
        abb_check = self.archivio.trovaAbbonamento(abb.getId())
        assert abb_check is not None
        self.assertEqual(abb_check.getStato(), StatoAbbonamento.SOSPESO)

        # Senza login non e' possibile consultare gli avvisi personali.
        with self.assertRaises(PermissionError):
            self.servizi.scadenze.elencaAvvisiCliente(cliente1.getId())

        # Cliente1 legge i propri avvisi, mentre Cliente2 non puo' consultarli ne' segnarli come letti.
        self.servizi.autenticazione.autentica("mario", "MarioPass1!")
        avvisi_c1 = self.servizi.scadenze.elencaAvvisiCliente(cliente1.getId())
        self.assertGreater(len(avvisi_c1), 0)

        self.servizi.autenticazione.chiudiSessione()
        self.servizi.autenticazione.autentica("anna", "AnnaPass1!")
        with self.assertRaises(PermissionError):
            self.servizi.scadenze.elencaAvvisiCliente(cliente1.getId())
        with self.assertRaises(PermissionError):
            self.servizi.scadenze.segnaAvvisoLetto(avvisi_c1[0])

        self.servizi.autenticazione.chiudiSessione()
        self.servizi.autenticazione.autentica("mario", "MarioPass1!")
        letto = self.servizi.scadenze.segnaAvvisoLetto(avvisi_c1[0])
        self.assertTrue(letto.getStatoLettura())


if __name__ == "__main__":
    unittest.main()
