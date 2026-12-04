"""Interfacce fornite e richieste dal componente Amministrazione."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping, Optional

if TYPE_CHECKING:
    from app.amministrazione.models import PDF, Pagamento, Sospensione


class IAbbonamenti(ABC):
    """Servizio di gestione sospensioni e idoneita' fornito da GestoreAbbonamenti."""

    @abstractmethod
    def sospendi(self, idAbbonamento: int, inizio: date, fine: date, causale: str) -> Sospensione:
        """Registra il periodo di sospensione e aggiorna stato e scadenza nella stessa transazione."""

    @abstractmethod
    def valutaIdoneitaEPeriodo(self, idAbbonamento: int, inizio: date, fine: date) -> bool:
        """Verifica che l'abbonamento sia attivo e che il periodo sia valido e compatibile."""


class IScadenzeAbbonamenti(ABC):
    """Contratto di collaborazione fra componenti per scadenze e sospensioni mediche."""

    @abstractmethod
    def aggiornaPerScadenze(
        self,
        idCliente: int,
        oggi: date,
        scadenzaCertificato: Optional[date],
    ) -> None:
        """Aggiorna gli abbonamenti scaduti e applica il blocco medico quando dovuto."""

    @abstractmethod
    def rimuoviSospensioneMedica(self, idCliente: int) -> None:
        """Rimuove soltanto la sospensione medica dopo il rinnovo del certificato e ricalcola lo stato."""


class IPagamenti(ABC):
    """Servizio di registrazione incassi, storico e generazione ricevute fornito da GestorePagamenti."""

    @abstractmethod
    def registraPagamento(self, dati: Mapping[str, Any]) -> Pagamento:
        """Registra l'incasso confermato con causale, importo, metodo e data."""

    @abstractmethod
    def storicoCronologico(self, idCliente: int) -> list[Pagamento]:
        """Restituisce lo storico pagamenti in ordine cronologico nel rispetto dei permessi."""

    @abstractmethod
    def componiRicevuta(self, idPagamento: int) -> PDF:
        """Compone dinamicamente il PDF della ricevuta fiscale senza duplicare file nel database."""


class IConsultazioneIncassi(ABC):
    """Contratto di collaborazione per l'estrazione degli incassi completati nel periodo."""

    @abstractmethod
    def consultaIncassiCompletati(self, inizio: date, fine: date) -> list[Pagamento]:
        """Restituisce gli incassi completati nell'intervallo specificato per i report mensili."""
