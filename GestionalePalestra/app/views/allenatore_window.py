# Finestra principale per il ruolo Allenatore caricata da allenatore_window.ui (RF4, RF13, RF16, RF18).

from __future__ import annotations

from datetime import date
from typing import Callable, Optional

from PyQt6 import uic
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtWidgets import (
    QButtonGroup,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.attivita.models import GiornoSettimana, Lezione, Turno
from app.utente.models import Allenatore, Cliente
from app.views.profilo_widget import ProfiloWidget
from app.views.styles import (
    aggiorna_badge,
    configura_tabella_moderna,
    imposta_icona_pulsante,
    imposta_variante_pulsante,
    percorso_ui,
)
from main import ContenitoreServizi

_GIORNI_IT = [
    "Lunedì",
    "Martedì",
    "Mercoledì",
    "Giovedì",
    "Venerdì",
    "Sabato",
    "Domenica",
]
_MESI_IT = [
    "",
    "gennaio",
    "febbraio",
    "marzo",
    "aprile",
    "maggio",
    "giugno",
    "luglio",
    "agosto",
    "settembre",
    "ottobre",
    "novembre",
    "dicembre",
]
_MAPPA_WEEKDAY_ENUM = [
    GiornoSettimana.LUNEDI,
    GiornoSettimana.MARTEDI,
    GiornoSettimana.MERCOLEDI,
    GiornoSettimana.GIOVEDI,
    GiornoSettimana.VENERDI,
    GiornoSettimana.SABATO,
    GiornoSettimana.DOMENICA,
]


# Formatta una data in italiano esteso (es. Lunedì 8 giugno 2026).
def _formatta_data_estesa(d: date) -> str:
    return f"{_GIORNI_IT[d.weekday()]} {d.day} {_MESI_IT[d.month]} {d.year}"


# Dashboard dell'Allenatore fedele al mockup Figma (caricata da app/views/ui/allenatore_window.ui).
class AllenatoreWindow(QMainWindow):
    # Carica la struttura .ui e collega navigazione laterale, turni, calendario, schede e profilo.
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
        self._clienti_filtrati: list[Cliente] = []
        self._turni: list[Turno] = []
        self._lezioni: list[Lezione] = []
        self._caricamento_scheda_in_corso = False

        uic.loadUi(percorso_ui("allenatore_window.ui"), self)

        nome_completo = f"{self._allenatore.getNome()} {self._allenatore.getCognome()}"
        self.setWindowTitle(f"Gestionale Palestra - Area Allenatore ({nome_completo})")
        self.lblTopUserName.setText(nome_completo)
        self.lblDataOggiSchede.setText(_formatta_data_estesa(date.today()))

        # Icone SVG e stili pulsanti da Figma
        imposta_icona_pulsante(self.btnNavTurni, "clock.svg", 16)
        imposta_icona_pulsante(self.btnNavCalendario, "calendar.svg", 16)
        imposta_icona_pulsante(self.btnNavSchede, "doc_active.svg", 16)
        imposta_icona_pulsante(self.btnNavProfilo, "user.svg", 16)
        imposta_icona_pulsante(self.btnEsci, "logout.svg", 16)
        imposta_icona_pulsante(self.btnAggiorna, "refresh.svg", 15)
        imposta_variante_pulsante(self.btnAggiorna, "ghost")
        imposta_variante_pulsante(self.btnConsultaTuttiTurni, "linkGreen")
        imposta_variante_pulsante(self.btnSalvaScheda, "primary")

        # Costruzione delle pagine secondarie nel QStackedWidget del file .ui
        self._popola_pagina_turni()
        self._popola_pagina_calendario()
        self._profilo_widget = ProfiloWidget(self._servizi, self.pageProfilo)
        lay_prof = QVBoxLayout(self.pageProfilo)
        lay_prof.setContentsMargins(28, 22, 28, 20)
        lay_prof.addWidget(self._profilo_widget)

        # Gruppo esclusivo per i pulsanti della sidebar
        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        voci_nav = [
            (self.btnNavTurni, self.pageTurni, "I miei turni"),
            (self.btnNavCalendario, self.pageCalendario, "Calendario corsi"),
            (self.btnNavSchede, self.pageSchede, "Schede di allenamento"),
            (self.btnNavProfilo, self.pageProfilo, "Il mio profilo"),
        ]
        for btn, page, titolo in voci_nav:
            self._nav_group.addButton(btn)
            btn.clicked.connect(lambda _=False, p=page, t=titolo: self._cambia_pagina(p, t))

        self.btnConsultaTuttiTurni.clicked.connect(self._vai_ai_turni)
        self.btnAggiorna.clicked.connect(self.aggiorna_tutto)
        self.btnEsci.clicked.connect(self._esegui_logout)

        # Collegamenti editor schede di allenamento (pageSchede del .ui)
        self.listClientiScheda.setWordWrap(True)
        self.listClientiScheda.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.txtCercaClienteScheda.textChanged.connect(self._filtra_lista_clienti)
        self.listClientiScheda.currentRowChanged.connect(self._carica_scheda_cliente)
        self.txtProgrammaEsercizi.textChanged.connect(self._segnala_modifiche_non_salvate)
        self.spinDurataSettimane.valueChanged.connect(self._segnala_modifiche_non_salvate)
        self.btnSalvaScheda.clicked.connect(self._salva_scheda)

        self.aggiorna_tutto()

    # Cambia la vista attiva nel QStackedWidget aggiornando il breadcrumb superiore.
    def _cambia_pagina(self, pagina: QWidget, titolo: str) -> None:
        self.stackedPagine.setCurrentWidget(pagina)
        self.lblBreadcrumbSezione.setText(titolo)

    # Porta direttamente alla sezione I miei turni dal link del banner verde.
    def _vai_ai_turni(self) -> None:
        self.btnNavTurni.setChecked(True)
        self._cambia_pagina(self.pageTurni, "I miei turni")

    # Termina la sessione autenticata e ritorna alla schermata di login.
    def _esegui_logout(self) -> None:
        self._servizi.autenticazione.chiudiSessione()
        self._on_logout()

    # --- Pagina 1: I miei turni (RF18) ---

    # Monta l'intestazione e la tabella turni dentro pageTurni del file .ui.
    def _popola_pagina_turni(self) -> None:
        lay = QVBoxLayout(self.pageTurni)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        tit = QLabel("I miei turni", self.pageTurni)
        tit.setObjectName("PageTitle")
        sub = QLabel("Orari settimanali di presenza e mansioni assegnate in palestra.", self.pageTurni)
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        card = QFrame(self.pageTurni)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        self._tab_turni = QTableWidget(0, 4, card)
        self._tab_turni.setHorizontalHeaderLabels(["GIORNO", "ORA INIZIO", "ORA FINE", "MANSIONE"])
        self._tab_turni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_turni.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_turni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_turni)
        c_lay.addWidget(self._tab_turni)
        lay.addWidget(card, 1)

    # Carica i turni dell'allenatore e aggiorna anche il banner del turno odierno nella vista schede.
    def _aggiorna_turni(self) -> None:
        self._turni = self._servizi.corsiTurni.elencaTurniAllenatore(self._allenatore.getId())
        self._tab_turni.setRowCount(len(self._turni))
        for idx, t in enumerate(self._turni):
            self._tab_turni.setItem(idx, 0, QTableWidgetItem(t.getGiorno().value))
            self._tab_turni.setItem(idx, 1, QTableWidgetItem(t.getOraInizio().strftime("%H:%M")))
            self._tab_turni.setItem(idx, 2, QTableWidgetItem(t.getOraFine().strftime("%H:%M")))
            self._tab_turni.setItem(idx, 3, QTableWidgetItem(t.getMansione()))

        giorno_oggi = _MAPPA_WEEKDAY_ENUM[date.today().weekday()]
        turni_oggi = [t for t in self._turni if t.getGiorno() == giorno_oggi]
        if turni_oggi:
            t0 = turni_oggi[0]
            self.lblDettaglioTurnoOggi.setText(
                f"{t0.getOraInizio().strftime('%H:%M')} – {t0.getOraFine().strftime('%H:%M')}   ·   {t0.getMansione()}"
            )
        elif self._turni:
            t0 = self._turni[0]
            self.lblCapTurnoOggi.setText("PROSSIMO TURNO SETTIMANALE")
            self.lblDettaglioTurnoOggi.setText(
                f"{t0.getGiorno().value} {t0.getOraInizio().strftime('%H:%M')} – {t0.getOraFine().strftime('%H:%M')}   ·   {t0.getMansione()}"
            )
        else:
            self.lblCapTurnoOggi.setText("IL TUO TURNO DI OGGI")
            self.lblDettaglioTurnoOggi.setText("Nessun turno settimanale assegnato")

    # --- Pagina 2: Calendario corsi (RF13) ---

    # Monta il filtro date e la tabella calendario corsi dentro pageCalendario del file .ui.
    def _popola_pagina_calendario(self) -> None:
        lay = QVBoxLayout(self.pageCalendario)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        tit = QLabel("Calendario corsi", self.pageCalendario)
        tit.setObjectName("PageTitle")
        sub = QLabel("Programmazione delle lezioni di gruppo con orari e posti residui.", self.pageCalendario)
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        card = QFrame(self.pageCalendario)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        c_lay.setSpacing(12)

        filtro = QHBoxLayout()
        self._cal_inizio = QDateEdit(QDate.currentDate(), card)
        self._cal_inizio.setCalendarPopup(True)
        self._cal_fine = QDateEdit(QDate.currentDate().addDays(14), card)
        self._cal_fine.setCalendarPopup(True)
        btn = QPushButton("Filtra periodo", card)
        imposta_variante_pulsante(btn, "primary")
        btn.clicked.connect(self._aggiorna_calendario)
        filtro.addWidget(QLabel("Dal:", card))
        filtro.addWidget(self._cal_inizio)
        filtro.addWidget(QLabel("Al:", card))
        filtro.addWidget(self._cal_fine)
        filtro.addWidget(btn)
        filtro.addStretch()
        c_lay.addLayout(filtro)

        self._tab_lezioni = QTableWidget(0, 4, card)
        self._tab_lezioni.setHorizontalHeaderLabels(["CORSO", "ALLENATORE", "DATA E ORA", "POSTI DISPONIBILI"])
        self._tab_lezioni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_lezioni.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_lezioni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_lezioni)
        c_lay.addWidget(self._tab_lezioni)
        lay.addWidget(card, 1)

    # Aggiorna la tabella delle lezioni nel periodo selezionato.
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
            disp = f"{lez.postiDisponibili()} liberi su {corso.getCapienzaMassima()}"
            self._tab_lezioni.setItem(idx, 0, QTableWidgetItem(corso.getNomeCorso()))
            self._tab_lezioni.setItem(
                idx, 1, QTableWidgetItem(f"{corso.getAllenatore().getNome()} {corso.getAllenatore().getCognome()}")
            )
            self._tab_lezioni.setItem(idx, 2, QTableWidgetItem(lez.getDataOra().strftime("%d/%m/%Y %H:%M")))
            self._tab_lezioni.setItem(idx, 3, QTableWidgetItem(disp))

    # --- Pagina 3: Schede di allenamento (RF16, da allenatore_window.ui) ---

    # Ricarica l'elenco clienti e aggiorna la lista filtrabile a sinistra.
    def _aggiorna_lista_clienti(self) -> None:
        self._clienti = self._servizi.anagrafica.elencaClienti()
        self._filtra_lista_clienti()

    # Filtra i clienti per nome, cognome o email mostrando lo stato sintetico della scheda.
    def _filtra_lista_clienti(self) -> None:
        filtro = self.txtCercaClienteScheda.text().strip().lower()
        if not filtro:
            self._clienti_filtrati = list(self._clienti)
        else:
            self._clienti_filtrati = [
                c
                for c in self._clienti
                if filtro in c.getNome().lower()
                or filtro in c.getCognome().lower()
                or filtro in c.getEmail().lower()
            ]

        self.listClientiScheda.blockSignals(True)
        self.listClientiScheda.clear()
        for c in self._clienti_filtrati:
            scheda = self._servizi.schede.consultaScheda(c.getId())
            stato_str = (
                f"Scheda attiva · {scheda.getDurataSettimane()} settimane"
                if scheda is not None
                else "Nessuna scheda assegnata"
            )
            item = QListWidgetItem(f"{c.getNome()} {c.getCognome()}\n{stato_str}")
            item.setData(Qt.ItemDataRole.UserRole, c.getId())
            self.listClientiScheda.addItem(item)
        self.listClientiScheda.blockSignals(False)

        if self._clienti_filtrati:
            self.listClientiScheda.setCurrentRow(0)
            self._carica_scheda_cliente(0)
        else:
            self._carica_scheda_cliente(-1)

    # Popola l'editor di destra con i dati della scheda del cliente selezionato.
    def _carica_scheda_cliente(self, row: int) -> None:
        self._caricamento_scheda_in_corso = True
        try:
            if row < 0 or row >= len(self._clienti_filtrati):
                self.lblSchedaClienteNome.setText("Nessun cliente selezionato")
                self.lblSchedaClienteEmail.setText("-")
                aggiorna_badge(self.lblBadgeScheda, "Nessun cliente", "neutral")
                self.spinDurataSettimane.setValue(4)
                self.lblSchedaAutore.setText("-")
                self.lblSchedaDataCreazione.setText("-")
                self.txtProgrammaEsercizi.clear()
                self.lblStatoModifiche.setText("Seleziona un cliente dall'elenco a sinistra.")
                self.lblStatoModifiche.setStyleSheet("color: #62756F; font-size: 11px;")
                return

            cli = self._clienti_filtrati[row]
            self.lblSchedaClienteNome.setText(f"{cli.getNome()} {cli.getCognome()}")
            self.lblSchedaClienteEmail.setText(cli.getEmail())

            scheda = self._servizi.schede.consultaScheda(cli.getId())
            if scheda is None:
                aggiorna_badge(self.lblBadgeScheda, "Nuova scheda", "amber")
                self.spinDurataSettimane.setValue(4)
                self.lblSchedaAutore.setText(f"{self._allenatore.getNome()} {self._allenatore.getCognome()}")
                self.lblSchedaDataCreazione.setText("Oggi")
                self.txtProgrammaEsercizi.clear()
            else:
                aggiorna_badge(self.lblBadgeScheda, "Scheda esistente", "green")
                self.spinDurataSettimane.setValue(scheda.getDurataSettimane())
                aut = scheda.getAllenatore()
                self.lblSchedaAutore.setText(f"{aut.getNome()} {aut.getCognome()}")
                d = scheda.getDataCreazione()
                self.lblSchedaDataCreazione.setText(f"{d.day} {_MESI_IT[d.month]} {d.year}")
                self.txtProgrammaEsercizi.setPlainText(scheda.getEsercizi())

            self.lblStatoModifiche.setText("La scheda viene associata al cliente selezionato.")
            self.lblStatoModifiche.setStyleSheet("color: #62756F; font-size: 11px;")
        finally:
            self._caricamento_scheda_in_corso = False

    # Evidenzia visivamente la presenza di modifiche non ancora salvate nell'editor scheda.
    def _segnala_modifiche_non_salvate(self) -> None:
        if self._caricamento_scheda_in_corso:
            return
        self.lblStatoModifiche.setText("Modifiche non salvate")
        self.lblStatoModifiche.setStyleSheet("color: #91620B; font-size: 11px; font-weight: 600;")

    # Salva la scheda di allenamento associata al cliente selezionato (UC16).
    def _salva_scheda(self) -> None:
        row = self.listClientiScheda.currentRow()
        if row < 0 or row >= len(self._clienti_filtrati):
            QMessageBox.information(self, "Selezione", "Selezionare un cliente dall'elenco a sinistra.")
            return
        cli = self._clienti_filtrati[row]
        try:
            self._servizi.schede.creaOAggiornaScheda(
                idCliente=cli.getId(),
                esercizi=self.txtProgrammaEsercizi.toPlainText(),
                durata=self.spinDurataSettimane.value(),
                idAllenatore=self._allenatore.getId(),
            )
            QMessageBox.information(self, "Scheda salvata", "Scheda di allenamento salvata con successo.")
            self._aggiorna_lista_clienti()
            # Ripristina la selezione sul cliente appena aggiornato
            for i, c in enumerate(self._clienti_filtrati):
                if c.getId() == cli.getId():
                    self.listClientiScheda.setCurrentRow(i)
                    break
        except Exception as exc:
            QMessageBox.warning(self, "Dati non validi", str(exc))

    # Ricarica tutte le viste dell'area allenatore.
    def aggiorna_tutto(self) -> None:
        self._aggiorna_turni()
        self._aggiorna_calendario()
        self._aggiorna_lista_clienti()
        self._profilo_widget.aggiorna()
