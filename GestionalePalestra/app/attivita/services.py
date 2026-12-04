"""Servizi applicativi del package Attivita': GestoreCorsiTurni, GestorePrenotazioni, GestoreSchede."""

from __future__ import annotations

from datetime import date
from typing import Any, Mapping, Optional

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


class GestoreCorsiTurni(ICorsiTurni):
    """Gestisce il catalogo corsi, il calendario delle lezioni e i turni degli allenatori (RF6, RF7, RF13, RF18)."""

    def __init__(
        self,
        archivio: IArchivio,
        consultazioneProfili: Optional[IConsultazioneProfili] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._consultazioneProfili: Optional[IConsultazioneProfili] = consultazioneProfili

    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        """Collega il contratto IConsultazioneProfili richiesto dal componente (Figura 28)."""
        self._consultazioneProfili = consultazioneProfili

    def salvaCorso(self, corso: Corso, idAllenatore: int) -> Corso:
        """RF6. Crea o modifica il corso verificando l'allenatore e la capienza rispetto alle prenotazioni."""
        if not isinstance(corso, Corso):
            raise ValueError("E' richiesto un oggetto Corso valido.")
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaCorso(self, idCorso: int) -> Corso:
        """RF6. Recupera il corso con orari, allenatore e capienza massima."""
        if not isinstance(idCorso, int) or idCorso <= 0:
            raise ValueError("L'identificativo del corso deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def eliminaCorso(self, idCorso: int) -> bool:
        """RF6. Elimina il corso nel rispetto dei vincoli sulle lezioni e prenotazioni associate."""
        if not isinstance(idCorso, int) or idCorso <= 0:
            raise ValueError("L'identificativo del corso deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaCalendario(self, inizio: date, fine: date) -> list[Lezione]:
        """RF13. Restituisce le lezioni in calendario previste nell'intervallo selezionato."""
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date del calendario non valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def salvaTurno(self, idAllenatore: int, turno: Turno) -> Turno:
        """RF7. Crea o modifica un turno settimanale controllando orari e sovrapposizioni."""
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        if not isinstance(turno, Turno) or not turno.orarioValido():
            raise ValueError("Il turno specificato non e' valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaTurno(self, idTurno: int) -> Turno:
        """RF7. Recupera il turno programmato e le relative mansioni."""
        if not isinstance(idTurno, int) or idTurno <= 0:
            raise ValueError("L'identificativo del turno deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def eliminaTurno(self, idTurno: int) -> bool:
        """RF7. Rimuove il turno dalla pianificazione settimanale."""
        if not isinstance(idTurno, int) or idTurno <= 0:
            raise ValueError("L'identificativo del turno deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def elencaTurniAllenatore(self, idAllenatore: int) -> list[Turno]:
        """RF18. Restituisce i turni settimanali e le mansioni assegnate a un allenatore."""
        if not isinstance(idAllenatore, int) or idAllenatore <= 0:
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")


class GestorePrenotazioni(IPrenotazioni, IConsultazioneOccupazione):
    """Gestisce le prenotazioni e disdette alle lezioni con controllo anti-sovraffollamento (RF14, RF15)."""

    def __init__(self, archivio: IArchivio) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio

    def esistePrenotazioneConfermata(self, idCliente: int, idLezione: int) -> bool:
        """Verifica se esiste gia' una prenotazione confermata per la coppia cliente-lezione."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idLezione, int) or idLezione <= 0:
            raise ValueError("L'identificativo della lezione deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def prenotaLezione(self, idCliente: int, idLezione: int) -> Prenotazione:
        """RF14. Verifica duplicati e capienza residua e registra la prenotazione nella stessa transazione."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idLezione, int) or idLezione <= 0:
            raise ValueError("L'identificativo della lezione deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def disdiciPrenotazione(self, idPrenotazione: int) -> None:
        """RF15. Annulla una prenotazione confermata liberando un posto disponibile nella lezione."""
        if not isinstance(idPrenotazione, int) or idPrenotazione <= 0:
            raise ValueError("L'identificativo della prenotazione deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaOccupazione(self, inizio: date, fine: date) -> Mapping[int, Any]:
        """Restituisce i dati di occupazione delle lezioni nel periodo per il calcolo delle statistiche."""
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per la consultazione dell'occupazione non valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")


class GestoreSchede(ISchede):
    """Gestisce la creazione, modifica e consultazione delle schede di allenamento (RF16, RF17)."""

    def __init__(
        self,
        archivio: IArchivio,
        consultazioneProfili: Optional[IConsultazioneProfili] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._consultazioneProfili: Optional[IConsultazioneProfili] = consultazioneProfili

    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        """Collega il contratto IConsultazioneProfili richiesto dal componente (Figura 28)."""
        self._consultazioneProfili = consultazioneProfili

    def creaOAggiornaScheda(
        self,
        idCliente: int,
        esercizi: str,
        durata: int,
        idAllenatore: Optional[int] = None,
    ) -> SchedaAllenamento:
        """RF16. Crea o aggiorna la scheda di allenamento personalizzata del cliente."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(esercizi, str) or not esercizi.strip():
            raise ValueError("L'elenco degli esercizi non puo' essere vuoto.")
        if not isinstance(durata, int) or isinstance(durata, bool) or durata <= 0:
            raise ValueError("La durata della scheda in settimane deve essere un intero positivo.")
        if idAllenatore is not None and (not isinstance(idAllenatore, int) or idAllenatore <= 0):
            raise ValueError("L'identificativo dell'allenatore deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def consultaScheda(self, idCliente: int) -> Optional[SchedaAllenamento]:
        """RF17. Recupera la scheda di allenamento attiva associata al cliente, oppure None se assente."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")
