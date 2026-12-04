# Unit test delle classi di dominio, enumerazioni e assemblaggio dei componenti.

from __future__ import annotations

import os
import sys
import unittest
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from typing import Any, Mapping
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.amministrazione import (
    PDF,
    Abbonamento,
    GestorePagamenti,
    Pagamento,
    Sospensione,
    StatoAbbonamento,
    StatoPagamento,
    TipologiaAbbonamento,
)
from app.attivita import (
    Corso,
    GiornoSettimana,
    Lezione,
    Prenotazione,
    SchedaAllenamento,
    StatoPrenotazione,
    Turno,
)
from app.interfaces import (
    IArchivio,
    IConsultazioneIncassi,
    IConsultazioneOccupazione,
)
from app.sistema import (
    Avviso,
    CopiaBackup,
    Esito,
    GestoreStatistiche,
    TipoAvviso,
)
from app.utente import (
    Account,
    Allenatore,
    Amministratore,
    Cliente,
    DocumentoCliente,
    RuoloUtente,
    Utilizzatore,
)
from main import costruisciServizi


# Factory stub di IArchivio conforme al contratto astratto per i test di cablaggio.
def _StubArchivio() -> IArchivio:
    return MagicMock(spec=IArchivio)


# Stub di consultazione incassi basato su lista in memoria.
class _StubIncassi(IConsultazioneIncassi):
    # Inizializza lo stub con l'elenco dei pagamenti simulati.
    def __init__(self, pagamenti: list[Pagamento]) -> None:
        self._pagamenti = pagamenti

    # Restituisce i pagamenti confermati compresi nell'intervallo indicato.
    def consultaIncassiCompletati(self, inizio: date, fine: date) -> list[Pagamento]:
        return [
            p
            for p in self._pagamenti
            if inizio <= p.getDataPagamento() <= fine and p.incassoConfermato()
        ]


# Stub di consultazione occupazione basato su mappa predefinita.
class _StubOccupazione(IConsultazioneOccupazione):
    # Inizializza lo stub con i dati simulati di capienza e prenotazioni.
    def __init__(self, mappa: Mapping[int, Any]) -> None:
        self._mappa = mappa

    # Restituisce la mappa di occupazione simulata per l'intervallo richiesto.
    def consultaOccupazione(self, inizio: date, fine: date) -> Mapping[int, Any]:
        return self._mappa


