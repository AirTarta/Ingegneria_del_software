"""Interfacce fornite e richieste dal componente Sistema."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, time
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from app.sistema.models import CopiaBackup


class IBackup(ABC):
    """Servizio di configurazione backup e ripristino fornito da GestoreBackup."""

    @abstractmethod
    def configuraOrario(self, orario: time) -> None:
        """RF23. Imposta l'ora del backup giornaliero conservando il valore precedente in caso di errore."""

    @abstractmethod
    def ripristinaCopia(self, copia: CopiaBackup) -> None:
        """RF23. Verifica la copia selezionata ed esegue il ripristino coerente del database."""


class IStatistiche(ABC):
    """Servizio di calcolo report mensili e statistiche fornito da GestoreStatistiche."""

    @abstractmethod
    def reportIncassiMensili(self, anno: int, mese: int) -> Decimal:
        """RF20. Aggrega soltanto gli incassi completati nel mese di riferimento."""

    @abstractmethod
    def statisticheOccupazione(self, inizio: date, fine: date) -> Mapping[str, Any]:
        """RF20. Calcola le statistiche di occupazione dei corsi sul periodo selezionato."""
