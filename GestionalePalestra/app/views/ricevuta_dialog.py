# Finestra di dialogo per visualizzazione ed esportazione PDF della ricevuta fiscale (RF8, UC8).

from __future__ import annotations

from typing import Optional

from PyQt6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from app.amministrazione.models import PDF


class RicevutaDialog(QDialog):
    def __init__(self, pdf: PDF, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._pdf = pdf
        self.setWindowTitle(f"Ricevuta di Pagamento - {pdf.nomeFile}")
        self.resize(540, 420)

        layout = QVBoxLayout(self)
        browser = QTextBrowser(self)
        browser.setHtml(pdf.testoHtml)
        layout.addWidget(browser)

        btn_row = QHBoxLayout()
        btn_esporta = QPushButton("Esporta PDF...", self)
        btn_esporta.clicked.connect(self._esporta_pdf)
        btn_chiudi = QPushButton("Chiudi", self)
        btn_chiudi.clicked.connect(self.accept)
        btn_row.addStretch()
        btn_row.addWidget(btn_esporta)
        btn_row.addWidget(btn_chiudi)
        layout.addLayout(btn_row)

    def _esporta_pdf(self) -> None:
        percorso, _ = QFileDialog.getSaveFileName(
            self, "Esporta Ricevuta PDF", self._pdf.nomeFile, "File PDF (*.pdf)"
        )
        if not percorso:
            return
        try:
            self._pdf.salvaSuFile(percorso)
            QMessageBox.information(self, "Ricevuta esportata", f"Ricevuta salvata in:\n{percorso}")
        except Exception as exc:
            QMessageBox.critical(self, "Errore esportazione", str(exc))