# Suite di unit test per i modelli di dominio e il cablaggio applicativo.
class TestDomainModels(unittest.TestCase):
    # Verifica che Utilizzatore sia astratto e controlla ruoli e campi delle sottoclassi.
    def test_utilizzatore_astratto_e_sottoclassi(self) -> None:
        with self.assertRaises(TypeError):
            Utilizzatore("Mario", "Rossi", "mario@palestra.it", "3331112233", RuoloUtente.CLIENTE)

        admin = Amministratore("Giulia", "Bianchi", "giulia@palestra.it", "3330001111")
        coach = Allenatore("Luca", "Verdi", "luca@palestra.it", "3332223333", "Laurea Scienze Motorie")
        cliente = Cliente("Marco", "Neri", "marco@palestra.it", "3334445555")

        self.assertEqual(admin.getRuolo(), RuoloUtente.AMMINISTRATORE)
        self.assertEqual(coach.getRuolo(), RuoloUtente.ALLENATORE)
        self.assertEqual(coach.getQualifica(), "Laurea Scienze Motorie")
        self.assertEqual(cliente.getRuolo(), RuoloUtente.CLIENTE)
        self.assertEqual(cliente.getPercorsoFotografia(), "")

    # Verifica hashing con salt individuale (RNF4) e validazione della password.
    def test_account_hash_password_con_salt_individuale_rnf4(self) -> None:
        acc1 = Account.creaDaPasswordInChiaro("marco.neri", "Segreta123")
        acc2 = Account.creaDaPasswordInChiaro("marco.neri2", "Segreta123")

        # Due account con la stessa password devono avere hash differenti (salt individuale)
        self.assertNotEqual(acc1.getPasswordHash(), acc2.getPasswordHash())
        self.assertNotIn("Segreta123", acc1.getPasswordHash())
        self.assertTrue(acc1.verificaPassword("Segreta123"))
        self.assertFalse(acc1.verificaPassword("PasswordErrata"))

    # Verifica l'obbligo di scadenza del certificato medico e il confronto con il consenso privacy.
    def test_documento_cliente_certificato_medico(self) -> None:
        cliente = Cliente("Marco", "Neri", "marco@palestra.it", "3334445555")
        oggi = date(2026, 5, 10)

        # Il certificato medico richiede obbligatoriamente una scadenza
        with self.assertRaises(ValueError):
            DocumentoCliente(cliente, "CERTIFICATO_MEDICO", b"%PDF-cert", None)

        cert = DocumentoCliente(cliente, "CERTIFICATO_MEDICO", b"%PDF-cert", date(2026, 12, 31))
        self.assertTrue(cert.validoAl(oggi))
        self.assertFalse(cert.validoAl(date(2027, 1, 1)))

        consenso = DocumentoCliente(cliente, "CONSENSO_PRIVACY", b"%PDF-privacy", None)
        self.assertTrue(consenso.validoAl(date(2030, 1, 1)))

    # Verifica scadenza dell'abbonamento, validità della sospensione e transizioni di stato.
    def test_abbonamento_sospensione_e_transizioni_stato(self) -> None:
        cliente = Cliente("Marco", "Neri", "marco@palestra.it", "3334445555")
        mensile = TipologiaAbbonamento("Mensile Open", 30, 49.90)
        inizio = date(2026, 3, 1)

        abb = Abbonamento(cliente, mensile, inizio)
        self.assertEqual(abb.getStato(), StatoAbbonamento.ATTIVO)
        self.assertEqual(abb.getDataScadenza(), inizio + timedelta(days=30))
        self.assertTrue(abb.validoAl(date(2026, 3, 15)))

        # Sospensione con fine precedente all'inizio deve fallire
        with self.assertRaises(ValueError):
            Sospensione(abb, date(2026, 3, 20), date(2026, 3, 10), "Infortunio")

        sosp = Sospensione(abb, date(2026, 3, 10), date(2026, 3, 19), "Infortunio")
        self.assertTrue(sosp.periodoValido())
        self.assertEqual(sosp.durataGiorni(), 10)

        # L'abbonamento annullato non può tornare attivo
        abb.aggiornaStato(StatoAbbonamento.ANNULLATO)
        with self.assertRaises(ValueError):
            abb.aggiornaStato(StatoAbbonamento.ATTIVO)

    # Verifica esito del pagamento, ricevuta PDF (RF8) e validazione dati in GestorePagamenti.
    def test_pagamento_e_generazione_ricevuta_pdf_rf8(self) -> None:
        cliente = Cliente("Marco", "Neri", "marco@palestra.it", "3334445555")
        pag = Pagamento(
            cliente=cliente,
            importo=50.0,
            metodoPagamento="Carta",
            causale="Abbonamento Mensile",
            dataPagamento=date(2026, 4, 1),
            esito=StatoPagamento.IN_ATTESA,
        )
        pag.setId(42)
        # La ricevuta è generabile solo dopo la conferma dell'incasso
        self.assertFalse(pag.incassoConfermato())
        with self.assertRaises(ValueError):
            PDF.generaRicevuta(pag)

        pag.registraEsito(StatoPagamento.COMPLETATO)
        self.assertTrue(pag.incassoConfermato())

        ricevuta = PDF.generaRicevuta(pag)
        self.assertEqual(ricevuta.idPagamento, 42)
        self.assertTrue(ricevuta.contenuto.startswith(b"%PDF-1.4"))
        self.assertIn("Marco Neri", ricevuta.testoHtml)

        # Controllo validazione payload pagamenti tramite GestorePagamenti
        gestore_pag = GestorePagamenti(_StubArchivio())
        self.assertTrue(
            gestore_pag.validaDatiPagamento(
                {
                    "idCliente": 1,
                    "importo": 50.0,
                    "metodoPagamento": "Contanti",
                    "causale": "Iscrizione",
                    "dataPagamento": date(2026, 4, 1),
                }
            )
        )
        self.assertFalse(gestore_pag.validaDatiPagamento({"idCliente": 1, "importo": -10}))

    # Verifica capienza delle lezioni, annullamento prenotazioni, scheda allenamento e turni.
    def test_lezione_capienza_prenotazione_turno_e_scheda(self) -> None:
        coach = Allenatore("Luca", "Verdi", "luca@palestra.it", "3332223333", "Sala Pesi e Pilates")
        cliente = Cliente("Marco", "Neri", "marco@palestra.it", "3334445555")

        corso = Corso(coach, "Pilates", "Corso posturale", 2)
        lezione = Lezione(corso, datetime(2026, 5, 12, 18, 0))
        self.assertEqual(lezione.postiDisponibili(), 2)

        lezione.incrementaPostiPrenotati()
        lezione.incrementaPostiPrenotati()
        self.assertEqual(lezione.postiDisponibili(), 0)

        with self.assertRaises(ValueError):
            lezione.incrementaPostiPrenotati()

        # Verifica prenotazione, disdetta e ripristino posti disponibili
        pren = Prenotazione(cliente, lezione)
        self.assertEqual(pren.getStato(), StatoPrenotazione.CONFERMATA)
        pren.annulla()
        lezione.decrementaPostiPrenotati()
        self.assertEqual(pren.getStato(), StatoPrenotazione.ANNULLATA)
        self.assertEqual(lezione.postiDisponibili(), 1)

        # Verifica creazione/aggiornamento scheda e vincolo orario del turno
        scheda = SchedaAllenamento(cliente, coach, "Squat 4x8, Panca 4x8", 6)
        scheda.aggiornaProgramma("Stacco 4x5, Trazioni 4x8", 8)
        self.assertEqual(scheda.getDurataSettimane(), 8)

        with self.assertRaises(ValueError):
            Turno(coach, GiornoSettimana.LUNEDI, time(18, 0), time(14, 0), "Sala pesi")
        turno = Turno(coach, GiornoSettimana.LUNEDI, time(9, 0), time(13, 0), "Sala pesi")
        self.assertTrue(turno.orarioValido())

    # Verifica avvisi, backup, statistiche su stub e assemblaggio servizi in costruisciServizi.
    def test_sistema_avvisi_backup_statistiche_e_cablaggio_componenti(self) -> None:
        cliente = Cliente("Marco", "Neri", "marco@palestra.it", "3334445555")
        avviso = Avviso(cliente, TipoAvviso.SCADENZA, "Certificato in scadenza", "Rinnova entro 14 giorni")
        self.assertFalse(avviso.getStatoLettura())
        avviso.segnaLetto()
        self.assertTrue(avviso.getStatoLettura())

        copia = CopiaBackup("backup_20260501.sqlite", datetime(2026, 5, 1, 23, 0), 4096, Esito.COMPLETATO)
        self.assertEqual(copia.getEsito(), Esito.COMPLETATO)

        # Aggregazione incassi e occupazione tramite stub dedicati
        p1 = Pagamento(cliente, 49.90, "Carta", "Mensile", date(2026, 5, 3), StatoPagamento.COMPLETATO)
        p2 = Pagamento(cliente, 30.10, "Contanti", "PT", date(2026, 5, 18), StatoPagamento.COMPLETATO)
        stat = GestoreStatistiche(
            consultazioneIncassi=_StubIncassi([p1, p2]),
            consultazioneOccupazione=_StubOccupazione(
                {1: {"capienzaMassima": 10, "postiPrenotati": 8}, 2: {"capienzaMassima": 10, "postiPrenotati": 6}}
            ),
        )
        self.assertEqual(stat.reportIncassiMensili(2026, 5), Decimal("80.00"))
        occ = stat.statisticheOccupazione(date(2026, 5, 1), date(2026, 5, 31))
        self.assertEqual(occ["percentualeOccupazioneMedia"], 70.0)

        # Cablaggio completo dei servizi applicativi con archivio stub
        servizi = costruisciServizi(_StubArchivio(), cartellaBackup="data/backups")
        self.assertIsNotNone(servizi.autenticazione)
        self.assertIsNotNone(servizi.statistiche)


if __name__ == "__main__":
    unittest.main()
