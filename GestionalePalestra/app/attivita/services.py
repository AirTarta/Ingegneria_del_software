# Servizi applicativi del package Attivita': GestoreCorsiTurni, GestorePrenotazioni, GestoreSchede.

from __future__ import annotations

from datetime import date, datetime
from typing import TYPE_CHECKING, Any, Mapping, Optional

from app.attivita.models import (
    Corso,
    Lezione,
    Prenotazione,
    SchedaAllenamento,
    Turno,
)
from app.interfaces.attivita_interfaces import (
    IConsultazioneOccupazione,
    ICorsiTurni,
    IPrenotazioni,
    ISchede,
)
from app.interfaces.i_archivio import IArchivio
from app.interfaces.utente_interfaces import IConsultazioneProfili
from app.utente.models import RuoloUtente

if TYPE_CHECKING:
    from app.utente.services import GestoreAutenticazione


# Gestisce catalogo corsi, calendario lezioni e turni degli allenatori (RF6, RF7, RF13, RF18).
class GestoreCorsiTurni(ICorsiTurni):

    # Inizializza il gestore con archivio, porta IConsultazioneProfili e autenticazione.
    def __init__(
        self,
        archivio: IArchivio,
        consultazioneProfili: Optional[IConsultazioneProfili] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._consultazioneProfili: Optional[IConsultazioneProfili] = consultazioneProfili
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Inietta la porta di consultazione profili del package Utente.
    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        self._consultazioneProfili = consultazioneProfili

    # Inietta il gestore autenticazione per il controllo dei permessi.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Verifica che la sessione corrente appartenga a un Amministratore.
    def _verifica_admin(self) -> None:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE)

    # Crea o aggiorna un corso verificando l'esistenza dell'allenatore e la coerenza della capienza (RF6).
    def salvaCorso(self, corso: Corso, idAllenatore: int) -> Corso:
        self._verifica_admin()
        if not isinstance(corso, Corso):
            raise ValueError("E' richiesto un oggetto Corso valido.")
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        # Utilizza la porta IConsultazioneProfili quando iniettata (rispetto dei confini fra package).
        allenatore = (
            self._consultazioneProfili.consultaAllenatore(idAllenatore)
            if self._consultazioneProfili is not None
            else self._archivio.trovaAllenatore(idAllenatore)
        )
        if allenatore is None:
            raise LookupError(f"Allenatore con id {idAllenatore} non trovato.")
        # In aggiornamento verifica che nessuna lezione del corso superi la nuova capienza massima.
        if corso.getId() > 0:
            lezioni_esistenti = self._archivio.elencaLezioniNelPeriodo(date(1900, 1, 1), date(2100, 12, 31))
            for lez in lezioni_esistenti:
                if lez.getCorso().getId() == corso.getId() and lez.getPostiPrenotati() > corso.getCapienzaMassima():
                    raise ValueError(
                        f"Impossibile ridurre la capienza a {corso.getCapienzaMassima()}: "
                        f"la lezione del {lez.getDataOra().strftime('%d/%m/%Y %H:%M')} ha gia' "
                        f"{lez.getPostiPrenotati()} posti prenotati."
                    )
        corso.setAllenatore(allenatore)
        return self._archivio.salvaCorso(corso)

    # Recupera un corso per identificativo (RF6).
    def consultaCorso(self, idCorso: int) -> Corso:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo()
        if not isinstance(idCorso, int) or idCorso <= 0:
            raise ValueError("L'identificativo del corso deve essere un intero positivo.")
        corso = self._archivio.trovaCorso(idCorso)
        if corso is None:
            raise LookupError(f"Corso con id {idCorso} non trovato.")
        return corso

    # Restituisce l'elenco completo dei corsi configurati in palestra (RF6).
    def elencaCorsi(self) -> list[Corso]:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo()
        return self._archivio.elencaCorsi()

    # Elimina un corso nel rispetto dei vincoli sulle lezioni con prenotazioni confermate (RF6).
    def eliminaCorso(self, idCorso: int) -> bool:
        self._verifica_admin()
        if not isinstance(idCorso, int) or idCorso <= 0:
            raise ValueError("L'identificativo del corso deve essere un intero positivo.")
        for lez in self._archivio.elencaLezioniNelPeriodo(date.min, date.max):
            if lez.getCorso().getId() == idCorso and lez.getPostiPrenotati() > 0:
                raise ValueError("Impossibile eliminare il corso: esistono lezioni con prenotazioni confermate.")
        return self._archivio.eliminaCorso(idCorso)

    # Pianifica o aggiorna una singola lezione in calendario (RF6).
    def salvaLezione(self, lezione: Lezione) -> Lezione:
        self._verifica_admin()
        if not isinstance(lezione, Lezione):
            raise ValueError("E' richiesto un oggetto Lezione valido.")
        return self._archivio.salvaLezione(lezione)

    # Restituisce le lezioni programmate nell'intervallo di date richiesto (RF13).
    def consultaCalendario(self, inizio: date, fine: date) -> list[Lezione]:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo()
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date del calendario non valido.")
        return self._archivio.elencaLezioniNelPeriodo(inizio, fine)

    # Salva un turno settimanale controllando l'esistenza dell'allenatore e l'assenza di sovrapposizioni (RF7).
    def salvaTurno(self, idAllenatore: int, turno: Turno) -> Turno:
        self._verifica_admin()
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        if not isinstance(turno, Turno) or not turno.orarioValido():
            raise ValueError("Il turno specificato non e' valido.")
        allenatore = (
            self._consultazioneProfili.consultaAllenatore(idAllenatore)
            if self._consultazioneProfili is not None
            else self._archivio.trovaAllenatore(idAllenatore)
        )
        if allenatore is None:
            raise LookupError(f"Allenatore con id {idAllenatore} non trovato.")

        for esistente in self._archivio.elencaTurniAllenatore(idAllenatore):
            if esistente.getId() == turno.getId():
                continue
            if esistente.getGiorno() == turno.getGiorno():
                if (
                    turno.getOraInizio() < esistente.getOraFine()
                    and esistente.getOraInizio() < turno.getOraFine()
                ):
                    raise ValueError("Il turno si sovrappone ad un altro turno gia' pianificato.")

        turno_salvato = Turno(
            allenatore=allenatore,
            giorno=turno.getGiorno(),
            oraInizio=turno.getOraInizio(),
            oraFine=turno.getOraFine(),
            mansione=turno.getMansione(),
        )
        turno_salvato.setId(turno.getId())
        return self._archivio.salvaTurno(turno_salvato)

    # Recupera un singolo turno controllando che l'allenatore acceda solo ai propri (RF7, RF18).
    def consultaTurno(self, idTurno: int) -> Turno:
        if not isinstance(idTurno, int) or idTurno <= 0:
            raise ValueError("L'identificativo del turno deve essere un intero positivo.")
        turno = self._archivio.trovaTurno(idTurno)
        if turno is None:
            raise LookupError(f"Turno con id {idTurno} non trovato.")
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE, RuoloUtente.ALLENATORE)
            if u.getRuolo() == RuoloUtente.ALLENATORE and turno.getAllenatore().getId() != u.getId():
                raise PermissionError("Non puoi consultare i turni di un altro allenatore.")
        return turno

    # Elimina un turno lavorativo esistente (RF7).
    def eliminaTurno(self, idTurno: int) -> bool:
        self._verifica_admin()
        if not isinstance(idTurno, int) or idTurno <= 0:
            raise ValueError("L'identificativo del turno deve essere un intero positivo.")
        return self._archivio.eliminaTurno(idTurno)

    # Restituisce tutti i turni settimanali assegnati a un allenatore (RF7, RF18).
    def elencaTurniAllenatore(self, idAllenatore: int) -> list[Turno]:
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE, RuoloUtente.ALLENATORE)
            if u.getRuolo() == RuoloUtente.ALLENATORE and u.getId() != idAllenatore:
                raise PermissionError("Non puoi consultare i turni di un altro allenatore.")
        return self._archivio.elencaTurniAllenatore(idAllenatore)


