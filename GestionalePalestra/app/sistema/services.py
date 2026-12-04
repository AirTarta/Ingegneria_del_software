"""Servizi applicativi del package Sistema: GestoreBackup, GestoreScadenze, GestoreStatistiche."""

from __future__ import annotations

import calendar
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any, Mapping, Optional

from app.interfaces.amministrazione_interfaces import (
    IConsultazioneIncassi,
    IScadenzeAbbonamenti,
)
from app.interfaces.attivita_interfaces import IConsultazioneOccupazione
from app.interfaces.i_archivio import IArchivio
from app.interfaces.sistema_interfaces import IBackup, IStatistiche
from app.interfaces.utente_interfaces import ICertificati
from app.sistema.models import CopiaBackup, Esito


class GestoreBackup(IBackup):
    """Gestisce la pianificazione automatica giornaliera, l'esecuzione e il ripristino dei backup (RF23)."""

    def __init__(
        self,
        percorsoDestinazione: str,
        orarioPianificato: time,
        automatico: bool = True,
        archivio: Optional[IArchivio] = None,
    ) -> None:
        self._percorsoDestinazione: str = ""
        self._orarioPianificato: time = time(23, 0)
        self._automatico: bool = True
        self._archivio: Optional[IArchivio] = archivio

        self.setPercorsoDestinazione(percorsoDestinazione)
        self.setOrarioPianificato(orarioPianificato)
        self.setAutomatico(automatico)

    def setArchivio(self, archivio: IArchivio) -> None:
        self._archivio = archivio

    def configuraOrario(self, orario: time) -> None:
        """RF23. Aggiorna l'orario del backup giornaliero mantenendo il valore precedente se invalido."""
        self.setOrarioPianificato(orario)
        if self._archivio is not None:
            raise NotImplementedError("Salvataggio configurazione su IArchivio previsto nello Step 2.")

    def eseguiBackupPianificato(self, adesso: datetime) -> CopiaBackup:
        """RF23. Esegue una copia coerente di palestra.sqlite (tramite SQLite Backup API) quando dovuta."""
        if not isinstance(adesso, datetime):
            raise ValueError("Il timestamp corrente deve essere un oggetto datetime valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (SQLite Backup API).")

    def ripristinaCopia(self, copia: CopiaBackup) -> None:
        """RF23. Verifica la copia selezionata ed esegue il ripristino esclusivo del database."""
        if not isinstance(copia, CopiaBackup):
            raise ValueError("E' richiesto un oggetto CopiaBackup valido.")
        if copia.getEsito() != Esito.COMPLETATO:
            raise ValueError("Impossibile ripristinare una copia di backup fallita o incompleta.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (SQLite Backup API).")

    def getAutomatico(self) -> bool:
        return self._automatico

    def getOrarioPianificato(self) -> time:
        return self._orarioPianificato

    def getPercorsoDestinazione(self) -> str:
        return self._percorsoDestinazione

    def setAutomatico(self, automatico: bool) -> None:
        if not isinstance(automatico, bool):
            raise ValueError("Il flag di backup automatico deve essere un valore booleano.")
        self._automatico = automatico

    def setOrarioPianificato(self, orarioPianificato: time) -> None:
        if not isinstance(orarioPianificato, time):
            raise ValueError("L'orario pianificato del backup deve essere un oggetto time valido.")
        self._orarioPianificato = orarioPianificato

    def setPercorsoDestinazione(self, percorsoDestinazione: str) -> None:
        if not isinstance(percorsoDestinazione, str) or not percorsoDestinazione.strip():
            raise ValueError("Il percorso di destinazione dei backup e' obbligatorio.")
        self._percorsoDestinazione = percorsoDestinazione.strip()


