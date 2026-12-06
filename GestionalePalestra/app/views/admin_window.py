# Finestra principale per il ruolo Amministratore (RF2-RF12, RF19-RF23, Figura 32).

from __future__ import annotations

from datetime import date, datetime, time
from typing import Callable, Optional

from PyQt6.QtCore import QDate, QDateTime, QTime
from PyQt6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDateTimeEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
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
    QTabWidget,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from app.amministrazione.models import Abbonamento, Pagamento, StatoPagamento, TipologiaAbbonamento
from app.attivita.models import Corso, GiornoSettimana, Lezione, Turno
from app.sistema.models import CopiaBackup
from app.utente.models import Allenatore, Amministratore, Cliente, DocumentoCliente
from app.views.profilo_widget import ProfiloWidget
from app.views.ricevuta_dialog import RicevutaDialog
from app.views.styles import (
    configura_tabella_moderna,
    crea_card_kpi,
    crea_header_dashboard,
    imposta_variante_pulsante,
)
from main import ContenitoreServizi


# Dashboard completa dell'Amministratore con tutte le schede gestionali e di sistema (Figura 32).
class AdminWindow(QMainWindow):
    # Inizializza la finestra dell'amministratore autenticato e monta le sei schede operative.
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

        self.setWindowTitle(
            f"Gestionale Palestra - Area Amministratore ({self._admin.getNome()} {self._admin.getCognome()})"
        )
        self.resize(1120, 740)

        central = QWidget(self)
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        nome_completo = f"{self._admin.getNome()} {self._admin.getCognome()}"
        root.addWidget(
            crea_header_dashboard(
                nome_utente=nome_completo,
                ruolo="AMMINISTRATORE",
                on_aggiorna=self.aggiorna_tutto,
                on_logout=self._esegui_logout,
                parent=self,
            )
        )

        # Striscia KPI riepilogativa aggiornata automaticamente in aggiorna_tutto().
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(12)
        card_cli, self._kpi_clienti = crea_card_kpi("Clienti Registrati", "0", self)
        card_all, self._kpi_allenatori = crea_card_kpi("Allenatori", "0", self)
        card_cor, self._kpi_corsi = crea_card_kpi("Corsi Attivi", "0", self)
        card_pag, self._kpi_pagamenti = crea_card_kpi("Pagamenti Registrati", "0", self)
        for card in (card_cli, card_all, card_cor, card_pag):
            kpi_row.addWidget(card)
        root.addLayout(kpi_row)

        tabs = QTabWidget(self)
        root.addWidget(tabs)

        tabs.addTab(self._build_tab_clienti(), "Clienti e Account")
        tabs.addTab(self._build_tab_allenatori(), "Allenatori")
        tabs.addTab(self._build_tab_abbonamenti(), "Abbonamenti e Tipologie")
        tabs.addTab(self._build_tab_corsi_turni(), "Corsi, Lezioni e Turni")
        tabs.addTab(self._build_tab_pagamenti(), "Pagamenti e Ricevute")
        tabs.addTab(self._build_tab_sistema(), "Statistiche, Scadenze e Backup")
        self._profilo_widget = ProfiloWidget(self._servizi, self)
        tabs.addTab(self._profilo_widget, "Profilo")

        self.aggiorna_tutto()

    # Termina la sessione corrente e ritorna alla schermata di login.
    def _esegui_logout(self) -> None:
        self._servizi.autenticazione.chiudiSessione()
        self._on_logout()

    # --- Tab 1: Clienti e Account (RF2, RF11, Figura 32) ---

    # Costruisce la scheda anagrafica clienti con ricerca, CRUD, account, certificati e documenti (RF2).
    def _build_tab_clienti(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)

        barra_ricerca = QHBoxLayout()
        self._txt_cerca_cliente = QLineEdit(w)
        self._txt_cerca_cliente.setPlaceholderText("Cerca cliente per nome, cognome o email...")
        self._txt_cerca_cliente.textChanged.connect(self._filtra_tabella_clienti)
        barra_ricerca.addWidget(QLabel("Ricerca:", w))
        barra_ricerca.addWidget(self._txt_cerca_cliente)
        layout.addLayout(barra_ricerca)

        self._tab_clienti = QTableWidget(0, 7, w)
        self._tab_clienti.setHorizontalHeaderLabels(
            ["ID", "Nome", "Cognome", "Email", "Telefono", "Abbonamento", "Certificato Medico"]
        )
        self._tab_clienti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_clienti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_clienti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_clienti)
        layout.addWidget(self._tab_clienti)

        azioni = QHBoxLayout()
        btn_nuovo = QPushButton("Nuovo Cliente", w)
        imposta_variante_pulsante(btn_nuovo, "primary")
        btn_nuovo.clicked.connect(self._nuovo_cliente)
        btn_mod = QPushButton("Modifica", w)
        btn_mod.clicked.connect(self._modifica_cliente)
        btn_elim = QPushButton("Elimina", w)
        imposta_variante_pulsante(btn_elim, "danger")
        btn_elim.clicked.connect(self._elimina_cliente)
        btn_acc = QPushButton("Crea/Aggiorna Account", w)
        btn_acc.clicked.connect(self._account_cliente)
        btn_cert = QPushButton("Registra Certificato Medico", w)
        btn_cert.clicked.connect(self._registra_certificato)
        btn_doc = QPushButton("Carica Documento", w)
        btn_doc.clicked.connect(self._carica_documento)

        for btn in (btn_nuovo, btn_mod, btn_elim, btn_acc, btn_cert, btn_doc):
            azioni.addWidget(btn)
        azioni.addStretch()
        layout.addLayout(azioni)
        return w

    # Restituisce il cliente correntemente selezionato nella tabella filtrata.
    def _cliente_selezionato(self) -> Optional[Cliente]:
        row = self._tab_clienti.currentRow()
        if row < 0 or row >= len(self._clienti_filtrati):
            return None
        return self._clienti_filtrati[row]

    # Ricarica dal servizio l'elenco clienti e riapplica il filtro testuale corrente.
    def _aggiorna_clienti(self) -> None:
        self._clienti = self._servizi.anagrafica.elencaClienti()
        self._filtra_tabella_clienti()

    # Filtra la tabella clienti per nome, cognome o email mostrando stato abbonamento e certificato.
    def _filtra_tabella_clienti(self) -> None:
        filtro = self._txt_cerca_cliente.text().strip().lower()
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

        oggi = date.today()
        self._tab_clienti.setRowCount(len(self._clienti_filtrati))
        for idx, c in enumerate(self._clienti_filtrati):
            abbs = self._servizi.abbonamenti.cercaAbbonamenti(c.getId())
            if abbs:
                ultimo = abbs[0]
                stato_abb = f"{ultimo.getStato().value} (scad. {ultimo.getDataScadenza().strftime('%d/%m/%Y')})"
            else:
                stato_abb = "Nessuno"

            scad_cert = self._servizi.anagrafica.leggiScadenzaCertificato(c.getId())
            if scad_cert is None:
                stato_cert = "Assente"
            elif scad_cert < oggi:
                stato_cert = f"Scaduto ({scad_cert.strftime('%d/%m/%Y')})"
            else:
                stato_cert = f"Valido ({scad_cert.strftime('%d/%m/%Y')})"

            self._tab_clienti.setItem(idx, 0, QTableWidgetItem(str(c.getId())))
            self._tab_clienti.setItem(idx, 1, QTableWidgetItem(c.getNome()))
            self._tab_clienti.setItem(idx, 2, QTableWidgetItem(c.getCognome()))
            self._tab_clienti.setItem(idx, 3, QTableWidgetItem(c.getEmail()))
            self._tab_clienti.setItem(idx, 4, QTableWidgetItem(c.getTelefono()))
            self._tab_clienti.setItem(idx, 5, QTableWidgetItem(stato_abb))
            self._tab_clienti.setItem(idx, 6, QTableWidgetItem(stato_cert))

    # Apre il modulo di creazione o modifica di un cliente mantenendo i dati su errore.
    def _dialog_cliente(self, cliente: Optional[Cliente] = None) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Nuovo Cliente" if cliente is None else "Modifica Cliente")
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

        # Valida e salva tramite un oggetto candidato per evitare mutazioni parziali in memoria se si annulla.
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
        form = QFormLayout(dlg)
        scadenza = QDateEdit(QDate.currentDate().addYears(1), dlg)
        scadenza.setCalendarPopup(True)
        percorso_lbl = QLabel("Nessun file selezionato", dlg)
        contenuto_holder: list[bytes] = []

        # Apre il file picker e legge i byte del certificato medico selezionato.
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
        dlg.setWindowTitle("Carica Documento Cliente")
        form = QFormLayout(dlg)
        tipo = QLineEdit("CONSENSO_PRIVACY", dlg)
        percorso_lbl = QLabel("Nessun file selezionato", dlg)
        contenuto_holder: list[bytes] = []

        # Apre il file picker e legge i byte del documento generico selezionato.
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

    # --- Tab 2: Allenatori (RF3) ---

    # Costruisce la scheda anagrafica allenatori con CRUD e gestione account (RF3).
    def _build_tab_allenatori(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        self._tab_allenatori = QTableWidget(0, 6, w)
        self._tab_allenatori.setHorizontalHeaderLabels(
            ["ID", "Nome", "Cognome", "Email", "Telefono", "Qualifica"]
        )
        self._tab_allenatori.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_allenatori.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_allenatori.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._tab_allenatori)

        azioni = QHBoxLayout()
        btn_nuovo = QPushButton("Nuovo Allenatore", w)
        btn_nuovo.clicked.connect(lambda: self._dialog_allenatore(None))
        btn_mod = QPushButton("Modifica", w)
        btn_mod.clicked.connect(self._modifica_allenatore)
        btn_elim = QPushButton("Elimina", w)
        btn_elim.clicked.connect(self._elimina_allenatore)
        btn_acc = QPushButton("Crea/Aggiorna Account", w)
        btn_acc.clicked.connect(self._account_allenatore)
        for btn in (btn_nuovo, btn_mod, btn_elim, btn_acc):
            azioni.addWidget(btn)
        azioni.addStretch()
        layout.addLayout(azioni)
        return w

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
            self._tab_allenatori.setItem(idx, 0, QTableWidgetItem(str(a.getId())))
            self._tab_allenatori.setItem(idx, 1, QTableWidgetItem(a.getNome()))
            self._tab_allenatori.setItem(idx, 2, QTableWidgetItem(a.getCognome()))
            self._tab_allenatori.setItem(idx, 3, QTableWidgetItem(a.getEmail()))
            self._tab_allenatori.setItem(idx, 4, QTableWidgetItem(a.getTelefono()))
            self._tab_allenatori.setItem(idx, 5, QTableWidgetItem(a.getQualifica()))

    # Apre il modulo di creazione o modifica di un allenatore senza mutare lo stato su annullamento.
    def _dialog_allenatore(self, allenatore: Optional[Allenatore]) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Nuovo Allenatore" if allenatore is None else "Modifica Allenatore")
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
        # Valida su un'istanza candidata per preservare lo stato in memoria in caso di errore o annullamento.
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

    # Chiede conferma ed elimina il profilo dell'allenatore selezionato se non ha corsi o schede.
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

    # --- Tab 3: Abbonamenti e Tipologie (RF5, RF9, RF10, RF11) ---

    # Costruisce la scheda del catalogo tipologie e degli abbonamenti per cliente (RF5, RF9, RF10).
    def _build_tab_abbonamenti(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)

        box_tip = QGroupBox("Catalogo Tipologie Abbonamento (RF5)", w)
        tip_layout = QVBoxLayout(box_tip)
        self._tab_tipologie = QTableWidget(0, 4, box_tip)
        self._tab_tipologie.setHorizontalHeaderLabels(["ID", "Nome Tipologia", "Durata (giorni)", "Prezzo (EUR)"])
        self._tab_tipologie.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_tipologie.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_tipologie.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        tip_layout.addWidget(self._tab_tipologie)

        row_tip = QHBoxLayout()
        btn_nt = QPushButton("Nuova Tipologia", box_tip)
        btn_nt.clicked.connect(lambda: self._dialog_tipologia(None))
        btn_mt = QPushButton("Modifica Tipologia", box_tip)
        btn_mt.clicked.connect(self._modifica_tipologia)
        btn_et = QPushButton("Elimina Tipologia", box_tip)
        btn_et.clicked.connect(self._elimina_tipologia)
        for b in (btn_nt, btn_mt, btn_et):
            row_tip.addWidget(b)
        row_tip.addStretch()
        tip_layout.addLayout(row_tip)
        layout.addWidget(box_tip)

        box_abb = QGroupBox("Abbonamenti Cliente (RF9, RF10, RF11)", w)
        abb_layout = QVBoxLayout(box_abb)
        top_abb = QHBoxLayout()
        self._cmb_abb_cliente = QComboBox(box_abb)
        self._cmb_abb_cliente.currentIndexChanged.connect(self._aggiorna_abbonamenti_cliente)
        btn_attiva = QPushButton("Attiva Nuovo Abbonamento", box_abb)
        btn_attiva.clicked.connect(self._attiva_abbonamento)
        top_abb.addWidget(QLabel("Cliente:", box_abb))
        top_abb.addWidget(self._cmb_abb_cliente, 1)
        top_abb.addWidget(btn_attiva)
        abb_layout.addLayout(top_abb)

        self._tab_abbonamenti = QTableWidget(0, 5, box_abb)
        self._tab_abbonamenti.setHorizontalHeaderLabels(["ID", "Tipologia", "Data Inizio", "Data Scadenza", "Stato"])
        self._tab_abbonamenti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_abbonamenti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_abbonamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        abb_layout.addWidget(self._tab_abbonamenti)

        row_abb = QHBoxLayout()
        btn_rinn = QPushButton("Rinnova", box_abb)
        btn_rinn.clicked.connect(self._rinnova_abbonamento)
        btn_pror = QPushButton("Proroga (+ mesi)", box_abb)
        btn_pror.clicked.connect(self._proroga_abbonamento)
        btn_camb = QPushButton("Cambia Tipologia", box_abb)
        btn_camb.clicked.connect(self._cambia_tipologia_abbonamento)
        btn_sosp = QPushButton("Sospendi", box_abb)
        btn_sosp.clicked.connect(self._sospendi_abbonamento)
        btn_ann = QPushButton("Annulla", box_abb)
        btn_ann.clicked.connect(self._annulla_abbonamento)
        for b in (btn_rinn, btn_pror, btn_camb, btn_sosp, btn_ann):
            row_abb.addWidget(b)
        row_abb.addStretch()
        abb_layout.addLayout(row_abb)
        layout.addWidget(box_abb)
        return w

    # Ricarica il catalogo tipologie e aggiorna il selettore clienti nella scheda abbonamenti.
    def _aggiorna_tipologie(self) -> None:
        self._tipologie = self._servizi.abbonamenti.elencaTipologieAbbonamento()
        self._tab_tipologie.setRowCount(len(self._tipologie))
        for idx, t in enumerate(self._tipologie):
            self._tab_tipologie.setItem(idx, 0, QTableWidgetItem(str(t.getId())))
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

    # Mostra nella tabella inferiore tutti gli abbonamenti del cliente scelto dal selettore.
    def _aggiorna_abbonamenti_cliente(self) -> None:
        id_cliente = self._cmb_abb_cliente.currentData()
        if id_cliente is None:
            self._abbonamenti_cliente = []
            self._tab_abbonamenti.setRowCount(0)
            return
        self._abbonamenti_cliente = self._servizi.abbonamenti.cercaAbbonamenti(int(id_cliente))
        self._tab_abbonamenti.setRowCount(len(self._abbonamenti_cliente))
        for idx, abb in enumerate(self._abbonamenti_cliente):
            self._tab_abbonamenti.setItem(idx, 0, QTableWidgetItem(str(abb.getId())))
            self._tab_abbonamenti.setItem(idx, 1, QTableWidgetItem(abb.getTipologia().getNomeTipologia()))
            self._tab_abbonamenti.setItem(idx, 2, QTableWidgetItem(abb.getDataInizio().strftime("%d/%m/%Y")))
            self._tab_abbonamenti.setItem(idx, 3, QTableWidgetItem(abb.getDataScadenza().strftime("%d/%m/%Y")))
            self._tab_abbonamenti.setItem(idx, 4, QTableWidgetItem(abb.getStato().value))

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
        # Mantiene aperto il dialogo in caso di errore di validazione per non perdere i dati inseriti.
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

    # Apre il dialogo per registrare una sospensione temporanea di un abbonamento attivo (RF9).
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
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)
        form.addRow(buttons)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            try:
                self._servizi.abbonamenti.sospendi(
                    abb.getId(),
                    inizio.date().toPyDate(),
                    fine.date().toPyDate(),
                    causale.text(),
                )
                self.aggiorna_tutto()
                return
            except Exception as exc:
                QMessageBox.warning(dlg, "Errore", str(exc))

    # Chiede conferma e imposta lo stato ANNULLATO sull'abbonamento selezionato (RF10).
    def _annulla_abbonamento(self) -> None:
        abb = self._abbonamento_selezionato()
        if abb is None:
            QMessageBox.information(self, "Selezione", "Selezionare un abbonamento dalla tabella.")
            return
        try:
            self._servizi.abbonamenti.annullaAbbonamento(abb.getId())
            self.aggiorna_tutto()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # --- Tab 4: Corsi, Lezioni e Turni (RF6, RF7) ---

    # Costruisce la scheda per corsi, calendario lezioni e turni settimanali allenatori (RF6, RF7).
    def _build_tab_corsi_turni(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)

        box_corsi = QGroupBox("Corsi (RF6)", w)
        c_layout = QVBoxLayout(box_corsi)
        self._tab_corsi = QTableWidget(0, 5, box_corsi)
        self._tab_corsi.setHorizontalHeaderLabels(["ID", "Nome Corso", "Allenatore", "Capienza", "Descrizione"])
        self._tab_corsi.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_corsi.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_corsi.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        c_layout.addWidget(self._tab_corsi)

        row_c = QHBoxLayout()
        btn_nc = QPushButton("Nuovo Corso", box_corsi)
        btn_nc.clicked.connect(lambda: self._dialog_corso(None))
        btn_mc = QPushButton("Modifica Corso", box_corsi)
        btn_mc.clicked.connect(self._modifica_corso)
        btn_ec = QPushButton("Elimina Corso", box_corsi)
        btn_ec.clicked.connect(self._elimina_corso)
        btn_nl = QPushButton("Aggiungi Lezione a Calendario", box_corsi)
        btn_nl.clicked.connect(self._nuova_lezione)
        for b in (btn_nc, btn_mc, btn_ec, btn_nl):
            row_c.addWidget(b)
        row_c.addStretch()
        c_layout.addLayout(row_c)
        layout.addWidget(box_corsi)

        box_lez = QGroupBox("Lezioni a Calendario (prossimi 30 giorni)", w)
        l_layout = QVBoxLayout(box_lez)
        self._tab_lezioni = QTableWidget(0, 4, box_lez)
        self._tab_lezioni.setHorizontalHeaderLabels(["ID", "Corso", "Data e Ora", "Posti Disponibili"])
        self._tab_lezioni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_lezioni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        l_layout.addWidget(self._tab_lezioni)
        layout.addWidget(box_lez)

        box_turni = QGroupBox("Turni Settimanali Allenatori (RF7)", w)
        t_layout = QVBoxLayout(box_turni)
        top_t = QHBoxLayout()
        self._cmb_turno_allenatore = QComboBox(box_turni)
        self._cmb_turno_allenatore.currentIndexChanged.connect(self._aggiorna_turni_allenatore)
        btn_nt = QPushButton("Nuovo Turno", box_turni)
        btn_nt.clicked.connect(lambda: self._dialog_turno(None))
        btn_mt = QPushButton("Modifica Turno", box_turni)
        btn_mt.clicked.connect(self._modifica_turno)
        btn_et = QPushButton("Elimina Turno", box_turni)
        btn_et.clicked.connect(self._elimina_turno)
        top_t.addWidget(QLabel("Allenatore:", box_turni))
        top_t.addWidget(self._cmb_turno_allenatore, 1)
        top_t.addWidget(btn_nt)
        top_t.addWidget(btn_mt)
        top_t.addWidget(btn_et)
        t_layout.addLayout(top_t)

        self._tab_turni = QTableWidget(0, 5, box_turni)
        self._tab_turni.setHorizontalHeaderLabels(["ID", "Giorno", "Ora Inizio", "Ora Fine", "Mansione"])
        self._tab_turni.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_turni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_turni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        t_layout.addWidget(self._tab_turni)
        layout.addWidget(box_turni)
        return w

    # Ricarica tabelle corsi, lezioni in calendario e selettore allenatori per i turni.
    def _aggiorna_corsi_e_turni(self) -> None:
        self._corsi = self._servizi.corsiTurni.elencaCorsi()
        self._tab_corsi.setRowCount(len(self._corsi))
        for idx, c in enumerate(self._corsi):
            all_c = c.getAllenatore()
            self._tab_corsi.setItem(idx, 0, QTableWidgetItem(str(c.getId())))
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
            self._tab_lezioni.setItem(idx, 0, QTableWidgetItem(str(lez.getId())))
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

    # Apre il modulo di creazione o modifica di un corso verificando allenatore e capienza (RF6).
    def _dialog_corso(self, corso: Optional[Corso]) -> None:
        if not self._allenatori:
            QMessageBox.information(self, "Dati mancanti", "Registrare almeno un allenatore prima di creare un corso.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Nuovo Corso" if corso is None else "Modifica Corso")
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
        # Crea un oggetto Corso candidato per evitare mutazioni parziali se la validazione fallisce.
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

    # Chiede conferma ed elimina il corso selezionato con le relative lezioni.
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

    # Apre il dialogo per pianificare una nuova lezione per il corso selezionato (RF6).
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
            self._tab_turni.setItem(idx, 0, QTableWidgetItem(str(t.getId())))
            self._tab_turni.setItem(idx, 1, QTableWidgetItem(t.getGiorno().value))
            self._tab_turni.setItem(idx, 2, QTableWidgetItem(t.getOraInizio().strftime("%H:%M")))
            self._tab_turni.setItem(idx, 3, QTableWidgetItem(t.getOraFine().strftime("%H:%M")))
            self._tab_turni.setItem(idx, 4, QTableWidgetItem(t.getMansione()))

    # Apre il modulo per aggiungere o modificare un turno verificando assenza di sovrapposizioni (RF7).
    def _dialog_turno(self, turno: Optional[Turno]) -> None:
        id_all = self._cmb_turno_allenatore.currentData()
        if id_all is None:
            QMessageBox.information(self, "Dati mancanti", "Selezionare un allenatore.")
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
        # Crea un oggetto Turno candidato per non alterare il turno in memoria se la validazione fallisce.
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

    # --- Tab 5: Pagamenti e Ricevute (RF8, RF12, RF19) ---

    # Costruisce la scheda per consultare, registrare pagamenti e aprire le ricevute PDF (RF8, RF12, RF19).
    def _build_tab_pagamenti(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)
        top = QHBoxLayout()
        self._cmb_pag_cliente = QComboBox(w)
        self._cmb_pag_cliente.currentIndexChanged.connect(self._aggiorna_pagamenti)
        btn_reg = QPushButton("Registra Pagamento", w)
        btn_reg.clicked.connect(self._registra_pagamento)
        btn_ric = QPushButton("Genera / Visualizza Ricevuta", w)
        btn_ric.clicked.connect(self._visualizza_ricevuta)
        top.addWidget(QLabel("Filtro Cliente:", w))
        top.addWidget(self._cmb_pag_cliente, 1)
        top.addWidget(btn_reg)
        top.addWidget(btn_ric)
        layout.addLayout(top)

        self._tab_pagamenti = QTableWidget(0, 7, w)
        self._tab_pagamenti.setHorizontalHeaderLabels(
            ["ID", "Cliente", "Data", "Importo (EUR)", "Metodo", "Causale", "Esito"]
        )
        self._tab_pagamenti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_pagamenti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_pagamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self._tab_pagamenti)
        return w

    # Aggiorna il filtro clienti della scheda pagamenti e ricarica la tabella.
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
            self._tab_pagamenti.setItem(idx, 0, QTableWidgetItem(str(p.getId())))
            self._tab_pagamenti.setItem(idx, 1, QTableWidgetItem(f"{cli.getNome()} {cli.getCognome()}"))
            self._tab_pagamenti.setItem(idx, 2, QTableWidgetItem(p.getDataPagamento().strftime("%d/%m/%Y")))
            self._tab_pagamenti.setItem(idx, 3, QTableWidgetItem(f"{p.getImporto():.2f}"))
            self._tab_pagamenti.setItem(idx, 4, QTableWidgetItem(p.getMetodoPagamento()))
            self._tab_pagamenti.setItem(idx, 5, QTableWidgetItem(p.getCausale()))
            self._tab_pagamenti.setItem(idx, 6, QTableWidgetItem(p.getEsito().value))

    # Apre il modulo per registrare un nuovo pagamento intestato a un cliente (RF12).
    def _registra_pagamento(self) -> None:
        if not self._clienti:
            QMessageBox.information(self, "Dati mancanti", "Nessun cliente registrato.")
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("Registra Pagamento")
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
        form.addRow("Cliente:", cmb_cli)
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
                self._servizi.pagamenti.registraPagamento(
                    {
                        "idCliente": int(cmb_cli.currentData()),
                        "importo": importo.value(),
                        "metodoPagamento": metodo.currentText(),
                        "causale": causale.text(),
                        "dataPagamento": data_p.date().toPyDate(),
                        "esito": esito.currentData(),
                    }
                )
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

    # --- Tab 6: Statistiche, Scadenze e Backup (RF20, RF21, RF22, RF23) ---

    # Costruisce la scheda con statistiche incassi/occupazione, scadenze e backup/ripristino (RF20-RF23).
    def _build_tab_sistema(self) -> QWidget:
        w = QWidget(self)
        layout = QVBoxLayout(w)

        box_stat = QGroupBox("Statistiche e Report (RF20)", w)
        s_layout = QVBoxLayout(box_stat)
        row_inc = QHBoxLayout()
        self._spin_anno = QSpinBox(box_stat)
        self._spin_anno.setRange(2000, 2100)
        self._spin_anno.setValue(date.today().year)
        self._spin_mese = QSpinBox(box_stat)
        self._spin_mese.setRange(1, 12)
        self._spin_mese.setValue(date.today().month)
        btn_inc = QPushButton("Calcola Incassi Mensili", box_stat)
        btn_inc.clicked.connect(self._calcola_incassi)
        self._lbl_incassi = QLabel("Totale incassi: -", box_stat)
        row_inc.addWidget(QLabel("Anno:", box_stat))
        row_inc.addWidget(self._spin_anno)
        row_inc.addWidget(QLabel("Mese:", box_stat))
        row_inc.addWidget(self._spin_mese)
        row_inc.addWidget(btn_inc)
        row_inc.addWidget(self._lbl_incassi)
        row_inc.addStretch()
        s_layout.addLayout(row_inc)

        row_occ = QHBoxLayout()
        self._stat_inizio = QDateEdit(QDate.currentDate().addDays(-30), box_stat)
        self._stat_inizio.setCalendarPopup(True)
        self._stat_fine = QDateEdit(QDate.currentDate().addDays(30), box_stat)
        self._stat_fine.setCalendarPopup(True)
        btn_occ = QPushButton("Calcola Occupazione Corsi", box_stat)
        btn_occ.clicked.connect(self._calcola_occupazione)
        self._lbl_occupazione = QLabel("Occupazione: -", box_stat)
        row_occ.addWidget(QLabel("Dal:", box_stat))
        row_occ.addWidget(self._stat_inizio)
        row_occ.addWidget(QLabel("Al:", box_stat))
        row_occ.addWidget(self._stat_fine)
        row_occ.addWidget(btn_occ)
        row_occ.addWidget(self._lbl_occupazione)
        row_occ.addStretch()
        s_layout.addLayout(row_occ)
        layout.addWidget(box_stat)

        box_scad = QGroupBox("Verifica Scadenze e Avvisi (RF21, RF22)", w)
        sc_layout = QHBoxLayout(box_scad)
        btn_scad = QPushButton("Esegui Verifica Scadenze Oggi", box_scad)
        btn_scad.clicked.connect(self._esegui_verifica_scadenze)
        sc_layout.addWidget(btn_scad)
        sc_layout.addStretch()
        layout.addWidget(box_scad)

        box_bkp = QGroupBox("Backup e Ripristino Dati (RF23)", w)
        b_layout = QVBoxLayout(box_bkp)
        row_ora = QHBoxLayout()
        orario_corrente = self._servizi.backup.getOrarioPianificato()
        self._time_backup = QTimeEdit(QTime(orario_corrente.hour, orario_corrente.minute), box_bkp)
        btn_ora = QPushButton("Salva Orario Automatico", box_bkp)
        btn_ora.clicked.connect(self._salva_orario_backup)
        btn_bkp_now = QPushButton("Esegui Backup Ora", box_bkp)
        btn_bkp_now.clicked.connect(self._esegui_backup_ora)
        btn_ripr = QPushButton("Ripristina Copia Selezionata", box_bkp)
        btn_ripr.clicked.connect(self._ripristina_backup)
        row_ora.addWidget(QLabel("Orario giornaliero:", box_bkp))
        row_ora.addWidget(self._time_backup)
        row_ora.addWidget(btn_ora)
        row_ora.addStretch()
        row_ora.addWidget(btn_bkp_now)
        row_ora.addWidget(btn_ripr)
        b_layout.addLayout(row_ora)

        self._tab_backup = QTableWidget(0, 4, box_bkp)
        self._tab_backup.setHorizontalHeaderLabels(["ID", "Data e Ora", "Percorso File", "Dimensione (byte)"])
        self._tab_backup.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_backup.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_backup.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        b_layout.addWidget(self._tab_backup)
        layout.addWidget(box_bkp)
        return w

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
                f"Lezioni: {rep['totaleLezioni']} | Posti: {rep['prenotazioniConfermate']}/{rep['postiTotali']} ({rep['percentualeOccupazioneMedia']}%)"
            )
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Avvia manualmente la scansione scadenze e la generazione degli avvisi (RF21, RF22).
    def _esegui_verifica_scadenze(self) -> None:
        try:
            self._servizi.scadenze.verificaScadenze(date.today())
            QMessageBox.information(self, "Verifica completata", "Controllo scadenze e avvisi eseguito.")
            self.aggiorna_tutto()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # Ricarica l'elenco delle copie di sicurezza e riallinea l'orario pianificato nella UI (RF23).
    def _aggiorna_backup(self) -> None:
        orario = self._servizi.backup.getOrarioPianificato()
        self._time_backup.setTime(QTime(orario.hour, orario.minute))
        self._copie_backup = self._servizi.backup.elencaCopie()
        self._tab_backup.setRowCount(len(self._copie_backup))
        for idx, b in enumerate(self._copie_backup):
            self._tab_backup.setItem(idx, 0, QTableWidgetItem(str(b.getId())))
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

    # Aggiorna tutte le tabelle, i selettori e i dati di sistema dell'area amministratore.
    def aggiorna_tutto(self) -> None:
        self._aggiorna_clienti()
        self._aggiorna_allenatori()
        self._aggiorna_tipologie()
        self._aggiorna_corsi_e_turni()
        self._aggiorna_pagamenti_filtro()
        self._aggiorna_backup()
        self._profilo_widget.aggiorna()
        self._kpi_clienti.setText(str(len(self._clienti)))
        self._kpi_allenatori.setText(str(len(self._allenatori)))
        self._kpi_corsi.setText(str(len(self._corsi)))
        self._kpi_pagamenti.setText(str(len(self._pagamenti)))
        for tab in (
            self._tab_allenatori,
            self._tab_tipologie,
            self._tab_abbonamenti,
            self._tab_corsi,
            self._tab_lezioni,
            self._tab_turni,
            self._tab_pagamenti,
            self._tab_backup,
        ):
            configura_tabella_moderna(tab)