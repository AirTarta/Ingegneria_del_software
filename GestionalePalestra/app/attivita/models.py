# Modelli di dominio del package Attivita' (Cap. 5.1 - Figura 22).

from __future__ import annotations

from datetime import date, datetime, time
from enum import Enum

from app.utente.models import Allenatore, Cliente


# Giorni della settimana per la pianificazione dei turni degli allenatori (RF7).
class GiornoSettimana(str, Enum):

    LUNEDI = "LUNEDI"
    MARTEDI = "MARTEDI"
    MERCOLEDI = "MERCOLEDI"
    GIOVEDI = "GIOVEDI"
    VENERDI = "VENERDI"
    SABATO = "SABATO"
    DOMENICA = "DOMENICA"


# Stati della macchina a stati di una Prenotazione lezione (RF14, RF15, Figura 26).
class StatoPrenotazione(str, Enum):

    ANNULLATA = "ANNULLATA"
    CONFERMATA = "CONFERMATA"
    EROGATA = "EROGATA"


# Attivita' sportiva a catalogo con allenatore responsabile e capienza massima (RF6).
class Corso:

    # Inizializza il corso validando allenatore, nome, descrizione e capienza.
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

    # Aggiorna la capienza massima del corso verificando che sia strettamente positiva.
    def impostaCapienza(self, capienza: int) -> None:
        self.setCapienzaMassima(capienza)

    # Getter dei campi del corso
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

    # Setter con validazione: ID >= 0 (no bool), stringhe non vuote per il nome, capienza > 0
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


# Singola sessione a calendario di un Corso con controllo dei posti disponibili (RF13, RF14).
class Lezione:

    # Inizializza la lezione associandola al corso e validando data e ora.
    def __init__(self, corso: Corso, dataOra: datetime) -> None:
        if not isinstance(corso, Corso):
            raise ValueError("La lezione deve essere associata a un Corso valido.")

        self._id: int = 0
        self._corso: Corso = corso
        self._dataOra: datetime = dataOra
        self._postiPrenotati: int = 0

        self.setDataOra(dataOra)

    # Calcola i posti residui tra capienza massima del corso e posti gia' occupati.
    def postiDisponibili(self) -> int:
        return max(0, self._corso.getCapienzaMassima() - self._postiPrenotati)

    # Incrementa di un'unita' i posti occupati se la capienza massima non e' raggiunta.
    def incrementaPostiPrenotati(self) -> None:
        if self.postiDisponibili() <= 0:
            raise ValueError("Lezione al completo: nessun posto disponibile.")
        self.setPostiPrenotati(self._postiPrenotati + 1)

    # Libera un posto nella lezione a seguito di una disdetta.
    def decrementaPostiPrenotati(self) -> None:
        if self._postiPrenotati <= 0:
            raise ValueError("Nessun posto prenotato da liberare per questa lezione.")
        self.setPostiPrenotati(self._postiPrenotati - 1)

    # Getter dei campi della lezione
    def getId(self) -> int:
        return self._id

    def getCorso(self) -> Corso:
        return self._corso

    def getDataOra(self) -> datetime:
        return self._dataOra

    def getPostiPrenotati(self) -> int:
        return self._postiPrenotati

    # Setter con validazione dei campi della lezione
    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo della lezione deve essere un intero non negativo.")
        self._id = id

    def setDataOra(self, dataOra: datetime) -> None:
        if not isinstance(dataOra, datetime):
            raise ValueError("La data e ora della lezione devono essere un oggetto datetime valido.")
        self._dataOra = dataOra

    # Vincola i posti prenotati nell'intervallo [0, capienzaMassima] del corso associato.
    def setPostiPrenotati(self, postiPrenotati: int) -> None:
        if not isinstance(postiPrenotati, int) or isinstance(postiPrenotati, bool) or postiPrenotati < 0:
            raise ValueError("Il numero di posti prenotati non puo' essere negativo.")
        if postiPrenotati > self._corso.getCapienzaMassima():
            raise ValueError("Il numero di posti prenotati non puo' superare la capienza massima del corso.")
        self._postiPrenotati = postiPrenotati


