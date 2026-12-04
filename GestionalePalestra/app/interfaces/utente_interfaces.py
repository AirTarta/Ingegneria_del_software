"""Interfacce fornite e richieste dal componente Utente."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from app.utente.models import Account, Allenatore, Cliente, DocumentoCliente


class IAutenticazione(ABC):
    """Servizio di autenticazione e verifica primo avvio fornito da GestoreAutenticazione."""

    @abstractmethod
    def autentica(self, username: str, password: str) -> Account:
        """Verifica la password contro l'hash dell'account. In caso di credenziali errate segnala il fallimento."""

    @abstractmethod
    def verificaPrimoAvvio(self) -> bool:
        """Restituisce True quando non esistono account registrati nel sistema."""


class IConsultazioneProfili(ABC):
    """Contratto di consultazione dei profili per gli altri componenti."""

    @abstractmethod
    def consultaCliente(self, idCliente: int) -> Cliente:
        """RF2. Recupera il profilo cliente o segnala che l'identificativo non esiste."""

    @abstractmethod
    def consultaAllenatore(self, idAllenatore: int) -> Allenatore:
        """RF3. Recupera il profilo allenatore o segnala che l'identificativo non esiste."""


class ICertificati(ABC):
    """Contratto di collaborazione fra componenti per la verifica del certificato medico."""

    @abstractmethod
    def leggiScadenzaCertificato(self, idCliente: int) -> Optional[date]:
        """Restituisce la scadenza del certificato medico corrente del cliente, se presente."""


class IAnagrafica(IConsultazioneProfili, ABC):
    """Servizio di gestione anagrafica, account e certificati fornito da GestoreAnagrafica."""

    @abstractmethod
    def salvaCliente(self, cliente: Cliente) -> Cliente:
        """RF2. Crea una nuova anagrafica o aggiorna un cliente esistente dopo aver validato i dati."""

    @abstractmethod
    def salvaAllenatore(self, allenatore: Allenatore) -> Allenatore:
        """RF3. Crea o aggiorna i dati anagrafici e la qualifica dell'allenatore."""

    @abstractmethod
    def eliminaProfilo(self, idUtilizzatore: int) -> bool:
        """RF2/RF3. Elimina un profilo cliente o allenatore nel rispetto dei vincoli di integrita'."""

    @abstractmethod
    def creaOAggiornaAccount(self, idUtilizzatore: int, username: str, password: str) -> Account:
        """RF2. Crea l'account oppure ne aggiorna le credenziali salvando la password solo come hash."""

    @abstractmethod
    def registraCertificato(self, idCliente: int, documento: DocumentoCliente) -> DocumentoCliente:
        """RF2/RF21. Registra il nuovo certificato e rimuove la sola sospensione medica quando dovuto."""
