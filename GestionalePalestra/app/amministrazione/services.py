"""Servizi applicativi del package Amministrazione: GestoreAbbonamenti e GestorePagamenti."""

from __future__ import annotations

from datetime import date
from typing import Any, Mapping, Optional

from app.amministrazione.models import (
    PDF,
    Abbonamento,
    Pagamento,
    Sospensione,
    TipologiaAbbonamento,
)
from app.interfaces.amministrazione_interfaces import (
    IAbbonamenti,
    IConsultazioneIncassi,
    IPagamenti,
    IScadenzeAbbonamenti,
)
from app.interfaces.i_archivio import IArchivio
from app.interfaces.utente_interfaces import IConsultazioneProfili


class GestoreAbbonamenti(IAbbonamenti, IScadenzeAbbonamenti):
    """Gestisce il catalogo tipologie, le sottoscrizioni, le proroghe e le sospensioni (RF5, RF9, RF10, RF11, RF21)."""

    def __init__(self, archivio: IArchivio) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio

    # --- CRUD TipologiaAbbonamento (RF5) ---

    def creaTipologiaAbbonamento(
        self,
        nomeTipologia: str,
        durataGiorni: int,
        prezzo: float,
    ) -> TipologiaAbbonamento:
        """RF5. Crea una tipologia con nome valido, durata positiva e prezzo non negativo."""
        _ = TipologiaAbbonamento(
            nomeTipologia=nomeTipologia,
            durataGiorni=durataGiorni,
            prezzo=prezzo,
        )
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def modificaTipologiaAbbonamento(
        self,
        idTipologia: int,
        nomeTipologia: str,
        durataGiorni: int,
        prezzo: float,
    ) -> TipologiaAbbonamento:
        """RF5. Valida e aggiorna la tipologia esistente senza riscrivere gli abbonamenti gia' stipulati."""
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        _ = TipologiaAbbonamento(
            nomeTipologia=nomeTipologia,
            durataGiorni=durataGiorni,
            prezzo=prezzo,
        )
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def eliminaTipologiaAbbonamento(self, idTipologia: int) -> bool:
        """RF5. Elimina la tipologia solo se esiste e nessun abbonamento vi fa riferimento."""
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaTipologiaAbbonamento(self, idTipologia: int) -> Optional[TipologiaAbbonamento]:
        """RF5. Restituisce la tipologia richiesta, oppure None se assente."""
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def elencaTipologieAbbonamento(self) -> list[TipologiaAbbonamento]:
        """RF5. Elenca il catalogo completo delle tipologie di abbonamento."""
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # --- Attivazione, rinnovo, modifica e consultazione Abbonamento (RF9, RF10, RF11) ---

    def attivaAbbonamento(self, idCliente: int, idTipologia: int, dataInizio: date) -> Abbonamento:
        """RF10. Crea e salva l'abbonamento per il cliente registrato calcolando la scadenza dalla tipologia."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        if not isinstance(dataInizio, date):
            raise ValueError("La data di inizio deve essere un oggetto date valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def rinnovaAbbonamento(self, idAbbonamento: int, idTipologia: int) -> Abbonamento:
        """RF10. Registra un nuovo periodo per il cliente secondo la tipologia selezionata."""
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def prorogaAbbonamento(self, idAbbonamento: int, mesi: int) -> Abbonamento:
        """RF9. Aggiunge un numero positivo di mesi alla scadenza di un abbonamento attivo."""
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(mesi, int) or isinstance(mesi, bool) or mesi <= 0:
            raise ValueError("Il numero di mesi da aggiungere deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def cambiaTipologiaAbbonamento(self, idAbbonamento: int, idNuovaTipologia: int) -> Abbonamento:
        """RF9. Applica la nuova tipologia (es. passaggio ad annuale) e ricalcola la scadenza."""
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(idNuovaTipologia, int) or idNuovaTipologia <= 0:
            raise ValueError("L'identificativo della nuova tipologia deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def annullaAbbonamento(self, idAbbonamento: int) -> Abbonamento:
        """RF9. Registra lo stato ANNULLATO mantenendo lo storico dell'abbonamento."""
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaAbbonamento(self, idAbbonamento: int) -> Optional[Abbonamento]:
        """RF11. Recupera l'abbonamento con stato e scadenza, oppure None se assente."""
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def cercaAbbonamenti(self, idCliente: int) -> list[Abbonamento]:
        """RF11. Restituisce gli abbonamenti associati al cliente o una lista vuota."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # --- Sospensioni manuali e automatiche (RF9, RF21) ---

    def valutaIdoneitaEPeriodo(self, idAbbonamento: int, inizio: date, fine: date) -> bool:
        """Verifica che l'abbonamento sia attivo e che il periodo sia valido e compatibile."""
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            return False
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            return False
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def sospendi(self, idAbbonamento: int, inizio: date, fine: date, causale: str) -> Sospensione:
        """RF9. Registra la sospensione e aggiorna stato e scadenza nella stessa transazione."""
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(inizio, date) or not isinstance(fine, date):
            raise ValueError("Le date di inizio e fine sospensione sono obbligatorie.")
        if fine < inizio:
            raise ValueError("La data di fine sospensione non puo' precedere la data di inizio.")
        if not isinstance(causale, str) or not causale.strip():
            raise ValueError("La causale della sospensione e' obbligatoria.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def aggiornaPerScadenze(
        self,
        idCliente: int,
        oggi: date,
        scadenzaCertificato: Optional[date],
    ) -> None:
        """RF21. Aggiorna gli abbonamenti scaduti e applica la sospensione medica dopo 7 giorni di scadenza."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(oggi, date):
            raise ValueError("La data di controllo deve essere un oggetto date valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def rimuoviSospensioneMedica(self, idCliente: int) -> None:
        """RF21. Rimuove la sola sospensione per certificato scaduto e ricalcola lo stato dell'abbonamento."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")


