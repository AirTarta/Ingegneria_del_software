# Finestra principale per il ruolo Cliente caricata da cliente_window.ui (RF4, RF8, RF11-RF15, RF17, RF19, RF22).

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Callable, Optional

from PyQt6 import uic
from PyQt6.QtWidgets import (
    QButtonGroup,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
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
    QVBoxLayout,
    QWidget,
)

from app.amministrazione.models import Pagamento, StatoAbbonamento, StatoPagamento
from app.attivita.models import Lezione, Prenotazione, StatoPrenotazione
from app.sistema.models import Avviso
from app.utente.models import Cliente
from app.views.profilo_widget import ProfiloWidget
from app.views.ricevuta_dialog import RicevutaDialog
from app.views.styles import (
    aggiorna_badge,
    configura_tabella_moderna,
    crea_cella_badge,
    crea_separatore,
    imposta_icona_pulsante,
    imposta_variante_pulsante,
    percorso_ui,
)
from main import ContenitoreServizi

_SIGLE_GIORNI = ["LUN", "MAR", "MER", "GIO", "VEN", "SAB", "DOM"]
_NOMI_GIORNI = ["Lunedì", "Martedì", "Mercoledì", "Giovedì", "Venerdì", "Sabato", "Domenica"]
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


# Dashboard del Cliente fedele al mockup Figma (caricata da app/views/ui/cliente_window.ui).
class ClienteWindow(QMainWindow):
    # Carica il layout .ui e collega calendario settimanale, prenotazioni, scheda, abbonamento, pagamenti e avvisi.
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

        self._lezioni_settimana: list[Lezione] = []
        self._prenotazioni: list[Prenotazione] = []
        self._pagamenti: list[Pagamento] = []
        self._avvisi: list[Avviso] = []

        oggi = date.today()
        self._lunedi_settimana: date = oggi - timedelta(days=oggi.weekday())
        self._giorno_selezionato: date = oggi

        uic.loadUi(percorso_ui("cliente_window.ui"), self)

        nome_completo = f"{self._cliente.getNome()} {self._cliente.getCognome()}"
        self.setWindowTitle(f"Gestionale Palestra - Area Cliente ({nome_completo})")
        self.lblTopUserName.setText(nome_completo)
        self.lblSalutoCliente.setText(f"Ciao {self._cliente.getNome()}, trova il tuo prossimo allenamento.")

        # Icone SVG locali da Figma
        imposta_icona_pulsante(self.btnNavCalendario, "calendar_active.svg", 16)
        imposta_icona_pulsante(self.btnNavPrenotazioni, "check.svg", 16)
        imposta_icona_pulsante(self.btnNavScheda, "doc.svg", 16)
        imposta_icona_pulsante(self.btnNavAbbonamento, "card.svg", 16)
        imposta_icona_pulsante(self.btnNavPagamenti, "card.svg", 16)
        imposta_icona_pulsante(self.btnNavAvvisi, "bell.svg", 16)
        imposta_icona_pulsante(self.btnNavProfilo, "user.svg", 16)
        imposta_icona_pulsante(self.btnEsci, "logout.svg", 16)
        imposta_icona_pulsante(self.btnAggiorna, "refresh.svg", 15)
        imposta_variante_pulsante(self.btnAggiorna, "ghost")

        # Configurazione dei 7 pulsanti giorno nel selettore settimana del .ui
        self._pulsanti_giorno: list[QPushButton] = [
            self.btnGiorno0,
            self.btnGiorno1,
            self.btnGiorno2,
            self.btnGiorno3,
            self.btnGiorno4,
            self.btnGiorno5,
            self.btnGiorno6,
        ]
        self._gruppo_giorni = QButtonGroup(self)
        self._gruppo_giorni.setExclusive(True)
        for idx, btn_g in enumerate(self._pulsanti_giorno):
            imposta_variante_pulsante(btn_g, "dayPill")
            self._gruppo_giorni.addButton(btn_g, idx)
            btn_g.clicked.connect(lambda _=False, offset=idx: self._seleziona_giorno_settimana(offset))

        self.btnSettPrec.clicked.connect(lambda: self._sposta_settimana(-7))
        self.btnSettSucc.clicked.connect(lambda: self._sposta_settimana(7))
        self.btnSettOggi.clicked.connect(self._vai_a_oggi)
        self.btnRiepilogoPrenotazioni.clicked.connect(self._apri_sezione_prenotazioni)

        # Layout interni per le due aree scrollabili della pagina Calendario
        self._lay_cards_lezioni = QVBoxLayout(self.contenutoLezioniGiorno)
        self._lay_cards_lezioni.setContentsMargins(0, 0, 4, 0)
        self._lay_cards_lezioni.setSpacing(10)

        self._lay_cards_pren = QVBoxLayout(self.contenutoTuePrenotazioni)
        self._lay_cards_pren.setContentsMargins(0, 0, 4, 0)
        self._lay_cards_pren.setSpacing(10)

        # Costruzione pagine secondarie del QStackedWidget definito in cliente_window.ui
        self._popola_pagina_prenotazioni()
        self._popola_pagina_scheda()
        self._popola_pagina_abbonamento()
        self._popola_pagina_pagamenti()
        self._popola_pagina_avvisi()
        self._profilo_widget = ProfiloWidget(self._servizi, self.pageProfilo)
        lay_prof = QVBoxLayout(self.pageProfilo)
        lay_prof.setContentsMargins(28, 22, 28, 20)
        lay_prof.addWidget(self._profilo_widget)

        # Navigazione esclusiva della sidebar
        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        voci_nav = [
            (self.btnNavCalendario, self.pageCalendario, "Calendario corsi"),
            (self.btnNavPrenotazioni, self.pagePrenotazioni, "Le mie prenotazioni"),
            (self.btnNavScheda, self.pageScheda, "Scheda di allenamento"),
            (self.btnNavAbbonamento, self.pageAbbonamento, "Abbonamento e certificato"),
            (self.btnNavPagamenti, self.pagePagamenti, "Pagamenti e ricevute"),
            (self.btnNavAvvisi, self.pageAvvisi, "Avvisi"),
            (self.btnNavProfilo, self.pageProfilo, "Il mio profilo"),
        ]
        for btn, page, titolo in voci_nav:
            self._nav_group.addButton(btn)
            btn.clicked.connect(lambda _=False, p=page, t=titolo: self._cambia_pagina(p, t))

        self.btnAggiorna.clicked.connect(self.aggiorna_tutto)
        self.btnEsci.clicked.connect(self._esegui_logout)

        self.aggiorna_tutto()

    # Cambia la pagina attiva del QStackedWidget e aggiorna il breadcrumb in alto.
    def _cambia_pagina(self, pagina: QWidget, titolo: str) -> None:
        self.stackedPagine.setCurrentWidget(pagina)
        self.lblBreadcrumbSezione.setText(titolo)

    # Passa direttamente alla scheda completa delle prenotazioni.
    def _apri_sezione_prenotazioni(self) -> None:
        self.btnNavPrenotazioni.setChecked(True)
        self._cambia_pagina(self.pagePrenotazioni, "Le mie prenotazioni")

    # Chiude la sessione corrente e ritorna alla schermata di login.
    def _esegui_logout(self) -> None:
        self._servizi.autenticazione.chiudiSessione()
        self._on_logout()

    # Svuota ricorsivamente i widget figli di un layout dinamico prima del ripopolamento.
    def _svuota_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    # --- Pagina 1: Calendario corsi settimanale a card (RF13, RF14, RF15) ---

    # Sposta la settimana visualizzata avanti o indietro di N giorni.
    def _sposta_settimana(self, delta_giorni: int) -> None:
        self._lunedi_settimana = self._lunedi_settimana + timedelta(days=delta_giorni)
        self._giorno_selezionato = self._lunedi_settimana
        self._aggiorna_calendario()

    # Riporta il selettore settimanale alla settimana e al giorno odierni.
    def _vai_a_oggi(self) -> None:
        oggi = date.today()
        self._lunedi_settimana = oggi - timedelta(days=oggi.weekday())
        self._giorno_selezionato = oggi
        self._aggiorna_calendario()

    # Seleziona uno dei 7 giorni della barra settimanale e filtra le card lezioni.
    def _seleziona_giorno_settimana(self, offset: int) -> None:
        self._giorno_selezionato = self._lunedi_settimana + timedelta(days=offset)
        self._renderizza_lezioni_giorno()

    # Aggiorna intestazioni settimana, pulsanti giorno, lezioni e prenotazioni attive.
    def _aggiorna_calendario(self) -> None:
        domenica = self._lunedi_settimana + timedelta(days=6)
        mese_tit = f"{_MESI_IT[self._lunedi_settimana.month].capitalize()} {self._lunedi_settimana.year}"
        self.lblMeseSettimana.setText(mese_tit)
        self.lblRangeSettimana.setText(
            f"{self._lunedi_settimana.day} {_MESI_IT[self._lunedi_settimana.month]} – "
            f"{domenica.day} {_MESI_IT[domenica.month]}"
        )

        for idx, btn_g in enumerate(self._pulsanti_giorno):
            g_data = self._lunedi_settimana + timedelta(days=idx)
            btn_g.setText(f"{_SIGLE_GIORNI[idx]}  {g_data.day}")
            if g_data == self._giorno_selezionato:
                btn_g.setChecked(True)

        self._lezioni_settimana = self._servizi.corsiTurni.consultaCalendario(self._lunedi_settimana, domenica)
        self._prenotazioni = self._servizi.prenotazioni.elencaPrenotazioniCliente(self._cliente.getId())

        confermate = [p for p in self._prenotazioni if p.getStato() == StatoPrenotazione.CONFERMATA]
        self.btnRiepilogoPrenotazioni.setText(f"Le mie prenotazioni  ·  {len(confermate)}")
        aggiorna_badge(self.lblBadgeNumPren, str(len(confermate)), "green")

        self._renderizza_lezioni_giorno()
        self._renderizza_prenotazioni_laterali(confermate)
        self._popola_tabella_prenotazioni()

    # Costruisce le card orarie delle lezioni per il giorno selezionato (fedele a Figma 3:15).
    def _renderizza_lezioni_giorno(self) -> None:
        self._svuota_layout(self._lay_cards_lezioni)
        g = self._giorno_selezionato
        self.lblTitoloGiornoSelezionato.setText(f"{_NOMI_GIORNI[g.weekday()]} {g.day} {_MESI_IT[g.month]}")

        lezioni_giorno = [l for l in self._lezioni_settimana if l.getDataOra().date() == g]
        n = len(lezioni_giorno)
        self.lblConteggioLezioniGiorno.setText("1 lezione in programma" if n == 1 else f"{n} lezioni in programma")

        ids_prenotate = {
            p.getLezione().getId()
            for p in self._prenotazioni
            if p.getStato() == StatoPrenotazione.CONFERMATA
        }

        if not lezioni_giorno:
            vuoto = QFrame(self.contenutoLezioniGiorno)
            vuoto.setObjectName("Card")
            v_lay = QVBoxLayout(vuoto)
            v_lay.setContentsMargins(20, 24, 20, 24)
            lbl = QLabel("Nessuna lezione in programma per questa giornata.", vuoto)
            lbl.setObjectName("MutedLabel")
            v_lay.addWidget(lbl)
            self._lay_cards_lezioni.addWidget(vuoto)
            self._lay_cards_lezioni.addStretch()
            return

        for lez in lezioni_giorno:
            corso = lez.getCorso()
            coach = corso.getAllenatore()
            card = QFrame(self.contenutoLezioniGiorno)
            card.setObjectName("Card")
            row = QHBoxLayout(card)
            row.setContentsMargins(18, 16, 18, 16)
            row.setSpacing(18)

            # Colonna orario
            col_ora = QVBoxLayout()
            col_ora.setSpacing(2)
            lbl_ora = QLabel(lez.getDataOra().strftime("%H:%M"), card)
            lbl_ora.setStyleSheet("color: #182F2A; font-size: 20px; font-weight: 700;")
            lbl_ini = QLabel("INIZIO", card)
            lbl_ini.setObjectName("MicroLabel")
            col_ora.addWidget(lbl_ora)
            col_ora.addWidget(lbl_ini)
            row.addLayout(col_ora)

            # Colonna dettagli corso
            col_info = QVBoxLayout()
            col_info.setSpacing(3)
            lbl_nome = QLabel(corso.getNomeCorso(), card)
            lbl_nome.setStyleSheet("color: #182F2A; font-size: 16px; font-weight: 700;")
            lbl_coach = QLabel(f"{coach.getNome()} {coach.getCognome()}", card)
            lbl_coach.setObjectName("MutedLabel")
            col_info.addWidget(lbl_nome)
            col_info.addWidget(lbl_coach)
            if corso.getDescrizione():
                lbl_desc = QLabel(corso.getDescrizione(), card)
                lbl_desc.setObjectName("MutedLabel")
                col_info.addWidget(lbl_desc)
            row.addLayout(col_info, 1)

            # Colonna disponibilita' e pulsante azione (UC14)
            col_azione = QVBoxLayout()
            col_azione.setSpacing(6)
            liberi = lez.postiDisponibili()
            cap = corso.getCapienzaMassima()
            gia_pren = lez.getId() in ids_prenotate
            iniziata = lez.getDataOra() <= datetime.now()

            if gia_pren:
                lbl_disp = QLabel(f"{liberi} posti liberi su {cap}", card)
                lbl_disp.setStyleSheet("color: #176956; font-size: 10px; font-weight: 600;")
                btn_az = QPushButton("Già prenotata", card)
                btn_az.setEnabled(False)
            elif iniziata:
                lbl_disp = QLabel("Lezione già iniziata", card)
                lbl_disp.setObjectName("MutedLabel")
                btn_az = QPushButton("Non prenotabile", card)
                btn_az.setEnabled(False)
            elif liberi <= 0:
                lbl_disp = QLabel("Nessun posto disponibile", card)
                lbl_disp.setObjectName("MutedLabel")
                btn_az = QPushButton("Al completo", card)
                btn_az.setEnabled(False)
            else:
                lbl_disp = QLabel(f"{liberi} posti liberi su {cap}", card)
                lbl_disp.setStyleSheet("color: #176956; font-size: 10px; font-weight: 600;")
                btn_az = QPushButton("Prenota lezione", card)
                imposta_variante_pulsante(btn_az, "primary")
                btn_az.clicked.connect(lambda _=False, id_l=lez.getId(): self._prenota_da_id(id_l))

            btn_az.setMinimumWidth(148)
            col_azione.addWidget(lbl_disp)
            col_azione.addWidget(btn_az)
            row.addLayout(col_azione)

            self._lay_cards_lezioni.addWidget(card)

        self._lay_cards_lezioni.addStretch()

    # Popola il pannello destro "Le tue prenotazioni" con le prenotazioni confermate e pulsante Disdici.
    def _renderizza_prenotazioni_laterali(self, confermate: list[Prenotazione]) -> None:
        self._svuota_layout(self._lay_cards_pren)
        if not confermate:
            lbl = QLabel("Non hai prenotazioni confermate al momento.", self.contenutoTuePrenotazioni)
            lbl.setObjectName("MutedLabel")
            lbl.setWordWrap(True)
            self._lay_cards_pren.addWidget(lbl)
            self._lay_cards_pren.addStretch()
            return

        for idx, pren in enumerate(confermate):
            if idx > 0:
                self._lay_cards_pren.addWidget(crea_separatore(self.contenutoTuePrenotazioni))
            lez = pren.getLezione()
            corso = lez.getCorso()
            coach = corso.getAllenatore()
            dt = lez.getDataOra()

            blocco = QWidget(self.contenutoTuePrenotazioni)
            b_lay = QVBoxLayout(blocco)
            b_lay.setContentsMargins(0, 4, 0, 4)
            b_lay.setSpacing(5)

            lbl_giorno = QLabel(
                f"{_NOMI_GIORNI[dt.weekday()].upper()} · {dt.day} {_MESI_IT[dt.month].upper()}",
                blocco,
            )
            lbl_giorno.setStyleSheet("color: #176956; font-size: 9px; font-weight: 700;")
            b_lay.addWidget(lbl_giorno)

            r_tit = QHBoxLayout()
            lbl_c = QLabel(corso.getNomeCorso(), blocco)
            lbl_c.setStyleSheet("color: #182F2A; font-size: 16px; font-weight: 700;")
            lbl_h = QLabel(dt.strftime("%H:%M"), blocco)
            lbl_h.setStyleSheet("color: #182F2A; font-size: 13px; font-weight: 600;")
            r_tit.addWidget(lbl_c)
            r_tit.addStretch()
            r_tit.addWidget(lbl_h)
            b_lay.addLayout(r_tit)

            lbl_all = QLabel(f"{coach.getNome()} {coach.getCognome()}", blocco)
            lbl_all.setObjectName("MutedLabel")
            b_lay.addWidget(lbl_all)

            r_az = QHBoxLayout()
            pill = QLabel("Confermata", blocco)
            aggiorna_badge(pill, "Confermata", "green")
            btn_dis = QPushButton("Disdici", blocco)
            imposta_variante_pulsante(btn_dis, "linkRed")
            if dt <= datetime.now():
                btn_dis.setEnabled(False)
                btn_dis.setToolTip("Impossibile disdire una lezione gia' iniziata.")
            else:
                btn_dis.clicked.connect(lambda _=False, id_p=pren.getId(): self._disdici_da_id(id_p))
            r_az.addWidget(pill)
            r_az.addStretch()
            r_az.addWidget(btn_dis)
            b_lay.addLayout(r_az)

            self._lay_cards_pren.addWidget(blocco)

        self._lay_cards_pren.addStretch()

    # Esegue la prenotazione di una lezione tramite id (UC14).
    def _prenota_da_id(self, id_lezione: int) -> None:
        try:
            self._servizi.prenotazioni.prenotaLezione(self._cliente.getId(), id_lezione)
            QMessageBox.information(self, "Prenotazione confermata", "Posto prenotato con successo.")
            self._aggiorna_calendario()
        except Exception as exc:
            QMessageBox.warning(self, "Prenotazione non riuscita", str(exc))

    # Chiede conferma al cliente ed esegue la disdetta di una prenotazione confermata tramite id (UC15).
    def _disdici_da_id(self, id_prenotazione: int) -> None:
        risp = QMessageBox.question(
            self,
            "Conferma disdetta",
            "Confermi di voler annullare la prenotazione selezionata?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if risp != QMessageBox.StandardButton.Yes:
            return
        try:
            self._servizi.prenotazioni.disdiciPrenotazione(id_prenotazione)
            QMessageBox.information(self, "Disdetta effettuata", "Prenotazione annullata e posto liberato.")
            self._aggiorna_calendario()
        except Exception as exc:
            QMessageBox.warning(self, "Errore", str(exc))

    # --- Pagina 2: Le mie prenotazioni (storico completo RF14, RF15) ---

    # Costruisce la pagina tabellare dello storico prenotazioni del cliente.
    def _popola_pagina_prenotazioni(self) -> None:
        lay = QVBoxLayout(self.pagePrenotazioni)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        tit = QLabel("Le mie prenotazioni", self.pagePrenotazioni)
        tit.setObjectName("PageTitle")
        sub = QLabel("Elenco completo delle lezioni prenotate e stato attuale.", self.pagePrenotazioni)
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        card = QFrame(self.pagePrenotazioni)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        c_lay.setSpacing(12)

        self._tab_prenotazioni = QTableWidget(0, 5, card)
        self._tab_prenotazioni.setHorizontalHeaderLabels(
            ["ID", "CORSO", "DATA E ORA LEZIONE", "DATA PRENOTAZIONE", "STATO"]
        )
        self._tab_prenotazioni.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_prenotazioni.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_prenotazioni.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_prenotazioni)
        c_lay.addWidget(self._tab_prenotazioni)

        row_btn = QHBoxLayout()
        self._btn_disdici_tabella = QPushButton("Disdici prenotazione selezionata", card)
        imposta_variante_pulsante(self._btn_disdici_tabella, "danger")
        self._btn_disdici_tabella.setEnabled(False)
        self._btn_disdici_tabella.clicked.connect(self._disdici_prenotazione_tabella)
        self._tab_prenotazioni.currentCellChanged.connect(
            lambda row, _c, _pr, _pc: self._aggiorna_stato_btn_disdici_tabella(row)
        )
        row_btn.addStretch()
        row_btn.addWidget(self._btn_disdici_tabella)
        c_lay.addLayout(row_btn)
        lay.addWidget(card, 1)

    # Abilita il pulsante di disdetta in tabella solo per prenotazioni confermate di lezioni non ancora iniziate.
    def _aggiorna_stato_btn_disdici_tabella(self, row: int) -> None:
        abilitato = False
        if 0 <= row < len(self._prenotazioni):
            pren = self._prenotazioni[row]
            abilitato = (
                pren.getStato() == StatoPrenotazione.CONFERMATA
                and pren.getLezione().getDataOra() > datetime.now()
            )
        self._btn_disdici_tabella.setEnabled(abilitato)

    # Aggiorna le righe della tabella storico prenotazioni.
    def _popola_tabella_prenotazioni(self) -> None:
        self._tab_prenotazioni.setRowCount(len(self._prenotazioni))
        for idx, pren in enumerate(self._prenotazioni):
            lez = pren.getLezione()
            st = pren.getStato()
            var = "green" if st == StatoPrenotazione.CONFERMATA else "neutral"
            self._tab_prenotazioni.setItem(idx, 0, QTableWidgetItem(f"#{pren.getId()}"))
            self._tab_prenotazioni.setItem(idx, 1, QTableWidgetItem(lez.getCorso().getNomeCorso()))
            self._tab_prenotazioni.setItem(idx, 2, QTableWidgetItem(lez.getDataOra().strftime("%d/%m/%Y %H:%M")))
            self._tab_prenotazioni.setItem(idx, 3, QTableWidgetItem(pren.getDataPrenotazione().strftime("%d/%m/%Y")))
            self._tab_prenotazioni.setCellWidget(idx, 4, crea_cella_badge(st.value.capitalize(), var))
        self._aggiorna_stato_btn_disdici_tabella(self._tab_prenotazioni.currentRow())

    # Annulla la prenotazione selezionata dalla tabella storico (UC15).
    def _disdici_prenotazione_tabella(self) -> None:
        row = self._tab_prenotazioni.currentRow()
        if row < 0 or row >= len(self._prenotazioni):
            QMessageBox.information(self, "Selezione", "Selezionare una prenotazione dalla tabella.")
            return
        pren = self._prenotazioni[row]
        if pren.getStato() != StatoPrenotazione.CONFERMATA:
            QMessageBox.warning(self, "Operazione non consentita", "La prenotazione selezionata non e' attiva.")
            return
        self._disdici_da_id(pren.getId())

    # --- Pagina 3: Scheda di allenamento (RF17) ---

    # Costruisce la vista in sola lettura della scheda di allenamento personale.
    def _popola_pagina_scheda(self) -> None:
        lay = QVBoxLayout(self.pageScheda)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        tit = QLabel("Scheda di allenamento", self.pageScheda)
        tit.setObjectName("PageTitle")
        sub = QLabel("Programma di esercizi personalizzato assegnato dal tuo allenatore.", self.pageScheda)
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        card = QFrame(self.pageScheda)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(22, 20, 22, 20)
        c_lay.setSpacing(14)

        meta = QHBoxLayout()
        meta.setSpacing(32)
        self._lbl_scheda_coach = QLabel("-", card)
        self._lbl_scheda_coach.setStyleSheet("font-weight: 700;")
        self._lbl_scheda_data = QLabel("-", card)
        self._lbl_scheda_data.setStyleSheet("font-weight: 700;")
        self._lbl_scheda_durata = QLabel("-", card)
        self._lbl_scheda_durata.setStyleSheet("font-weight: 700;")

        for etichetta, val_lbl in (
            ("ALLENATORE", self._lbl_scheda_coach),
            ("DATA CREAZIONE", self._lbl_scheda_data),
            ("DURATA", self._lbl_scheda_durata),
        ):
            col = QVBoxLayout()
            cap = QLabel(etichetta, card)
            cap.setObjectName("MicroLabel")
            col.addWidget(cap)
            col.addWidget(val_lbl)
            meta.addLayout(col)
        meta.addStretch()
        c_lay.addLayout(meta)
        c_lay.addWidget(crea_separatore(card))

        self._txt_scheda_esercizi = QPlainTextEdit(card)
        self._txt_scheda_esercizi.setReadOnly(True)
        c_lay.addWidget(self._txt_scheda_esercizi, 1)
        lay.addWidget(card, 1)

    # Aggiorna i contenuti della scheda di allenamento del cliente.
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
        self._lbl_scheda_durata.setText(f"{scheda.getDurataSettimane()} settimane")
        self._txt_scheda_esercizi.setPlainText(scheda.getEsercizi())

    # --- Pagina 4: Abbonamento e certificato (RF11) ---

    # Costruisce la vista riepilogativa di abbonamenti e certificato medico.
    def _popola_pagina_abbonamento(self) -> None:
        lay = QVBoxLayout(self.pageAbbonamento)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        tit = QLabel("Abbonamento e certificato", self.pageAbbonamento)
        tit.setObjectName("PageTitle")
        sub = QLabel("Stato delle sottoscrizioni e validità dell'idoneità medica.", self.pageAbbonamento)
        sub.setObjectName("PageSubtitle")
        lay.addWidget(tit)
        lay.addWidget(sub)

        card = QFrame(self.pageAbbonamento)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        c_lay.setSpacing(12)

        self._lbl_certificato = QLabel(card)
        self._lbl_certificato.setStyleSheet("font-weight: 600; padding: 6px;")
        c_lay.addWidget(self._lbl_certificato)

        self._tab_abbonamenti = QTableWidget(0, 5, card)
        self._tab_abbonamenti.setHorizontalHeaderLabels(["ID", "TIPOLOGIA", "DATA INIZIO", "DATA SCADENZA", "STATO"])
        self._tab_abbonamenti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_abbonamenti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_abbonamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_abbonamenti)
        c_lay.addWidget(self._tab_abbonamenti)
        lay.addWidget(card, 1)

    # Aggiorna sia la pagina Abbonamento sia le due card di stato in cima al Calendario.
    def _aggiorna_abbonamenti(self) -> None:
        oggi = date.today()
        scad_cert = self._servizi.anagrafica.leggiScadenzaCertificato(self._cliente.getId())

        if scad_cert is None:
            self._lbl_certificato.setText("Certificato medico: non presente in archivio")
            self.lblTitoloTuoCert.setText("Non registrato")
            self.lblDettaglioTuoCert.setText("Consegna il certificato medico in segreteria.")
        elif scad_cert < oggi:
            self._lbl_certificato.setText(f"Certificato medico: SCADUTO il {scad_cert.strftime('%d/%m/%Y')}")
            self.lblTitoloTuoCert.setText("Certificato scaduto")
            self.lblDettaglioTuoCert.setText(f"Scaduto il {scad_cert.strftime('%d/%m/%Y')}. Rinnovo richiesto.")
        else:
            giorni = (scad_cert - oggi).days
            self._lbl_certificato.setText(f"Certificato medico: valido fino al {scad_cert.strftime('%d/%m/%Y')}")
            if giorni <= 14:
                self.lblTitoloTuoCert.setText(f"Scade tra {giorni} giorni")
                self.lblDettaglioTuoCert.setText(
                    f"Entro il {scad_cert.strftime('%d/%m/%Y')} consegna il nuovo certificato."
                )
            else:
                self.lblTitoloTuoCert.setText("Idoneità valida")
                self.lblDettaglioTuoCert.setText(f"Valido fino al {scad_cert.strftime('%d/%m/%Y')}.")

        abbs = self._servizi.abbonamenti.cercaAbbonamenti(self._cliente.getId())
        if abbs:
            ultimo = abbs[0]
            st = ultimo.getStato()
            self.lblTitoloTuoAbb.setText(ultimo.getTipologia().getNomeTipologia())
            scad = ultimo.getDataScadenza()
            self.lblScadenzaTuoAbb.setText(f"Valido fino al {scad.day} {_MESI_IT[scad.month]} {scad.year}")
            var_top = "green" if st == StatoAbbonamento.ATTIVO else ("amber" if st == StatoAbbonamento.SOSPESO else "red")
            aggiorna_badge(self.lblBadgeTuoAbb, st.value.capitalize(), var_top)
        else:
            self.lblTitoloTuoAbb.setText("Nessun abbonamento")
            self.lblScadenzaTuoAbb.setText("Rivolgiti in segreteria per attivare un piano.")
            aggiorna_badge(self.lblBadgeTuoAbb, "Assente", "neutral")

        self._tab_abbonamenti.setRowCount(len(abbs))
        for idx, abb in enumerate(abbs):
            st = abb.getStato()
            var = "green" if st == StatoAbbonamento.ATTIVO else ("amber" if st == StatoAbbonamento.SOSPESO else "red")
            self._tab_abbonamenti.setItem(idx, 0, QTableWidgetItem(f"#{abb.getId()}"))
            self._tab_abbonamenti.setItem(idx, 1, QTableWidgetItem(abb.getTipologia().getNomeTipologia()))
            self._tab_abbonamenti.setItem(idx, 2, QTableWidgetItem(abb.getDataInizio().strftime("%d/%m/%Y")))
            self._tab_abbonamenti.setItem(idx, 3, QTableWidgetItem(abb.getDataScadenza().strftime("%d/%m/%Y")))
            self._tab_abbonamenti.setCellWidget(idx, 4, crea_cella_badge(st.value.capitalize(), var))

    # --- Pagina 5: Pagamenti e ricevute (RF8, RF12, RF19) ---

    # Costruisce la pagina storico pagamenti e generazione ricevuta PDF.
    def _popola_pagina_pagamenti(self) -> None:
        lay = QVBoxLayout(self.pagePagamenti)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(16)

        hdr = QHBoxLayout()
        col_t = QVBoxLayout()
        tit = QLabel("Pagamenti e ricevute", self.pagePagamenti)
        tit.setObjectName("PageTitle")
        sub = QLabel("Storico delle transazioni effettuate e ricevute scaricabili.", self.pagePagamenti)
        sub.setObjectName("PageSubtitle")
        col_t.addWidget(tit)
        col_t.addWidget(sub)
        hdr.addLayout(col_t)
        hdr.addStretch()

        btn_ric = QPushButton("Visualizza ricevuta", self.pagePagamenti)
        btn_ric.clicked.connect(self._apri_ricevuta)
        btn_paga = QPushButton("+  Effettua pagamento", self.pagePagamenti)
        imposta_variante_pulsante(btn_paga, "primary")
        btn_paga.clicked.connect(self._apri_registra_pagamento)
        hdr.addWidget(btn_ric)
        hdr.addWidget(btn_paga)
        lay.addLayout(hdr)

        card = QFrame(self.pagePagamenti)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        self._tab_pagamenti = QTableWidget(0, 6, card)
        self._tab_pagamenti.setHorizontalHeaderLabels(["ID", "DATA", "CAUSALE", "METODO", "IMPORTO (EUR)", "ESITO"])
        self._tab_pagamenti.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_pagamenti.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_pagamenti.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_pagamenti)
        c_lay.addWidget(self._tab_pagamenti)
        lay.addWidget(card, 1)

    # Ricarica lo storico cronologico dei pagamenti del cliente.
    def _aggiorna_pagamenti(self) -> None:
        self._pagamenti = self._servizi.pagamenti.storicoCronologico(self._cliente.getId())
        self._tab_pagamenti.setRowCount(len(self._pagamenti))
        for idx, p in enumerate(self._pagamenti):
            es = p.getEsito()
            var = "green" if es == StatoPagamento.COMPLETATO else ("amber" if es == StatoPagamento.IN_ATTESA else "red")
            self._tab_pagamenti.setItem(idx, 0, QTableWidgetItem(f"#{p.getId()}"))
            self._tab_pagamenti.setItem(idx, 1, QTableWidgetItem(p.getDataPagamento().strftime("%d/%m/%Y")))
            self._tab_pagamenti.setItem(idx, 2, QTableWidgetItem(p.getCausale()))
            self._tab_pagamenti.setItem(idx, 3, QTableWidgetItem(p.getMetodoPagamento()))
            self._tab_pagamenti.setItem(idx, 4, QTableWidgetItem(f"{p.getImporto():.2f}"))
            self._tab_pagamenti.setCellWidget(idx, 5, crea_cella_badge(es.value.capitalize(), var))

    # Apre il modulo di pagamento mantenendo i dati inseriti in caso di errore (RF12, UC12).
    def _apri_registra_pagamento(self) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle("Effettua Pagamento")
        dlg.setMinimumWidth(380)
        form = QFormLayout(dlg)
        cmb_abb = QComboBox(dlg)
        cmb_abb.addItem("Nessun abbonamento specifico / Altro servizio", None)
        abb_per_id: dict[int, Any] = {}
        for abb in self._servizi.abbonamenti.cercaAbbonamenti(self._cliente.getId()):
            abb_per_id[abb.getId()] = abb
            nome = abb.getTipologia().getNomeTipologia()
            stato = abb.getStato().value
            if self._servizi.pagamenti.abbonamentoGiaSaldato(self._cliente.getId(), abb.getId()):
                cmb_abb.addItem(f"#{abb.getId()} - {nome} ({stato}) [Già saldato]", abb.getId())
                item = cmb_abb.model().item(cmb_abb.count() - 1)  # type: ignore[attr-defined]
                if item is not None:
                    item.setEnabled(False)
            else:
                prezzo = abb.getTipologia().getPrezzo()
                cmb_abb.addItem(f"#{abb.getId()} - {nome} ({stato} - {prezzo:.2f} EUR)", abb.getId())
        spin_imp = QDoubleSpinBox(dlg)
        spin_imp.setRange(0.01, 100000.0)
        spin_imp.setDecimals(2)
        spin_imp.setValue(50.0)

        # Precompila l'importo con il prezzo della tipologia dell'abbonamento scelto.
        def _aggiorna_importo(_i: int) -> None:
            id_abb = cmb_abb.currentData()
            if id_abb is not None and int(id_abb) in abb_per_id:
                spin_imp.setValue(float(abb_per_id[int(id_abb)].getTipologia().getPrezzo()))

        cmb_abb.currentIndexChanged.connect(_aggiorna_importo)
        cmb_met = QComboBox(dlg)
        cmb_met.addItems(["Carta", "Bonifico", "Contanti"])
        txt_cau = QLineEdit("Quota abbonamento", dlg)
        btn_ok = QPushButton("Conferma pagamento", dlg)
        imposta_variante_pulsante(btn_ok, "primary")
        form.addRow("Abbonamento:", cmb_abb)
        form.addRow("Importo (EUR):", spin_imp)
        form.addRow("Metodo:", cmb_met)
        form.addRow("Causale:", txt_cau)
        form.addRow(btn_ok)

        # Valida e salva il pagamento lasciando aperto il dialogo in caso di errore.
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

    # --- Pagina 6: Avvisi (RF22) ---

    # Costruisce la pagina degli avvisi ricevuti dal cliente con riquadro di lettura integrato.
    def _popola_pagina_avvisi(self) -> None:
        lay = QVBoxLayout(self.pageAvvisi)
        lay.setContentsMargins(28, 22, 28, 20)
        lay.setSpacing(14)

        hdr = QHBoxLayout()
        col_t = QVBoxLayout()
        tit = QLabel("Avvisi", self.pageAvvisi)
        tit.setObjectName("PageTitle")
        sub = QLabel("Notifiche di scadenza, promemoria lezioni e comunicazioni.", self.pageAvvisi)
        sub.setObjectName("PageSubtitle")
        col_t.addWidget(tit)
        col_t.addWidget(sub)
        hdr.addLayout(col_t)
        hdr.addStretch()

        self._btn_avviso_letto = QPushButton("Segna come letto", self.pageAvvisi)
        imposta_variante_pulsante(self._btn_avviso_letto, "primary")
        self._btn_avviso_letto.setEnabled(False)
        self._btn_avviso_letto.clicked.connect(self._segna_avviso_letto)
        hdr.addWidget(self._btn_avviso_letto)
        lay.addLayout(hdr)

        card = QFrame(self.pageAvvisi)
        card.setObjectName("Card")
        c_lay = QVBoxLayout(card)
        c_lay.setContentsMargins(16, 16, 16, 16)
        self._tab_avvisi = QTableWidget(0, 5, card)
        self._tab_avvisi.setHorizontalHeaderLabels(["DATA", "TIPO", "OGGETTO", "MESSAGGIO", "STATO"])
        self._tab_avvisi.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_avvisi.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._tab_avvisi.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        header = self._tab_avvisi.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Fixed)
        self._tab_avvisi.setColumnWidth(4, 125)
        configura_tabella_moderna(self._tab_avvisi)
        self._tab_avvisi.currentCellChanged.connect(
            lambda row, _c, _pr, _pc: self._aggiorna_dettaglio_avviso(row)
        )
        c_lay.addWidget(self._tab_avvisi)
        lay.addWidget(card, 1)

        # Riquadro fisso sotto la tabella per leggere per intero oggetto e messaggio dell'avviso selezionato.
        card_dett = QFrame(self.pageAvvisi)
        card_dett.setObjectName("Card")
        d_lay = QVBoxLayout(card_dett)
        d_lay.setContentsMargins(18, 14, 18, 16)
        d_lay.setSpacing(8)

        top_dett = QHBoxLayout()
        cap_dett = QLabel("DETTAGLIO AVVISO SELEZIONATO", card_dett)
        cap_dett.setObjectName("MicroLabel")
        self._lbl_avviso_meta = QLabel("", card_dett)
        self._lbl_avviso_meta.setObjectName("MutedLabel")
        self._lbl_avviso_badge = QLabel("", card_dett)
        self._lbl_avviso_badge.setVisible(False)
        top_dett.addWidget(cap_dett)
        top_dett.addStretch()
        top_dett.addWidget(self._lbl_avviso_meta)
        top_dett.addSpacing(8)
        top_dett.addWidget(self._lbl_avviso_badge)
        d_lay.addLayout(top_dett)

        self._lbl_avviso_oggetto = QLabel("Seleziona un avviso dalla tabella per leggerne il contenuto completo.", card_dett)
        self._lbl_avviso_oggetto.setWordWrap(True)
        self._lbl_avviso_oggetto.setStyleSheet("color: #182F2A; font-size: 15px; font-weight: 700;")
        d_lay.addWidget(self._lbl_avviso_oggetto)

        self._txt_avviso_messaggio = QPlainTextEdit(card_dett)
        self._txt_avviso_messaggio.setReadOnly(True)
        self._txt_avviso_messaggio.setPlaceholderText("Il testo integrale del messaggio apparira' qui.")
        self._txt_avviso_messaggio.setFixedHeight(84)
        self._txt_avviso_messaggio.setStyleSheet(
            "QPlainTextEdit { background-color: #F9FBFA; color: #182F2A; "
            "border: 1px solid #DFE7E3; border-radius: 8px; padding: 8px 10px; font-size: 13px; }"
        )
        d_lay.addWidget(self._txt_avviso_messaggio)
        lay.addWidget(card_dett)

    # Aggiorna il riquadro di lettura inferiore in base alla riga selezionata nella tabella avvisi.
    def _aggiorna_dettaglio_avviso(self, row: int) -> None:
        if row < 0 or row >= len(self._avvisi):
            self._lbl_avviso_oggetto.setText("Seleziona un avviso dalla tabella per leggerne il contenuto completo.")
            self._lbl_avviso_meta.setText("")
            self._lbl_avviso_badge.setVisible(False)
            self._txt_avviso_messaggio.clear()
            self._btn_avviso_letto.setEnabled(False)
            return
        avv = self._avvisi[row]
        letto = avv.getStatoLettura()
        self._lbl_avviso_oggetto.setText(avv.getOggetto())
        self._lbl_avviso_meta.setText(
            f"{avv.getTipo().value}  ·  {avv.getDataEmissione().strftime('%d/%m/%Y')}"
        )
        aggiorna_badge(self._lbl_avviso_badge, "Letto" if letto else "Da leggere", "neutral" if letto else "amber")
        self._lbl_avviso_badge.setVisible(True)
        self._txt_avviso_messaggio.setPlainText(avv.getMessaggio())
        self._btn_avviso_letto.setEnabled(not letto)

    # Ricarica gli avvisi e aggiorna il contatore dei messaggi non letti nella sidebar.
    def _aggiorna_avvisi(self) -> None:
        prev_row = self._tab_avvisi.currentRow()
        self._avvisi = self._servizi.scadenze.elencaAvvisiCliente(self._cliente.getId())
        non_letti = sum(1 for a in self._avvisi if not a.getStatoLettura())
        self.btnNavAvvisi.setText(f"Avvisi ({non_letti})" if non_letti > 0 else "Avvisi")

        self._tab_avvisi.blockSignals(True)
        self._tab_avvisi.setRowCount(len(self._avvisi))
        for idx, avv in enumerate(self._avvisi):
            letto = avv.getStatoLettura()
            it_ogg = QTableWidgetItem(avv.getOggetto())
            it_ogg.setToolTip(avv.getOggetto())
            it_msg = QTableWidgetItem(avv.getMessaggio())
            it_msg.setToolTip(avv.getMessaggio())
            self._tab_avvisi.setItem(idx, 0, QTableWidgetItem(avv.getDataEmissione().strftime("%d/%m/%Y")))
            self._tab_avvisi.setItem(idx, 1, QTableWidgetItem(avv.getTipo().value))
            self._tab_avvisi.setItem(idx, 2, it_ogg)
            self._tab_avvisi.setItem(idx, 3, it_msg)
            self._tab_avvisi.setCellWidget(
                idx,
                4,
                crea_cella_badge("Letto" if letto else "Da leggere", "neutral" if letto else "amber"),
            )
        self._tab_avvisi.blockSignals(False)

        if self._avvisi:
            target = prev_row if 0 <= prev_row < len(self._avvisi) else 0
            self._tab_avvisi.selectRow(target)
            self._aggiorna_dettaglio_avviso(target)
        else:
            self._aggiorna_dettaglio_avviso(-1)

    # Marca come letto l'avviso selezionato nella tabella.
    def _segna_avviso_letto(self) -> None:
        row = self._tab_avvisi.currentRow()
        if row < 0 or row >= len(self._avvisi):
            QMessageBox.information(self, "Selezione", "Selezionare un avviso dalla tabella.")
            return
        self._servizi.scadenze.segnaAvvisoLetto(self._avvisi[row])
        self._aggiorna_avvisi()

    # Sincronizza tutte le sezioni dell'area cliente.
    def aggiorna_tutto(self) -> None:
        self._aggiorna_abbonamenti()
        self._aggiorna_calendario()
        self._aggiorna_scheda()
        self._aggiorna_pagamenti()
        self._aggiorna_avvisi()
        self._profilo_widget.aggiorna()
