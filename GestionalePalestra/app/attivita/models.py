"""Modelli di dominio del package Attivita' (Cap. 5.1 - Figura 22)."""

from __future__ import annotations

from datetime import date, datetime, time
from enum import Enum

from app.utente.models import Allenatore, Cliente


class GiornoSettimana(str, Enum):
    """Giorni della settimana per la pianificazione dei turni degli allenatori (RF7)."""

    LUNEDI = "LUNEDI"
    MARTEDI = "MARTEDI"
    MERCOLEDI = "MERCOLEDI"
    GIOVEDI = "GIOVEDI"
    VENERDI = "VENERDI"
    SABATO = "SABATO"
    DOMENICA = "DOMENICA"


class StatoPrenotazione(str, Enum):
    """Stati della macchina a stati di una Prenotazione lezione (RF14, RF15, Figura 26)."""

    ANNULLATA = "ANNULLATA"
    CONFERMATA = "CONFERMATA"
    EROGATA = "EROGATA"


class Corso:
    """Attivita' sportiva a catalogo caratterizzata da allenatore responsabile e capienza massima (RF6)."""

    def __init__(
        self,
        allenatore: Allenatore,
        nomeCorso: str,
        descrizione: str,
        capienzaMassima: int,
    ) -> None:
        if not isinstance(allenatore, Allenatore):
            raise ValueError("Il corso richiede un Allenatore responsabile valido.")

        self._id: int = 0
        self._allenatore: Allenatore = allenatore
        self._nomeCorso: str = ""
        self._descrizione: str = ""
        self._capienzaMassima: int = 1

        self.setNomeCorso(nomeCorso)
        self.setDescrizione(descrizione)
        self.setCapienzaMassima(capienzaMassima)

    def impostaCapienza(self, capienza: int) -> None:
        """Aggiorna la capienza massima del corso verificando che sia strettamente positiva."""
        self.setCapienzaMassima(capienza)

    def getId(self) -> int:
        return self._id

    def getAllenatore(self) -> Allenatore:
        return self._allenatore

    def getNomeCorso(self) -> str:
        return self._nomeCorso

    def getDescrizione(self) -> str:
        return self._descrizione

    def getCapienzaMassima(self) -> int:
        return self._capienzaMassima

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo del corso deve essere un intero non negativo.")
        self._id = id

    def setAllenatore(self, allenatore: Allenatore) -> None:
        if not isinstance(allenatore, Allenatore):
            raise ValueError("Il corso richiede un Allenatore responsabile valido.")
        self._allenatore = allenatore

    def setNomeCorso(self, nomeCorso: str) -> None:
        if not isinstance(nomeCorso, str) or not nomeCorso.strip():
            raise ValueError("Il nome del corso e' obbligatorio.")
        self._nomeCorso = nomeCorso.strip()

    def setDescrizione(self, descrizione: str) -> None:
        if not isinstance(descrizione, str):
            raise ValueError("La descrizione del corso deve essere una stringa.")
        self._descrizione = descrizione.strip()

    def setCapienzaMassima(self, capienzaMassima: int) -> None:
        if not isinstance(capienzaMassima, int) or isinstance(capienzaMassima, bool) or capienzaMassima <= 0:
            raise ValueError("La capienza massima del corso deve essere un intero positivo.")
        self._capienzaMassima = capienzaMassima


class Lezione:
    """Singola sessione a calendario di un Corso con controllo dei posti disponibili (RF13, RF14)."""

    def __init__(self, corso: Corso, dataOra: datetime) -> None:
        if not isinstance(corso, Corso):
            raise ValueError("La lezione deve essere associata a un Corso valido.")

        self._id: int = 0
        self._corso: Corso = corso
        self._dataOra: datetime = dataOra
        self._postiPrenotati: int = 0

        self.setDataOra(dataOra)

    def postiDisponibili(self) -> int:
        """Calcola la differenza tra la capienza massima del corso e i posti gia' occupati."""
        return max(0, self._corso.getCapienzaMassima() - self._postiPrenotati)

    def incrementaPostiPrenotati(self) -> None:
        """Incrementa di un'unita' i posti occupati se la capienza massima non e' stata raggiunta."""
        if self.postiDisponibili() <= 0:
            raise ValueError("Lezione al completo: nessun posto disponibile.")
        self.setPostiPrenotati(self._postiPrenotati + 1)

    def decrementaPostiPrenotati(self) -> None:
        """Libera un posto nella lezione a seguito di una disdetta."""
        if self._postiPrenotati <= 0:
            raise ValueError("Nessun posto prenotato da liberare per questa lezione.")
        self.setPostiPrenotati(self._postiPrenotati - 1)

    def getId(self) -> int:
        return self._id

    def getCorso(self) -> Corso:
        return self._corso

    def getDataOra(self) -> datetime:
        return self._dataOra

    def getPostiPrenotati(self) -> int:
        return self._postiPrenotati

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo della lezione deve essere un intero non negativo.")
        self._id = id

    def setDataOra(self, dataOra: datetime) -> None:
        if not isinstance(dataOra, datetime):
            raise ValueError("La data e ora della lezione devono essere un oggetto datetime valido.")
        self._dataOra = dataOra

    def setPostiPrenotati(self, postiPrenotati: int) -> None:
        if not isinstance(postiPrenotati, int) or isinstance(postiPrenotati, bool) or postiPrenotati < 0:
            raise ValueError("Il numero di posti prenotati non puo' essere negativo.")
        if postiPrenotati > self._corso.getCapienzaMassima():
            raise ValueError("Il numero di posti prenotati non puo' superare la capienza massima del corso.")
        self._postiPrenotati = postiPrenotati


