# Servizi applicativi del package Attivita': GestoreCorsiTurni, GestorePrenotazioni, GestoreSchede.

from __future__ import annotations

from datetime import date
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

if TYPE_CHECKING:
    from app.utente.services import GestoreAutenticazione


# Gestisce catalogo corsi, calendario lezioni e turni degli allenatori (RF6, RF7, RF13, RF18).
class GestoreCorsiTurni(ICorsiTurni):

    # Inizializza il gestore con IArchivio obbligatorio, consultazione profili e autenticazione opzionali.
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

    # Collega il contratto IConsultazioneProfili richiesto dal componente (Figura 28).
    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        self._consultazioneProfili = consultazioneProfili

    # Collega il gestore autenticazione per la verifica dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # RF6. Valida corso e idAllenatore; persistenza su IArchivio prevista nello Step 2.
    def salvaCorso(self, corso: Corso, idAllenatore: int) -> Corso:
        if not isinstance(corso, Corso):
            raise ValueError("E' richiesto un oggetto Corso valido.")
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF6. Valida idCorso; recupero di corso, orari, allenatore e capienza previsto nello Step 2.
    def consultaCorso(self, idCorso: int) -> Corso:
        if not isinstance(idCorso, int) or idCorso <= 0:
            raise ValueError("L'identificativo del corso deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF6. Valida idCorso; eliminazione con verifica dei vincoli su lezioni e prenotazioni prevista nello Step 2.
    def eliminaCorso(self, idCorso: int) -> bool:
        if not isinstance(idCorso, int) or idCorso <= 0:
            raise ValueError("L'identificativo del corso deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF13. Valida l'intervallo [inizio, fine]; lettura lezioni in calendario prevista nello Step 2.
    def consultaCalendario(self, inizio: date, fine: date) -> list[Lezione]:
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date del calendario non valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF7. Valida idAllenatore e orari del turno; controllo sovrapposizioni e salvataggio previsti nello Step 2.
    def salvaTurno(self, idAllenatore: int, turno: Turno) -> Turno:
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        if not isinstance(turno, Turno) or not turno.orarioValido():
            raise ValueError("Il turno specificato non e' valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF7. Valida idTurno; recupero del turno programmato e mansioni previsto nello Step 2.
    def consultaTurno(self, idTurno: int) -> Turno:
        if not isinstance(idTurno, int) or idTurno <= 0:
            raise ValueError("L'identificativo del turno deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF7. Valida idTurno; rimozione dalla pianificazione settimanale prevista nello Step 2.
    def eliminaTurno(self, idTurno: int) -> bool:
        if not isinstance(idTurno, int) or idTurno <= 0:
            raise ValueError("L'identificativo del turno deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF18. Valida idAllenatore; elenco turni settimanali e mansioni previsto nello Step 2.
    def elencaTurniAllenatore(self, idAllenatore: int) -> list[Turno]:
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")


# Gestisce prenotazioni e disdette alle lezioni con controllo anti-sovraffollamento (RF14, RF15).
class GestorePrenotazioni(IPrenotazioni, IConsultazioneOccupazione):

    # Inizializza il gestore richiedendo un riferimento valido a IArchivio e l'autenticazione opzionale.
    def __init__(
        self,
        archivio: IArchivio,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Collega il gestore autenticazione per la verifica dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Valida gli ID; verifica esistenza di una prenotazione confermata cliente-lezione prevista nello Step 2.
    def esistePrenotazioneConfermata(self, idCliente: int, idLezione: int) -> bool:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idLezione, int) or idLezione <= 0:
            raise ValueError("L'identificativo della lezione deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF14. Valida gli ID; controllo duplicati, capienza residua e registrazione transazionale previsti nello Step 2.
    def prenotaLezione(self, idCliente: int, idLezione: int) -> Prenotazione:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idLezione, int) or idLezione <= 0:
            raise ValueError("L'identificativo della lezione deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF15. Valida idPrenotazione; annullamento e liberazione del posto sulla lezione previsti nello Step 2.
    def disdiciPrenotazione(self, idPrenotazione: int) -> None:
        if not isinstance(idPrenotazione, int) or idPrenotazione <= 0:
            raise ValueError("L'identificativo della prenotazione deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # Valida l'intervallo [inizio, fine]; aggregazione occupazione lezioni per statistiche prevista nello Step 2.
    def consultaOccupazione(self, inizio: date, fine: date) -> Mapping[int, Any]:
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per la consultazione dell'occupazione non valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")


# Gestisce creazione, modifica e consultazione delle schede di allenamento (RF16, RF17).
class GestoreSchede(ISchede):

    # Inizializza il gestore con IArchivio obbligatorio, IConsultazioneProfili e autenticazione opzionali.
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

    # Collega il contratto IConsultazioneProfili richiesto dal componente (Figura 28).
    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        self._consultazioneProfili = consultazioneProfili

    # Collega il gestore autenticazione per la verifica dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # RF16. Valida cliente, esercizi non vuoti, durata > 0 (no bool) e allenatore opzionale; persistenza nello Step 2.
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
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF17. Valida idCliente; recupero della scheda attiva o None previsto nello Step 2.
    def consultaScheda(self, idCliente: int) -> Optional[SchedaAllenamento]:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")
