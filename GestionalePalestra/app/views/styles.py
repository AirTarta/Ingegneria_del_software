# Foglio di stile QSS e componenti grafici condivisi per l'interfaccia PyQt6 (RNF3, RNF5).

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTableWidget,
    QVBoxLayout,
    QWidget,
)


# Foglio di stile globale moderno (palette Slate + Indigo) applicato all'intera QApplication.
TEMA_GLOBALE_QSS = (
    "QMainWindow, QDialog {\n"
    "    background-color: #F4F6F9;\n"
    "    color: #0F172A;\n"
    "    font-family: 'Segoe UI', 'Inter', Arial, sans-serif;\n"
    "    font-size: 13px;\n"
    "}\n"
    "QWidget {\n"
    "    color: #0F172A;\n"
    "    font-family: 'Segoe UI', 'Inter', Arial, sans-serif;\n"
    "    font-size: 13px;\n"
    "}\n"
    "QFrame#HeaderBar {\n"
    "    background-color: #1E293B;\n"
    "    border-radius: 10px;\n"
    "}\n"
    "QLabel#HeaderTitle {\n"
    "    color: #FFFFFF;\n"
    "    font-size: 17px;\n"
    "    font-weight: 700;\n"
    "}\n"
    "QLabel#HeaderSubtitle {\n"
    "    color: #CBD5E1;\n"
    "    font-size: 12px;\n"
    "}\n"
    "QLabel#RoleBadge {\n"
    "    background-color: #2563EB;\n"
    "    color: #FFFFFF;\n"
    "    font-size: 11px;\n"
    "    font-weight: 700;\n"
    "    padding: 4px 10px;\n"
    "    border-radius: 10px;\n"
    "}\n"
    "QLabel#RoleBadge[role='ALLENATORE'] {\n"
    "    background-color: #0F766E;\n"
    "}\n"
    "QLabel#RoleBadge[role='CLIENTE'] {\n"
    "    background-color: #4F46E5;\n"
    "}\n"
    "QFrame#KpiCard {\n"
    "    background-color: #FFFFFF;\n"
    "    border: 1px solid #E2E8F0;\n"
    "    border-radius: 10px;\n"
    "}\n"
    "QLabel#KpiLabel {\n"
    "    color: #64748B;\n"
    "    font-size: 11px;\n"
    "    font-weight: 600;\n"
    "}\n"
    "QLabel#KpiValue {\n"
    "    color: #0F172A;\n"
    "    font-size: 20px;\n"
    "    font-weight: 700;\n"
    "}\n"
    "QFrame#LoginBanner {\n"
    "    background-color: #1E293B;\n"
    "    border-radius: 10px;\n"
    "}\n"
    "QLabel#LoginTitle {\n"
    "    color: #FFFFFF;\n"
    "    font-size: 18px;\n"
    "    font-weight: 700;\n"
    "}\n"
    "QLabel#LoginSubtitle {\n"
    "    color: #CBD5E1;\n"
    "    font-size: 12px;\n"
    "}\n"
    "QFrame#LoginCard {\n"
    "    background-color: #FFFFFF;\n"
    "    border: 1px solid #E2E8F0;\n"
    "    border-radius: 10px;\n"
    "}\n"
    "QTabWidget::pane {\n"
    "    background-color: #FFFFFF;\n"
    "    border: 1px solid #E2E8F0;\n"
    "    border-radius: 10px;\n"
    "    padding: 8px;\n"
    "    top: -1px;\n"
    "}\n"
    "QTabBar::tab {\n"
    "    background-color: #E2E8F0;\n"
    "    color: #334155;\n"
    "    padding: 8px 16px;\n"
    "    margin-right: 4px;\n"
    "    border-top-left-radius: 8px;\n"
    "    border-top-right-radius: 8px;\n"
    "    font-weight: 600;\n"
    "}\n"
    "QTabBar::tab:selected {\n"
    "    background-color: #2563EB;\n"
    "    color: #FFFFFF;\n"
    "}\n"
    "QTabBar::tab:hover:!selected {\n"
    "    background-color: #CBD5E1;\n"
    "}\n"
    "QGroupBox {\n"
    "    background-color: #FFFFFF;\n"
    "    border: 1px solid #E2E8F0;\n"
    "    border-radius: 8px;\n"
    "    margin-top: 14px;\n"
    "    padding: 12px 10px 10px 10px;\n"
    "    font-weight: 600;\n"
    "    color: #1E293B;\n"
    "}\n"
    "QGroupBox::title {\n"
    "    subcontrol-origin: margin;\n"
    "    left: 12px;\n"
    "    padding: 0 6px;\n"
    "    background-color: #FFFFFF;\n"
    "    color: #1E293B;\n"
    "}\n"
    "QPushButton {\n"
    "    background-color: #FFFFFF;\n"
    "    color: #1E293B;\n"
    "    border: 1px solid #CBD5E1;\n"
    "    border-radius: 6px;\n"
    "    padding: 6px 14px;\n"
    "    font-weight: 600;\n"
    "}\n"
    "QPushButton:hover {\n"
    "    background-color: #F1F5F9;\n"
    "    border-color: #94A3B8;\n"
    "}\n"
    "QPushButton:pressed {\n"
    "    background-color: #E2E8F0;\n"
    "}\n"
    "QPushButton[variant='primary'] {\n"
    "    background-color: #2563EB;\n"
    "    color: #FFFFFF;\n"
    "    border: 1px solid #2563EB;\n"
    "}\n"
    "QPushButton[variant='primary']:hover {\n"
    "    background-color: #1D4ED8;\n"
    "    border-color: #1D4ED8;\n"
    "}\n"
    "QPushButton[variant='danger'] {\n"
    "    background-color: #FEE2E2;\n"
    "    color: #B91C1C;\n"
    "    border: 1px solid #FECACA;\n"
    "}\n"
    "QPushButton[variant='danger']:hover {\n"
    "    background-color: #DC2626;\n"
    "    color: #FFFFFF;\n"
    "    border-color: #DC2626;\n"
    "}\n"
    "QPushButton[variant='header'] {\n"
    "    background-color: #334155;\n"
    "    color: #F8FAFC;\n"
    "    border: 1px solid #475569;\n"
    "}\n"
    "QPushButton[variant='header']:hover {\n"
    "    background-color: #475569;\n"
    "}\n"
    "QPushButton[variant='headerDanger'] {\n"
    "    background-color: #DC2626;\n"
    "    color: #FFFFFF;\n"
    "    border: 1px solid #B91C1C;\n"
    "}\n"
    "QPushButton[variant='headerDanger']:hover {\n"
    "    background-color: #B91C1C;\n"
    "}\n"
    "QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTimeEdit, QDateTimeEdit, QPlainTextEdit {\n"
    "    background-color: #FFFFFF;\n"
    "    color: #0F172A;\n"
    "    border: 1px solid #CBD5E1;\n"
    "    border-radius: 6px;\n"
    "    padding: 5px 8px;\n"
    "}\n"
    "QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,\n"
    "QDateEdit:focus, QTimeEdit:focus, QDateTimeEdit:focus, QPlainTextEdit:focus {\n"
    "    border: 1.5px solid #2563EB;\n"
    "}\n"
    "QTableWidget {\n"
    "    background-color: #FFFFFF;\n"
    "    alternate-background-color: #F8FAFC;\n"
    "    gridline-color: #E2E8F0;\n"
    "    border: 1px solid #E2E8F0;\n"
    "    border-radius: 6px;\n"
    "    selection-background-color: #DBEAFE;\n"
    "    selection-color: #1E3A8A;\n"
    "}\n"
    "QHeaderView::section {\n"
    "    background-color: #F1F5F9;\n"
    "    color: #334155;\n"
    "    font-weight: 700;\n"
    "    padding: 7px 8px;\n"
    "    border: none;\n"
    "    border-bottom: 1px solid #CBD5E1;\n"
    "    border-right: 1px solid #E2E8F0;\n"
    "}\n"
)


