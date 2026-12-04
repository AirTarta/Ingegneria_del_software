# Servizi applicativi del package Utente: GestoreAutenticazione e GestoreAnagrafica.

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
    RuoloUtente,
    Utilizzatore,
)


# Gestisce il login, il controllo del primo avvio e la sessione corrente (RF1, RNF4).
class GestoreAutenticazione(IAutenticazione):

    # Inizializza il gestore autenticazione con il riferimento a IArchivio e nessuna sessione attiva.
    def __init__(self, archivio: IArchivio) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._accountCorrente: Optional[Account] = None
        self._utilizzatoreCorrente: Optional[Utilizzatore] = None

    # Restituisce True quando non esistono account registrati nel database (UC1).
    def verificaPrimoAvvio(self) -> bool:
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # Verifica le credenziali inserite rispetto all'hash salvato e avvia la sessione (RF1).
    def autentica(self, username: str, password: str) -> Account:
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Inserire il nome utente.")
        if not isinstance(password, str) or not password:
            raise ValueError("Inserire la password.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # Registra il primo account Amministratore principale al primo avvio assoluto (UC1).
    def configuraAmministratoreIniziale(
        self,
        amministratore: Amministratore,
        username: str,
        password: str,
    ) -> Account:
        if not isinstance(amministratore, Amministratore):
            raise ValueError("E' richiesto un profilo Amministratore valido.")
        # Valida username e requisiti minimi password costruendo un Account temporaneo
        _ = Account.creaDaPasswordInChiaro(username=username, password=password)
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # Chiude la sessione autenticata corrente (logout).
    def chiudiSessione(self) -> None:
        self._accountCorrente = None
        self._utilizzatoreCorrente = None

    # Accessori (getter) dello stato della sessione corrente
    def getAccountCorrente(self) -> Optional[Account]:
        return self._accountCorrente

    def getUtilizzatoreCorrente(self) -> Optional[Utilizzatore]:
        return self._utilizzatoreCorrente

    # Verifica che esista una sessione attiva e, se indicati, che il ruolo sia autorizzato (RF1, Cap. 6.1).
    def verificaRuolo(self, *ruoliAmmessi: RuoloUtente) -> Utilizzatore:
        if self._utilizzatoreCorrente is None:
            raise PermissionError("Accesso non autenticato: effettuare prima il login.")
        if ruoliAmmessi and self._utilizzatoreCorrente.getRuolo() not in ruoliAmmessi:
            raise PermissionError("Permessi insufficienti per eseguire questa operazione.")
        return self._utilizzatoreCorrente


# Gestisce l'anagrafica di clienti e allenatori, gli account e i certificati medici (RF2, RF3, RF4).
class GestoreAnagrafica(IAnagrafica, IConsultazioneProfili, ICertificati):

    # Inizializza il gestore con archivio, riferimento opzionale a IScadenzeAbbonamenti e autenticazione.
    def __init__(
        self,
        archivio: IArchivio,
        scadenzeAbbonamenti: Optional[IScadenzeAbbonamenti] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._scadenzeAbbonamenti: Optional[IScadenzeAbbonamenti] = scadenzeAbbonamenti
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Collega il contratto IScadenzeAbbonamenti per sbloccare le sospensioni mediche (Figura 28).
    def setScadenzeAbbonamenti(self, scadenzeAbbonamenti: IScadenzeAbbonamenti) -> None:
        self._scadenzeAbbonamenti = scadenzeAbbonamenti

    # Collega il gestore autenticazione per la verifica dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # RF2. Crea una nuova anagrafica o aggiorna un cliente esistente dopo aver validato i dati.
    def salvaCliente(self, cliente: Cliente) -> Cliente:
        if not isinstance(cliente, Cliente):
            raise ValueError("Il profilo fornito non e' un Cliente valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF2. Recupera il profilo cliente o segnala che l'identificativo non esiste.
    def consultaCliente(self, idCliente: int) -> Cliente:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF3. Crea o aggiorna i dati anagrafici e la qualifica dell'allenatore.
    def salvaAllenatore(self, allenatore: Allenatore) -> Allenatore:
        if not isinstance(allenatore, Allenatore):
            raise ValueError("Il profilo fornito non e' un Allenatore valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF3. Recupera il profilo allenatore o segnala che l'identificativo non esiste.
    def consultaAllenatore(self, idAllenatore: int) -> Allenatore:
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF2/RF3. Elimina un profilo cliente o allenatore nel rispetto dei vincoli di integrita'.
    def eliminaProfilo(self, idUtilizzatore: int) -> bool:
        if not isinstance(idUtilizzatore, int) or idUtilizzatore <= 0:
            raise ValueError("L'identificativo dell'utilizzatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF2. Crea l'account dell'utilizzatore oppure ne aggiorna le credenziali salvando solo l'hash.
    def creaOAggiornaAccount(self, idUtilizzatore: int, username: str, password: str) -> Account:
        if not isinstance(idUtilizzatore, int) or idUtilizzatore <= 0:
            raise ValueError("L'identificativo dell'utilizzatore deve essere un intero positivo.")
        # Valida username e password generando l'hash prima dell'archiviazione
        _ = Account.creaDaPasswordInChiaro(username=username, password=password)
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF2/RF21. Registra il nuovo certificato medico e rimuove l'eventuale sospensione medica.
    def registraCertificato(self, idCliente: int, documento: DocumentoCliente) -> DocumentoCliente:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(documento, DocumentoCliente):
            raise ValueError("E' richiesto un oggetto DocumentoCliente valido.")
        if documento.getDataScadenza() is None:
            raise ValueError("Il certificato medico richiede obbligatoriamente una data di scadenza.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # Restituisce la data di scadenza del certificato medico corrente del cliente, se presente.
    def leggiScadenzaCertificato(self, idCliente: int) -> Optional[date]:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")
