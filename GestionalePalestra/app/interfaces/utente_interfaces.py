# Interfacce fornite e richieste dal componente Utente.

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from app.utente.models import Account, Allenatore, Cliente, DocumentoCliente


# Servizio di autenticazione e verifica primo avvio fornito da GestoreAutenticazione.
class IAutenticazione(ABC):

    # Verifica la password contro l'hash dell'account; in caso di credenziali errate segnala il fallimento.
    @abstractmethod
    def autentica(self, username: str, password: str) -> Account:
        pass

    # Restituisce True quando non esistono account registrati nel sistema.
    @abstractmethod
    def verificaPrimoAvvio(self) -> bool:
        pass


# Contratto di consultazione dei profili per gli altri componenti.
class IConsultazioneProfili(ABC):

    # RF2. Recupera il profilo cliente o segnala che l'identificativo non esiste.
    @abstractmethod
    def consultaCliente(self, idCliente: int) -> Cliente:
        pass

    # RF3. Recupera il profilo allenatore o segnala che l'identificativo non esiste.
    @abstractmethod
    def consultaAllenatore(self, idAllenatore: int) -> Allenatore:
        pass


# Contratto di collaborazione fra componenti per la verifica del certificato medico.
class ICertificati(ABC):

    # Restituisce la scadenza del certificato medico corrente del cliente, se presente.
    @abstractmethod
    def leggiScadenzaCertificato(self, idCliente: int) -> Optional[date]:
        pass


# Servizio di gestione anagrafica, account e certificati fornito da GestoreAnagrafica.
class IAnagrafica(IConsultazioneProfili, ABC):

    # RF2. Crea una nuova anagrafica o aggiorna un cliente esistente dopo aver validato i dati.
    @abstractmethod
    def salvaCliente(self, cliente: Cliente) -> Cliente:
        pass

    # RF3. Crea o aggiorna i dati anagrafici e la qualifica dell'allenatore.
    @abstractmethod
    def salvaAllenatore(self, allenatore: Allenatore) -> Allenatore:
        pass

    # RF2/RF3. Elimina un profilo cliente o allenatore nel rispetto dei vincoli di integrità.
    @abstractmethod
    def eliminaProfilo(self, idUtilizzatore: int) -> bool:
        pass

    # RF2. Crea l'account oppure ne aggiorna le credenziali salvando la password solo come hash.
    @abstractmethod
    def creaOAggiornaAccount(self, idUtilizzatore: int, username: str, password: str) -> Account:
        pass

    # RF2/RF21. Registra il nuovo certificato e rimuove la sola sospensione medica quando dovuto.
    @abstractmethod
    def registraCertificato(self, idCliente: int, documento: DocumentoCliente) -> DocumentoCliente:
        pass