# Gestisce prenotazioni e disdette alle lezioni con controllo anti-sovraffollamento (RF14, RF15).
class GestorePrenotazioni(IPrenotazioni, IConsultazioneOccupazione):

    # Inizializza il gestore prenotazioni con archivio e autenticazione opzionale.
    def __init__(
        self,
        archivio: IArchivio,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Inietta il gestore autenticazione per il controllo dei permessi.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Verifica se il cliente ha gia' una prenotazione confermata sulla lezione indicata.
    def esistePrenotazioneConfermata(self, idCliente: int, idLezione: int) -> bool:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idLezione, int) or idLezione <= 0:
            raise ValueError("L'identificativo della lezione deve essere un intero positivo.")
        return self._archivio.esistePrenotazioneConfermata(idCliente, idLezione)

    # Registra atomicamente la prenotazione controllando duplicati e capienza massima (RF14, UC14).
    def prenotaLezione(self, idCliente: int, idLezione: int) -> Prenotazione:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idLezione, int) or idLezione <= 0:
            raise ValueError("L'identificativo della lezione deve essere un intero positivo.")

        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.CLIENTE, RuoloUtente.AMMINISTRATORE)
            if u.getRuolo() == RuoloUtente.CLIENTE and u.getId() != idCliente:
                raise PermissionError("Non puoi effettuare prenotazioni per un altro cliente.")

        with self._archivio.transazione():
            cliente = self._archivio.trovaCliente(idCliente)
            if cliente is None:
                raise LookupError(f"Cliente con id {idCliente} non trovato.")
            lezione = self._archivio.trovaLezione(idLezione)
            if lezione is None:
                raise LookupError(f"Lezione con id {idLezione} non trovata.")
            if lezione.getDataOra() <= datetime.now():
                raise ValueError("Impossibile prenotare una lezione gia' iniziata o conclusa.")
            if self._archivio.esistePrenotazioneConfermata(idCliente, idLezione):
                raise ValueError("Esiste gia' una prenotazione confermata per questa lezione.")
            lezione.incrementaPostiPrenotati()
            self._archivio.salvaLezione(lezione)
            prenotazione = Prenotazione(cliente=cliente, lezione=lezione)
            return self._archivio.salvaPrenotazione(prenotazione)

    # Annulla atomicamente una prenotazione confermata e libera un posto nella lezione (RF15, UC15).
    def disdiciPrenotazione(self, idPrenotazione: int) -> None:
        if not isinstance(idPrenotazione, int) or idPrenotazione <= 0:
            raise ValueError("L'identificativo della prenotazione deve essere un intero positivo.")

        with self._archivio.transazione():
            pren = self._archivio.trovaPrenotazione(idPrenotazione)
            if pren is None:
                raise LookupError(f"Prenotazione {idPrenotazione} non trovata.")
            if self._autenticazione is not None:
                u = self._autenticazione.verificaRuolo(RuoloUtente.CLIENTE, RuoloUtente.AMMINISTRATORE)
                if u.getRuolo() == RuoloUtente.CLIENTE and pren.getCliente().getId() != u.getId():
                    raise PermissionError("Non puoi disdire la prenotazione di un altro cliente.")
            lezione = pren.getLezione()
            if lezione.getDataOra() <= datetime.now():
                raise ValueError("Impossibile disdire la prenotazione di una lezione gia' iniziata o conclusa.")
            pren.annulla()
            lezione.decrementaPostiPrenotati()
            self._archivio.salvaLezione(lezione)
            self._archivio.salvaPrenotazione(pren)

    # Restituisce tutte le prenotazioni effettuate da un cliente (RF14, RF15).
    def elencaPrenotazioniCliente(self, idCliente: int) -> list[Prenotazione]:
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.CLIENTE, RuoloUtente.AMMINISTRATORE)
            if u.getRuolo() == RuoloUtente.CLIENTE and u.getId() != idCliente:
                raise PermissionError("Non puoi consultare le prenotazioni di un altro cliente.")
        return self._archivio.elencaPrenotazioniCliente(idCliente)

    # Fornisce al package Sistema i dati di capienza e posti prenotati per le statistiche (RF20).
    def consultaOccupazione(self, inizio: date, fine: date) -> Mapping[int, Any]:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE)
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per la consultazione dell'occupazione non valido.")
        lezioni = self._archivio.elencaLezioniNelPeriodo(inizio, fine)
        return {
            l.getId(): {
                "nomeCorso": l.getCorso().getNomeCorso(),
                "dataOra": l.getDataOra(),
                "capienzaMassima": l.getCorso().getCapienzaMassima(),
                "postiPrenotati": l.getPostiPrenotati(),
            }
            for l in lezioni
        }


