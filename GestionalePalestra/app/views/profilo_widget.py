# Widget per la visualizzazione del profilo utilizzatore e dei documenti collegati.

from __future__ import annotations

import os
from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.utente.models import Allenatore, Cliente, DocumentoCliente
from app.views.styles import configura_tabella_moderna
from main import ContenitoreServizi


# Deduce un'estensione file appropriata dai magic byte del documento salvato in SQLite.
def _estensione_da_contenuto(dati: bytes) -> str:
    if dati.startswith(b"%PDF"):
        return ".pdf"
    if dati.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if dati.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    return ".bin"


# Widget riutilizzabile nelle finestre di tutti i ruoli per consultare il proprio profilo.
class ProfiloWidget(QWidget):
    # Inizializza il widget profilo caricando i dati anagrafici e l'eventuale foto profilo.
    def __init__(self, servizi: ContenitoreServizi, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._servizi = servizi
        self._documenti: list[DocumentoCliente] = []

        layout = QVBoxLayout(self)
        box = QGroupBox("Dati Personali", self)
        box_layout = QHBoxLayout(box)
        form = QFormLayout()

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
        box_layout.addLayout(form, stretch=1)

        # Anteprima grafica della fotografia del cliente quando il percorso punta a un'immagine valida.
        self._lbl_foto_preview = QLabel(box)
        self._lbl_foto_preview.setFixedSize(104, 104)
        self._lbl_foto_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_foto_preview.setVisible(False)
        box_layout.addWidget(self._lbl_foto_preview)
        layout.addWidget(box)

        self._box_docs = QGroupBox("Documenti e Certificati Collegati", self)
        docs_layout = QVBoxLayout(self._box_docs)
        self._tab_docs = QTableWidget(0, 4, self._box_docs)
        self._tab_docs.setHorizontalHeaderLabels(["ID", "TIPO", "DATA CARICAMENTO", "DATA SCADENZA"])
        self._tab_docs.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._tab_docs.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._tab_docs.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        configura_tabella_moderna(self._tab_docs)
        docs_layout.addWidget(self._tab_docs)

        btn_row = QHBoxLayout()
        btn_esporta = QPushButton("Salva Documento Selezionato...", self._box_docs)
        btn_esporta.clicked.connect(self._esporta_documento)
        btn_row.addStretch()
        btn_row.addWidget(btn_esporta)
        docs_layout.addLayout(btn_row)

        layout.addWidget(self._box_docs, 1)
        self._spacer_fondo = QWidget(self)
        layout.addWidget(self._spacer_fondo, 1)
        self.aggiorna()

    # Ricarica i dati anagrafici, l'eventuale foto e la tabella documenti dell'utente autenticato.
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
            self._lbl_foto_preview.setVisible(False)
            self._box_docs.setVisible(False)
            self._spacer_fondo.setVisible(True)
        elif isinstance(u, Cliente):
            percorso_foto = u.getPercorsoFotografia()
            self._lbl_extra_label.setText("Fotografia:")
            self._lbl_extra_val.setText(percorso_foto or "Nessuna fotografia impostata")
            # Carica la miniatura se il file immagine esiste ed e' leggibile da Qt.
            if percorso_foto and os.path.isfile(percorso_foto):
                pixmap = QPixmap(percorso_foto)
                if not pixmap.isNull():
                    self._lbl_foto_preview.setPixmap(
                        pixmap.scaled(
                            96,
                            96,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                    )
                    self._lbl_foto_preview.setVisible(True)
                else:
                    self._lbl_foto_preview.setVisible(False)
            else:
                self._lbl_foto_preview.setVisible(False)

            self._box_docs.setVisible(True)
            self._spacer_fondo.setVisible(False)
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
            self._lbl_foto_preview.setVisible(False)
            self._box_docs.setVisible(False)
            self._spacer_fondo.setVisible(True)

    # Esporta su disco il contenuto binario del documento selezionato con estensione coerente.
    def _esporta_documento(self) -> None:
        row = self._tab_docs.currentRow()
        if row < 0 or row >= len(self._documenti):
            QMessageBox.information(self, "Selezione", "Selezionare un documento dalla tabella.")
            return
        doc = self._documenti[row]
        ext = _estensione_da_contenuto(doc.getContenuto())
        percorso, _ = QFileDialog.getSaveFileName(
            self, "Salva Documento", f"documento_{doc.getId()}{ext}"
        )
        if not percorso:
            return
        try:
            with open(percorso, "wb") as f:
                f.write(doc.getContenuto())
            QMessageBox.information(self, "Esportazione completata", f"Documento salvato in {percorso}")
        except OSError as exc:
            QMessageBox.critical(self, "Errore salvataggio", f"Impossibile salvare il file: {exc}")