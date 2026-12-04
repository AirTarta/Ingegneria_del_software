# Interfacce fornite e richieste dal componente Attività.

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping, Optional

if TYPE_CHECKING:
    from app.attivita.models import Corso, Prenotazione, SchedaAllenamento, Turno


# Servizio di gestione corsi e turni fornito da GestoreCorsiTurni.
class ICorsiTurni(ABC):

    # RF6. Crea o modifica il corso verificando l'allenatore e la capienza rispetto alle prenotazioni.
    @abstractmethod
    def salvaCorso(self, corso: Corso, idAllenatore: int) -> Corso:
        pass

    # RF6. Recupera il corso con orari, allenatore e capienza.
    @abstractmethod
    def consultaCorso(self, idCorso: int) -> Corso:
        pass

    # RF6. Elimina il corso nel rispetto dei vincoli sulle lezioni e prenotazioni associate.
    @abstractmethod
    def eliminaCorso(self, idCorso: int) -> bool:
        pass

    # RF7. Crea o modifica un turno controllando gli orari e le sovrapposizioni.
    @abstractmethod
    def salvaTurno(self, idAllenatore: int, turno: Turno) -> Turno:
        pass

    # RF7. Recupera il turno programmato e le relative mansioni.
    @abstractmethod
    def consultaTurno(self, idTurno: int) -> Turno:
        pass

    # RF7. Rimuove il turno dalla pianificazione.
    @abstractmethod
    def eliminaTurno(self, idTurno: int) -> bool:
        pass


# Servizio di prenotazione e disdetta lezioni fornito da GestorePrenotazioni.
class IPrenotazioni(ABC):

    # RF14. Verifica duplicati e capienza e registra il posto nella stessa transazione.
    @abstractmethod
    def prenotaLezione(self, idCliente: int, idLezione: int) -> Prenotazione:
        pass

    # RF15. Annulla una prenotazione confermata liberando il posto nella lezione.
    @abstractmethod
    def disdiciPrenotazione(self, idPrenotazione: int) -> None:
        pass


# Contratto di collaborazione per i dati di occupazione delle lezioni.
class IConsultazioneOccupazione(ABC):

    # Restituisce lezioni, capienza e prenotazioni confermate nel periodo per le statistiche.
    @abstractmethod
    def consultaOccupazione(self, inizio: date, fine: date) -> Mapping[int, Any]:
        pass


# Servizio di gestione delle schede di allenamento fornito da GestoreSchede.
class ISchede(ABC):

    # RF16. L'allenatore autorizzato crea o aggiorna la scheda del cliente (durata in settimane).
    @abstractmethod
    def creaOAggiornaScheda(
        self,
        idCliente: int,
        esercizi: str,
        durata: int,
        idAllenatore: Optional[int] = None,
    ) -> SchedaAllenamento:
        pass