# Gestisce creazione, modifica e consultazione delle schede di allenamento (RF16, RF17).
class GestoreSchede(ISchede):

    # Inizializza il gestore schede con archivio, consultazione profili e autenticazione.
    def __init__(
        self,
        archivio: IArchivio,
        consultazioneProfili: Optional[IConsultazioneProfili] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._consultazioneProfili: Optional[IConsultazioneProfili] = consultazioneProfili
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Inietta la porta di consultazione profili del package Utente.
    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        self._consultazioneProfili = consultazioneProfili

    # Inietta il gestore autenticazione per il controllo dei permessi.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Crea una nuova scheda o aggiorna quella attiva del cliente (RF16, UC16).
    def creaOAggiornaScheda(
        self,
        idCliente: int,
        esercizi: str,
        durata: int,
        idAllenatore: Optional[int] = None,
    ) -> SchedaAllenamento:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(esercizi, str) or not esercizi.strip():
            raise ValueError("L'elenco degli esercizi non puo' essere vuoto.")
        if not isinstance(durata, int) or isinstance(durata, bool) or durata <= 0:
            raise ValueError("La durata della scheda in settimane deve essere un intero positivo.")
        if idAllenatore is not None and (not isinstance(idAllenatore, int) or idAllenatore <= 0):
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")

        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.ALLENATORE, RuoloUtente.AMMINISTRATORE)
            if idAllenatore is None and u.getRuolo() == RuoloUtente.ALLENATORE:
                idAllenatore = u.getId()

        cliente = self._archivio.trovaCliente(idCliente)
        if cliente is None:
            raise LookupError(f"Cliente con id {idCliente} non trovato.")

        if idAllenatore is None:
            allenatori = self._archivio.elencaAllenatori()
            if not allenatori:
                raise LookupError("Nessun allenatore registrato per assegnare la scheda.")
            allenatore = allenatori[0]
        else:
            allenatore = self._archivio.trovaAllenatore(idAllenatore)
            if allenatore is None:
                raise LookupError(f"Allenatore con id {idAllenatore} non trovato.")

        esistente = self._archivio.trovaSchedaCliente(idCliente)
        if esistente is not None:
            esistente.aggiornaProgramma(esercizi, durata)
            esistente.setAllenatore(allenatore)
            esistente.setDataCreazione(date.today())
            return self._archivio.salvaSchedaAllenamento(esistente)

        scheda = SchedaAllenamento(
            cliente=cliente,
            allenatore=allenatore,
            esercizi=esercizi,
            durataSettimane=durata,
        )
        return self._archivio.salvaSchedaAllenamento(scheda)

    # Restituisce la scheda di allenamento attiva del cliente se presente (RF17, UC17).
    def consultaScheda(self, idCliente: int) -> Optional[SchedaAllenamento]:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(
                RuoloUtente.ALLENATORE,
                RuoloUtente.AMMINISTRATORE,
                RuoloUtente.CLIENTE,
            )
            if u.getRuolo() == RuoloUtente.CLIENTE and u.getId() != idCliente:
                raise PermissionError("Non puoi consultare la scheda di un altro cliente.")
        return self._archivio.trovaSchedaCliente(idCliente)
