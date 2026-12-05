# Widget per la visualizzazione del profilo utilizzatore e dei documenti collegati (RF4, UC4).

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.utente.models import Allenatore, Cliente, DocumentoCliente
from main import ContenitoreServizi


class ProfiloWidget(QWidget):
    def __init__(self, servizi: ContenitoreServizi, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._servizi = servizi
        self._documenti: list[DocumentoCliente] = []

        layout = QVBoxLayout(self)
        box = QGroupBox("Dati Personali", self)
        form = QFormLayout(box)

        self._lbl_nome = QLabel(self)
        self._lbl_email = QLabel(self)
        self._lbl_telefono = QLabel(self)
        self._lbl_ruolo = QLabel(self)
        self._lbl_reg = QLabel(self)
        self._lbl_extra_label = QLabel(self)
        self._lbl_extra_val = QLabel(self)

        form.addRow("Nome e Cognome:", self._lbl_nome)
        form.addRow("Email:", self._lbl_email)
        form.addRow("Telefono:", self._lbl_telefono)
        form.addRow("Ruolo:", self._lbl_ruolo)
        form.addRow("Data Registrazione:", self._lbl_reg)
        form.addRow(self._lbl_extra_label, self._lbl_extra_val)
        layout.addWidget(box)

        self._box_docs = QGroupBox("Documenti e Certificati Collegati", self)
        docs_layout = QVBoxLayout(self._box_docs)
        self._tab_docs = QTableWidget(0, 4, self._box_docs)
        self._tab_docs.setHorizontalHeaderLabels(["ID", "Tipo", "Data Caricamento", "Data Scadenza"])
        self._tab_docs.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_docs.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        docs_layout.addWidget(self._tab_docs)

        btn_row = QHBoxLayout()
        btn_esporta = QPushButton("Salva Documento Selezionato...", self._box_docs)
        btn_esporta.clicked.connect(self._esporta_documento)
        btn_row.addStretch()
        btn_row.addWidget(btn_esporta)
        docs_layout.addLayout(btn_row)

        layout.addWidget(self._box_docs)
        self.aggiorna()

    def aggiorna(self) -> None:
        u = self._servizi.autenticazione.getUtilizzatoreCorrente()
        if u is None:
            return
        self._lbl_nome.setText(f"{u.getNome()} {u.getCognome()}")
        self._lbl_email.setText(u.getEmail())
        self._lbl_telefono.setText(u.getTelefono())
        self._lbl_ruolo.setText(u.getRuolo().value)
        self._lbl_reg.setText(u.getDataRegistrazione().strftime("%d/%m/%Y"))

        if isinstance(u, Allenatore):
            self._lbl_extra_label.setText("Qualifica:")
            self._lbl_extra_val.setText(u.getQualifica())
            self._box_docs.setVisible(False)
        elif isinstance(u, Cliente):
            self._lbl_extra_label.setText("Fotografia:")
            self._lbl_extra_val.setText(u.getPercorsoFotografia() or "Nessuna fotografia impostata")
            self._box_docs.setVisible(True)
            self._documenti = self._servizi.anagrafica.elencaDocumentiCliente(u.getId())
            self._tab_docs.setRowCount(len(self._documenti))
            for idx, doc in enumerate(self._documenti):
                scad_dt = doc.getDataScadenza()
                scad = scad_dt.strftime("%d/%m/%Y") if scad_dt is not None else "-"
                self._tab_docs.setItem(idx, 0, QTableWidgetItem(str(doc.getId())))
                self._tab_docs.setItem(idx, 1, QTableWidgetItem(doc.getTipo()))
                self._tab_docs.setItem(idx, 2, QTableWidgetItem(doc.getDataCaricamento().strftime("%d/%m/%Y")))
                self._tab_docs.setItem(idx, 3, QTableWidgetItem(scad))
        else:
            self._lbl_extra_label.setText("")
            self._lbl_extra_val.setText("")
            self._box_docs.setVisible(False)

    def _esporta_documento(self) -> None:
        row = self._tab_docs.currentRow()
        if row < 0 or row >= len(self._documenti):
            QMessageBox.information(self, "Selezione", "Selezionare un documento dalla tabella.")
            return
        doc = self._documenti[row]
        percorso, _ = QFileDialog.getSaveFileName(
            self, "Salva Documento", f"documento_{doc.getId()}.bin"
        )
        if not percorso:
            return
        with open(percorso, "wb") as f:
            f.write(doc.getContenuto())
        QMessageBox.information(self, "Esportazione completata", f"Documento salvato in {percorso}")
