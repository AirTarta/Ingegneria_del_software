# Servizi applicativi del package Amministrazione: GestoreAbbonamenti e GestorePagamenti.

from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Any, Mapping, Optional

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

if TYPE_CHECKING:
    from app.utente.services import GestoreAutenticazione


# Gestisce il catalogo tipologie, le sottoscrizioni, le proroghe e le sospensioni (RF5, RF9, RF10, RF11, RF21).
class GestoreAbbonamenti(IAbbonamenti, IScadenzeAbbonamenti):

    # Inizializza il gestore associando il riferimento obbligatorio all'archivio e l'autenticazione opzionale.
    def __init__(
        self,
        archivio: IArchivio,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Collega il gestore autenticazione per la verifica dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # --- CRUD TipologiaAbbonamento (RF5) ---

    # RF5. Crea una tipologia con nome valido, durata positiva e prezzo non negativo.
    def creaTipologiaAbbonamento(
        self,
        nomeTipologia: str,
        durataGiorni: int,
        prezzo: float,
    ) -> TipologiaAbbonamento:
        _ = TipologiaAbbonamento(
            nomeTipologia=nomeTipologia,
            durataGiorni=durataGiorni,
            prezzo=prezzo,
        )
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF5. Valida e aggiorna la tipologia esistente senza riscrivere gli abbonamenti gia' stipulati.
    def modificaTipologiaAbbonamento(
        self,
        idTipologia: int,
        nomeTipologia: str,
        durataGiorni: int,
        prezzo: float,
    ) -> TipologiaAbbonamento:
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        _ = TipologiaAbbonamento(
            nomeTipologia=nomeTipologia,
            durataGiorni=durataGiorni,
            prezzo=prezzo,
        )
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF5. Elimina la tipologia solo se esiste e nessun abbonamento vi fa riferimento.
    def eliminaTipologiaAbbonamento(self, idTipologia: int) -> bool:
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF5. Restituisce la tipologia richiesta, oppure None se assente.
    def consultaTipologiaAbbonamento(self, idTipologia: int) -> Optional[TipologiaAbbonamento]:
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF5. Elenca il catalogo completo delle tipologie di abbonamento.
    def elencaTipologieAbbonamento(self) -> list[TipologiaAbbonamento]:
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # --- Attivazione, rinnovo, modifica e consultazione Abbonamento (RF9, RF10, RF11) ---

    # RF10. Crea e salva l'abbonamento per il cliente registrato calcolando la scadenza dalla tipologia.
    def attivaAbbonamento(self, idCliente: int, idTipologia: int, dataInizio: date) -> Abbonamento:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        if not isinstance(dataInizio, date):
            raise ValueError("La data di inizio deve essere un oggetto date valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF10. Registra un nuovo periodo per il cliente secondo la tipologia selezionata.
    def rinnovaAbbonamento(self, idAbbonamento: int, idTipologia: int) -> Abbonamento:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF9. Aggiunge un numero positivo di mesi alla scadenza di un abbonamento attivo.
    def prorogaAbbonamento(self, idAbbonamento: int, mesi: int) -> Abbonamento:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(mesi, int) or isinstance(mesi, bool) or mesi <= 0:
            raise ValueError("Il numero di mesi da aggiungere deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF9. Applica la nuova tipologia (es. passaggio ad annuale) e ricalcola la scadenza.
    def cambiaTipologiaAbbonamento(self, idAbbonamento: int, idNuovaTipologia: int) -> Abbonamento:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(idNuovaTipologia, int) or idNuovaTipologia <= 0:
            raise ValueError("L'identificativo della nuova tipologia deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF9. Registra lo stato ANNULLATO mantenendo lo storico dell'abbonamento.
    def annullaAbbonamento(self, idAbbonamento: int) -> Abbonamento:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF11. Recupera l'abbonamento con stato e scadenza, oppure None se assente.
    def consultaAbbonamento(self, idAbbonamento: int) -> Optional[Abbonamento]:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF11. Restituisce gli abbonamenti associati al cliente o una lista vuota.
    def cercaAbbonamenti(self, idCliente: int) -> list[Abbonamento]:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # --- Sospensioni manuali e automatiche (RF9, RF21) ---

    # Verifica che l'abbonamento sia attivo e che il periodo sia valido e compatibile.
    def valutaIdoneitaEPeriodo(self, idAbbonamento: int, inizio: date, fine: date) -> bool:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            return False
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            return False
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF9. Registra la sospensione e aggiorna stato e scadenza nella stessa transazione.
    def sospendi(self, idAbbonamento: int, inizio: date, fine: date, causale: str) -> Sospensione:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(inizio, date) or not isinstance(fine, date):
            raise ValueError("Le date di inizio e fine sospensione sono obbligatorie.")
        if fine < inizio:
            raise ValueError("La data di fine sospensione non puo' precedere la data di inizio.")
        if not isinstance(causale, str) or not causale.strip():
            raise ValueError("La causale della sospensione e' obbligatoria.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF21. Aggiorna gli abbonamenti scaduti e applica la sospensione medica dopo 7 giorni di scadenza.
    def aggiornaPerScadenze(
        self,
        idCliente: int,
        oggi: date,
        scadenzaCertificato: Optional[date],
    ) -> None:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(oggi, date):
            raise ValueError("La data di controllo deve essere un oggetto date valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF21. Rimuove la sola sospensione per certificato scaduto e ricalcola lo stato dell'abbonamento.
    def rimuoviSospensioneMedica(self, idCliente: int) -> None:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")


# Gestisce la validazione e registrazione dei pagamenti, lo storico e le ricevute (RF8, RF12, RF19).
class GestorePagamenti(IPagamenti, IConsultazioneIncassi):

    # Inizializza il gestore con archivio obbligatorio, consultazione profili e autenticazione opzionali.
    def __init__(
        self,
        archivio: IArchivio,
        consultazioneProfili: Optional[IConsultazioneProfili] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._consultazioneProfili: Optional[IConsultazioneProfili] = consultazioneProfili
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Collega il contratto IConsultazioneProfili richiesto dal componente (Figura 28).
    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        self._consultazioneProfili = consultazioneProfili

    # Collega il gestore autenticazione per la verifica dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Verifica la presenza dei campi obbligatori e la positivita' dell'importo da saldare (RF12).
    def validaDatiPagamento(self, dati: Mapping[str, Any]) -> bool:
        if not isinstance(dati, Mapping):
            return False

        # Estrazione dei campi obbligatori (dataPagamento predefinita a oggi se assente)
        id_cliente = dati.get("idCliente")
        importo = dati.get("importo")
        metodo = dati.get("metodoPagamento")
        causale = dati.get("causale")
        data_pag = dati.get("dataPagamento", date.today())

        # Controllo tipi, positivita' di idCliente e importo, e non vuotezza di metodo e causale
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

    # RF12. Verifica l'esito e registra la transazione di pagamento confermata.
    def registraPagamento(self, dati: Mapping[str, Any]) -> Pagamento:
        if not self.validaDatiPagamento(dati):
            raise ValueError("Dati di pagamento incompleti o importo non valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF19. Restituisce lo storico dei pagamenti ordinato cronologicamente.
    def storicoCronologico(self, idCliente: int) -> list[Pagamento]:
        if not isinstance(idCliente, int) or isinstance(idCliente, bool) or idCliente < 0:
            raise ValueError("L'identificativo del cliente non e' valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # Restituisce gli incassi con stato COMPLETATO nell'intervallo specificato.
    def consultaIncassiCompletati(self, inizio: date, fine: date) -> list[Pagamento]:
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per la consultazione incassi non valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF8. Compone dinamicamente la ricevuta fiscale dai dati del pagamento e del cliente.
    def componiRicevuta(self, idPagamento: int) -> PDF:
        if not isinstance(idPagamento, int) or idPagamento <= 0:
            raise ValueError("L'identificativo del pagamento deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")
