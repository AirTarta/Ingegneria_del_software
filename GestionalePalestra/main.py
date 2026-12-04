"""Punto di ingresso dell'applicazione desktop Gestionale Palestra."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import time

from app.amministrazione.services import GestoreAbbonamenti, GestorePagamenti
from app.attivita.services import (
    GestoreCorsiTurni,
    GestorePrenotazioni,
    GestoreSchede,
)
from app.interfaces.i_archivio import IArchivio
from app.sistema.services import (
    GestoreBackup,
    GestoreScadenze,
    GestoreStatistiche,
)
from app.utente.services import GestoreAnagrafica, GestoreAutenticazione


@dataclass
class ContenitoreServizi:
    """Raccoglie e collega tutti i gestori applicativi secondo il Diagramma dei Componenti (Figura 28)."""

    archivio: IArchivio
    autenticazione: GestoreAutenticazione
    anagrafica: GestoreAnagrafica
    abbonamenti: GestoreAbbonamenti
    pagamenti: GestorePagamenti
    corsiTurni: GestoreCorsiTurni
    prenotazioni: GestorePrenotazioni
    schede: GestoreSchede
    backup: GestoreBackup
    scadenze: GestoreScadenze
    statistiche: GestoreStatistiche


def costruisciServizi(
    archivio: IArchivio,
    cartellaBackup: str,
    orarioBackupDefault: time = time(23, 0),
) -> ContenitoreServizi:
    """Istanzia e assembla le porte fornite/richieste tra i quattro componenti applicativi."""
    autenticazione = GestoreAutenticazione(archivio=archivio)
    abbonamenti = GestoreAbbonamenti(archivio=archivio)

    anagrafica = GestoreAnagrafica(
        archivio=archivio,
        scadenzeAbbonamenti=abbonamenti,
    )
    pagamenti = GestorePagamenti(
        archivio=archivio,
        consultazioneProfili=anagrafica,
    )
    corsi_turni = GestoreCorsiTurni(
        archivio=archivio,
        consultazioneProfili=anagrafica,
    )
    prenotazioni = GestorePrenotazioni(archivio=archivio)
    schede = GestoreSchede(
        archivio=archivio,
        consultazioneProfili=anagrafica,
    )
    backup = GestoreBackup(
        percorsoDestinazione=cartellaBackup,
        orarioPianificato=orarioBackupDefault,
        automatico=True,
        archivio=archivio,
    )
    scadenze = GestoreScadenze(
        archivio=archivio,
        certificati=anagrafica,
        scadenzeAbbonamenti=abbonamenti,
    )
    statistiche = GestoreStatistiche(
        archivio=archivio,
        consultazioneIncassi=pagamenti,
        consultazioneOccupazione=prenotazioni,
    )

    return ContenitoreServizi(
        archivio=archivio,
        autenticazione=autenticazione,
        anagrafica=anagrafica,
        abbonamenti=abbonamenti,
        pagamenti=pagamenti,
        corsiTurni=corsi_turni,
        prenotazioni=prenotazioni,
        schede=schede,
        backup=backup,
        scadenze=scadenze,
        statistiche=statistiche,
    )


def main() -> int:
    """Avvia il Gestionale Palestra (verra' collegato a SQLite nello Step 2 e a PyQt6 nello Step 3)."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    print(
        "Gestionale Palestra - Scheletro architetturale pronto.\n"
        f"Percorso dati previsto: {os.path.join(data_dir, 'palestra.sqlite')}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
