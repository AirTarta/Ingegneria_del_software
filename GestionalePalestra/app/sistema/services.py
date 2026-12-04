# Servizi applicativi del package Sistema: GestoreBackup, GestoreScadenze, GestoreStatistiche.

from __future__ import annotations

import calendar
from datetime import date, datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Mapping, Optional

from app.interfaces.amministrazione_interfaces import (
    IConsultazioneIncassi,
    IScadenzeAbbonamenti,
)
from app.interfaces.attivita_interfaces import IConsultazioneOccupazione
from app.interfaces.i_archivio import IArchivio
from app.interfaces.sistema_interfaces import IBackup, IStatistiche
from app.interfaces.utente_interfaces import ICertificati
from app.sistema.models import CopiaBackup, Esito

if TYPE_CHECKING:
    from app.utente.services import GestoreAutenticazione


# Gestisce la pianificazione automatica giornaliera, l'esecuzione e il ripristino dei backup (RF23).
class GestoreBackup(IBackup):

    # Inizializza il gestore validando percorso di destinazione, orario pianificato, modalita' automatica e autenticazione.
    def __init__(
        self,
        percorsoDestinazione: str,
        orarioPianificato: time,
        automatico: bool = True,
        archivio: Optional[IArchivio] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        self._percorsoDestinazione: str = ""
        self._orarioPianificato: time = time(23, 0)
        self._automatico: bool = True
        self._archivio: Optional[IArchivio] = archivio
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

        self.setPercorsoDestinazione(percorsoDestinazione)
        self.setOrarioPianificato(orarioPianificato)
        self.setAutomatico(automatico)

    # Collega o aggiorna il riferimento al repository IArchivio.
    def setArchivio(self, archivio: IArchivio) -> None:
        self._archivio = archivio

    # Collega il gestore autenticazione per la verifica dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # RF23: aggiorna l'orario del backup giornaliero (mantiene il precedente se la validazione fallisce).
    def configuraOrario(self, orario: time) -> None:
        self.setOrarioPianificato(orario)
        # Se l'archivio e' collegato, la persistenza della configurazione e' demandata allo Step 2.
        if self._archivio is not None:
            raise NotImplementedError("Salvataggio configurazione su IArchivio previsto nello Step 2.")

    # RF23: esegue una copia coerente di palestra.sqlite (tramite SQLite Backup API) quando dovuta.
    def eseguiBackupPianificato(self, adesso: datetime) -> CopiaBackup:
        if not isinstance(adesso, datetime):
            raise ValueError("Il timestamp corrente deve essere un oggetto datetime valido.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (SQLite Backup API).")

    # RF23: verifica la copia selezionata ed esegue il ripristino esclusivo del database.
    def ripristinaCopia(self, copia: CopiaBackup) -> None:
        if not isinstance(copia, CopiaBackup):
            raise ValueError("E' richiesto un oggetto CopiaBackup valido.")
        # Consentito il ripristino solo da copie concluse con esito COMPLETATO.
        if copia.getEsito() != Esito.COMPLETATO:
            raise ValueError("Impossibile ripristinare una copia di backup fallita o incompleta.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (SQLite Backup API).")

    # Accessori (getter) della configurazione di backup.
    def getAutomatico(self) -> bool:
        return self._automatico

    def getOrarioPianificato(self) -> time:
        return self._orarioPianificato

    def getPercorsoDestinazione(self) -> str:
        return self._percorsoDestinazione

    # Mutatori (setter) con validazione: booleano, oggetto time e percorso stringa non vuoto.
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


# Esegue la verifica quotidiana delle scadenze e la generazione degli avvisi automatici (RF21, RF22).
class GestoreScadenze:

    # Soglie temporali (in giorni) per preavviso scadenza certificato e tolleranza prima della sospensione.
    PREAVVISO_CERTIFICATO_GIORNI = 14
    TOLLERANZA_SOSPESIONE_CERTIFICATO_GIORNI = 7

    # Inizializza il gestore richiedendo IArchivio obbligatorio e collaboratori opzionali.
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

    # Collega i contratti ICertificati e IScadenzeAbbonamenti (Figura 28).
    def setCollaboratori(
        self,
        certificati: ICertificati,
        scadenzeAbbonamenti: IScadenzeAbbonamenti,
    ) -> None:
        self._certificati = certificati
        self._scadenzeAbbonamenti = scadenzeAbbonamenti

    # RF21: scansiona clienti, abbonamenti e certificati aggiornando stati e sospensioni mediche.
    def verificaScadenze(self, oggi: date) -> None:
        if not isinstance(oggi, date):
            raise ValueError("La data di riferimento per la verifica scadenze non e' valida.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")

    # RF22: genera senza duplicazioni gli avvisi dovuti per il cliente (es. -14 giorni o scaduto).
    def generaAvvisi(self, idCliente: int, oggi: date) -> int:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(oggi, date):
            raise ValueError("La data di riferimento non e' valida.")
        raise NotImplementedError("Da collegare a IArchivio nello Step 2 (persistenza SQLite).")


# Aggrega i dati operativi e contabili per i report mensili e l'occupazione dei corsi (RF20).
class GestoreStatistiche(IStatistiche):

    # Inizializza il gestore con archivio, contratti di consultazione e autenticazione opzionali.
    def __init__(
        self,
        archivio: Optional[IArchivio] = None,
        consultazioneIncassi: Optional[IConsultazioneIncassi] = None,
        consultazioneOccupazione: Optional[IConsultazioneOccupazione] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        self._archivio: Optional[IArchivio] = archivio
        self._consultazioneIncassi: Optional[IConsultazioneIncassi] = consultazioneIncassi
        self._consultazioneOccupazione: Optional[IConsultazioneOccupazione] = consultazioneOccupazione
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Collega i contratti IConsultazioneIncassi e IConsultazioneOccupazione (Figura 28).
    def setCollaboratori(
        self,
        consultazioneIncassi: IConsultazioneIncassi,
        consultazioneOccupazione: IConsultazioneOccupazione,
    ) -> None:
        self._consultazioneIncassi = consultazioneIncassi
        self._consultazioneOccupazione = consultazioneOccupazione

    # Collega il gestore autenticazione per la verifica dei permessi di ruolo.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # RF20: calcola il totale degli incassi completati nel mese selezionato (Decimal('0.00') se assenti).
    def reportIncassiMensili(self, anno: int, mese: int) -> Decimal:
        if not isinstance(anno, int) or isinstance(anno, bool) or anno < 2000 or anno > 9999:
            raise ValueError("L'anno di riferimento non e' valido.")
        if not isinstance(mese, int) or isinstance(mese, bool) or mese < 1 or mese > 12:
            raise ValueError("Il mese di riferimento deve essere compreso tra 1 e 12.")

        if self._consultazioneIncassi is None:
            raise NotImplementedError(
                "Collegare IConsultazioneIncassi o IArchivio nello Step 2 per estrarre i pagamenti."
            )

        # Determina l'intervallo completo del mese ed estrae i pagamenti dal contratto applicativo.
        ultimo_giorno = calendar.monthrange(anno, mese)[1]
        inizio = date(anno, mese, 1)
        fine = date(anno, mese, ultimo_giorno)
        pagamenti = self._consultazioneIncassi.consultaIncassiCompletati(inizio, fine)

        # Somma in Decimal a 2 cifre decimali i soli pagamenti confermati.
        totale = Decimal("0.00")
        for pag in pagamenti:
            if pag.incassoConfermato():
                totale += Decimal(f"{pag.getImporto():.2f}")
        return totale

    # RF20: calcola i dati sintetici di occupazione delle lezioni nel periodo selezionato.
    def statisticheOccupazione(self, inizio: date, fine: date) -> Mapping[str, Any]:
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per le statistiche non valido.")

        if self._consultazioneOccupazione is None:
            raise NotImplementedError(
                "Collegare IConsultazioneOccupazione o IArchivio nello Step 2 per estrarre l'occupazione."
            )

        # Aggrega capienza totale e prenotazioni confermate sulle voci restituite.
        dati_lezioni = self._consultazioneOccupazione.consultaOccupazione(inizio, fine)
        totale_lezioni = len(dati_lezioni)
        posti_totali = 0
        prenotazioni_totali = 0

        for voce in dati_lezioni.values():
            if isinstance(voce, Mapping):
                posti_totali += int(voce.get("capienzaMassima", 0))
                prenotazioni_totali += int(voce.get("postiPrenotati", 0))

        # Calcola la percentuale media di occupazione evitando divisioni per zero.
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
