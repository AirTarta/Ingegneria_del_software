# Finestra principale per il ruolo Allenatore (RF4, RF13, RF16, RF18, Figura 34).

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import QDate
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.attivita.models import Lezione, Turno
from app.utente.models import Allenatore, Cliente
from app.views.profilo_widget import ProfiloWidget
from main import ContenitoreServizi


# Dashboard dell'Allenatore con schede Turni, Calendario Corsi, Schede di Allenamento e Profilo.
class AllenatoreWindow(QMainWindow):
    # Inizializza la finestra dell'allenatore autenticato e popola le quattro schede operative.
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
        assert isinstance(u, Allenatore)
        self._allenatore: Allenatore = u
        self._clienti: list[Cliente] = []
        self._turni: list[Turno] = []
        self._lezioni: list[Lezione] = []

        nome_completo = f"{self._allenatore.getNome()} {self._allenatore.getCognome()}"
        self.setWindowTitle(f"Gestionale Palestra - Area Allenatore ({nome_completo})")
        self.resize(940, 640)

        central = QWidget(self)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)

        top_bar = QHBoxLayout()
        lbl_user = QLabel(f"Allenatore autenticato: {nome_completo}", self)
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

        tabs = QTabWidget(self)
        root.addWidget(tabs)

        tabs.addTab(self._build_tab_turni(), "I Miei Turni")
        tabs.addTab(self._build_tab_calendario(), "Calendario Corsi")
        tabs.addTab(self._build_tab_schede(), "Schede di Allenamento")
        self._profilo_widget = ProfiloWidget(self._servizi, self)
        tabs.addTab(self._profilo_widget, "Profilo")

        self.aggiorna_tutto()

    # Termina la sessione autenticata e ritorna alla schermata di login.
    def _esegui_logout(self) -> None:
        self._servizi.autenticazione.chiudiSessione()
        self._on_logout()

    # --- Tab 1: I Miei Turni (RF18) ---

    # Costruisce la scheda in sola lettura dei turni settimanali assegnati all'allenatore.
    def _build_tab_turni(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        self._tab_turni = QTableWidget(0, 4, w)
        self._tab_turni.setHorizontalHeaderLabels(["Giorno", "Ora Inizio", "Ora Fine", "Mansione"])
        self._tab_turni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_turni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._tab_turni)
        return w

    # Carica dal servizio i turni settimanali dell'allenatore corrente.
    def _aggiorna_turni(self) -> None:
        self._turni = self._servizi.corsiTurni.elencaTurniAllenatore(self._allenatore.getId())
        self._tab_turni.setRowCount(len(self._turni))
        for idx, t in enumerate(self._turni):
            self._tab_turni.setItem(idx, 0, QTableWidgetItem(t.getGiorno().value))
            self._tab_turni.setItem(idx, 1, QTableWidgetItem(t.getOraInizio().strftime("%H:%M")))
            self._tab_turni.setItem(idx, 2, QTableWidgetItem(t.getOraFine().strftime("%H:%M")))
            self._tab_turni.setItem(idx, 3, QTableWidgetItem(t.getMansione()))

    # --- Tab 2: Calendario Corsi (RF13) ---

    # Costruisce la scheda del calendario corsi filtrabile per intervallo di date (RF13).
    def _build_tab_calendario(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        filtro = QHBoxLayout()
        self._cal_inizio = QDateEdit(QDate.currentDate(), w)
        self._cal_inizio.setCalendarPopup(True)
        self._cal_fine = QDateEdit(QDate.currentDate().addDays(14), w)
        self._cal_fine.setCalendarPopup(True)
        btn = QPushButton("Aggiorna Calendario", w)
        btn.clicked.connect(self._aggiorna_calendario)
        filtro.addWidget(QLabel("Dal:", w))
        filtro.addWidget(self._cal_inizio)
        filtro.addWidget(QLabel("Al:", w))
        filtro.addWidget(self._cal_fine)
        filtro.addWidget(btn)
        filtro.addStretch()
        layout.addLayout(filtro)

        self._tab_lezioni = QTableWidget(0, 4, w)
        self._tab_lezioni.setHorizontalHeaderLabels(["Corso", "Allenatore", "Data e Ora", "Posti Disponibili"])
        self._tab_lezioni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_lezioni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._tab_lezioni)
        return w

    # Aggiorna la tabella delle lezioni nel periodo selezionato mostrando i posti residui.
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
            self._tab_lezioni.setItem(idx, 0, QTableWidgetItem(corso.getNomeCorso()))
            self._tab_lezioni.setItem(idx, 1, QTableWidgetItem(f"{corso.getAllenatore().getNome()} {corso.getAllenatore().getCognome()}"))
            self._tab_lezioni.setItem(idx, 2, QTableWidgetItem(lez.getDataOra().strftime("%d/%m/%Y %H:%M")))
            self._tab_lezioni.setItem(idx, 3, QTableWidgetItem(disp))

    # --- Tab 3: Schede di Allenamento (RF16) ---

    # Costruisce la scheda per creare o aggiornare il programma di allenamento dei clienti (RF16).
    def _build_tab_schede(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        form = QFormLayout()
        self._cmb_cliente = QComboBox(w)
        self._cmb_cliente.currentIndexChanged.connect(self._carica_scheda_cliente)
        self._spin_durata = QSpinBox(w)
        self._spin_durata.setRange(1, 52)
        self._spin_durata.setValue(4)
        form.addRow("Cliente:", self._cmb_cliente)
        form.addRow("Durata (settimane):", self._spin_durata)
        layout.addLayout(form)

        layout.addWidget(QLabel("Programma / Esercizi:", w))
        self._txt_esercizi = QPlainTextEdit(w)
        layout.addWidget(self._txt_esercizi)

        row_btn = QHBoxLayout()
        btn_salva = QPushButton("Salva Scheda di Allenamento", w)
        btn_salva.clicked.connect(self._salva_scheda)
        row_btn.addStretch()
        row_btn.addWidget(btn_salva)
        layout.addLayout(row_btn)
        return w

    # Ricarica l'elenco dei clienti nel menu' a discesa e mostra la scheda del cliente selezionato.
    def _aggiorna_lista_clienti(self) -> None:
        self._clienti = self._servizi.anagrafica.elencaClienti()
        self._cmb_cliente.blockSignals(True)
        self._cmb_cliente.clear()
        for c in self._clienti:
            self._cmb_cliente.addItem(f"{c.getNome()} {c.getCognome()} ({c.getEmail()})", c.getId())
        self._cmb_cliente.blockSignals(False)
        self._carica_scheda_cliente()

    # Carica durata ed esercizi della scheda attiva del cliente selezionato.
    def _carica_scheda_cliente(self) -> None:
        idx = self._cmb_cliente.currentIndex()
        if idx < 0 or idx >= len(self._clienti):
            self._txt_esercizi.clear()
            return
        id_cliente = self._clienti[idx].getId()
        scheda = self._servizi.schede.consultaScheda(id_cliente)
        if scheda is None:
            self._spin_durata.setValue(4)
            self._txt_esercizi.clear()
        else:
            self._spin_durata.setValue(scheda.getDurataSettimane())
            self._txt_esercizi.setPlainText(scheda.getEsercizi())

    # Valida e salva la scheda di allenamento associata al cliente selezionato (UC16).
    def _salva_scheda(self) -> None:
        idx = self._cmb_cliente.currentIndex()
        if idx < 0 or idx >= len(self._clienti):
            QMessageBox.information(self, "Selezione", "Nessun cliente selezionato.")
            return
        id_cliente = self._clienti[idx].getId()
        try:
            self._servizi.schede.creaOAggiornaScheda(
                idCliente=id_cliente,
                esercizi=self._txt_esercizi.toPlainText(),
                durata=self._spin_durata.value(),
                idAllenatore=self._allenatore.getId(),
            )
            QMessageBox.information(self, "Scheda salvata", "Scheda di allenamento salvata con successo.")
        except Exception as exc:
            QMessageBox.warning(self, "Dati non validi", str(exc))

    # Ricarica tutte le viste dell'area allenatore.
    def aggiorna_tutto(self) -> None:
        self._aggiorna_turni()
        self._aggiorna_calendario()
        self._aggiorna_lista_clienti()
        self._profilo_widget.aggiorna()