class Prenotazione:
    """Prenotazione di un posto effettuata da un Cliente per una specifica Lezione (RF14, RF15, Figura 26)."""

    def __init__(self, cliente: Cliente, lezione: Lezione) -> None:
        if not isinstance(cliente, Cliente):
            raise ValueError("La prenotazione richiede un profilo Cliente valido.")
        if not isinstance(lezione, Lezione):
            raise ValueError("La prenotazione richiede una Lezione valida.")

        self._id: int = 0
        self._cliente: Cliente = cliente
        self._lezione: Lezione = lezione
        self._dataPrenotazione: date = date.today()
        self._stato: StatoPrenotazione = StatoPrenotazione.CONFERMATA

    def conferma(self) -> None:
        """Imposta lo stato della prenotazione a CONFERMATA."""
        if self._stato == StatoPrenotazione.ANNULLATA:
            raise ValueError("Una prenotazione annullata non puo' essere riconfermata.")
        self.setStato(StatoPrenotazione.CONFERMATA)

    def annulla(self) -> None:
        """Consente la disdetta di una prenotazione confermata portandola nello stato ANNULLATA."""
        if self._stato != StatoPrenotazione.CONFERMATA:
            raise ValueError("Soltanto una prenotazione confermata puo' essere annullata.")
        self.setStato(StatoPrenotazione.ANNULLATA)

    def segnaErogata(self) -> None:
        """Contrassegna la prenotazione come EROGATA al termine della lezione (Figura 26)."""
        if self._stato != StatoPrenotazione.CONFERMATA:
            raise ValueError("Soltanto una prenotazione confermata puo' passare allo stato EROGATA.")
        self.setStato(StatoPrenotazione.EROGATA)

    def getId(self) -> int:
        return self._id

    def getCliente(self) -> Cliente:
        return self._cliente

    def getLezione(self) -> Lezione:
        return self._lezione

    def getDataPrenotazione(self) -> date:
        return self._dataPrenotazione

    def getStato(self) -> StatoPrenotazione:
        return self._stato

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo della prenotazione deve essere un intero non negativo.")
        self._id = id

    def setDataPrenotazione(self, dataPrenotazione: date) -> None:
        if not isinstance(dataPrenotazione, date):
            raise ValueError("La data di prenotazione deve essere un oggetto date valido.")
        self._dataPrenotazione = dataPrenotazione

    def setStato(self, stato: StatoPrenotazione) -> None:
        if not isinstance(stato, StatoPrenotazione):
            raise ValueError("Lo stato della prenotazione specificato non e' valido.")
        self._stato = stato


