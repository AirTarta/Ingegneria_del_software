# Interfacce fornite e richieste dal componente Amministrazione.

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import TYPE_CHECKING, Any, Mapping, Optional

if TYPE_CHECKING:
    from app.amministrazione.models import PDF, Pagamento, Sospensione


# Servizio di gestione sospensioni e idoneità fornito da GestoreAbbonamenti.
class IAbbonamenti(ABC):

    # Registra il periodo di sospensione e aggiorna stato e scadenza nella stessa transazione.
    @abstractmethod
    def sospendi(self, idAbbonamento: int, inizio: date, fine: date, causale: str) -> Sospensione:
        pass

    # Verifica che l'abbonamento sia attivo e che il periodo sia valido e compatibile.
    @abstractmethod
    def valutaIdoneitaEPeriodo(self, idAbbonamento: int, inizio: date, fine: date) -> bool:
        pass


# Contratto di collaborazione fra componenti per scadenze e sospensioni mediche.
class IScadenzeAbbonamenti(ABC):

    # Aggiorna gli abbonamenti scaduti e applica il blocco medico quando dovuto.
    @abstractmethod
    def aggiornaPerScadenze(
        self,
        idCliente: int,
        oggi: date,
        scadenzaCertificato: Optional[date],
    ) -> None:
        pass

    # Rimuove soltanto la sospensione medica dopo il rinnovo del certificato e ricalcola lo stato.
    @abstractmethod
    def rimuoviSospensioneMedica(self, idCliente: int) -> None:
        pass


# Servizio di registrazione incassi, storico e generazione ricevute fornito da GestorePagamenti.
class IPagamenti(ABC):

    # Registra l'incasso confermato con causale, importo, metodo e data.
    @abstractmethod
    def registraPagamento(self, dati: Mapping[str, Any]) -> Pagamento:
        pass

    # Restituisce lo storico pagamenti in ordine cronologico nel rispetto dei permessi.
    @abstractmethod
    def storicoCronologico(self, idCliente: int) -> list[Pagamento]:
        pass

    # Compone dinamicamente il PDF della ricevuta fiscale senza duplicare file nel database.
    @abstractmethod
    def componiRicevuta(self, idPagamento: int) -> PDF:
        pass


# Contratto di collaborazione per l'estrazione degli incassi completati nel periodo.
class IConsultazioneIncassi(ABC):

    # Restituisce gli incassi completati nell'intervallo specificato per i report mensili.
    @abstractmethod
    def consultaIncassiCompletati(self, inizio: date, fine: date) -> list[Pagamento]:
        pass
