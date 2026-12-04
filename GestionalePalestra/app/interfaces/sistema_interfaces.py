# Interfacce fornite e richieste dal componente Sistema.

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, time
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Mapping

if TYPE_CHECKING:
    from app.sistema.models import CopiaBackup


# Servizio di configurazione backup e ripristino fornito da GestoreBackup.
class IBackup(ABC):

    # RF23. Imposta l'ora del backup giornaliero conservando il valore precedente in caso di errore.
    @abstractmethod
    def configuraOrario(self, orario: time) -> None:
        pass

    # RF23. Verifica la copia selezionata ed esegue il ripristino coerente del database.
    @abstractmethod
    def ripristinaCopia(self, copia: CopiaBackup) -> None:
        pass


# Servizio di calcolo report mensili e statistiche fornito da GestoreStatistiche.
class IStatistiche(ABC):

    # RF20. Aggrega soltanto gli incassi completati nel mese di riferimento.
    @abstractmethod
    def reportIncassiMensili(self, anno: int, mese: int) -> Decimal:
        pass

    # RF20. Calcola le statistiche di occupazione dei corsi sul periodo selezionato.
    @abstractmethod
    def statisticheOccupazione(self, inizio: date, fine: date) -> Mapping[str, Any]:
        pass