class GestorePagamenti(IPagamenti, IConsultazioneIncassi):
    """Gestisce la validazione e registrazione dei pagamenti, lo storico e le ricevute (RF8, RF12, RF19)."""

    def __init__(
        self,
        archivio: IArchivio,
        consultazioneProfili: Optional[IConsultazioneProfili] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._consultazioneProfili: Optional[IConsultazioneProfili] = consultazioneProfili

    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        """Collega il contratto IConsultazioneProfili richiesto dal componente (Figura 28)."""
        self._consultazioneProfili = consultazioneProfili

    def validaDatiPagamento(self, dati: Mapping[str, Any]) -> bool:
        """Verifica la presenza dei campi obbligatori e la positivita' dell'importo da saldare (RF12)."""
        if not isinstance(dati, Mapping):
            return False

        id_cliente = dati.get("idCliente")
        importo = dati.get("importo")
        metodo = dati.get("metodoPagamento")
        causale = dati.get("causale")
        data_pag = dati.get("dataPagamento", date.today())

        if not isinstance(id_cliente, int) or isinstance(id_cliente, bool) or id_cliente <= 0:
            return False
        if not isinstance(importo, (int, float)) or isinstance(importo, bool) or float(importo) <= 0.0:
            return False
        if not isinstance(metodo, str) or not metodo.strip():
            return False
        if not isinstance(causale, str) or not causale.strip():
            return False
        if not isinstance(data_pag, date):
            return False
        return True

    def registraPagamento(self, dati: Mapping[str, Any]) -> Pagamento:
        """RF12. Verifica l'esito e registra la transazione di pagamento confermata."""
        if not self.validaDatiPagamento(dati):
            raise ValueError("Dati di pagamento incompleti o importo non valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def storicoCronologico(self, idCliente: int) -> list[Pagamento]:
        """RF19. Restituisce lo storico dei pagamenti ordinato cronologicamente."""
        if not isinstance(idCliente, int) or isinstance(idCliente, bool) or idCliente < 0:
            raise ValueError("L'identificativo del cliente non e' valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaIncassiCompletati(self, inizio: date, fine: date) -> list[Pagamento]:
        """Restituisce gli incassi con stato COMPLETATO nell'intervallo specificato."""
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per la consultazione incassi non valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def componiRicevuta(self, idPagamento: int) -> PDF:
        """RF8. Compone dinamicamente la ricevuta fiscale dai dati del pagamento e del cliente."""
        if not isinstance(idPagamento, int) or idPagamento <= 0:
            raise ValueError("L'identificativo del pagamento deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")
