"""Servizi applicativi del package Utente: GestoreAutenticazione e GestoreAnagrafica."""

from __future__ import annotations

from datetime import date
from typing import Optional

from app.interfaces.amministrazione_interfaces import IScadenzeAbbonamenti
from app.interfaces.i_archivio import IArchivio
from app.interfaces.utente_interfaces import (
    IAnagrafica,
    IAutenticazione,
    ICertificati,
    IConsultazioneProfili,
)
from app.utente.models import (
    Account,
    Allenatore,
    Amministratore,
    Cliente,
    DocumentoCliente,
    Utilizzatore,
)


class GestoreAutenticazione(IAutenticazione):
    """Gestisce il login, il controllo del primo avvio e la sessione corrente (RF1, RNF4)."""

    def __init__(self, archivio: IArchivio) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._accountCorrente: Optional[Account] = None
        self._utilizzatoreCorrente: Optional[Utilizzatore] = None

    def verificaPrimoAvvio(self) -> bool:
        """Restituisce True quando non esistono account registrati nel database (UC1)."""
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def autentica(self, username: str, password: str) -> Account:
        """Verifica le credenziali inserite rispetto all'hash salvato e avvia la sessione (RF1)."""
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Inserire il nome utente.")
        if not isinstance(password, str) or not password:
            raise ValueError("Inserire la password.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def configuraAmministratoreIniziale(
        self,
        amministratore: Amministratore,
        username: str,
        password: str,
    ) -> Account:
        """Registra il primo account Amministratore principale al primo avvio assoluto (UC1)."""
        if not isinstance(amministratore, Amministratore):
            raise ValueError("E' richiesto un profilo Amministratore valido.")
        _ = Account.creaDaPasswordInChiaro(username=username, password=password)
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def chiudiSessione(self) -> None:
        """Chiude la sessione autenticata corrente (logout)."""
        self._accountCorrente = None
        self._utilizzatoreCorrente = None

    def getAccountCorrente(self) -> Optional[Account]:
        return self._accountCorrente

    def getUtilizzatoreCorrente(self) -> Optional[Utilizzatore]:
        return self._utilizzatoreCorrente


class GestoreAnagrafica(IAnagrafica, IConsultazioneProfili, ICertificati):
    """Gestisce l'anagrafica di clienti e allenatori, gli account e i certificati medici (RF2, RF3, RF4)."""

    def __init__(
        self,
        archivio: IArchivio,
        scadenzeAbbonamenti: Optional[IScadenzeAbbonamenti] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._scadenzeAbbonamenti: Optional[IScadenzeAbbonamenti] = scadenzeAbbonamenti

    def setScadenzeAbbonamenti(self, scadenzeAbbonamenti: IScadenzeAbbonamenti) -> None:
        """Collega il contratto IScadenzeAbbonamenti per sbloccare le sospensioni mediche (Figura 28)."""
        self._scadenzeAbbonamenti = scadenzeAbbonamenti

    def salvaCliente(self, cliente: Cliente) -> Cliente:
        """RF2. Crea una nuova anagrafica o aggiorna un cliente esistente dopo aver validato i dati."""
        if not isinstance(cliente, Cliente):
            raise ValueError("Il profilo fornito non e' un Cliente valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaCliente(self, idCliente: int) -> Cliente:
        """RF2. Recupera il profilo cliente o segnala che l'identificativo non esiste."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def salvaAllenatore(self, allenatore: Allenatore) -> Allenatore:
        """RF3. Crea o aggiorna i dati anagrafici e la qualifica dell'allenatore."""
        if not isinstance(allenatore, Allenatore):
            raise ValueError("Il profilo fornito non e' un Allenatore valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaAllenatore(self, idAllenatore: int) -> Allenatore:
        """RF3. Recupera il profilo allenatore o segnala che l'identificativo non esiste."""
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def eliminaProfilo(self, idUtilizzatore: int) -> bool:
        """RF2/RF3. Elimina un profilo cliente o allenatore nel rispetto dei vincoli di integrita'."""
        if not isinstance(idUtilizzatore, int) or idUtilizzatore <= 0:
            raise ValueError("L'identificativo dell'utilizzatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def creaOAggiornaAccount(self, idUtilizzatore: int, username: str, password: str) -> Account:
        """RF2. Crea l'account dell'utilizzatore oppure ne aggiorna le credenziali salvando solo l'hash."""
        if not isinstance(idUtilizzatore, int) or idUtilizzatore <= 0:
            raise ValueError("L'identificativo dell'utilizzatore deve essere un intero positivo.")
        _ = Account.creaDaPasswordInChiaro(username=username, password=password)
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def registraCertificato(self, idCliente: int, documento: DocumentoCliente) -> DocumentoCliente:
        """RF2/RF21. Registra il nuovo certificato medico e rimuove l'eventuale sospensione medica."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(documento, DocumentoCliente):
            raise ValueError("E' richiesto un oggetto DocumentoCliente valido.")
        if documento.getDataScadenza() is None:
            raise ValueError("Il certificato medico richiede obbligatoriamente una data di scadenza.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def leggiScadenzaCertificato(self, idCliente: int) -> Optional[date]:
        """Restituisce la data di scadenza del certificato medico corrente del cliente, se presente."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")