# Imposta una variante grafica su un QPushButton (primary, danger, header, headerDanger).
def imposta_variante_pulsante(btn: QPushButton, variante: str) -> None:
    btn.setProperty("variant", variante)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)


# Applica stile uniforme a una QTableWidget (righe alternate, niente intestazione verticale, altezza comoda).
def configura_tabella_moderna(tabella: QTableWidget) -> None:
    tabella.setAlternatingRowColors(True)
    tabella.setShowGrid(False)
    tabella.verticalHeader().setVisible(False)
    tabella.verticalHeader().setDefaultSectionSize(32)


# Costruisce la barra superiore unificata delle dashboard con titolo, badge ruolo e pulsanti azione.
def crea_header_dashboard(
    nome_utente: str,
    ruolo: str,
    on_aggiorna: Callable[[], None],
    on_logout: Callable[[], None],
    parent: Optional[QWidget] = None,
) -> QFrame:
    header = QFrame(parent)
    header.setObjectName("HeaderBar")
    layout = QHBoxLayout(header)
    layout.setContentsMargins(16, 12, 16, 12)
    layout.setSpacing(12)

    col_titolo = QVBoxLayout()
    col_titolo.setSpacing(2)
    lbl_brand = QLabel("Gestionale Palestra", header)
    lbl_brand.setObjectName("HeaderTitle")
    lbl_sub = QLabel(f"Sessione attiva: {nome_utente}", header)
    lbl_sub.setObjectName("HeaderSubtitle")
    col_titolo.addWidget(lbl_brand)
    col_titolo.addWidget(lbl_sub)
    layout.addLayout(col_titolo)

    badge = QLabel(ruolo, header)
    badge.setObjectName("RoleBadge")
    badge.setProperty("role", ruolo)
    layout.addWidget(badge)

    layout.addStretch()

    btn_aggiorna = QPushButton("Aggiorna Dati", header)
    imposta_variante_pulsante(btn_aggiorna, "header")
    btn_aggiorna.clicked.connect(on_aggiorna)

    btn_logout = QPushButton("Esci", header)
    imposta_variante_pulsante(btn_logout, "headerDanger")
    btn_logout.clicked.connect(on_logout)

    layout.addWidget(btn_aggiorna)
    layout.addWidget(btn_logout)
    return header


# Crea una scheda KPI compatta per la striscia riepilogativa della dashboard amministratore.
def crea_card_kpi(etichetta: str, valore_iniziale: str = "0", parent: Optional[QWidget] = None) -> tuple[QFrame, QLabel]:
    card = QFrame(parent)
    card.setObjectName("KpiCard")
    box = QVBoxLayout(card)
    box.setContentsMargins(14, 10, 14, 10)
    box.setSpacing(2)
    lbl_tit = QLabel(etichetta, card)
    lbl_tit.setObjectName("KpiLabel")
    lbl_val = QLabel(valore_iniziale, card)
    lbl_val.setObjectName("KpiValue")
    box.addWidget(lbl_tit)
    box.addWidget(lbl_val)
    return card, lbl_val
