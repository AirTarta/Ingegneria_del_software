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
        return self._archivio.contaAccount() == 0

    # Verifica le credenziali inserite rispetto all'hash salvato e avvia la sessione (RF1).
    def autentica(self, username: str, password: str) -> Account:
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Inserire il nome utente.")
        if not isinstance(password, str) or not password:
            raise ValueError("Inserire la password.")

        pulito = username.strip()
        account = self._archivio.trovaAccountPerUsername(pulito)
        if account is None or not account.verificaPassword(password):
            raise ValueError("Credenziali non valide: nome utente o password errati.")

        utilizzatore = self._archivio.trovaUtilizzatorePerUsername(pulito)
        if utilizzatore is None:
            raise ValueError("Profilo utilizzatore associato all'account non trovato.")

        utilizzatore.setAccount(account)
        self._accountCorrente = account
        self._utilizzatoreCorrente = utilizzatore
        return account

    # Registra il primo account Amministratore principale al primo avvio assoluto (UC1).
    def configuraAmministratoreIniziale(
        self,
        amministratore: Amministratore,
        username: str,
        password: str,
    ) -> Account:
        if not isinstance(amministratore, Amministratore):
            raise ValueError("E' richiesto un profilo Amministratore valido.")
        if not self.verificaPrimoAvvio():
            raise ValueError("L'amministratore iniziale e' gia' stato configurato.")

        account = Account.creaDaPasswordInChiaro(username=username, password=password)
        with self._archivio.transazione():
            salvato = self._archivio.salvaUtilizzatore(amministratore)
            self._archivio.salvaAccount(salvato.getId(), account)
            salvato.setAccount(account)
        return account

    # Chiude la sessione autenticata corrente (logout).
    def chiudiSessione(self) -> None:
        self._accountCorrente = None
        self._utilizzatoreCorrente = None

    # Accessori (getter) dello stato della sessione corrente
    def getAccountCorrente(self) -> Optional[Account]:
        return self._accountCorrente

    # Restituisce l'utilizzatore autenticato nella sessione corrente, o None se non loggato.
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

    # Collega la porta IScadenzeAbbonamenti usata alla registrazione del certificato medico (RF21).
    def setScadenzeAbbonamenti(self, scadenzeAbbonamenti: IScadenzeAbbonamenti) -> None:
        self._scadenzeAbbonamenti = scadenzeAbbonamenti

    # Collega il gestore autenticazione per il controllo dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Verifica che l'utente autenticato abbia il ruolo di Amministratore.
    def _verifica_admin(self) -> None:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE)

    # Consente l'accesso ai dati di un cliente solo a staff autorizzato o al cliente stesso (RF4).
    def _verifica_accesso_cliente(self, idCliente: int) -> None:
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(
                RuoloUtente.AMMINISTRATORE,
                RuoloUtente.ALLENATORE,
                RuoloUtente.CLIENTE,
            )
            if u.getRuolo() == RuoloUtente.CLIENTE and u.getId() != idCliente:
                raise PermissionError("Accesso negato al profilo di un altro cliente.")

    # RF2. Crea una nuova anagrafica o aggiorna un cliente esistente dopo aver validato i dati.
    def salvaCliente(self, cliente: Cliente) -> Cliente:
        self._verifica_admin()
        if not isinstance(cliente, Cliente):
            raise ValueError("Il profilo fornito non e' un Cliente valido.")
        salvato = self._archivio.salvaUtilizzatore(cliente)
        assert isinstance(salvato, Cliente)
        return salvato

    # RF2. Recupera il profilo cliente o segnala che l'identificativo non esiste.
    def consultaCliente(self, idCliente: int) -> Cliente:
        self._verifica_accesso_cliente(idCliente)
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        cliente = self._archivio.trovaCliente(idCliente)
        if cliente is None:
            raise LookupError(f"Cliente con id {idCliente} non trovato.")
        return cliente

    # RF2. Restituisce l'elenco completo dei clienti registrati (accessibile ad amministratori e allenatori).
    def elencaClienti(self) -> list[Cliente]:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE, RuoloUtente.ALLENATORE)
        return self._archivio.elencaClienti()

    # RF3. Crea o aggiorna i dati anagrafici e la qualifica dell'allenatore.
    def salvaAllenatore(self, allenatore: Allenatore) -> Allenatore:
        self._verifica_admin()
        if not isinstance(allenatore, Allenatore):
            raise ValueError("Il profilo fornito non e' un Allenatore valido.")
        salvato = self._archivio.salvaUtilizzatore(allenatore)
        assert isinstance(salvato, Allenatore)
        return salvato

    # RF3. Recupera il profilo allenatore o segnala che l'identificativo non esiste.
    def consultaAllenatore(self, idAllenatore: int) -> Allenatore:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo()
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        allenatore = self._archivio.trovaAllenatore(idAllenatore)
        if allenatore is None:
            raise LookupError(f"Allenatore con id {idAllenatore} non trovato.")
        return allenatore

    # RF3. Restituisce l'elenco completo degli allenatori registrati.
    def elencaAllenatori(self) -> list[Allenatore]:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo()
        return self._archivio.elencaAllenatori()

    # RF2/RF3. Elimina un profilo cliente o allenatore nel rispetto dei vincoli di integrita'.
    def eliminaProfilo(self, idUtilizzatore: int) -> bool:
        self._verifica_admin()
        if not isinstance(idUtilizzatore, int) or idUtilizzatore <= 0:
            raise ValueError("L'identificativo dell'utilizzatore deve essere un intero positivo.")
        if self._autenticazione is not None:
            corrente = self._autenticazione.getUtilizzatoreCorrente()
            if corrente is not None and corrente.getId() == idUtilizzatore:
                raise ValueError("Non e' possibile eliminare il profilo attualmente autenticato.")
        return self._archivio.eliminaUtilizzatore(idUtilizzatore)

    # RF2. Crea l'account dell'utilizzatore oppure ne aggiorna le credenziali salvando solo l'hash.
    def creaOAggiornaAccount(self, idUtilizzatore: int, username: str, password: str) -> Account:
        self._verifica_admin()
        if not isinstance(idUtilizzatore, int) or idUtilizzatore <= 0:
            raise ValueError("L'identificativo dell'utilizzatore deve essere un intero positivo.")
        if (
            self._archivio.trovaCliente(idUtilizzatore) is None
            and self._archivio.trovaAllenatore(idUtilizzatore) is None
        ):
            raise LookupError("Profilo cliente o allenatore non trovato per l'associazione account.")
        account = Account.creaDaPasswordInChiaro(username=username, password=password)
        return self._archivio.salvaAccount(idUtilizzatore, account)

    # RF2/RF21. Registra il nuovo certificato medico e allinea la sospensione medica usando l'ultimo certificato caricato.
    def registraCertificato(self, idCliente: int, documento: DocumentoCliente) -> DocumentoCliente:
        self._verifica_admin()
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(documento, DocumentoCliente):
            raise ValueError("E' richiesto un oggetto DocumentoCliente valido.")
        if documento.getTipo() != DocumentoCliente.TIPO_CERTIFICATO_MEDICO:
            raise ValueError("Il documento registrato deve essere di tipo CERTIFICATO_MEDICO.")
        if documento.getDataScadenza() is None:
            raise ValueError("Il certificato medico richiede obbligatoriamente una data di scadenza.")
        if self._archivio.trovaCliente(idCliente) is None:
            raise LookupError(f"Cliente con id {idCliente} non trovato.")

        oggi = date.today()
        with self._archivio.transazione():
            salvato = self._archivio.salvaDocumentoCliente(idCliente, documento)
            ultimo = self._archivio.trovaUltimoCertificatoMedico(idCliente)
            if ultimo is not None and self._scadenzeAbbonamenti is not None:
                if ultimo.validoAl(oggi):
                    self._scadenzeAbbonamenti.rimuoviSospensioneMedica(idCliente)
                else:
                    self._scadenzeAbbonamenti.aggiornaPerScadenze(idCliente, oggi, ultimo.getDataScadenza())
        return salvato

    # RF2. Salva un documento o consenso nell'archivio del cliente.
    def salvaDocumento(self, idCliente: int, documento: DocumentoCliente) -> DocumentoCliente:
        self._verifica_admin()
        if self._archivio.trovaCliente(idCliente) is None:
            raise LookupError(f"Cliente con id {idCliente} non trovato.")
        return self._archivio.salvaDocumentoCliente(idCliente, documento)

    # RF2/RF4. Elenca i documenti associati al cliente.
    def elencaDocumentiCliente(self, idCliente: int) -> list[DocumentoCliente]:
        self._verifica_accesso_cliente(idCliente)
        return self._archivio.elencaDocumentiCliente(idCliente)

    # Restituisce la data di scadenza del certificato medico corrente del cliente, se presente.
    def leggiScadenzaCertificato(self, idCliente: int) -> Optional[date]:
        self._verifica_accesso_cliente(idCliente)
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        cert = self._archivio.trovaUltimoCertificatoMedico(idCliente)
        return cert.getDataScadenza() if cert is not None else None