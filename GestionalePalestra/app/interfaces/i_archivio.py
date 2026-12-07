# Interfaccia del componente di persistenza IArchivio (Cap. 5.3 - Figura 28, Cap. 5.4 - Figura 29).
# Definisce tutti i metodi astratti che la classe concreta Persistenza SQLite (palestra.sqlite) dovra' implementare.

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date, time
from typing import TYPE_CHECKING, Any, ContextManager, Mapping, Optional

if TYPE_CHECKING:
    from app.amministrazione.models import (
        Abbonamento,
        Pagamento,
        Sospensione,
        TipologiaAbbonamento,
    )
    from app.attivita.models import (
        Corso,
        Lezione,
        Prenotazione,
        SchedaAllenamento,
        Turno,
    )
    from app.sistema.models import Avviso, CopiaBackup, TipoAvviso
    from app.utente.models import (
        Account,
        Allenatore,
        Cliente,
        DocumentoCliente,
        Utilizzatore,
    )


# Contratto di accesso ai dati persistenti, alle transazioni e al backup SQLite.
class IArchivio(ABC):

    # --- Transazioni (Cap. 6.1) ---

    # Context manager per eseguire piu' operazioni di lettura/scrittura nella stessa transazione atomica.
    @abstractmethod
    def transazione(self) -> ContextManager[None]:
        pass

    # --- INIZIO PACKAGE UTENTE: Utilizzatori, Account e Documenti (RF1-RF4, RF21) ---

    # Restituisce il numero totale di account registrati (0 indica il primo avvio del sistema).
    @abstractmethod
    def contaAccount(self) -> int:
        pass

    # Recupera un Account a partire dallo username, oppure None se non esiste.
    @abstractmethod
    def trovaAccountPerUsername(self, username: str) -> Optional[Account]:
        pass

    # Recupera il profilo Utilizzatore (Amministratore, Allenatore o Cliente) associato allo username.
    @abstractmethod
    def trovaUtilizzatorePerUsername(self, username: str) -> Optional[Utilizzatore]:
        pass

    # Inserisce o aggiorna un profilo Utilizzatore e restituisce l'istanza con id valorizzato.
    @abstractmethod
    def salvaUtilizzatore(self, utilizzatore: Utilizzatore) -> Utilizzatore:
        pass

    # Crea o aggiorna le credenziali Account (username e passwordHash) collegate all'utilizzatore.
    @abstractmethod
    def salvaAccount(self, idUtilizzatore: int, account: Account) -> Account:
        pass

    # Recupera un profilo Cliente per id, oppure None se assente.
    @abstractmethod
    def trovaCliente(self, idCliente: int) -> Optional[Cliente]:
        pass

    # Restituisce l'elenco di tutti i clienti registrati.
    @abstractmethod
    def elencaClienti(self) -> list[Cliente]:
        pass

    # Recupera un profilo Allenatore per id, oppure None se assente.
    @abstractmethod
    def trovaAllenatore(self, idAllenatore: int) -> Optional[Allenatore]:
        pass

    # Restituisce l'elenco di tutti gli allenatori registrati.
    @abstractmethod
    def elencaAllenatori(self) -> list[Allenatore]:
        pass

    # Elimina il profilo utilizzatore e il relativo account nel rispetto dei vincoli di integrita'.
    @abstractmethod
    def eliminaUtilizzatore(self, idUtilizzatore: int) -> bool:
        pass

    # Salva un documento o certificato medico binario (BLOB) associato al cliente.
    @abstractmethod
    def salvaDocumentoCliente(self, idCliente: int, documento: DocumentoCliente) -> DocumentoCliente:
        pass

    # Restituisce tutti i documenti/consensi/certificati associati a un cliente.
    @abstractmethod
    def elencaDocumentiCliente(self, idCliente: int) -> list[DocumentoCliente]:
        pass

    # Restituisce il certificato medico piu' recente del cliente, oppure None se assente.
    @abstractmethod
    def trovaUltimoCertificatoMedico(self, idCliente: int) -> Optional[DocumentoCliente]:
        pass

    # --- INIZIO PACKAGE AMMINISTRAZIONE: Tipologie, Abbonamenti, Sospensioni e Pagamenti (RF5, RF8-RF12, RF19) ---

    # Inserisce o aggiorna una TipologiaAbbonamento nel catalogo.
    @abstractmethod
    def salvaTipologiaAbbonamento(self, tipologia: TipologiaAbbonamento) -> TipologiaAbbonamento:
        pass

    # Recupera una TipologiaAbbonamento per id, oppure None se assente.
    @abstractmethod
    def trovaTipologiaAbbonamento(self, idTipologia: int) -> Optional[TipologiaAbbonamento]:
        pass

    # Restituisce l'intero catalogo delle tipologie di abbonamento.
    @abstractmethod
    def elencaTipologieAbbonamento(self) -> list[TipologiaAbbonamento]:
        pass

    # Elimina una tipologia di abbonamento se non referenziata da abbonamenti esistenti.
    @abstractmethod
    def eliminaTipologiaAbbonamento(self, idTipologia: int) -> bool:
        pass

    # Inserisce o aggiorna un Abbonamento del cliente.
    @abstractmethod
    def salvaAbbonamento(self, abbonamento: Abbonamento) -> Abbonamento:
        pass

    # Recupera un Abbonamento per id, oppure None se assente.
    @abstractmethod
    def trovaAbbonamento(self, idAbbonamento: int) -> Optional[Abbonamento]:
        pass

    # Restituisce tutti gli abbonamenti associati a un cliente.
    @abstractmethod
    def elencaAbbonamentiCliente(self, idCliente: int) -> list[Abbonamento]:
        pass

    # Inserisce o aggiorna una Sospensione collegata a un abbonamento.
    @abstractmethod
    def salvaSospensione(self, sospensione: Sospensione) -> Sospensione:
        pass

    # Restituisce tutte le sospensioni registrate per un determinato abbonamento.
    @abstractmethod
    def elencaSospensioniAbbonamento(self, idAbbonamento: int) -> list[Sospensione]:
        pass

    # Rimuove le sospensioni automatiche per certificato medico scaduto associate a un abbonamento.
    @abstractmethod
    def eliminaSospensioniMedicheAbbonamento(self, idAbbonamento: int) -> int:
        pass

    # Inserisce o aggiorna una transazione di Pagamento.
    @abstractmethod
    def salvaPagamento(self, pagamento: Pagamento) -> Pagamento:
        pass

    # Recupera un Pagamento per id, oppure None se assente.
    @abstractmethod
    def trovaPagamento(self, idPagamento: int) -> Optional[Pagamento]:
        pass

    # Restituisce lo storico pagamenti ordinato cronologicamente (tutti se idCliente e' None, altrimenti solo del cliente).
    @abstractmethod
    def elencaPagamenti(self, idCliente: Optional[int] = None) -> list[Pagamento]:
        pass

    # Restituisce i pagamenti con stato COMPLETATO compresi nell'intervallo [inizio, fine].
    @abstractmethod
    def elencaPagamentiCompletatiNelPeriodo(self, inizio: date, fine: date) -> list[Pagamento]:
        pass

    # --- INIZIO PACKAGE ATTIVITA': Corsi, Lezioni, Prenotazioni, Turni e Schede (RF6, RF7, RF13-RF18) ---

    # Inserisce o aggiorna un Corso nel catalogo.
    @abstractmethod
    def salvaCorso(self, corso: Corso) -> Corso:
        pass

    # Recupera un Corso per id, oppure None se assente.
    @abstractmethod
    def trovaCorso(self, idCorso: int) -> Optional[Corso]:
        pass

    # Restituisce l'elenco completo dei corsi.
    @abstractmethod
    def elencaCorsi(self) -> list[Corso]:
        pass

    # Elimina un corso nel rispetto dei vincoli sulle lezioni e prenotazioni collegate.
    @abstractmethod
    def eliminaCorso(self, idCorso: int) -> bool:
        pass

    # Inserisce o aggiorna una Lezione a calendario.
    @abstractmethod
    def salvaLezione(self, lezione: Lezione) -> Lezione:
        pass

    # Recupera una Lezione per id, oppure None se assente.
    @abstractmethod
    def trovaLezione(self, idLezione: int) -> Optional[Lezione]:
        pass

    # Restituisce le lezioni programmate nell'intervallo di date [inizio, fine].
    @abstractmethod
    def elencaLezioniNelPeriodo(self, inizio: date, fine: date) -> list[Lezione]:
        pass

    # Inserisce o aggiorna una Prenotazione di un cliente per una lezione.
    @abstractmethod
    def salvaPrenotazione(self, prenotazione: Prenotazione) -> Prenotazione:
        pass

    # Recupera una Prenotazione per id, oppure None se assente.
    @abstractmethod
    def trovaPrenotazione(self, idPrenotazione: int) -> Optional[Prenotazione]:
        pass

    # Verifica se esiste gia' una prenotazione CONFERMATA per la coppia (idCliente, idLezione).
    @abstractmethod
    def esistePrenotazioneConfermata(self, idCliente: int, idLezione: int) -> bool:
        pass

    # Restituisce tutte le prenotazioni associate a una specifica lezione.
    @abstractmethod
    def elencaPrenotazioniLezione(self, idLezione: int) -> list[Prenotazione]:
        pass

    # Restituisce tutte le prenotazioni effettuate da uno specifico cliente.
    @abstractmethod
    def elencaPrenotazioniCliente(self, idCliente: int) -> list[Prenotazione]:
        pass

    # Inserisce o aggiorna un Turno settimanale di un allenatore.
    @abstractmethod
    def salvaTurno(self, turno: Turno) -> Turno:
        pass

    # Recupera un Turno per id, oppure None se assente.
    @abstractmethod
    def trovaTurno(self, idTurno: int) -> Optional[Turno]:
        pass

    # Restituisce tutti i turni settimanali assegnati a un allenatore.
    @abstractmethod
    def elencaTurniAllenatore(self, idAllenatore: int) -> list[Turno]:
        pass

    # Elimina un turno dalla pianificazione settimanale.
    @abstractmethod
    def eliminaTurno(self, idTurno: int) -> bool:
        pass

    # Inserisce o aggiorna la SchedaAllenamento associata a un cliente.
    @abstractmethod
    def salvaSchedaAllenamento(self, scheda: SchedaAllenamento) -> SchedaAllenamento:
        pass

    # Recupera la SchedaAllenamento attiva di un cliente, oppure None se non assegnata.
    @abstractmethod
    def trovaSchedaCliente(self, idCliente: int) -> Optional[SchedaAllenamento]:
        pass

    # --- INIZIO PACKAGE SISTEMA: Avvisi, ConfigurazioneBackup e Copie di Backup (RF21-RF23) ---

    # Salva un nuovo Avviso destinato a un cliente o aggiorna il suo stato di lettura.
    @abstractmethod
    def salvaAvviso(self, avviso: Avviso) -> Avviso:
        pass

    # Recupera un Avviso per identificativo, oppure None se assente.
    @abstractmethod
    def trovaAvviso(self, idAvviso: int) -> Optional[Avviso]:
        pass

    # Restituisce gli avvisi destinati a un cliente.
    @abstractmethod
    def elencaAvvisiCliente(self, idCliente: int) -> list[Avviso]:
        pass

    # Verifica se e' gia' presente un avviso equivalente per evitare notifiche duplicate nello stesso controllo.
    @abstractmethod
    def esisteAvvisoSimile(
        self,
        idCliente: int,
        tipo: TipoAvviso,
        oggetto: str,
        dataEmissione: date,
    ) -> bool:
        pass

    # Salva in SQLite (tabella ConfigurazioneBackup) percorso, orario e stato automatico del backup.
    @abstractmethod
    def salvaConfigurazioneBackup(
        self,
        percorsoDestinazione: str,
        orarioPianificato: time,
        automatico: bool,
    ) -> None:
        pass

    # Carica la configurazione corrente del backup, oppure None se non ancora inizializzata.
    @abstractmethod
    def caricaConfigurazioneBackup(self) -> Optional[Mapping[str, Any]]:
        pass

    # Registra i metadati di una CopiaBackup eseguita (nomeFile, dataOraEsecuzione, dimensione, esito).
    @abstractmethod
    def salvaCopiaBackup(self, copia: CopiaBackup) -> CopiaBackup:
        pass

    # Restituisce lo storico delle copie di backup registrate.
    @abstractmethod
    def elencaCopieBackup(self) -> list[CopiaBackup]:
        pass

    # Esegue fisicamente la copia coerente di palestra.sqlite (SQLite Backup API) nel percorso indicato.
    @abstractmethod
    def eseguiBackupDatabase(self, percorsoFileDestinazione: str) -> CopiaBackup:
        pass

    # Ripristina il database locale da una copia di backup valida e riapre la connessione coerente.
    @abstractmethod
    def ripristinaBackupDatabase(self, percorsoFileSorgente: str) -> None:
        pass
