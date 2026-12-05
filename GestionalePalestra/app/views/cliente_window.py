# Finestra principale per il ruolo Cliente (RF4, RF8, RF11, RF12, RF13-RF15, RF17, RF19, RF22, Figura 33).

from __future__ import annotations

from datetime import date, timedelta
from typing import Callable, Optional

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.amministrazione.models import Pagamento, StatoPagamento
from app.attivita.models import Lezione, Prenotazione, StatoPrenotazione
from app.sistema.models import Avviso
from app.utente.models import Cliente
from app.views.profilo_widget import ProfiloWidget
from app.views.ricevuta_dialog import RicevutaDialog
from main import ContenitoreServizi


# Dashboard del Cliente con calendario corsi, prenotazioni, scheda, abbonamento, pagamenti, avvisi e profilo.
class ClienteWindow(QMainWindow):
    # Inizializza la finestra del cliente autenticato e carica tutte le schede dell'area personale.
    def __init__(
        self,
        servizi: ContenitoreServizi,
        on_logout: Callable[[], None],
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self._servizi = servizi
        self._on_logout = on_logout
        u = self._servizi.autenticazione.getUtilizzatoreCorrente()
        assert isinstance(u, Cliente)
        self._cliente: Cliente = u

        self._lezioni: list[Lezione] = []
        self._prenotazioni: list[Prenotazione] = []
        self._pagamenti: list[Pagamento] = []
        self._avvisi: list[Avviso] = []

        nome_completo = f"{self._cliente.getNome()} {self._cliente.getCognome()}"
        self.setWindowTitle(f"Gestionale Palestra - Area Cliente ({nome_completo})")
        self.resize(980, 680)

        central = QWidget(self)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        top_bar = QHBoxLayout()
        lbl_user = QLabel(f"Cliente autenticato: {nome_completo}", self)
        lbl_user.setStyleSheet("font-weight: bold;")
        btn_aggiorna = QPushButton("Aggiorna Dati", self)
        btn_aggiorna.clicked.connect(self.aggiorna_tutto)
        btn_logout = QPushButton("Logout", self)
        btn_logout.clicked.connect(self._esegui_logout)
        top_bar.addWidget(lbl_user)
        top_bar.addStretch()
        top_bar.addWidget(btn_aggiorna)
        top_bar.addWidget(btn_logout)
        root.addLayout(top_bar)

        self._tabs = QTabWidget(self)
        root.addWidget(self._tabs)

        self._tabs.addTab(self._build_tab_calendario(), "Calendario e Prenotazioni")
        self._tabs.addTab(self._build_tab_scheda(), "Scheda di Allenamento")
        self._tabs.addTab(self._build_tab_abbonamento(), "Abbonamento e Certificato")
        self._tabs.addTab(self._build_tab_pagamenti(), "Pagamenti e Ricevute")
        self._tabs.addTab(self._build_tab_avvisi(), "Avvisi")
        self._profilo_widget = ProfiloWidget(self._servizi, self)
        self._tabs.addTab(self._profilo_widget, "Profilo")

        self.aggiorna_tutto()

    # Chiude la sessione corrente e ritorna alla schermata di accesso.
    def _esegui_logout(self) -> None:
        self._servizi.autenticazione.chiudiSessione()
        self._on_logout()

    # --- Tab 1: Calendario e Prenotazioni (RF13, RF14, RF15) ---

    # Costruisce la scheda con calendario lezioni disponibili e tabella delle prenotazioni del cliente (RF13-RF15).
    def _build_tab_calendario(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)

        filtro = QHBoxLayout()
        self._cal_inizio = QDateEdit(QDate.currentDate(), w)
        self._cal_inizio.setCalendarPopup(True)
        self._cal_fine = QDateEdit(QDate.currentDate().addDays(14), w)
        self._cal_fine.setCalendarPopup(True)
        btn_cerca = QPushButton("Mostra Calendario", w)
        btn_cerca.clicked.connect(self._aggiorna_calendario)
        btn_prenota = QPushButton("Prenota Lezione Selezionata", w)
        btn_prenota.clicked.connect(self._prenota_lezione)
        filtro.addWidget(QLabel("Dal:", w))
        filtro.addWidget(self._cal_inizio)
        filtro.addWidget(QLabel("Al:", w))
        filtro.addWidget(self._cal_fine)
        filtro.addWidget(btn_cerca)
        filtro.addStretch()
        filtro.addWidget(btn_prenota)
        layout.addLayout(filtro)

        self._tab_lezioni = QTableWidget(0, 5, w)
        self._tab_lezioni.setHorizontalHeaderLabels(["ID", "Corso", "Allenatore", "Data e Ora", "Posti Disponibili"])
        self._tab_lezioni.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_lezioni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_lezioni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._tab_lezioni)

        box_pren = QGroupBox("Le Mie Prenotazioni", w)
        pren_layout = QVBoxLayout(box_pren)
        self._tab_prenotazioni = QTableWidget(0, 5, box_pren)
        self._tab_prenotazioni.setHorizontalHeaderLabels(["ID", "Corso", "Data e Ora", "Data Prenotazione", "Stato"])
        self._tab_prenotazioni.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_prenotazioni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_prenotazioni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        pren_layout.addWidget(self._tab_prenotazioni)

        row_disdici = QHBoxLayout()
        btn_disdici = QPushButton("Disdici Prenotazione Selezionata", box_pren)
        btn_disdici.clicked.connect(self._disdici_prenotazione)
        row_disdici.addStretch()
        row_disdici.addWidget(btn_disdici)
        pren_layout.addLayout(row_disdici)
        layout.addWidget(box_pren)
        return w

    # Ricarica le lezioni nell'intervallo selezionato e lo storico delle prenotazioni del cliente.
    def _aggiorna_calendario(self) -> None:
        inizio = self._cal_inizio.date().toPyDate()
        fine = self._cal_fine.date().toPyDate()
        try:
            self._lezioni = self._servizi.corsiTurni.consultaCalendario(inizio, fine)
        except Exception as exc:
            QMessageBox.warning(self, "Intervallo non valido", str(exc))
            return
        self._tab_lezioni.setRowCount(len(self._lezioni))
        for idx, lez in enumerate(self._lezioni):
            corso = lez.getCorso()
            disp = f"{lez.postiDisponibili()} / {corso.getCapienzaMassima()}"
            self._tab_lezioni.setItem(idx, 0, QTableWidgetItem(str(lez.getId())))
            self._tab_lezioni.setItem(idx, 1, QTableWidgetItem(corso.getNomeCorso()))
            self._tab_lezioni.setItem(idx, 2, QTableWidgetItem(f"{corso.getAllenatore().getNome()} {corso.getAllenatore().getCognome()}"))
            self._tab_lezioni.setItem(idx, 3, QTableWidgetItem(lez.getDataOra().strftime("%d/%m/%Y %H:%M")))
            self._tab_lezioni.setItem(idx, 4, QTableWidgetItem(disp))

        self._prenotazioni = self._servizi.prenotazioni.elencaPrenotazioniCliente(self._cliente.getId())
        self._tab_prenotazioni.setRowCount(len(self._prenotazioni))
        for idx, pren in enumerate(self._prenotazioni):
            lez = pren.getLezione()
            self._tab_prenotazioni.setItem(idx, 0, QTableWidgetItem(str(pren.getId())))
            self._tab_prenotazioni.setItem(idx, 1, QTableWidgetItem(lez.getCorso().getNomeCorso()))
            self._tab_prenotazioni.setItem(idx, 2, QTableWidgetItem(lez.getDataOra().strftime("%d/%m/%Y %H:%M")))
            self._tab_prenotazioni.setItem(idx, 3, QTableWidgetItem(pren.getDataPrenotazione().strftime("%d/%m/%Y")))
            self._tab_prenotazioni.setItem(idx, 4, QTableWidgetItem(pren.getStato().value))

    # Invia la richiesta di prenotazione per la lezione selezionata nel calendario (UC14).
    def _prenota_lezione(self) -> None:
        row = self._tab_lezioni.currentRow()
        if row < 0 or row >= len(self._lezioni):
            QMessageBox.information(self, "Selezione", "Selezionare una lezione dal calendario.")
            return
        try:
            self._servizi.prenotazioni.prenotaLezione(self._cliente.getId(), self._lezioni[row].getId())
            QMessageBox.information(self, "Prenotazione confermata", "Posto prenotato con successo.")
            self._aggiorna_calendario()
        except Exception as exc:
            QMessageBox.warning(self, "Prenotazione non riuscita", str(exc))

    # Annulla la prenotazione confermata selezionata liberando il posto nella lezione (UC15).
    def _disdici_prenotazione(self) -> None:
        row = self._tab_prenotazioni.currentRow()
        if row < 0 or row >= len(self._prenotazioni):
            QMessageBox.information(self, "Selezione", "Selezionare una prenotazione da disdire.")
            return
        pren = self._prenotazioni[row]
        if pren.getStato() != StatoPrenotazione.CONFERMATA:
            QMessageBox.warning(self, "Operazione non consentita", "La prenotazione selezionata non e' attiva.")
            return
        try:
            self._servizi.prenotazioni.disdiciPrenotazione(pren.getId())
            QMessageBox.information(self, "Disdetta effettuata", "Prenotazione annullata e posto liberato.")
            self._aggiorna_calendario()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # --- Tab 2: Scheda di Allenamento (RF17) ---

    # Costruisce la scheda in sola lettura per consultare il programma di allenamento assegnato (RF17).
    def _build_tab_scheda(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        info = QFormLayout()
        self._lbl_scheda_coach = QLabel("-", w)
        self._lbl_scheda_data = QLabel("-", w)
        self._lbl_scheda_durata = QLabel("-", w)
        info.addRow("Allenatore:", self._lbl_scheda_coach)
        info.addRow("Data Creazione:", self._lbl_scheda_data)
        info.addRow("Durata (settimane):", self._lbl_scheda_durata)
        layout.addLayout(info)

        self._txt_scheda_esercizi = QPlainTextEdit(w)
        self._txt_scheda_esercizi.setReadOnly(True)
        layout.addWidget(self._txt_scheda_esercizi)
        return w

    # Carica e mostra i dettagli e gli esercizi della scheda attiva del cliente.
    def _aggiorna_scheda(self) -> None:
        scheda = self._servizi.schede.consultaScheda(self._cliente.getId())
        if scheda is None:
            self._lbl_scheda_coach.setText("Nessuna scheda assegnata")
            self._lbl_scheda_data.setText("-")
            self._lbl_scheda_durata.setText("-")
            self._txt_scheda_esercizi.setPlainText("Non e' ancora stata assegnata una scheda di allenamento.")
            return
        self._lbl_scheda_coach.setText(f"{scheda.getAllenatore().getNome()} {scheda.getAllenatore().getCognome()}")
        self._lbl_scheda_data.setText(scheda.getDataCreazione().strftime("%d/%m/%Y"))
        self._lbl_scheda_durata.setText(str(scheda.getDurataSettimane()))
        self._txt_scheda_esercizi.setPlainText(scheda.getEsercizi())

    # --- Tab 3: Abbonamento e Certificato (RF11) ---

    # Costruisce la scheda riepilogativa di abbonamenti e stato del certificato medico (RF11).
    def _build_tab_abbonamento(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        self._lbl_certificato = QLabel(w)
        self._lbl_certificato.setStyleSheet("font-weight: bold; padding: 4px;")
        layout.addWidget(self._lbl_certificato)

        self._tab_abbonamenti = QTableWidget(0, 5, w)
        self._tab_abbonamenti.setHorizontalHeaderLabels(["ID", "Tipologia", "Data Inizio", "Data Scadenza", "Stato"])
        self._tab_abbonamenti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_abbonamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._tab_abbonamenti)
        return w

    # Aggiorna l'indicatore del certificato medico e la tabella degli abbonamenti del cliente.
    def _aggiorna_abbonamenti(self) -> None:
        scad_cert = self._servizi.anagrafica.leggiScadenzaCertificato(self._cliente.getId())
        if scad_cert is None:
            self._lbl_certificato.setText("Certificato medico: non presente")
        elif scad_cert < date.today():
            self._lbl_certificato.setText(f"Certificato medico: SCADUTO il {scad_cert.strftime('%d/%m/%Y')}")
        else:
            self._lbl_certificato.setText(f"Certificato medico: valido fino al {scad_cert.strftime('%d/%m/%Y')}")

        abbs = self._servizi.abbonamenti.cercaAbbonamenti(self._cliente.getId())
        self._tab_abbonamenti.setRowCount(len(abbs))
        for idx, abb in enumerate(abbs):
            self._tab_abbonamenti.setItem(idx, 0, QTableWidgetItem(str(abb.getId())))
            self._tab_abbonamenti.setItem(idx, 1, QTableWidgetItem(abb.getTipologia().getNomeTipologia()))
            self._tab_abbonamenti.setItem(idx, 2, QTableWidgetItem(abb.getDataInizio().strftime("%d/%m/%Y")))
            self._tab_abbonamenti.setItem(idx, 3, QTableWidgetItem(abb.getDataScadenza().strftime("%d/%m/%Y")))
            self._tab_abbonamenti.setItem(idx, 4, QTableWidgetItem(abb.getStato().value))

    # --- Tab 4: Pagamenti e Ricevute (RF8, RF12, RF19) ---

    # Costruisce la scheda con lo storico pagamenti e i comandi di pagamento e ricevuta (RF8, RF12, RF19).
    def _build_tab_pagamenti(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        bar = QHBoxLayout()
        btn_paga = QPushButton("Registra Pagamento", w)
        btn_paga.clicked.connect(self._apri_registra_pagamento)
        btn_ric = QPushButton("Visualizza Ricevuta", w)
        btn_ric.clicked.connect(self._apri_ricevuta)
        bar.addWidget(btn_paga)
        bar.addWidget(btn_ric)
        bar.addStretch()
        layout.addLayout(bar)

        self._tab_pagamenti = QTableWidget(0, 6, w)
        self._tab_pagamenti.setHorizontalHeaderLabels(["ID", "Data", "Causale", "Metodo", "Importo (EUR)", "Esito"])
        self._tab_pagamenti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_pagamenti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_pagamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._tab_pagamenti)
        return w

    # Ricarica lo storico cronologico dei pagamenti del cliente autenticato.
    def _aggiorna_pagamenti(self) -> None:
        self._pagamenti = self._servizi.pagamenti.storicoCronologico(self._cliente.getId())
        self._tab_pagamenti.setRowCount(len(self._pagamenti))
        for idx, p in enumerate(self._pagamenti):
            self._tab_pagamenti.setItem(idx, 0, QTableWidgetItem(str(p.getId())))
            self._tab_pagamenti.setItem(idx, 1, QTableWidgetItem(p.getDataPagamento().strftime("%d/%m/%Y")))
            self._tab_pagamenti.setItem(idx, 2, QTableWidgetItem(p.getCausale()))
            self._tab_pagamenti.setItem(idx, 3, QTableWidgetItem(p.getMetodoPagamento()))
            self._tab_pagamenti.setItem(idx, 4, QTableWidgetItem(f"{p.getImporto():.2f}"))
            self._tab_pagamenti.setItem(idx, 5, QTableWidgetItem(p.getEsito().value))

    # Apre il modulo di pagamento mantenendo i dati inseriti in caso di errore di validazione (RF12, UC12).
    def _apri_registra_pagamento(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Effettua Pagamento")
        form = QFormLayout(dlg)
        cmb_abb = QComboBox(dlg)
        cmb_abb.addItem("Nessun abbonamento specifico", None)
        for abb in self._servizi.abbonamenti.cercaAbbonamenti(self._cliente.getId()):
            cmb_abb.addItem(
                f"#{abb.getId()} - {abb.getTipologia().getNomeTipologia()} ({abb.getStato().value})",
                abb.getId(),
            )
        spin_imp = QDoubleSpinBox(dlg)
        spin_imp.setRange(0.01, 100000.0)
        spin_imp.setDecimals(2)
        spin_imp.setValue(50.0)
        cmb_met = QComboBox(dlg)
        cmb_met.addItems(["Carta", "Bonifico", "Contanti"])
        txt_cau = QLineEdit(dlg)
        btn_ok = QPushButton("Conferma Pagamento", dlg)
        form.addRow("Abbonamento:", cmb_abb)
        form.addRow("Importo (EUR):", spin_imp)
        form.addRow("Metodo:", cmb_met)
        form.addRow("Causale:", txt_cau)
        form.addRow(btn_ok)

        # Valida e registra il pagamento lasciando aperto il dialogo in caso di errore.
        def _salva() -> None:
            try:
                dati = {
                    "idCliente": self._cliente.getId(),
                    "importo": spin_imp.value(),
                    "metodoPagamento": cmb_met.currentText(),
                    "causale": txt_cau.text(),
                    "dataPagamento": date.today(),
                    "esito": StatoPagamento.COMPLETATO,
                }
                if cmb_abb.currentData() is not None:
                    dati["idAbbonamento"] = int(cmb_abb.currentData())
                self._servizi.pagamenti.registraPagamento(dati)
                dlg.accept()
            except Exception as exc:
                QMessageBox.warning(dlg, "Dati non validi", str(exc))

        btn_ok.clicked.connect(_salva)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self._aggiorna_pagamenti()

    # Genera e visualizza la ricevuta PDF del pagamento selezionato (UC8).
    def _apri_ricevuta(self) -> None:
        row = self._tab_pagamenti.currentRow()
        if row < 0 or row >= len(self._pagamenti):
            QMessageBox.information(self, "Selezione", "Selezionare un pagamento dalla tabella.")
            return
        try:
            pdf = self._servizi.pagamenti.componiRicevuta(self._pagamenti[row].getId())
            RicevutaDialog(pdf, self).exec()
        except Exception as exc:
            QMessageBox.warning(self, "Ricevuta non disponibile", str(exc))

    # --- Tab 5: Avvisi (RF22) ---

    # Costruisce la scheda con l'elenco degli avvisi automatici ricevuti dal cliente (RF22).
    def _build_tab_avvisi(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        self._tab_avvisi = QTableWidget(0, 5, w)
        self._tab_avvisi.setHorizontalHeaderLabels(["Data", "Tipo", "Oggetto", "Messaggio", "Stato"])
        self._tab_avvisi.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_avvisi.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_avvisi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._tab_avvisi)

        row_btn = QHBoxLayout()
        btn_letto = QPushButton("Segna come Letto", w)
        btn_letto.clicked.connect(self._segna_avviso_letto)
        row_btn.addStretch()
        row_btn.addWidget(btn_letto)
        layout.addLayout(row_btn)
        return w

    # Ricarica gli avvisi di scadenza e promemoria indirizzati al cliente.
    def _aggiorna_avvisi(self) -> None:
        self._avvisi = self._servizi.scadenze.elencaAvvisiCliente(self._cliente.getId())
        self._tab_avvisi.setRowCount(len(self._avvisi))
        for idx, avv in enumerate(self._avvisi):
            self._tab_avvisi.setItem(idx, 0, QTableWidgetItem(avv.getDataEmissione().strftime("%d/%m/%Y")))
            self._tab_avvisi.setItem(idx, 1, QTableWidgetItem(avv.getTipo().value))
            self._tab_avvisi.setItem(idx, 2, QTableWidgetItem(avv.getOggetto()))
            self._tab_avvisi.setItem(idx, 3, QTableWidgetItem(avv.getMessaggio()))
            self._tab_avvisi.setItem(idx, 4, QTableWidgetItem("Letto" if avv.getStatoLettura() else "Da leggere"))

    # Marca come letto l'avviso selezionato nella tabella.
    def _segna_avviso_letto(self) -> None:
        row = self._tab_avvisi.currentRow()
        if row < 0 or row >= len(self._avvisi):
            QMessageBox.information(self, "Selezione", "Selezionare un avviso dalla tabella.")
            return
        self._servizi.scadenze.segnaAvvisoLetto(self._avvisi[row])
        self._aggiorna_avvisi()

    # Sincronizza tutti i dati visualizzati nelle schede dell'area cliente.
    def aggiorna_tutto(self) -> None:
        self._aggiorna_calendario()
        self._aggiorna_scheda()
        self._aggiorna_abbonamenti()
        self._aggiorna_pagamenti()
        self._aggiorna_avvisi()
        self._profilo_widget.aggiorna()
