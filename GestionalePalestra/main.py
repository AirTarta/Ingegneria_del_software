# Punto di ingresso dell'applicazione desktop Gestionale Palestra.

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import Optional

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
        autenticazione=autenticazione,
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


# Avvia il Gestionale Palestra collegando ArchivioSQLite (palestra.sqlite) e la GUI PyQt6.
def main() -> int:
    from PyQt6.QtCore import QEvent, QObject, QTimer
    from PyQt6.QtWidgets import QApplication, QDialog, QMainWindow

    from app.persistence import ArchivioSQLite
    from app.utente.models import RuoloUtente
    from app.views import (
        TEMA_GLOBALE_QSS,
        AdminWindow,
        AllenatoreWindow,
        ClienteWindow,
        LoginDialog,
    )

    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base_dir, "data")
    backup_dir = os.path.join(data_dir, "backup")
    os.makedirs(data_dir, exist_ok=True)
    os.makedirs(backup_dir, exist_ok=True)

    db_path = os.path.join(data_dir, "palestra.sqlite")
    archivio = ArchivioSQLite(db_path)
    servizi = costruisciServizi(archivio=archivio, cartellaBackup=backup_dir)

    # Verifica giornaliera delle scadenze e del backup automatico all'avvio (RF21, RF22, RF23)
    adesso_avvio = datetime.now()
    ultima_verifica = adesso_avvio.date()
    servizi.scadenze.verificaScadenze(ultima_verifica)
    try:
        servizi.backup.eseguiBackupSeDovuto(adesso_avvio)
    except Exception:
        pass

    app = QApplication(sys.argv)
    app.setApplicationName("Gestionale Palestra")
    # Evita che la chiusura della finestra di ruolo termini l'app prima di riaprire il login.
    app.setQuitOnLastWindowClosed(False)
    app.setStyleSheet(TEMA_GLOBALE_QSS)

    # Controlla periodicamente il cambio giorno per la verifica scadenze (RF21/RF22) e il backup pianificato (RF23).
    def tick_manutenzione() -> None:
        nonlocal ultima_verifica
        adesso = datetime.now()
        oggi = adesso.date()
        if oggi != ultima_verifica:
            ultima_verifica = oggi
            servizi.scadenze.verificaScadenze(oggi)
        try:
            servizi.backup.eseguiBackupSeDovuto(adesso)
        except Exception:
            pass

    timer = QTimer()
    timer.timeout.connect(tick_manutenzione)
    timer.start(60_000)

    finestra_attiva: Optional[QMainWindow] = None
    stato_sessione = {"logout": False}

    # Chiude l'applicazione se la finestra di ruolo viene chiusa senza passare dal pulsante Esci.
    class _FiltroChiusuraFinestra(QObject):
        def eventFilter(self, obj: QObject, event: QEvent) -> bool:
            if event.type() == QEvent.Type.Close and not stato_sessione["logout"]:
                QTimer.singleShot(0, app.quit)
            return False

    # Mostra la finestra di login (o configurazione primo avvio) e apre la dashboard del ruolo autenticato (RF1).
    def apri_sessione() -> None:
        nonlocal finestra_attiva
        stato_sessione["logout"] = False
        dlg = LoginDialog(servizi)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            app.quit()
            return
        utente = servizi.autenticazione.getUtilizzatoreCorrente()
        if utente is None:
            app.quit()
            return

        # Chiude la finestra del ruolo corrente e riapre il dialogo di login.
        def on_logout() -> None:
            nonlocal finestra_attiva
            stato_sessione["logout"] = True
            if finestra_attiva is not None:
                finestra_attiva.close()
                finestra_attiva = None
            QTimer.singleShot(0, apri_sessione)

        ruolo = utente.getRuolo()
        win: QMainWindow
        if ruolo == RuoloUtente.AMMINISTRATORE:
            win = AdminWindow(servizi, on_logout)
        elif ruolo == RuoloUtente.ALLENATORE:
            win = AllenatoreWindow(servizi, on_logout)
        else:
            win = ClienteWindow(servizi, on_logout)
        finestra_attiva = win
        win.installEventFilter(_FiltroChiusuraFinestra(win))
        win.show()

    try:
        QTimer.singleShot(0, apri_sessione)
        return app.exec()
    finally:
        timer.stop()
        archivio.chiudi()


if __name__ == "__main__":
    raise SystemExit(main())
