"""Interfacce fornite e richieste dal componente Attivita'."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping, Optional

if TYPE_CHECKING:
    from app.attivita.models import Corso, Prenotazione, SchedaAllenamento, Turno


class ICorsiTurni(ABC):
    """Servizio di gestione corsi e turni fornito da GestoreCorsiTurni."""

    @abstractmethod
    def salvaCorso(self, corso: Corso, idAllenatore: int) -> Corso:
        """RF6. Crea o modifica il corso verificando l'allenatore e la capienza rispetto alle prenotazioni."""

    @abstractmethod
    def consultaCorso(self, idCorso: int) -> Corso:
        """RF6. Recupera il corso con orari, allenatore e capienza."""

    @abstractmethod
    def eliminaCorso(self, idCorso: int) -> bool:
        """RF6. Elimina il corso nel rispetto dei vincoli sulle lezioni e prenotazioni associate."""

    @abstractmethod
    def salvaTurno(self, idAllenatore: int, turno: Turno) -> Turno:
        """RF7. Crea o modifica un turno controllando gli orari e le sovrapposizioni."""

    @abstractmethod
    def consultaTurno(self, idTurno: int) -> Turno:
        """RF7. Recupera il turno programmato e le relative mansioni."""

    @abstractmethod
    def eliminaTurno(self, idTurno: int) -> bool:
        """RF7. Rimuove il turno dalla pianificazione."""


class IPrenotazioni(ABC):
    """Servizio di prenotazione e disdetta lezioni fornito da GestorePrenotazioni."""

    @abstractmethod
    def prenotaLezione(self, idCliente: int, idLezione: int) -> Prenotazione:
        """RF14. Verifica duplicati e capienza e registra il posto nella stessa transazione."""

    @abstractmethod
    def disdiciPrenotazione(self, idPrenotazione: int) -> None:
        """RF15. Annulla una prenotazione confermata liberando il posto nella lezione."""


class IConsultazioneOccupazione(ABC):
    """Contratto di collaborazione per i dati di occupazione delle lezioni."""

    @abstractmethod
    def consultaOccupazione(self, inizio: date, fine: date) -> Mapping[int, Any]:
        """Restituisce lezioni, capienza e prenotazioni confermate nel periodo per le statistiche."""


class ISchede(ABC):
    """Servizio di gestione delle schede di allenamento fornito da GestoreSchede."""

    @abstractmethod
    def creaOAggiornaScheda(
        self,
        idCliente: int,
        esercizi: str,
        durata: int,
        idAllenatore: Optional[int] = None,
    ) -> SchedaAllenamento:
        """RF16. L'allenatore autorizzato crea o aggiorna la scheda del cliente (durata in settimane)."""