# Prenotazione di un posto effettuata da un Cliente per una Lezione (RF14, RF15, Figura 26).
class Prenotazione:

    # Crea la prenotazione in stato iniziale CONFERMATA alla data odierna.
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

    # Imposta lo stato a CONFERMATA (vietato se la prenotazione e' gia' ANNULLATA).
    def conferma(self) -> None:
        if self._stato == StatoPrenotazione.ANNULLATA:
            raise ValueError("Una prenotazione annullata non puo' essere riconfermata.")
        self.setStato(StatoPrenotazione.CONFERMATA)

    # Annulla una prenotazione confermata portandola nello stato ANNULLATA.
    def annulla(self) -> None:
        if self._stato != StatoPrenotazione.CONFERMATA:
            raise ValueError("Soltanto una prenotazione confermata puo' essere annullata.")
        self.setStato(StatoPrenotazione.ANNULLATA)

    # Contrassegna una prenotazione confermata come EROGATA al termine della lezione (Figura 26).
    def segnaErogata(self) -> None:
        if self._stato != StatoPrenotazione.CONFERMATA:
            raise ValueError("Soltanto una prenotazione confermata puo' passare allo stato EROGATA.")
        self.setStato(StatoPrenotazione.EROGATA)

    # Getter dei campi della prenotazione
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

    # Setter con validazione di ID, data e stato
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


# Piano di esercizi personalizzato assegnato da un Allenatore a un Cliente (RF16, RF17).
class SchedaAllenamento:

    # Inizializza la scheda alla data odierna validando cliente, allenatore, esercizi e durata.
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

    # Aggiorna esercizi e durata in settimane validando entrambi prima della modifica.
    def aggiornaProgramma(self, esercizi: str, durataSettimane: int) -> None:
        if not isinstance(esercizi, str) or not esercizi.strip():
            raise ValueError("L'elenco degli esercizi della scheda non puo' essere vuoto.")
        if not isinstance(durataSettimane, int) or isinstance(durataSettimane, bool) or durataSettimane <= 0:
            raise ValueError("La durata della scheda in settimane deve essere un intero positivo.")
        self.setEsercizi(esercizi)
        self.setDurataSettimane(durataSettimane)

    # Getter dei campi della scheda di allenamento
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

    # Setter con validazione: ID >= 0, durata > 0 (no bool), esercizi non vuoti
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


# Disponibilita' e mansione settimanale pianificata per un Allenatore (RF7, RF18).
class Turno:

    # Inizializza il turno verificando allenatore, giorno, coerenza oraria (inizio < fine) e mansione.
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

    # Verifica che l'orario di fine turno sia strettamente successivo all'orario di inizio.
    def orarioValido(self) -> bool:
        return isinstance(self._oraInizio, time) and isinstance(self._oraFine, time) and (
            self._oraInizio < self._oraFine
        )

    # Getter dei campi del turno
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

    # Setter con validazione dei vincoli su ID, giorno, intervallo orario e mansione
    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo del turno deve essere un intero non negativo.")
        self._id = id

    def setGiorno(self, giorno: GiornoSettimana) -> None:
        if not isinstance(giorno, GiornoSettimana):
            raise ValueError("Il giorno della settimana specificato non e' valido.")
        self._giorno = giorno

    # Garantisce che il nuovo inizio preceda l'ora di fine gia' impostata.
    def setOraInizio(self, oraInizio: time) -> None:
        if not isinstance(oraInizio, time):
            raise ValueError("L'orario di inizio turno deve essere un oggetto time valido.")
        if hasattr(self, "_oraFine") and oraInizio >= self._oraFine:
            raise ValueError("L'orario di inizio deve precedere l'orario di fine turno.")
        self._oraInizio = oraInizio

    # Garantisce che la nuova fine sia successiva all'ora di inizio corrente.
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
