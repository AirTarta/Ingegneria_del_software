# Finestra principale per il ruolo Amministratore caricata da admin_window.ui (RF2-RF12, RF19-RF23).

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from typing import Any, Callable, Optional

from PyQt6 import uic
from PyQt6.QtCore import QDate, QDateTime, QTime
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from app.amministrazione.models import (
    Abbonamento,
    Pagamento,
    StatoAbbonamento,
    StatoPagamento,
    TipologiaAbbonamento,
)
from app.attivita.models import Corso, GiornoSettimana, Lezione, Turno
from app.sistema.models import CopiaBackup
from app.utente.models import Allenatore, Amministratore, Cliente, DocumentoCliente
from app.views.profilo_widget import ProfiloWidget
from app.views.ricevuta_dialog import RicevutaDialog
from app.views.styles import (
    aggiorna_badge,
    configura_tabella_moderna,
    crea_cella_badge,
    crea_cella_doppia_riga,
    imposta_icona_pulsante,
    imposta_variante_pulsante,
    percorso_ui,
)
from main import ContenitoreServizi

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


# Formatta una data in stile leggibile italiano (es. 30 settembre 2026).
def _data_lunga(d: date) -> str:
    return f"{d.day} {_MESI_IT[d.month]} {d.year}"


# Dashboard completa dell'Amministratore fedele al mockup Figma (caricata da app/views/ui/admin_window.ui).
class AdminWindow(QMainWindow):
    # Carica il layout .ui e monta le sezioni operative della sidebar verde bosco.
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
        assert isinstance(u, Amministratore)
        self._admin: Amministratore = u

        self._clienti: list[Cliente] = []
        self._clienti_filtrati: list[Cliente] = []
        self._allenatori: list[Allenatore] = []
        self._tipologie: list[TipologiaAbbonamento] = []
        self._abbonamenti_cliente: list[Abbonamento] = []
        self._corsi: list[Corso] = []
        self._lezioni: list[Lezione] = []
        self._turni: list[Turno] = []
        self._pagamenti: list[Pagamento] = []
        self._copie_backup: list[CopiaBackup] = []

        uic.loadUi(percorso_ui("admin_window.ui"), self)

        nome_completo = f"{self._admin.getNome()} {self._admin.getCognome()}"
        self.setWindowTitle(f"Gestionale Palestra - Area Amministratore ({nome_completo})")
        self.lblTopUserName.setText(nome_completo)

        # Icone SVG locali da Figma sulla sidebar e barra superiore
        imposta_icona_pulsante(self.btnNavClienti, "users.svg", 16)
        imposta_icona_pulsante(self.btnNavAllenatori, "user.svg", 16)
        imposta_icona_pulsante(self.btnNavAbbonamenti, "card.svg", 16)
        imposta_icona_pulsante(self.btnNavCorsi, "calendar.svg", 16)
        imposta_icona_pulsante(self.btnNavTurni, "clock.svg", 16)
        imposta_icona_pulsante(self.btnNavPagamenti, "card.svg", 16)
        imposta_icona_pulsante(self.btnNavStatistiche, "chart.svg", 16)
        imposta_icona_pulsante(self.btnNavScadenze, "bell.svg", 16)
        imposta_icona_pulsante(self.btnNavBackup, "settings.svg", 16)
        imposta_icona_pulsante(self.btnNavProfilo, "user.svg", 16)
        imposta_icona_pulsante(self.btnEsci, "logout.svg", 16)
        imposta_icona_pulsante(self.btnAggiorna, "refresh.svg", 15)

        # Stili pulsanti della pagina Clienti definita in admin_window.ui
        imposta_variante_pulsante(self.btnAggiorna, "ghost")
        imposta_variante_pulsante(self.btnNuovoCliente, "primary")
        imposta_variante_pulsante(self.btnRegistraCertificato, "primary")
        imposta_variante_pulsante(self.btnGestisciAbbonamentoCliente, "linkGreen")
        imposta_variante_pulsante(self.btnEliminaCliente, "linkRed")

        self.tabClienti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tabClienti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabClienti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self.tabClienti, altezza_riga=48)

        # Collegamenti pagina Clienti (master-detail del file .ui)
        self.txtCercaCliente.textChanged.connect(self._filtra_tabella_clienti)
        self.cmbStatoFiltro.currentIndexChanged.connect(self._filtra_tabella_clienti)
        self.tabClienti.currentCellChanged.connect(lambda row, _c, _pr, _pc: self._aggiorna_dettaglio_cliente(row))
        self.btnNuovoCliente.clicked.connect(self._nuovo_cliente)
        self.btnModificaCliente.clicked.connect(self._modifica_cliente)
        self.btnEliminaCliente.clicked.connect(self._elimina_cliente)
        self.btnAccountCliente.clicked.connect(self._account_cliente)
        self.btnRegistraCertificato.clicked.connect(self._registra_certificato)
        self.btnDocumentiCliente.clicked.connect(self._carica_documento)
        self.btnGestisciAbbonamentoCliente.clicked.connect(self._apri_abbonamento_da_cliente)

        # Popolamento delle altre pagine del QStackedWidget del file .ui
        self._popola_pagina_allenatori()
        self._popola_pagina_abbonamenti()
        self._popola_pagina_corsi()
        self._popola_pagina_turni()
        self._popola_pagina_pagamenti()
        self._popola_pagina_statistiche()
        self._popola_pagina_scadenze()
        self._popola_pagina_backup()
        self._profilo_widget = ProfiloWidget(self._servizi, self.pageProfilo)
        lay_prof = QVBoxLayout(self.pageProfilo)
        lay_prof.setContentsMargins(28, 22, 28, 20)
        lay_prof.addWidget(self._profilo_widget)

        # Gruppo esclusivo per le 10 sezioni della sidebar Figma
        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        voci_nav = [
            (self.btnNavClienti, self.pageClienti, "Clienti"),
            (self.btnNavAllenatori, self.pageAllenatori, "Allenatori"),
            (self.btnNavAbbonamenti, self.pageAbbonamenti, "Abbonamenti"),
            (self.btnNavCorsi, self.pageCorsi, "Corsi e lezioni"),
            (self.btnNavTurni, self.pageTurni, "Turni allenatori"),
            (self.btnNavPagamenti, self.pagePagamenti, "Pagamenti e ricevute"),
            (self.btnNavStatistiche, self.pageStatistiche, "Statistiche"),
            (self.btnNavScadenze, self.pageScadenze, "Scadenze e avvisi"),
            (self.btnNavBackup, self.pageBackup, "Backup e ripristino"),
            (self.btnNavProfilo, self.pageProfilo, "Il mio profilo"),
        ]
        for btn, page, titolo in voci_nav:
            self._nav_group.addButton(btn)
            btn.clicked.connect(lambda _=False, p=page, t=titolo: self._cambia_pagina(p, t))

        self.btnAggiorna.clicked.connect(self.aggiorna_tutto)
        self.btnEsci.clicked.connect(self._esegui_logout)

        self.aggiorna_tutto()

    # Cambia la sezione attiva nel QStackedWidget e aggiorna il breadcrumb superiore.
    def _cambia_pagina(self, pagina: QWidget, titolo: str) -> None:
        self.stackedPagine.setCurrentWidget(pagina)
        self.lblBreadcrumbSezione.setText(titolo)

    # Termina la sessione corrente e ritorna alla schermata di login.
    def _esegui_logout(self) -> None:
        self._servizi.autenticazione.chiudiSessione()
        self._on_logout()

    # --- Sezione 1: Clienti e Account (RF2, RF11, da admin_window.ui) ---

    # Restituisce il cliente correntemente selezionato nella tabella filtrata.
    def _cliente_selezionato(self) -> Optional[Cliente]:
        row = self.tabClienti.currentRow()
        if row < 0 or row >= len(self._clienti_filtrati):
            return None
        return self._clienti_filtrati[row]

    # Ricarica l'anagrafica clienti, calcola i 4 KPI e applica i filtri alla tabella.
    def _aggiorna_clienti(self) -> None:
        self._clienti = self._servizi.anagrafica.elencaClienti()
        oggi = date.today()
        tot = len(self._clienti)
        attivi = 0
        in_scadenza = 0
        cert_scaduti = 0

        for c in self._clienti:
            abbs = self._servizi.abbonamenti.cercaAbbonamenti(c.getId())
            if abbs and abbs[0].getStato() == StatoAbbonamento.ATTIVO:
                attivi += 1
                giorni_abb = (abbs[0].getDataScadenza() - oggi).days
                if 0 <= giorni_abb <= 14:
                    in_scadenza += 1
            scad_c = self._servizi.anagrafica.leggiScadenzaCertificato(c.getId())
            if scad_c is not None and scad_c < oggi:
                cert_scaduti += 1

        self.lblKpiClientiVal.setText(str(tot))
        self.lblKpiAttiviVal.setText(str(attivi))
        self.lblKpiAttiviSub.setText(f"Su {tot} clienti registrati")
        self.lblKpiScadenzaVal.setText(str(in_scadenza))
        self.lblKpiCertVal.setText(str(cert_scaduti))
        self._filtra_tabella_clienti()

    # Filtra la tabella clienti per testo e stato popolando i badge e il pannello laterale.
    def _filtra_tabella_clienti(self) -> None:
        filtro = self.txtCercaCliente.text().strip().lower()
        modo_stato = self.cmbStatoFiltro.currentIndex()
        oggi = date.today()

        risultato: list[Cliente] = []
        for c in self._clienti:
            if filtro and not (
                filtro in c.getNome().lower()
                or filtro in c.getCognome().lower()
                or filtro in c.getEmail().lower()
            ):
                continue
            abbs = self._servizi.abbonamenti.cercaAbbonamenti(c.getId())
            ultimo = abbs[0] if abbs else None
            scad_cert = self._servizi.anagrafica.leggiScadenzaCertificato(c.getId())

            if modo_stato == 1:
                if ultimo is None or ultimo.getStato() != StatoAbbonamento.ATTIVO:
                    continue
            elif modo_stato == 2:
                if ultimo is None or ultimo.getStato() != StatoAbbonamento.ATTIVO:
                    continue
                if not (0 <= (ultimo.getDataScadenza() - oggi).days <= 14):
                    continue
            elif modo_stato == 3:
                cert_ko = scad_cert is None or scad_cert < oggi
                abb_ko = ultimo is not None and ultimo.getStato() in (
                    StatoAbbonamento.SOSPESO,
                    StatoAbbonamento.SCADUTO,
                )
                if not (cert_ko or abb_ko):
                    continue
            risultato.append(c)

        self._clienti_filtrati = risultato
        self.tabClienti.blockSignals(True)
        self.tabClienti.setRowCount(len(self._clienti_filtrati))

        for idx, c in enumerate(self._clienti_filtrati):
            abbs = self._servizi.abbonamenti.cercaAbbonamenti(c.getId())
            if abbs:
                ultimo = abbs[0]
                st = ultimo.getStato()
                if st == StatoAbbonamento.ATTIVO:
                    var_abb, txt_abb = "green", "Attivo"
                elif st == StatoAbbonamento.SOSPESO:
                    var_abb, txt_abb = "amber", "Sospeso"
                else:
                    var_abb, txt_abb = "red", st.value.capitalize()
                scad_str = ultimo.getDataScadenza().strftime("%d/%m/%Y")
            else:
                var_abb, txt_abb = "neutral", "Nessuno"
                scad_str = "-"

            scad_cert = self._servizi.anagrafica.leggiScadenzaCertificato(c.getId())
            if scad_cert is None:
                var_cert, txt_cert = "neutral", "Assente"
            elif scad_cert < oggi:
                var_cert, txt_cert = "red", "Scaduto"
            elif (scad_cert - oggi).days <= 14:
                var_cert, txt_cert = "amber", f"Scade il {scad_cert.strftime('%d/%m')}"
            else:
                var_cert, txt_cert = "green", "Valido"

            self.tabClienti.setCellWidget(
                idx,
                0,
                crea_cella_doppia_riga(f"{c.getNome()} {c.getCognome()}", c.getEmail()),
            )
            self.tabClienti.setCellWidget(idx, 1, crea_cella_badge(txt_abb, var_abb))
            self.tabClienti.setItem(idx, 2, QTableWidgetItem(scad_str))
            self.tabClienti.setCellWidget(idx, 3, crea_cella_badge(txt_cert, var_cert))

        self.tabClienti.blockSignals(False)
        tot = len(self._clienti)
        vis = len(self._clienti_filtrati)
        self.lblConteggioClienti.setText(f"{vis} di {tot} clienti")

        if self._clienti_filtrati:
            self.tabClienti.selectRow(0)
            self._aggiorna_dettaglio_cliente(0)
        else:
            self._aggiorna_dettaglio_cliente(-1)

    # Aggiorna l'ispettore laterale destro con i dati del cliente selezionato (fedele a Figma 3:5).
    def _aggiorna_dettaglio_cliente(self, row: int) -> None:
        if row < 0 or row >= len(self._clienti_filtrati):
            self.lblDettId.setText("#-")
            self.lblDettNome.setText("Nessun cliente selezionato")
            self.lblDettIscrittoDal.setText("Seleziona una riga dalla tabella")
            aggiorna_badge(self.lblDettBadgeStato, "Nessuna selezione", "neutral")
            self.lblDettEmail.setText("-")
            self.lblDettTelefono.setText("-")
            self.lblDettTipologia.setText("-")
            self.lblDettScadenza.setText("-")
            self.lblAvvisoCertTitolo.setText("Certificato medico")
            self.lblAvvisoCertTesto.setText("Seleziona un cliente per verificare lo stato.")
            return

        c = self._clienti_filtrati[row]
        oggi = date.today()
        self.lblDettId.setText(f"#{c.getId():05d}")
        self.lblDettNome.setText(f"{c.getNome()} {c.getCognome()}")
        self.lblDettIscrittoDal.setText(f"Iscritto dal {_data_lunga(c.getDataRegistrazione())}")
        self.lblDettEmail.setText(c.getEmail())
        self.lblDettTelefono.setText(c.getTelefono())

        abbs = self._servizi.abbonamenti.cercaAbbonamenti(c.getId())
        if abbs:
            ultimo = abbs[0]
            st = ultimo.getStato()
            var = "green" if st == StatoAbbonamento.ATTIVO else ("amber" if st == StatoAbbonamento.SOSPESO else "red")
            aggiorna_badge(self.lblDettBadgeStato, f"Abbonamento {st.value.lower()}", var)
            self.lblDettTipologia.setText(ultimo.getTipologia().getNomeTipologia())
            self.lblDettScadenza.setText(_data_lunga(ultimo.getDataScadenza()))
        else:
            aggiorna_badge(self.lblDettBadgeStato, "Nessun abbonamento", "neutral")
            self.lblDettTipologia.setText("Nessuna")
            self.lblDettScadenza.setText("-")

        scad_cert = self._servizi.anagrafica.leggiScadenzaCertificato(c.getId())
        if scad_cert is None:
            self.frameAvvisoCert.setStyleSheet(
                "QFrame#frameAvvisoCert { background-color: #FFF7E4; border: 1px solid #EEDCB3; border-radius: 8px; }"
            )
            self.lblAvvisoCertTitolo.setStyleSheet("color: #91620B; font-size: 12px; font-weight: 700; border: none; background: transparent;")
            self.lblAvvisoCertTesto.setStyleSheet("color: #91620B; font-size: 11px; border: none; background: transparent;")
            self.lblAvvisoCertTitolo.setText("Certificato assente")
            self.lblAvvisoCertTesto.setText("Nessun certificato medico registrato per questo cliente.")
        elif scad_cert < oggi:
            self.frameAvvisoCert.setStyleSheet(
                "QFrame#frameAvvisoCert { background-color: #FBECE9; border: 1px solid #F1C9C2; border-radius: 8px; }"
            )
            self.lblAvvisoCertTitolo.setStyleSheet("color: #AD413A; font-size: 12px; font-weight: 700; border: none; background: transparent;")
            self.lblAvvisoCertTesto.setStyleSheet("color: #AD413A; font-size: 11px; border: none; background: transparent;")
            self.lblAvvisoCertTitolo.setText("Certificato scaduto")
            self.lblAvvisoCertTesto.setText(f"Scaduto il {_data_lunga(scad_cert)}. Registra un nuovo certificato.")
        elif (scad_cert - oggi).days <= 14:
            self.frameAvvisoCert.setStyleSheet(
                "QFrame#frameAvvisoCert { background-color: #FFF7E4; border: 1px solid #EEDCB3; border-radius: 8px; }"
            )
            self.lblAvvisoCertTitolo.setStyleSheet("color: #91620B; font-size: 12px; font-weight: 700; border: none; background: transparent;")
            self.lblAvvisoCertTesto.setStyleSheet("color: #91620B; font-size: 11px; border: none; background: transparent;")
            self.lblAvvisoCertTitolo.setText("Certificato in scadenza")
            self.lblAvvisoCertTesto.setText(f"Valido fino al {_data_lunga(scad_cert)}.")
        else:
            self.frameAvvisoCert.setStyleSheet(
                "QFrame#frameAvvisoCert { background-color: #EAF3EC; border: 1px solid #CBE0D0; border-radius: 8px; }"
            )
            self.lblAvvisoCertTitolo.setStyleSheet("color: #176956; font-size: 12px; font-weight: 700; border: none; background: transparent;")
            self.lblAvvisoCertTesto.setStyleSheet("color: #176956; font-size: 11px; border: none; background: transparent;")
            self.lblAvvisoCertTitolo.setText("Certificato valido")
            self.lblAvvisoCertTesto.setText(f"Idoneità valida fino al {_data_lunga(scad_cert)}.")

    # Passa alla sezione Abbonamenti preselezionando il cliente attivo nel pannello dettaglio.
    def _apri_abbonamento_da_cliente(self) -> None:
        c = self._cliente_selezionato()
        self.btnNavAbbonamenti.setChecked(True)
        self._cambia_pagina(self.pageAbbonamenti, "Abbonamenti")
        if c is not None:
            idx = self._cmb_abb_cliente.findData(c.getId())
            if idx >= 0:
                self._cmb_abb_cliente.setCurrentIndex(idx)

    # Apre il modulo di creazione o modifica di un cliente mantenendo i dati su errore.
    def _dialog_cliente(self, cliente: Optional[Cliente] = None) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Nuovo Cliente" if cliente is None else "Modifica Cliente")
        dlg.setMinimumWidth(400)
        form = QFormLayout(dlg)

        nome = QLineEdit(cliente.getNome() if cliente else "", dlg)
        cognome = QLineEdit(cliente.getCognome() if cliente else "", dlg)
        email = QLineEdit(cliente.getEmail() if cliente else "", dlg)
        telefono = QLineEdit(cliente.getTelefono() if cliente else "", dlg)
        foto = QLineEdit(cliente.getPercorsoFotografia() if cliente else "", dlg)

        form.addRow("Nome:", nome)
        form.addRow("Cognome:", cognome)
        form.addRow("Email:", email)
        form.addRow("Telefono:", telefono)
        form.addRow("Percorso Fotografia:", foto)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)

        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                candidato = Cliente(nome.text(), cognome.text(), email.text(), telefono.text())
                candidato.setPercorsoFotografia(foto.text())
                if cliente is not None:
                    candidato.setId(cliente.getId())
                    candidato.setDataRegistrazione(cliente.getDataRegistrazione())
                    candidato.setAccount(cliente.getAccount())
                self._servizi.anagrafica.salvaCliente(candidato)
                self.aggiorna_tutto()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Dati non validi", str(exc))

    # Apre il dialogo per registrare un nuovo cliente.
    def _nuovo_cliente(self) -> None:
        self._dialog_cliente(None)

    # Apre il dialogo di modifica per il cliente selezionato.
    def _modifica_cliente(self) -> None:
        c = self._cliente_selezionato()
        if c is None:
            QMessageBox.information(self, "Selezione", "Selezionare un cliente dalla tabella.")
            return
        self._dialog_cliente(c)

    # Chiede conferma ed elimina il profilo del cliente selezionato.
    def _elimina_cliente(self) -> None:
        c = self._cliente_selezionato()
        if c is None:
            QMessageBox.information(self, "Selezione", "Selezionare un cliente dalla tabella.")
            return
        risp = QMessageBox.question(
            self,
            "Conferma eliminazione",
            f"Eliminare il cliente {c.getNome()} {c.getCognome()}?",
        )
        if risp != QMessageBox.StandardButton.Yes:
            return
        try:
            self._servizi.anagrafica.eliminaProfilo(c.getId())
            self.aggiorna_tutto()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Apre il dialogo per creare o aggiornare username e password di un utilizzatore (RNF4).
    def _dialog_account(self, id_utilizzatore: int, etichetta: str) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Account - {etichetta}")
        dlg.setMinimumWidth(360)
        form = QFormLayout(dlg)
        username = QLineEdit(dlg)
        password = QLineEdit(dlg)
        password.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Username:", username)
        form.addRow("Password:", password)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self._servizi.anagrafica.creaOAggiornaAccount(id_utilizzatore, username.text(), password.text())
                QMessageBox.information(self, "Account salvato", "Credenziali salvate con successo.")
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Apre la gestione credenziali per il cliente selezionato.
    def _account_cliente(self) -> None:
        c = self._cliente_selezionato()
        if c is None:
            QMessageBox.information(self, "Selezione", "Selezionare un cliente dalla tabella.")
            return
        self._dialog_account(c.getId(), f"{c.getNome()} {c.getCognome()}")

    # Carica un certificato medico con scadenza per il cliente selezionato (RF2, RF21).
    def _registra_certificato(self) -> None:
        c = self._cliente_selezionato()
        if c is None:
            QMessageBox.information(self, "Selezione", "Selezionare un cliente dalla tabella.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Registra Certificato Medico")
        dlg.setMinimumWidth(400)
        form = QFormLayout(dlg)
        scadenza = QDateEdit(QDate.currentDate().addYears(1), dlg)
        scadenza.setCalendarPopup(True)
        percorso_lbl = QLabel("Nessun file selezionato", dlg)
        contenuto_holder: list[bytes] = []

        # Seleziona da disco i byte binari del certificato medico.
        def scegli_file() -> None:
            p, _ = QFileDialog.getOpenFileName(dlg, "Seleziona Certificato Medico")
            if p:
                try:
                    with open(p, "rb") as f:
                        contenuto_holder.clear()
                        contenuto_holder.append(f.read())
                    percorso_lbl.setText(p)
                except OSError as exc:
                    QMessageBox.warning(dlg, "Errore lettura file", f"Impossibile leggere il file: {exc}")

        btn_file = QPushButton("Scegli File...", dlg)
        btn_file.clicked.connect(scegli_file)
        form.addRow("Data Scadenza:", scadenza)
        form.addRow("Allegato:", btn_file)
        form.addRow("File selezionato:", percorso_lbl)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            if not contenuto_holder:
                QMessageBox.warning(dlg, "File mancante", "Selezionare il file del certificato medico.")
                continue
            try:
                doc = DocumentoCliente(
                    cliente=c,
                    tipo=DocumentoCliente.TIPO_CERTIFICATO_MEDICO,
                    contenuto=contenuto_holder[0],
                    dataScadenza=scadenza.date().toPyDate(),
                )
                self._servizi.anagrafica.registraCertificato(c.getId(), doc)
                QMessageBox.information(self, "Certificato registrato", "Certificato medico salvato.")
                self.aggiorna_tutto()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Carica un documento o consenso generico nell'archivio del cliente selezionato (RF2).
    def _carica_documento(self) -> None:
        c = self._cliente_selezionato()
        if c is None:
            QMessageBox.information(self, "Selezione", "Selezionare un cliente dalla tabella.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Documenti e Consensi Cliente")
        dlg.setMinimumWidth(400)
        form = QFormLayout(dlg)
        tipo = QLineEdit("CONSENSO_PRIVACY", dlg)
        percorso_lbl = QLabel("Nessun file selezionato", dlg)
        contenuto_holder: list[bytes] = []

        # Seleziona da disco il file del documento/consenso.
        def scegli_file() -> None:
            p, _ = QFileDialog.getOpenFileName(dlg, "Seleziona Documento")
            if p:
                try:
                    with open(p, "rb") as f:
                        contenuto_holder.clear()
                        contenuto_holder.append(f.read())
                    percorso_lbl.setText(p)
                except OSError as exc:
                    QMessageBox.warning(dlg, "Errore lettura file", f"Impossibile leggere il file: {exc}")

        btn_file = QPushButton("Scegli File...", dlg)
        btn_file.clicked.connect(scegli_file)
        form.addRow("Tipo Documento:", tipo)
        form.addRow("Allegato:", btn_file)
        form.addRow("File selezionato:", percorso_lbl)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            if not contenuto_holder:
                QMessageBox.warning(dlg, "File mancante", "Selezionare un file da allegare.")
                continue
            try:
                doc = DocumentoCliente(cliente=c, tipo=tipo.text(), contenuto=contenuto_holder[0])
                self._servizi.anagrafica.salvaDocumento(c.getId(), doc)
                QMessageBox.information(self, "Documento salvato", "Documento allegato al profilo cliente.")
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # --- Sezione 2: Allenatori (RF3) ---

    # Costruisce la pagina anagrafica allenatori dentro pageAllenatori del file .ui.
    def _popola_pagina_allenatori(self) -> None:
        lay = QVBoxLayout(self.pageAllenatori)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        hdr = QHBoxLayout()
        col_t = QVBoxLayout()
        tit = QLabel("Allenatori", self.pageAllenatori)
        tit.setObjectName("PageTitle")
        sub = QLabel("Gestione anagrafica, qualifiche professionali e credenziali dello staff tecnico.", self.pageAllenatori)
        sub.setObjectName("PageSubtitle")
        col_t.addWidget(tit)
        col_t.addWidget(sub)
        hdr.addLayout(col_t)
        hdr.addStretch()

        btn_nuovo = QPushButton("+  Nuovo allenatore", self.pageAllenatori)
        imposta_variante_pulsante(btn_nuovo, "primary")
        btn_nuovo.clicked.connect(lambda: self._dialog_allenatore(None))
        hdr.addWidget(btn_nuovo)
        lay.addLayout(hdr)

        card = QFrame(self.pageAllenatori)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        c_lay.setSpacing(12)

        self._tab_allenatori = QTableWidget(0, 6, card)
        self._tab_allenatori.setHorizontalHeaderLabels(["ID", "NOME", "COGNOME", "EMAIL", "TELEFONO", "QUALIFICA"])
        self._tab_allenatori.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_allenatori.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_allenatori.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_allenatori)
        c_lay.addWidget(self._tab_allenatori)

        azioni = QHBoxLayout()
        btn_mod = QPushButton("Modifica", card)
        btn_mod.clicked.connect(self._modifica_allenatore)
        btn_acc = QPushButton("Crea account", card)
        btn_acc.clicked.connect(self._account_allenatore)
        btn_elim = QPushButton("Elimina", card)
        imposta_variante_pulsante(btn_elim, "danger")
        btn_elim.clicked.connect(self._elimina_allenatore)
        azioni.addWidget(btn_mod)
        azioni.addWidget(btn_acc)
        azioni.addStretch()
        azioni.addWidget(btn_elim)
        c_lay.addLayout(azioni)
        lay.addWidget(card, 1)

    # Restituisce l'allenatore attualmente selezionato in tabella.
    def _allenatore_selezionato(self) -> Optional[Allenatore]:
        row = self._tab_allenatori.currentRow()
        if row < 0 or row >= len(self._allenatori):
            return None
        return self._allenatori[row]

    # Ricarica dal servizio l'elenco degli allenatori in tabella.
    def _aggiorna_allenatori(self) -> None:
        self._allenatori = self._servizi.anagrafica.elencaAllenatori()
        self._tab_allenatori.setRowCount(len(self._allenatori))
        for idx, a in enumerate(self._allenatori):
            self._tab_allenatori.setItem(idx, 0, QTableWidgetItem(f"#{a.getId()}"))
            self._tab_allenatori.setItem(idx, 1, QTableWidgetItem(a.getNome()))
            self._tab_allenatori.setItem(idx, 2, QTableWidgetItem(a.getCognome()))
            self._tab_allenatori.setItem(idx, 3, QTableWidgetItem(a.getEmail()))
            self._tab_allenatori.setItem(idx, 4, QTableWidgetItem(a.getTelefono()))
            self._tab_allenatori.setItem(idx, 5, QTableWidgetItem(a.getQualifica()))

    # Apre il modulo di creazione o modifica di un allenatore senza mutare lo stato su annullamento.
    def _dialog_allenatore(self, allenatore: Optional[Allenatore]) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Nuovo Allenatore" if allenatore is None else "Modifica Allenatore")
        dlg.setMinimumWidth(400)
        form = QFormLayout(dlg)
        nome = QLineEdit(allenatore.getNome() if allenatore else "", dlg)
        cognome = QLineEdit(allenatore.getCognome() if allenatore else "", dlg)
        email = QLineEdit(allenatore.getEmail() if allenatore else "", dlg)
        telefono = QLineEdit(allenatore.getTelefono() if allenatore else "", dlg)
        qualifica = QLineEdit(allenatore.getQualifica() if allenatore else "", dlg)
        form.addRow("Nome:", nome)
        form.addRow("Cognome:", cognome)
        form.addRow("Email:", email)
        form.addRow("Telefono:", telefono)
        form.addRow("Qualifica:", qualifica)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                candidato = Allenatore(
                    nome.text(), cognome.text(), email.text(), telefono.text(), qualifica.text()
                )
                if allenatore is not None:
                    candidato.setId(allenatore.getId())
                    candidato.setDataRegistrazione(allenatore.getDataRegistrazione())
                    candidato.setAccount(allenatore.getAccount())
                self._servizi.anagrafica.salvaAllenatore(candidato)
                self.aggiorna_tutto()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Dati non validi", str(exc))

    # Apre il dialogo di modifica per l'allenatore selezionato.
    def _modifica_allenatore(self) -> None:
        a = self._allenatore_selezionato()
        if a is None:
            QMessageBox.information(self, "Selezione", "Selezionare un allenatore dalla tabella.")
            return
        self._dialog_allenatore(a)

    # Chiede conferma ed elimina il profilo dell'allenatore selezionato.
    def _elimina_allenatore(self) -> None:
        a = self._allenatore_selezionato()
        if a is None:
            QMessageBox.information(self, "Selezione", "Selezionare un allenatore dalla tabella.")
            return
        risp = QMessageBox.question(
            self,
            "Conferma eliminazione",
            f"Eliminare l'allenatore {a.getNome()} {a.getCognome()}?",
        )
        if risp != QMessageBox.StandardButton.Yes:
            return
        try:
            self._servizi.anagrafica.eliminaProfilo(a.getId())
            self.aggiorna_tutto()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Apre la gestione credenziali per l'allenatore selezionato.
    def _account_allenatore(self) -> None:
        a = self._allenatore_selezionato()
        if a is None:
            QMessageBox.information(self, "Selezione", "Selezionare un allenatore dalla tabella.")
            return
        self._dialog_account(a.getId(), f"{a.getNome()} {a.getCognome()}")

    # --- Sezione 3: Abbonamenti e Tipologie (RF5, RF9, RF10, RF11) ---

    # Costruisce la pagina catalogo tipologie e gestione abbonamenti cliente.
    def _popola_pagina_abbonamenti(self) -> None:
        lay = QVBoxLayout(self.pageAbbonamenti)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(14)

        tit = QLabel("Abbonamenti", self.pageAbbonamenti)
        tit.setObjectName("PageTitle")
        sub = QLabel("Catalogo tipologie e gestione attivazioni, rinnovi, proroghe e sospensioni.", self.pageAbbonamenti)
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        box_tip = QGroupBox("Catalogo Tipologie Abbonamento", self.pageAbbonamenti)
        tip_layout = QVBoxLayout(box_tip)
        self._tab_tipologie = QTableWidget(0, 4, box_tip)
        self._tab_tipologie.setHorizontalHeaderLabels(["ID", "NOME TIPOLOGIA", "DURATA (GIORNI)", "PREZZO (EUR)"])
        self._tab_tipologie.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_tipologie.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_tipologie.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_tipologie, altezza_riga=38)
        tip_layout.addWidget(self._tab_tipologie)

        row_tip = QHBoxLayout()
        btn_nt = QPushButton("+  Nuova tipologia", box_tip)
        imposta_variante_pulsante(btn_nt, "primary")
        btn_nt.clicked.connect(lambda: self._dialog_tipologia(None))
        btn_mt = QPushButton("Modifica tipologia", box_tip)
        btn_mt.clicked.connect(self._modifica_tipologia)
        btn_et = QPushButton("Elimina tipologia", box_tip)
        imposta_variante_pulsante(btn_et, "danger")
        btn_et.clicked.connect(self._elimina_tipologia)
        row_tip.addWidget(btn_nt)
        row_tip.addWidget(btn_mt)
        row_tip.addStretch()
        row_tip.addWidget(btn_et)
        tip_layout.addLayout(row_tip)
        lay.addWidget(box_tip)

        box_abb = QGroupBox("Abbonamenti per Cliente", self.pageAbbonamenti)
        abb_layout = QVBoxLayout(box_abb)
        top_abb = QHBoxLayout()
        self._cmb_abb_cliente = QComboBox(box_abb)
        self._cmb_abb_cliente.currentIndexChanged.connect(self._aggiorna_abbonamenti_cliente)
        btn_attiva = QPushButton("+  Attiva abbonamento", box_abb)
        imposta_variante_pulsante(btn_attiva, "primary")
        btn_attiva.clicked.connect(self._attiva_abbonamento)
        top_abb.addWidget(QLabel("Cliente:", box_abb))
        top_abb.addWidget(self._cmb_abb_cliente, 1)
        top_abb.addWidget(btn_attiva)
        abb_layout.addLayout(top_abb)

        self._tab_abbonamenti = QTableWidget(0, 5, box_abb)
        self._tab_abbonamenti.setHorizontalHeaderLabels(["ID", "TIPOLOGIA", "DATA INIZIO", "DATA SCADENZA", "STATO"])
        self._tab_abbonamenti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_abbonamenti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_abbonamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_abbonamenti, altezza_riga=40)
        abb_layout.addWidget(self._tab_abbonamenti)

        row_abb = QHBoxLayout()
        btn_rinn = QPushButton("Rinnova", box_abb)
        btn_rinn.clicked.connect(self._rinnova_abbonamento)
        btn_pror = QPushButton("Proroga (+ mesi)", box_abb)
        btn_pror.clicked.connect(self._proroga_abbonamento)
        btn_camb = QPushButton("Cambia tipologia", box_abb)
        btn_camb.clicked.connect(self._cambia_tipologia_abbonamento)
        btn_sosp = QPushButton("Sospendi", box_abb)
        btn_sosp.clicked.connect(self._sospendi_abbonamento)
        btn_ann = QPushButton("Annulla", box_abb)
        imposta_variante_pulsante(btn_ann, "danger")
        btn_ann.clicked.connect(self._annulla_abbonamento)
        for b in (btn_rinn, btn_pror, btn_camb, btn_sosp):
            row_abb.addWidget(b)
        row_abb.addStretch()
        row_abb.addWidget(btn_ann)
        abb_layout.addLayout(row_abb)
        lay.addWidget(box_abb, 1)

    # Ricarica il catalogo tipologie e il selettore clienti nella sezione Abbonamenti.
    def _aggiorna_tipologie(self) -> None:
        self._tipologie = self._servizi.abbonamenti.elencaTipologieAbbonamento()
        self._tab_tipologie.setRowCount(len(self._tipologie))
        for idx, t in enumerate(self._tipologie):
            self._tab_tipologie.setItem(idx, 0, QTableWidgetItem(f"#{t.getId()}"))
            self._tab_tipologie.setItem(idx, 1, QTableWidgetItem(t.getNomeTipologia()))
            self._tab_tipologie.setItem(idx, 2, QTableWidgetItem(str(t.getDurataGiorni())))
            self._tab_tipologie.setItem(idx, 3, QTableWidgetItem(f"{t.getPrezzo():.2f}"))

        self._cmb_abb_cliente.blockSignals(True)
        prev_id = self._cmb_abb_cliente.currentData()
        self._cmb_abb_cliente.clear()
        for c in self._clienti:
            self._cmb_abb_cliente.addItem(f"{c.getNome()} {c.getCognome()} ({c.getEmail()})", c.getId())
        if prev_id is not None:
            i = self._cmb_abb_cliente.findData(prev_id)
            if i >= 0:
                self._cmb_abb_cliente.setCurrentIndex(i)
        self._cmb_abb_cliente.blockSignals(False)
        self._aggiorna_abbonamenti_cliente()

    # Apre il dialogo per creare o modificare una tipologia di abbonamento (RF5).
    def _dialog_tipologia(self, tip: Optional[TipologiaAbbonamento]) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Nuova Tipologia" if tip is None else "Modifica Tipologia")
        dlg.setMinimumWidth(360)
        form = QFormLayout(dlg)
        nome = QLineEdit(tip.getNomeTipologia() if tip else "", dlg)
        durata = QSpinBox(dlg)
        durata.setRange(1, 3650)
        durata.setValue(tip.getDurataGiorni() if tip else 30)
        prezzo = QDoubleSpinBox(dlg)
        prezzo.setRange(0.0, 100000.0)
        prezzo.setDecimals(2)
        prezzo.setValue(tip.getPrezzo() if tip else 50.0)
        form.addRow("Nome:", nome)
        form.addRow("Durata (giorni):", durata)
        form.addRow("Prezzo (EUR):", prezzo)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                if tip is None:
                    self._servizi.abbonamenti.creaTipologiaAbbonamento(nome.text(), durata.value(), prezzo.value())
                else:
                    self._servizi.abbonamenti.modificaTipologiaAbbonamento(
                        tip.getId(), nome.text(), durata.value(), prezzo.value()
                    )
                self._aggiorna_tipologie()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Dati non validi", str(exc))

    # Apre la modifica per la tipologia di abbonamento selezionata.
    def _modifica_tipologia(self) -> None:
        row = self._tab_tipologie.currentRow()
        if row < 0 or row >= len(self._tipologie):
            QMessageBox.information(self, "Selezione", "Selezionare una tipologia.")
            return
        self._dialog_tipologia(self._tipologie[row])

    # Elimina la tipologia selezionata se non associata ad abbonamenti esistenti.
    def _elimina_tipologia(self) -> None:
        row = self._tab_tipologie.currentRow()
        if row < 0 or row >= len(self._tipologie):
            QMessageBox.information(self, "Selezione", "Selezionare una tipologia.")
            return
        try:
            self._servizi.abbonamenti.eliminaTipologiaAbbonamento(self._tipologie[row].getId())
            self._aggiorna_tipologie()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Mostra tutti gli abbonamenti del cliente scelto dal selettore con badge colorati.
    def _aggiorna_abbonamenti_cliente(self) -> None:
        id_cliente = self._cmb_abb_cliente.currentData()
        if id_cliente is None:
            self._abbonamenti_cliente = []
            self._tab_abbonamenti.setRowCount(0)
            return
        self._abbonamenti_cliente = self._servizi.abbonamenti.cercaAbbonamenti(int(id_cliente))
        self._tab_abbonamenti.setRowCount(len(self._abbonamenti_cliente))
        for idx, abb in enumerate(self._abbonamenti_cliente):
            st = abb.getStato()
            var = "green" if st == StatoAbbonamento.ATTIVO else ("amber" if st == StatoAbbonamento.SOSPESO else "red")
            self._tab_abbonamenti.setItem(idx, 0, QTableWidgetItem(f"#{abb.getId()}"))
            self._tab_abbonamenti.setItem(idx, 1, QTableWidgetItem(abb.getTipologia().getNomeTipologia()))
            self._tab_abbonamenti.setItem(idx, 2, QTableWidgetItem(abb.getDataInizio().strftime("%d/%m/%Y")))
            self._tab_abbonamenti.setItem(idx, 3, QTableWidgetItem(abb.getDataScadenza().strftime("%d/%m/%Y")))
            self._tab_abbonamenti.setCellWidget(idx, 4, crea_cella_badge(st.value.capitalize(), var))

    # Restituisce l'abbonamento selezionato nella tabella del cliente.
    def _abbonamento_selezionato(self) -> Optional[Abbonamento]:
        row = self._tab_abbonamenti.currentRow()
        if row < 0 or row >= len(self._abbonamenti_cliente):
            return None
        return self._abbonamenti_cliente[row]

    # Apre il dialogo per attivare un nuovo abbonamento sul cliente selezionato (RF10).
    def _attiva_abbonamento(self) -> None:
        id_cliente = self._cmb_abb_cliente.currentData()
        if id_cliente is None or not self._tipologie:
            QMessageBox.information(self, "Dati mancanti", "Selezionare un cliente e creare almeno una tipologia.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Attiva Nuovo Abbonamento")
        dlg.setMinimumWidth(380)
        form = QFormLayout(dlg)
        cmb_tip = QComboBox(dlg)
        for t in self._tipologie:
            cmb_tip.addItem(f"{t.getNomeTipologia()} ({t.getDurataGiorni()} gg - EUR {t.getPrezzo():.2f})", t.getId())
        data_inizio = QDateEdit(QDate.currentDate(), dlg)
        data_inizio.setCalendarPopup(True)
        form.addRow("Tipologia:", cmb_tip)
        form.addRow("Data Inizio:", data_inizio)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self._servizi.abbonamenti.attivaAbbonamento(
                    int(id_cliente),
                    int(cmb_tip.currentData()),
                    data_inizio.date().toPyDate(),
                )
                self.aggiorna_tutto()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Apre il dialogo per rinnovare l'abbonamento selezionato (RF10).
    def _rinnova_abbonamento(self) -> None:
        abb = self._abbonamento_selezionato()
        if abb is None or not self._tipologie:
            QMessageBox.information(self, "Selezione", "Selezionare un abbonamento dalla tabella.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Rinnova Abbonamento")
        form = QFormLayout(dlg)
        cmb_tip = QComboBox(dlg)
        for t in self._tipologie:
            cmb_tip.addItem(f"{t.getNomeTipologia()} ({t.getDurataGiorni()} gg)", t.getId())
        idx_curr = cmb_tip.findData(abb.getTipologia().getId())
        if idx_curr >= 0:
            cmb_tip.setCurrentIndex(idx_curr)
        form.addRow("Nuova Tipologia:", cmb_tip)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self._servizi.abbonamenti.rinnovaAbbonamento(abb.getId(), int(cmb_tip.currentData()))
                self.aggiorna_tutto()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Apre il dialogo per prorogare la scadenza dell'abbonamento selezionato di N mesi (RF10).
    def _proroga_abbonamento(self) -> None:
        abb = self._abbonamento_selezionato()
        if abb is None:
            QMessageBox.information(self, "Selezione", "Selezionare un abbonamento dalla tabella.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Proroga Abbonamento")
        form = QFormLayout(dlg)
        mesi = QSpinBox(dlg)
        mesi.setRange(1, 36)
        mesi.setValue(1)
        form.addRow("Mesi da aggiungere:", mesi)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self._servizi.abbonamenti.prorogaAbbonamento(abb.getId(), mesi.value())
                self.aggiorna_tutto()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Apre il dialogo per cambiare la tipologia di un abbonamento attivo (RF10).
    def _cambia_tipologia_abbonamento(self) -> None:
        abb = self._abbonamento_selezionato()
        if abb is None or not self._tipologie:
            QMessageBox.information(self, "Selezione", "Selezionare un abbonamento dalla tabella.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Cambia Tipologia Abbonamento")
        form = QFormLayout(dlg)
        cmb_tip = QComboBox(dlg)
        for t in self._tipologie:
            cmb_tip.addItem(t.getNomeTipologia(), t.getId())
        form.addRow("Nuova Tipologia:", cmb_tip)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self._servizi.abbonamenti.cambiaTipologiaAbbonamento(abb.getId(), int(cmb_tip.currentData()))
                self.aggiorna_tutto()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Apre il dialogo per registrare una sospensione temporanea previa conferma riepilogativa (RF9, UC9).
    def _sospendi_abbonamento(self) -> None:
        abb = self._abbonamento_selezionato()
        if abb is None:
            QMessageBox.information(self, "Selezione", "Selezionare un abbonamento dalla tabella.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Sospendi Abbonamento")
        form = QFormLayout(dlg)
        inizio = QDateEdit(QDate.currentDate(), dlg)
        inizio.setCalendarPopup(True)
        fine = QDateEdit(QDate.currentDate().addDays(14), dlg)
        fine.setCalendarPopup(True)
        causale = QLineEdit("Sospensione temporanea", dlg)
        form.addRow("Data Inizio:", inizio)
        form.addRow("Data Fine:", fine)
        form.addRow("Causale:", causale)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)

        # Valida i campi, chiede conferma con riepilogo della nuova scadenza e salva la sospensione.
        def _conferma_e_salva() -> None:
            d_inizio = inizio.date().toPyDate()
            d_fine = fine.date().toPyDate()
            testo_causale = causale.text().strip()
            if (
                d_fine >= d_inizio
                and testo_causale
                and self._servizi.abbonamenti.valutaIdoneitaEPeriodo(abb.getId(), d_inizio, d_fine)
            ):
                giorni = (d_fine - d_inizio).days + 1
                nuova_scad = abb.getDataScadenza() + timedelta(days=giorni)
                risp = QMessageBox.question(
                    dlg,
                    "Conferma sospensione",
                    f"Confermi la sospensione dell'abbonamento #{abb.getId()} "
                    f"({abb.getTipologia().getNomeTipologia()})?\n\n"
                    f"Periodo: dal {d_inizio.strftime('%d/%m/%Y')} al {d_fine.strftime('%d/%m/%Y')} "
                    f"({giorni} giorni)\n"
                    f"Causale: {testo_causale}\n"
                    f"Nuova scadenza prevista: {nuova_scad.strftime('%d/%m/%Y')}",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                    QMessageBox.StandardButton.No,
                )
                if risp != QMessageBox.StandardButton.Yes:
                    return
            try:
                self._servizi.abbonamenti.sospendi(abb.getId(), d_inizio, d_fine, causale.text())
                dlg.accept()
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

        buttons.accepted.connect(_conferma_e_salva)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            self.aggiorna_tutto()

    # Chiede conferma e imposta lo stato ANNULLATO sull'abbonamento selezionato (RF9, UC9).
    def _annulla_abbonamento(self) -> None:
        abb = self._abbonamento_selezionato()
        if abb is None:
            QMessageBox.information(self, "Selezione", "Selezionare un abbonamento dalla tabella.")
            return
        risp = QMessageBox.question(
            self,
            "Conferma annullamento",
            f"Confermi l'annullamento definitivo dell'abbonamento #{abb.getId()} "
            f"({abb.getTipologia().getNomeTipologia()})?\n"
            "L'operazione non puo' essere annullata.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if risp != QMessageBox.StandardButton.Yes:
            return
        try:
            self._servizi.abbonamenti.annullaAbbonamento(abb.getId())
            self.aggiorna_tutto()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # --- Sezione 4: Corsi e lezioni (RF6) ---

    # Costruisce la pagina dedicata al catalogo corsi e alle lezioni programmate.
    def _popola_pagina_corsi(self) -> None:
        lay = QVBoxLayout(self.pageCorsi)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(14)

        hdr = QHBoxLayout()
        col_t = QVBoxLayout()
        tit = QLabel("Corsi e lezioni", self.pageCorsi)
        tit.setObjectName("PageTitle")
        sub = QLabel("Catalogo delle discipline, capienze massime e programmazione lezioni a calendario.", self.pageCorsi)
        sub.setObjectName("PageSubtitle")
        col_t.addWidget(tit)
        col_t.addWidget(sub)
        hdr.addLayout(col_t)
        hdr.addStretch()

        btn_nc = QPushButton("+  Nuovo corso", self.pageCorsi)
        imposta_variante_pulsante(btn_nc, "primary")
        btn_nc.clicked.connect(lambda: self._dialog_corso(None))
        hdr.addWidget(btn_nc)
        lay.addLayout(hdr)

        box_corsi = QGroupBox("Catalogo Corsi", self.pageCorsi)
        c_layout = QVBoxLayout(box_corsi)
        self._tab_corsi = QTableWidget(0, 5, box_corsi)
        self._tab_corsi.setHorizontalHeaderLabels(["ID", "NOME CORSO", "ALLENATORE", "CAPIENZA", "DESCRIZIONE"])
        self._tab_corsi.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_corsi.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_corsi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_corsi, altezza_riga=38)
        c_layout.addWidget(self._tab_corsi)

        row_c = QHBoxLayout()
        btn_mc = QPushButton("Modifica corso", box_corsi)
        btn_mc.clicked.connect(self._modifica_corso)
        btn_nl = QPushButton("+  Pianifica lezione", box_corsi)
        imposta_variante_pulsante(btn_nl, "primary")
        btn_nl.clicked.connect(self._nuova_lezione)
        btn_ec = QPushButton("Elimina corso", box_corsi)
        imposta_variante_pulsante(btn_ec, "danger")
        btn_ec.clicked.connect(self._elimina_corso)
        row_c.addWidget(btn_mc)
        row_c.addWidget(btn_nl)
        row_c.addStretch()
        row_c.addWidget(btn_ec)
        c_layout.addLayout(row_c)
        lay.addWidget(box_corsi, 1)

        box_lez = QGroupBox("Lezioni in Calendario (prossimi 30 giorni)", self.pageCorsi)
        l_layout = QVBoxLayout(box_lez)
        self._tab_lezioni = QTableWidget(0, 4, box_lez)
        self._tab_lezioni.setHorizontalHeaderLabels(["ID", "CORSO", "DATA E ORA", "POSTI DISPONIBILI"])
        self._tab_lezioni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_lezioni.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_lezioni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_lezioni, altezza_riga=38)
        l_layout.addWidget(self._tab_lezioni)
        lay.addWidget(box_lez, 1)

    # --- Sezione 5: Turni allenatori (RF7) ---

    # Costruisce la pagina dedicata alla pianificazione settimanale dei turni allenatore.
    def _popola_pagina_turni(self) -> None:
        lay = QVBoxLayout(self.pageTurni)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        hdr = QHBoxLayout()
        col_t = QVBoxLayout()
        tit = QLabel("Turni allenatori", self.pageTurni)
        tit.setObjectName("PageTitle")
        sub = QLabel("Pianificazione settimanale di giorni, fasce orarie e mansioni in struttura.", self.pageTurni)
        sub.setObjectName("PageSubtitle")
        col_t.addWidget(tit)
        col_t.addWidget(sub)
        hdr.addLayout(col_t)
        hdr.addStretch()

        btn_nt = QPushButton("+  Nuovo turno", self.pageTurni)
        imposta_variante_pulsante(btn_nt, "primary")
        btn_nt.clicked.connect(lambda: self._dialog_turno(None))
        hdr.addWidget(btn_nt)
        lay.addLayout(hdr)

        card = QFrame(self.pageTurni)
        card.setObjectName("Card")
        t_layout = QVBoxLayout(card)
        t_layout.setContentsMargins(16, 16, 16, 16)
        t_layout.setSpacing(12)

        top_t = QHBoxLayout()
        self._cmb_turno_allenatore = QComboBox(card)
        self._cmb_turno_allenatore.currentIndexChanged.connect(self._aggiorna_turni_allenatore)
        top_t.addWidget(QLabel("Allenatore:", card))
        top_t.addWidget(self._cmb_turno_allenatore, 1)
        t_layout.addLayout(top_t)

        self._tab_turni = QTableWidget(0, 5, card)
        self._tab_turni.setHorizontalHeaderLabels(["ID", "GIORNO", "ORA INIZIO", "ORA FINE", "MANSIONE"])
        self._tab_turni.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_turni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_turni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_turni)
        t_layout.addWidget(self._tab_turni)

        bot_t = QHBoxLayout()
        btn_mt = QPushButton("Modifica turno", card)
        btn_mt.clicked.connect(self._modifica_turno)
        btn_et = QPushButton("Elimina turno", card)
        imposta_variante_pulsante(btn_et, "danger")
        btn_et.clicked.connect(self._elimina_turno)
        bot_t.addWidget(btn_mt)
        bot_t.addStretch()
        bot_t.addWidget(btn_et)
        t_layout.addLayout(bot_t)
        lay.addWidget(card, 1)

    # Ricarica tabelle corsi, lezioni in calendario e selettore allenatori per i turni.
    def _aggiorna_corsi_e_turni(self) -> None:
        self._corsi = self._servizi.corsiTurni.elencaCorsi()
        self._tab_corsi.setRowCount(len(self._corsi))
        for idx, c in enumerate(self._corsi):
            all_c = c.getAllenatore()
            self._tab_corsi.setItem(idx, 0, QTableWidgetItem(f"#{c.getId()}"))
            self._tab_corsi.setItem(idx, 1, QTableWidgetItem(c.getNomeCorso()))
            self._tab_corsi.setItem(idx, 2, QTableWidgetItem(f"{all_c.getNome()} {all_c.getCognome()}"))
            self._tab_corsi.setItem(idx, 3, QTableWidgetItem(str(c.getCapienzaMassima())))
            self._tab_corsi.setItem(idx, 4, QTableWidgetItem(c.getDescrizione()))

        oggi = date.today()
        self._lezioni = self._servizi.corsiTurni.consultaCalendario(
            oggi, date.fromordinal(oggi.toordinal() + 30)
        )
        self._tab_lezioni.setRowCount(len(self._lezioni))
        for idx, lez in enumerate(self._lezioni):
            c = lez.getCorso()
            self._tab_lezioni.setItem(idx, 0, QTableWidgetItem(f"#{lez.getId()}"))
            self._tab_lezioni.setItem(idx, 1, QTableWidgetItem(c.getNomeCorso()))
            self._tab_lezioni.setItem(idx, 2, QTableWidgetItem(lez.getDataOra().strftime("%d/%m/%Y %H:%M")))
            self._tab_lezioni.setItem(
                idx, 3, QTableWidgetItem(f"{lez.postiDisponibili()} / {c.getCapienzaMassima()}")
            )

        self._cmb_turno_allenatore.blockSignals(True)
        prev_all = self._cmb_turno_allenatore.currentData()
        self._cmb_turno_allenatore.clear()
        for a in self._allenatori:
            self._cmb_turno_allenatore.addItem(f"{a.getNome()} {a.getCognome()}", a.getId())
        if prev_all is not None:
            i = self._cmb_turno_allenatore.findData(prev_all)
            if i >= 0:
                self._cmb_turno_allenatore.setCurrentIndex(i)
        self._cmb_turno_allenatore.blockSignals(False)
        self._aggiorna_turni_allenatore()

    # Apre il modulo di creazione o modifica di un corso (RF6).
    def _dialog_corso(self, corso: Optional[Corso]) -> None:
        if not self._allenatori:
            QMessageBox.information(self, "Dati mancanti", "Registrare almeno un allenatore prima di creare un corso.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Nuovo Corso" if corso is None else "Modifica Corso")
        dlg.setMinimumWidth(380)
        form = QFormLayout(dlg)
        nome = QLineEdit(corso.getNomeCorso() if corso else "", dlg)
        desc = QLineEdit(corso.getDescrizione() if corso else "", dlg)
        cap = QSpinBox(dlg)
        cap.setRange(1, 200)
        cap.setValue(corso.getCapienzaMassima() if corso else 15)
        cmb_all = QComboBox(dlg)
        for a in self._allenatori:
            cmb_all.addItem(f"{a.getNome()} {a.getCognome()}", a.getId())
        if corso is not None:
            i = cmb_all.findData(corso.getAllenatore().getId())
            if i >= 0:
                cmb_all.setCurrentIndex(i)
        form.addRow("Nome Corso:", nome)
        form.addRow("Descrizione:", desc)
        form.addRow("Capienza Massima:", cap)
        form.addRow("Allenatore:", cmb_all)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                id_all = int(cmb_all.currentData())
                all_obj = next(a for a in self._allenatori if a.getId() == id_all)
                candidato = Corso(all_obj, nome.text(), desc.text(), cap.value())
                if corso is not None:
                    candidato.setId(corso.getId())
                self._servizi.corsiTurni.salvaCorso(candidato, id_all)
                self._aggiorna_corsi_e_turni()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Dati non validi", str(exc))

    # Apre il dialogo di modifica per il corso selezionato.
    def _modifica_corso(self) -> None:
        row = self._tab_corsi.currentRow()
        if row < 0 or row >= len(self._corsi):
            QMessageBox.information(self, "Selezione", "Selezionare un corso dalla tabella.")
            return
        self._dialog_corso(self._corsi[row])

    # Elimina il corso selezionato nel rispetto dei vincoli sulle prenotazioni confermate.
    def _elimina_corso(self) -> None:
        row = self._tab_corsi.currentRow()
        if row < 0 or row >= len(self._corsi):
            QMessageBox.information(self, "Selezione", "Selezionare un corso dalla tabella.")
            return
        try:
            self._servizi.corsiTurni.eliminaCorso(self._corsi[row].getId())
            self._aggiorna_corsi_e_turni()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Apre il dialogo per pianificare una nuova lezione sul corso selezionato (RF6).
    def _nuova_lezione(self) -> None:
        row = self._tab_corsi.currentRow()
        if row < 0 or row >= len(self._corsi):
            QMessageBox.information(self, "Selezione", "Selezionare un corso dalla tabella.")
            return
        corso = self._corsi[row]
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Nuova Lezione - {corso.getNomeCorso()}")
        form = QFormLayout(dlg)
        dt = QDateTimeEdit(QDateTime.currentDateTime(), dlg)
        dt.setCalendarPopup(True)
        form.addRow("Data e Ora:", dt)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                lez = Lezione(corso, dt.dateTime().toPyDateTime())
                self._servizi.corsiTurni.salvaLezione(lez)
                self._aggiorna_corsi_e_turni()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Carica nella tabella i turni settimanali dell'allenatore scelto dal selettore.
    def _aggiorna_turni_allenatore(self) -> None:
        id_all = self._cmb_turno_allenatore.currentData()
        if id_all is None:
            self._turni = []
            self._tab_turni.setRowCount(0)
            return
        self._turni = self._servizi.corsiTurni.elencaTurniAllenatore(int(id_all))
        self._tab_turni.setRowCount(len(self._turni))
        for idx, t in enumerate(self._turni):
            self._tab_turni.setItem(idx, 0, QTableWidgetItem(f"#{t.getId()}"))
            self._tab_turni.setItem(idx, 1, QTableWidgetItem(t.getGiorno().value))
            self._tab_turni.setItem(idx, 2, QTableWidgetItem(t.getOraInizio().strftime("%H:%M")))
            self._tab_turni.setItem(idx, 3, QTableWidgetItem(t.getOraFine().strftime("%H:%M")))
            self._tab_turni.setItem(idx, 4, QTableWidgetItem(t.getMansione()))

    # Apre il modulo per aggiungere o modificare un turno settimanale (RF7).
    def _dialog_turno(self, turno: Optional[Turno]) -> None:
        id_all = self._cmb_turno_allenatore.currentData()
        if id_all is None:
            QMessageBox.information(self, "Dati mancanti", "Selezionare prima un allenatore.")
            return
        all_obj = next(a for a in self._allenatori if a.getId() == int(id_all))
        dlg = QDialog(self)
        dlg.setWindowTitle("Nuovo Turno" if turno is None else "Modifica Turno")
        form = QFormLayout(dlg)
        cmb_giorno = QComboBox(dlg)
        for g in GiornoSettimana:
            cmb_giorno.addItem(g.value, g)
        ora_in = QTimeEdit(QTime(9, 0), dlg)
        ora_fi = QTimeEdit(QTime(13, 0), dlg)
        mansione = QLineEdit(turno.getMansione() if turno else "Sala pesi", dlg)
        if turno is not None:
            i = cmb_giorno.findData(turno.getGiorno())
            if i >= 0:
                cmb_giorno.setCurrentIndex(i)
            ora_in.setTime(QTime(turno.getOraInizio().hour, turno.getOraInizio().minute))
            ora_fi.setTime(QTime(turno.getOraFine().hour, turno.getOraFine().minute))
        form.addRow("Giorno:", cmb_giorno)
        form.addRow("Ora Inizio:", ora_in)
        form.addRow("Ora Fine:", ora_fi)
        form.addRow("Mansione:", mansione)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                giorno = cmb_giorno.currentData()
                t_in = ora_in.time().toPyTime()
                t_fi = ora_fi.time().toPyTime()
                candidato = Turno(all_obj, giorno, t_in, t_fi, mansione.text())
                if turno is not None:
                    candidato.setId(turno.getId())
                self._servizi.corsiTurni.salvaTurno(all_obj.getId(), candidato)
                self._aggiorna_turni_allenatore()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Dati non validi", str(exc))

    # Apre il dialogo di modifica per il turno selezionato.
    def _modifica_turno(self) -> None:
        row = self._tab_turni.currentRow()
        if row < 0 or row >= len(self._turni):
            QMessageBox.information(self, "Selezione", "Selezionare un turno dalla tabella.")
            return
        self._dialog_turno(self._turni[row])

    # Elimina il turno selezionato dell'allenatore corrente.
    def _elimina_turno(self) -> None:
        row = self._tab_turni.currentRow()
        if row < 0 or row >= len(self._turni):
            QMessageBox.information(self, "Selezione", "Selezionare un turno dalla tabella.")
            return
        try:
            self._servizi.corsiTurni.eliminaTurno(self._turni[row].getId())
            self._aggiorna_turni_allenatore()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # --- Sezione 6: Pagamenti e ricevute (RF8, RF12, RF19) ---

    # Costruisce la pagina dedicata allo storico pagamenti e alla generazione ricevute PDF.
    def _popola_pagina_pagamenti(self) -> None:
        lay = QVBoxLayout(self.pagePagamenti)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        hdr = QHBoxLayout()
        col_t = QVBoxLayout()
        tit = QLabel("Pagamenti e ricevute", self.pagePagamenti)
        tit.setObjectName("PageTitle")
        sub = QLabel("Registrazione incassi, verifica esiti e generazione dinamica delle ricevute fiscali.", self.pagePagamenti)
        sub.setObjectName("PageSubtitle")
        col_t.addWidget(tit)
        col_t.addWidget(sub)
        hdr.addLayout(col_t)
        hdr.addStretch()

        btn_ric = QPushButton("Genera / Visualizza ricevuta", self.pagePagamenti)
        btn_ric.clicked.connect(self._visualizza_ricevuta)
        btn_reg = QPushButton("+  Registra pagamento", self.pagePagamenti)
        imposta_variante_pulsante(btn_reg, "primary")
        btn_reg.clicked.connect(self._registra_pagamento)
        hdr.addWidget(btn_ric)
        hdr.addWidget(btn_reg)
        lay.addLayout(hdr)

        card = QFrame(self.pagePagamenti)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        c_lay.setSpacing(12)

        top = QHBoxLayout()
        self._cmb_pag_cliente = QComboBox(card)
        self._cmb_pag_cliente.currentIndexChanged.connect(self._aggiorna_pagamenti)
        top.addWidget(QLabel("Filtro Cliente:", card))
        top.addWidget(self._cmb_pag_cliente, 1)
        c_lay.addLayout(top)

        self._tab_pagamenti = QTableWidget(0, 7, card)
        self._tab_pagamenti.setHorizontalHeaderLabels(
            ["ID", "CLIENTE", "DATA", "IMPORTO (EUR)", "METODO", "CAUSALE", "ESITO"]
        )
        self._tab_pagamenti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_pagamenti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_pagamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_pagamenti)
        c_lay.addWidget(self._tab_pagamenti)
        lay.addWidget(card, 1)

    # Aggiorna il filtro clienti della sezione pagamenti e ricarica la tabella.
    def _aggiorna_pagamenti_filtro(self) -> None:
        self._cmb_pag_cliente.blockSignals(True)
        prev = self._cmb_pag_cliente.currentData()
        self._cmb_pag_cliente.clear()
        self._cmb_pag_cliente.addItem("Tutti i clienti", 0)
        for c in self._clienti:
            self._cmb_pag_cliente.addItem(f"{c.getNome()} {c.getCognome()}", c.getId())
        if prev is not None:
            i = self._cmb_pag_cliente.findData(prev)
            if i >= 0:
                self._cmb_pag_cliente.setCurrentIndex(i)
        self._cmb_pag_cliente.blockSignals(False)
        self._aggiorna_pagamenti()

    # Carica lo storico cronologico dei pagamenti filtrato o globale.
    def _aggiorna_pagamenti(self) -> None:
        id_cli = self._cmb_pag_cliente.currentData()
        id_val = int(id_cli) if id_cli is not None else 0
        self._pagamenti = self._servizi.pagamenti.storicoCronologico(id_val)
        self._tab_pagamenti.setRowCount(len(self._pagamenti))
        for idx, p in enumerate(self._pagamenti):
            cli = p.getCliente()
            es = p.getEsito()
            var = "green" if es == StatoPagamento.COMPLETATO else ("amber" if es == StatoPagamento.IN_ATTESA else "red")
            self._tab_pagamenti.setItem(idx, 0, QTableWidgetItem(f"#{p.getId()}"))
            self._tab_pagamenti.setItem(idx, 1, QTableWidgetItem(f"{cli.getNome()} {cli.getCognome()}"))
            self._tab_pagamenti.setItem(idx, 2, QTableWidgetItem(p.getDataPagamento().strftime("%d/%m/%Y")))
            self._tab_pagamenti.setItem(idx, 3, QTableWidgetItem(f"{p.getImporto():.2f}"))
            self._tab_pagamenti.setItem(idx, 4, QTableWidgetItem(p.getMetodoPagamento()))
            self._tab_pagamenti.setItem(idx, 5, QTableWidgetItem(p.getCausale()))
            self._tab_pagamenti.setCellWidget(idx, 6, crea_cella_badge(es.value.capitalize(), var))

    # Apre il modulo per registrare un nuovo pagamento comprensivo di esito (RF12).
    def _registra_pagamento(self) -> None:
        if not self._clienti:
            QMessageBox.information(self, "Dati mancanti", "Nessun cliente registrato.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Registra Pagamento")
        dlg.setMinimumWidth(400)
        form = QFormLayout(dlg)
        cmb_cli = QComboBox(dlg)
        for c in self._clienti:
            cmb_cli.addItem(f"{c.getNome()} {c.getCognome()}", c.getId())
        importo = QDoubleSpinBox(dlg)
        importo.setRange(0.01, 100000.0)
        importo.setDecimals(2)
        importo.setValue(50.0)
        metodo = QComboBox(dlg)
        metodo.addItems(["Contanti", "Carta", "Bonifico"])
        causale = QLineEdit("Quota abbonamento", dlg)
        data_p = QDateEdit(QDate.currentDate(), dlg)
        data_p.setCalendarPopup(True)
        esito = QComboBox(dlg)
        esito.addItem("Completato", StatoPagamento.COMPLETATO)
        esito.addItem("In attesa", StatoPagamento.IN_ATTESA)
        esito.addItem("Fallito", StatoPagamento.FALLITO)
        cmb_abb = QComboBox(dlg)
        abb_per_id: dict[int, Any] = {}

        # Ricarica gli abbonamenti del cliente selezionato disabilitando quelli gia' saldati.
        def _aggiorna_abbonamenti_cliente() -> None:
            id_cli = int(cmb_cli.currentData())
            cmb_abb.blockSignals(True)
            cmb_abb.clear()
            abb_per_id.clear()
            cmb_abb.addItem("Nessun abbonamento specifico / Altro servizio", None)
            for abb in self._servizi.abbonamenti.cercaAbbonamenti(id_cli):
                abb_per_id[abb.getId()] = abb
                nome = abb.getTipologia().getNomeTipologia()
                stato = abb.getStato().value
                if self._servizi.pagamenti.abbonamentoGiaSaldato(id_cli, abb.getId()):
                    cmb_abb.addItem(f"#{abb.getId()} - {nome} ({stato}) [Già saldato]", abb.getId())
                    item = cmb_abb.model().item(cmb_abb.count() - 1)  # type: ignore[attr-defined]
                    if item is not None:
                        item.setEnabled(False)
                else:
                    prezzo = abb.getTipologia().getPrezzo()
                    cmb_abb.addItem(f"#{abb.getId()} - {nome} ({stato} - {prezzo:.2f} EUR)", abb.getId())
            cmb_abb.setCurrentIndex(0)
            cmb_abb.blockSignals(False)

        # Precompila l'importo con il prezzo della tipologia dell'abbonamento scelto.
        def _aggiorna_importo_da_abbonamento() -> None:
            id_abb = cmb_abb.currentData()
            if id_abb is not None and int(id_abb) in abb_per_id:
                importo.setValue(float(abb_per_id[int(id_abb)].getTipologia().getPrezzo()))

        cmb_cli.currentIndexChanged.connect(lambda _i: _aggiorna_abbonamenti_cliente())
        cmb_abb.currentIndexChanged.connect(lambda _i: _aggiorna_importo_da_abbonamento())
        _aggiorna_abbonamenti_cliente()
        form.addRow("Cliente:", cmb_cli)
        form.addRow("Abbonamento:", cmb_abb)
        form.addRow("Importo (EUR):", importo)
        form.addRow("Metodo:", metodo)
        form.addRow("Causale:", causale)
        form.addRow("Data:", data_p)
        form.addRow("Esito:", esito)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel, dlg)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                dati_pag: dict[str, Any] = {
                    "idCliente": int(cmb_cli.currentData()),
                    "importo": importo.value(),
                    "metodoPagamento": metodo.currentText(),
                    "causale": causale.text(),
                    "dataPagamento": data_p.date().toPyDate(),
                    "esito": esito.currentData(),
                }
                if cmb_abb.currentData() is not None:
                    dati_pag["idAbbonamento"] = int(cmb_abb.currentData())
                self._servizi.pagamenti.registraPagamento(dati_pag)
                self._aggiorna_pagamenti()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Compone e apre la finestra di anteprima, stampa ed esportazione PDF della ricevuta (UC8).
    def _visualizza_ricevuta(self) -> None:
        row = self._tab_pagamenti.currentRow()
        if row < 0 or row >= len(self._pagamenti):
            QMessageBox.information(self, "Selezione", "Selezionare un pagamento dalla tabella.")
            return
        try:
            pdf = self._servizi.pagamenti.componiRicevuta(self._pagamenti[row].getId())
            RicevutaDialog(pdf, self).exec()
        except Exception as exc:
            QMessageBox.warning(self, "Ricevuta non disponibile", str(exc))

    # --- Sezione 7: Statistiche (RF20) ---

    # Costruisce la pagina dedicata ai report incassi mensili e all'occupazione corsi.
    def _popola_pagina_statistiche(self) -> None:
        lay = QVBoxLayout(self.pageStatistiche)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        tit = QLabel("Statistiche", self.pageStatistiche)
        tit.setObjectName("PageTitle")
        sub = QLabel("Analisi mensile degli incassi confermati e tasso di occupazione dei corsi.", self.pageStatistiche)
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        box_inc = QGroupBox("Report Mensile Incassi", self.pageStatistiche)
        i_lay = QVBoxLayout(box_inc)
        row_inc = QHBoxLayout()
        self._spin_anno = QSpinBox(box_inc)
        self._spin_anno.setRange(2000, 2100)
        self._spin_anno.setValue(date.today().year)
        self._spin_mese = QSpinBox(box_inc)
        self._spin_mese.setRange(1, 12)
        self._spin_mese.setValue(date.today().month)
        btn_inc = QPushButton("Calcola incassi mensili", box_inc)
        imposta_variante_pulsante(btn_inc, "primary")
        btn_inc.clicked.connect(self._calcola_incassi)
        self._lbl_incassi = QLabel("Totale incassi: -", box_inc)
        self._lbl_incassi.setStyleSheet("font-size: 16px; font-weight: 700; color: #176956;")
        row_inc.addWidget(QLabel("Anno:", box_inc))
        row_inc.addWidget(self._spin_anno)
        row_inc.addWidget(QLabel("Mese:", box_inc))
        row_inc.addWidget(self._spin_mese)
        row_inc.addWidget(btn_inc)
        row_inc.addSpacing(16)
        row_inc.addWidget(self._lbl_incassi)
        row_inc.addStretch()
        i_lay.addLayout(row_inc)
        lay.addWidget(box_inc)

        box_occ = QGroupBox("Occupazione Corsi nel Periodo", self.pageStatistiche)
        o_lay = QVBoxLayout(box_occ)
        row_occ = QHBoxLayout()
        self._stat_inizio = QDateEdit(QDate.currentDate().addDays(-30), box_occ)
        self._stat_inizio.setCalendarPopup(True)
        self._stat_fine = QDateEdit(QDate.currentDate().addDays(30), box_occ)
        self._stat_fine.setCalendarPopup(True)
        btn_occ = QPushButton("Calcola occupazione", box_occ)
        imposta_variante_pulsante(btn_occ, "primary")
        btn_occ.clicked.connect(self._calcola_occupazione)
        self._lbl_occupazione = QLabel("Occupazione: -", box_occ)
        self._lbl_occupazione.setStyleSheet("font-size: 15px; font-weight: 700; color: #182F2A;")
        row_occ.addWidget(QLabel("Dal:", box_occ))
        row_occ.addWidget(self._stat_inizio)
        row_occ.addWidget(QLabel("Al:", box_occ))
        row_occ.addWidget(self._stat_fine)
        row_occ.addWidget(btn_occ)
        row_occ.addSpacing(16)
        row_occ.addWidget(self._lbl_occupazione)
        row_occ.addStretch()
        o_lay.addLayout(row_occ)
        lay.addWidget(box_occ)
        lay.addStretch()

    # --- Sezione 8: Scadenze e avvisi (RF21, RF22) ---

    # Costruisce la pagina per l'esecuzione manuale e il monitoraggio delle scadenze.
    def _popola_pagina_scadenze(self) -> None:
        lay = QVBoxLayout(self.pageScadenze)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        tit = QLabel("Scadenze e avvisi", self.pageScadenze)
        tit.setObjectName("PageTitle")
        sub = QLabel(
            "Controllo automatico giornaliero di abbonamenti, certificati medici e generazione notifiche cliente.",
            self.pageScadenze,
        )
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        card = QFrame(self.pageScadenze)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(22, 20, 22, 20)
        c_lay.setSpacing(12)

        desc = QLabel(
            "Il sistema verifica automaticamente le scadenze all'avvio e al cambio di giornata.\n"
            "Puoi anche avviare manualmente una scansione immediata per aggiornare stati di sospensione "
            "medica (oltre 7 giorni dalla scadenza del certificato) ed emettere i promemoria dovuti.",
            card,
        )
        desc.setObjectName("MutedLabel")
        desc.setWordWrap(True)
        c_lay.addWidget(desc)

        row_b = QHBoxLayout()
        btn_scad = QPushButton("Esegui verifica scadenze adesso", card)
        imposta_variante_pulsante(btn_scad, "primary")
        btn_scad.clicked.connect(self._esegui_verifica_scadenze)
        row_b.addWidget(btn_scad)
        row_b.addStretch()
        c_lay.addLayout(row_b)
        lay.addWidget(card)
        lay.addStretch()

    # --- Sezione 9: Backup e ripristino (RF23) ---

    # Costruisce la pagina di configurazione orario automatico, backup immediato e ripristino copie.
    def _popola_pagina_backup(self) -> None:
        lay = QVBoxLayout(self.pageBackup)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        tit = QLabel("Backup e ripristino", self.pageBackup)
        tit.setObjectName("PageTitle")
        sub = QLabel(
            "Pianificazione giornaliera automatica del database SQLite comprensivo di documenti allegati.",
            self.pageBackup,
        )
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        card = QFrame(self.pageBackup)
        card.setObjectName("Card")
        b_layout = QVBoxLayout(card)
        b_layout.setContentsMargins(16, 16, 16, 16)
        b_layout.setSpacing(12)

        row_ora = QHBoxLayout()
        orario_corrente = self._servizi.backup.getOrarioPianificato()
        self._time_backup = QTimeEdit(QTime(orario_corrente.hour, orario_corrente.minute), card)
        btn_ora = QPushButton("Salva orario automatico", card)
        btn_ora.clicked.connect(self._salva_orario_backup)
        btn_bkp_now = QPushButton("+  Esegui backup ora", card)
        imposta_variante_pulsante(btn_bkp_now, "primary")
        btn_bkp_now.clicked.connect(self._esegui_backup_ora)
        btn_ripr = QPushButton("Ripristina copia selezionata", card)
        imposta_variante_pulsante(btn_ripr, "danger")
        btn_ripr.clicked.connect(self._ripristina_backup)

        row_ora.addWidget(QLabel("Orario giornaliero:", card))
        row_ora.addWidget(self._time_backup)
        row_ora.addWidget(btn_ora)
        row_ora.addStretch()
        row_ora.addWidget(btn_bkp_now)
        row_ora.addWidget(btn_ripr)
        b_layout.addLayout(row_ora)

        self._tab_backup = QTableWidget(0, 4, card)
        self._tab_backup.setHorizontalHeaderLabels(["ID", "DATA E ORA", "NOME FILE", "DIMENSIONE (BYTE)"])
        self._tab_backup.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_backup.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_backup.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_backup)
        b_layout.addWidget(self._tab_backup)
        lay.addWidget(card, 1)

    # Calcola e mostra il totale degli incassi mensili confermati (RF20).
    def _calcola_incassi(self) -> None:
        try:
            tot = self._servizi.statistiche.reportIncassiMensili(
                self._spin_anno.value(), self._spin_mese.value()
            )
            self._lbl_incassi.setText(f"Totale incassi: EUR {tot:.2f}")
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Calcola e mostra il tasso medio di occupazione dei corsi nell'intervallo scelto (RF20).
    def _calcola_occupazione(self) -> None:
        try:
            rep = self._servizi.statistiche.statisticheOccupazione(
                self._stat_inizio.date().toPyDate(),
                self._stat_fine.date().toPyDate(),
            )
            self._lbl_occupazione.setText(
                f"Lezioni: {rep['totaleLezioni']} | Posti: {rep['prenotazioniConfermate']}/{rep['postiTotali']} "
                f"({rep['percentualeOccupazioneMedia']}%)"
            )
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Avvia manualmente la scansione scadenze e la generazione degli avvisi (RF21, RF22).
    def _esegui_verifica_scadenze(self) -> None:
        try:
            self._servizi.scadenze.verificaScadenze(date.today())
            self.aggiorna_tutto()
            QMessageBox.information(
                self,
                "Verifica completata",
                "Controllo scadenze abbonamenti/certificati ed emissione avvisi completati.",
            )
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Aggiorna la tabella dello storico backup e riallinea l'orario mostrato nel selettore.
    def _aggiorna_backup(self) -> None:
        orario_cfg = self._servizi.backup.getOrarioPianificato()
        self._time_backup.setTime(QTime(orario_cfg.hour, orario_cfg.minute))
        self._copie_backup = self._servizi.backup.elencaCopie()
        self._tab_backup.setRowCount(len(self._copie_backup))
        for idx, b in enumerate(self._copie_backup):
            self._tab_backup.setItem(idx, 0, QTableWidgetItem(f"#{b.getId()}"))
            self._tab_backup.setItem(idx, 1, QTableWidgetItem(b.getDataOraEsecuzione().strftime("%d/%m/%Y %H:%M:%S")))
            self._tab_backup.setItem(idx, 2, QTableWidgetItem(b.getNomeFile()))
            self._tab_backup.setItem(idx, 3, QTableWidgetItem(str(b.getDimensione())))

    # Salva il nuovo orario giornaliero del backup automatico (RF23).
    def _salva_orario_backup(self) -> None:
        try:
            t = self._time_backup.time()
            self._servizi.backup.configuraOrario(time(t.hour(), t.minute()))
            QMessageBox.information(self, "Backup pianificato", "Orario di backup automatico aggiornato.")
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Avvia immediatamente un backup completo del database SQLite (RF23).
    def _esegui_backup_ora(self) -> None:
        try:
            self._servizi.backup.eseguiBackupPianificato(datetime.now())
            self._aggiorna_backup()
            QMessageBox.information(self, "Backup completato", "Copia di sicurezza salvata.")
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Ripristina il database dalla copia di backup selezionata previa conferma (RF23).
    def _ripristina_backup(self) -> None:
        row = self._tab_backup.currentRow()
        if row < 0 or row >= len(self._copie_backup):
            QMessageBox.information(self, "Selezione", "Selezionare una copia di backup dalla tabella.")
            return
        copia = self._copie_backup[row]
        risp = QMessageBox.question(
            self,
            "Conferma ripristino",
            f"Ripristinare il database dalla copia del {copia.getDataOraEsecuzione().strftime('%d/%m/%Y %H:%M:%S')}?",
        )
        if risp != QMessageBox.StandardButton.Yes:
            return
        try:
            self._servizi.backup.ripristinaCopia(copia)
            QMessageBox.information(self, "Ripristino completato", "Database ripristinato con successo.")
            self.aggiorna_tutto()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Aggiorna tutte le tabelle, i KPI, i selettori e i dati di sistema dell'area amministratore.
    def aggiorna_tutto(self) -> None:
        self._aggiorna_clienti()
        self._aggiorna_allenatori()
        self._aggiorna_tipologie()
        self._aggiorna_corsi_e_turni()
        self._aggiorna_pagamenti_filtro()
        self._aggiorna_backup()
        self._profilo_widget.aggiorna()