class GestoreScadenze:
    """Esegue la verifica quotidiana delle scadenze e la generazione degli avvisi automatici (RF21, RF22)."""

    PREAVVISO_CERTIFICATO_GIORNI = 14
    TOLLERANZA_SOSPESIONE_CERTIFICATO_GIORNI = 7

    def __init__(
        self,
        archivio: IArchivio,
        certificati: Optional[ICertificati] = None,
        scadenzeAbbonamenti: Optional[IScadenzeAbbonamenti] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._certificati: Optional[ICertificati] = certificati
        self._scadenzeAbbonamenti: Optional[IScadenzeAbbonamenti] = scadenzeAbbonamenti

    def setCollaboratori(
        self,
        certificati: ICertificati,
        scadenzeAbbonamenti: IScadenzeAbbonamenti,
    ) -> None:
        """Collega i contratti ICertificati e IScadenzeAbbonamenti (Figura 28)."""
        self._certificati = certificati
        self._scadenzeAbbonamenti = scadenzeAbbonamenti

    def verificaScadenze(self, oggi: date) -> None:
        """RF21. Scansiona clienti, abbonamenti e certificati aggiornando stati e sospensioni mediche."""
        if not isinstance(oggi, date):
            raise ValueError("La data di riferimento per la verifica scadenze non e' valida.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    def generaAvvisi(self, idCliente: int, oggi: date) -> int:
        """RF22. Genera senza duplicazioni gli avvisi dovuti per il cliente (es. -14 giorni o scaduto)."""
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(oggi, date):
            raise ValueError("La data di riferimento non e' valida.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")


class GestoreStatistiche(IStatistiche):
    """Aggrega i dati operativi e contabili per i report mensili e l'occupazione dei corsi (RF20)."""

    def __init__(
        self,
        archivio: Optional[IArchivio] = None,
        consultazioneIncassi: Optional[IConsultazioneIncassi] = None,
        consultazioneOccupazione: Optional[IConsultazioneOccupazione] = None,
    ) -> None:
        self._archivio: Optional[IArchivio] = archivio
        self._consultazioneIncassi: Optional[IConsultazioneIncassi] = consultazioneIncassi
        self._consultazioneOccupazione: Optional[IConsultazioneOccupazione] = consultazioneOccupazione

    def setCollaboratori(
        self,
        consultazioneIncassi: IConsultazioneIncassi,
        consultazioneOccupazione: IConsultazioneOccupazione,
    ) -> None:
        """Collega i contratti IConsultazioneIncassi e IConsultazioneOccupazione (Figura 28)."""
        self._consultazioneIncassi = consultazioneIncassi
        self._consultazioneOccupazione = consultazioneOccupazione

    def reportIncassiMensili(self, anno: int, mese: int) -> Decimal:
        """RF20. Calcola il totale degli incassi completati nel mese selezionato (Decimal('0.00') se assenti)."""
        if not isinstance(anno, int) or isinstance(anno, bool) or anno < 2000 or anno > 9999:
            raise ValueError("L'anno di riferimento non e' valido.")
        if not isinstance(mese, int) or isinstance(mese, bool) or mese < 1 or mese > 12:
            raise ValueError("Il mese di riferimento deve essere compreso tra 1 e 12.")

        if self._consultazioneIncassi is None:
            raise NotImplementedError(
                "Collegare IConsultazioneIncassi o IArchivio nello Step 2 per estrarre i pagamenti."
            )

        ultimo_giorno = calendar.monthrange(anno, mese)[1]
        inizio = date(anno, mese, 1)
        fine = date(anno, mese, ultimo_giorno)
        pagamenti = self._consultazioneIncassi.consultaIncassiCompletati(inizio, fine)

        totale = Decimal("0.00")
        for pag in pagamenti:
            if pag.incassoConfermato():
                totale += Decimal(f"{pag.getImporto():.2f}")
        return totale

    def statisticheOccupazione(self, inizio: date, fine: date) -> Mapping[str, Any]:
        """RF20. Calcola i dati sintetici di occupazione delle lezioni nel periodo selezionato."""
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per le statistiche non valido.")

        if self._consultazioneOccupazione is None:
            raise NotImplementedError(
                "Collegare IConsultazioneOccupazione o IArchivio nello Step 2 per estrarre l'occupazione."
            )

        dati_lezioni = self._consultazioneOccupazione.consultaOccupazione(inizio, fine)
        totale_lezioni = len(dati_lezioni)
        posti_totali = 0
        prenotazioni_totali = 0

        for voce in dati_lezioni.values():
            if isinstance(voce, Mapping):
                posti_totali += int(voce.get("capienzaMassima", 0))
                prenotazioni_totali += int(voce.get("postiPrenotati", 0))

        tasso_medio = (prenotazioni_totali / posti_totali * 100.0) if posti_totali > 0 else 0.0
        return {
            "inizio": inizio,
            "fine": fine,
            "totaleLezioni": totale_lezioni,
            "postiTotali": posti_totali,
            "prenotazioniConfermate": prenotazioni_totali,
            "percentualeOccupazioneMedia": round(tasso_medio, 2),
            "dettaglioLezioni": dict(dati_lezioni),
        }