class SchedaAllenamento:
    """Piano di esercizi personalizzato assegnato da un Allenatore a un Cliente (RF16, RF17)."""

    def __init__(
        self,
        cliente: Cliente,
        allenatore: Allenatore,
        esercizi: str,
        durataSettimane: int,
    ) -> None:
        if not isinstance(cliente, Cliente):
            raise ValueError("La scheda di allenamento richiede un profilo Cliente valido.")
        if not isinstance(allenatore, Allenatore):
            raise ValueError("La scheda di allenamento richiede un profilo Allenatore valido.")

        self._id: int = 0
        self._cliente: Cliente = cliente
        self._allenatore: Allenatore = allenatore
        self._dataCreazione: date = date.today()
        self._esercizi: str = ""
        self._durataSettimane: int = 1

        self.setEsercizi(esercizi)
        self.setDurataSettimane(durataSettimane)

    def aggiornaProgramma(self, esercizi: str, durataSettimane: int) -> None:
        """Aggiorna la lista degli esercizi e la durata in settimane validando entrambi i parametri."""
        if not isinstance(esercizi, str) or not esercizi.strip():
            raise ValueError("L'elenco degli esercizi della scheda non puo' essere vuoto.")
        if not isinstance(durataSettimane, int) or isinstance(durataSettimane, bool) or durataSettimane <= 0:
            raise ValueError("La durata della scheda in settimane deve essere un intero positivo.")
        self.setEsercizi(esercizi)
        self.setDurataSettimane(durataSettimane)

    def getId(self) -> int:
        return self._id

    def getCliente(self) -> Cliente:
        return self._cliente

    def getAllenatore(self) -> Allenatore:
        return self._allenatore

    def getDataCreazione(self) -> date:
        return self._dataCreazione

    def getDurataSettimane(self) -> int:
        return self._durataSettimane

    def getEsercizi(self) -> str:
        return self._esercizi

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo della scheda deve essere un intero non negativo.")
        self._id = id

    def setAllenatore(self, allenatore: Allenatore) -> None:
        if not isinstance(allenatore, Allenatore):
            raise ValueError("L'allenatore assegnato alla scheda non e' valido.")
        self._allenatore = allenatore

    def setDataCreazione(self, dataCreazione: date) -> None:
        if not isinstance(dataCreazione, date):
            raise ValueError("La data di creazione della scheda deve essere un oggetto date valido.")
        self._dataCreazione = dataCreazione

    def setDurataSettimane(self, durataSettimane: int) -> None:
        if not isinstance(durataSettimane, int) or isinstance(durataSettimane, bool) or durataSettimane <= 0:
            raise ValueError("La durata della scheda in settimane deve essere un intero positivo.")
        self._durataSettimane = durataSettimane

    def setEsercizi(self, esercizi: str) -> None:
        if not isinstance(esercizi, str) or not esercizi.strip():
            raise ValueError("L'elenco degli esercizi della scheda non puo' essere vuoto.")
        self._esercizi = esercizi.strip()


class Turno:
    """Disponibilita' e mansione settimanale pianificata per un Allenatore (RF7, RF18)."""

    def __init__(
        self,
        allenatore: Allenatore,
        giorno: GiornoSettimana,
        oraInizio: time,
        oraFine: time,
        mansione: str,
    ) -> None:
        if not isinstance(allenatore, Allenatore):
            raise ValueError("Il turno richiede un profilo Allenatore valido.")
        if not isinstance(oraInizio, time) or not isinstance(oraFine, time):
            raise ValueError("Gli orari di inizio e fine turno devono essere oggetti time validi.")

        self._id: int = 0
        self._allenatore: Allenatore = allenatore
        self._giorno: GiornoSettimana = giorno
        self._oraInizio: time = oraInizio
        self._oraFine: time = oraFine
        self._mansione: str = ""

        self.setGiorno(giorno)
        if not self.orarioValido():
            raise ValueError("L'orario di fine turno deve essere successivo all'orario di inizio.")
        self.setMansione(mansione)

    def orarioValido(self) -> bool:
        """Verifica che l'orario di fine turno sia strettamente successivo all'orario di inizio."""
        return isinstance(self._oraInizio, time) and isinstance(self._oraFine, time) and (
            self._oraInizio < self._oraFine
        )

    def getId(self) -> int:
        return self._id

    def getAllenatore(self) -> Allenatore:
        return self._allenatore

    def getGiorno(self) -> GiornoSettimana:
        return self._giorno

    def getOraInizio(self) -> time:
        return self._oraInizio

    def getOraFine(self) -> time:
        return self._oraFine

    def getMansione(self) -> str:
        return self._mansione

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo del turno deve essere un intero non negativo.")
        self._id = id

    def setGiorno(self, giorno: GiornoSettimana) -> None:
        if not isinstance(giorno, GiornoSettimana):
            raise ValueError("Il giorno della settimana specificato non e' valido.")
        self._giorno = giorno

    def setOraInizio(self, oraInizio: time) -> None:
        if not isinstance(oraInizio, time):
            raise ValueError("L'orario di inizio turno deve essere un oggetto time valido.")
        if hasattr(self, "_oraFine") and oraInizio >= self._oraFine:
            raise ValueError("L'orario di inizio deve precedere l'orario di fine turno.")
        self._oraInizio = oraInizio

    def setOraFine(self, oraFine: time) -> None:
        if not isinstance(oraFine, time):
            raise ValueError("L'orario di fine turno deve essere un oggetto time valido.")
        if oraFine <= self._oraInizio:
            raise ValueError("L'orario di fine deve essere successivo all'orario di inizio turno.")
        self._oraFine = oraFine

    def setMansione(self, mansione: str) -> None:
        if not isinstance(mansione, str) or not mansione.strip():
            raise ValueError("La mansione del turno (es. Sala pesi, Corso) e' obbligatoria.")
        self._mansione = mansione.strip()
