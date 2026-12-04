# Punto di ingresso dell'applicazione desktop Gestionale Palestra.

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


# Raccoglie e collega tutti i gestori applicativi secondo il Diagramma dei Componenti (Figura 28).
@dataclass
class ContenitoreServizi:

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


# Istanzia e assembla le porte fornite/richieste tra i quattro componenti applicativi.
def costruisciServizi(
    archivio: IArchivio,
    cartellaBackup: str,
    orarioBackupDefault: time = time(23, 0),
) -> ContenitoreServizi:
    # Gestori base che dipendono dal solo archivio di persistenza (e autenticazione condivisa per i permessi)
    autenticazione = GestoreAutenticazione(archivio=archivio)
    abbonamenti = GestoreAbbonamenti(
        archivio=archivio,
        autenticazione=autenticazione,
    )

    # Gestori anagrafici, amministrativi e delle attivita' collegati tramite le rispettive porte
    anagrafica = GestoreAnagrafica(
        archivio=archivio,
        scadenzeAbbonamenti=abbonamenti,
        autenticazione=autenticazione,
    )
    pagamenti = GestorePagamenti(
        archivio=archivio,
        consultazioneProfili=anagrafica,
        autenticazione=autenticazione,
    )
    corsi_turni = GestoreCorsiTurni(
        archivio=archivio,
        consultazioneProfili=anagrafica,
        autenticazione=autenticazione,
    )
    prenotazioni = GestorePrenotazioni(
        archivio=archivio,
        autenticazione=autenticazione,
    )
    schede = GestoreSchede(
        archivio=archivio,
        consultazioneProfili=anagrafica,
        autenticazione=autenticazione,
    )

    # Gestori di sistema per backup, controllo scadenze e statistiche aggregate
    backup = GestoreBackup(
        percorsoDestinazione=cartellaBackup,
        orarioPianificato=orarioBackupDefault,
        automatico=True,
        archivio=archivio,
        autenticazione=autenticazione,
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
        autenticazione=autenticazione,
    )

    # Restituzione del contenitore completo con tutti i servizi collegati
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


# Avvia il Gestionale Palestra (verrà collegato a SQLite nello Step 2 e a PyQt6 nello Step 3).
def main() -> int:
    # Inizializza la directory dati locale relativa alla posizione del modulo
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
