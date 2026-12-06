# Finestra di dialogo per visualizzazione, stampa ed esportazione PDF della ricevuta fiscale (RF8, UC8).

from __future__ import annotations

from typing import Optional

from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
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
from app.views.styles import imposta_variante_pulsante


# Dialog di anteprima della ricevuta generata dinamicamente senza duplicati nel database (RF8, UC8).
class RicevutaDialog(QDialog):
    # Inizializza il dialogo di anteprima della ricevuta PDF con pulsanti di stampa ed esportazione.
    def __init__(self, pdf: PDF, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._pdf = pdf
        self.setWindowTitle(f"Ricevuta di Pagamento - {pdf.nomeFile}")
        self.resize(560, 440)

        layout = QVBoxLayout(self)
        self._browser = QTextBrowser(self)
        self._browser.setStyleSheet(
            "QTextBrowser { background-color: #FFFFFF; color: #182F2A; border: 1px solid #DFE7E3; border-radius: 8px; padding: 14px; }"
        )
        html_chiaro = (
            "<div style='background-color: #FFFFFF; color: #182F2A; font-family: Segoe UI, Arial, sans-serif;'>"
            f"{pdf.testoHtml}"
            "</div>"
        )
        self._browser.setHtml(html_chiaro)
        layout.addWidget(self._browser)

        btn_row = QHBoxLayout()
        btn_stampa = QPushButton("Stampa...", self)
        btn_stampa.clicked.connect(self._stampa_ricevuta)
        btn_esporta = QPushButton("Esporta PDF...", self)
        imposta_variante_pulsante(btn_esporta, "primary")
        btn_esporta.clicked.connect(self._esporta_pdf)
        btn_chiudi = QPushButton("Chiudi", self)
        btn_chiudi.clicked.connect(self.accept)
        btn_row.addStretch()
        btn_row.addWidget(btn_stampa)
        btn_row.addWidget(btn_esporta)
        btn_row.addWidget(btn_chiudi)
        layout.addLayout(btn_row)

    # Invia la ricevuta a una stampante fisica o virtuale tramite QPrintDialog (UC8 punto 4).
    def _stampa_ricevuta(self) -> None:
        try:
            printer = QPrinter(QPrinter.PrinterMode.HighResolution)
            dlg = QPrintDialog(printer, self)
            dlg.setWindowTitle("Stampa Ricevuta di Pagamento")
            if dlg.exec() == QDialog.DialogCode.Accepted:
                self._browser.print(printer)
        except Exception as exc:
            QMessageBox.critical(self, "Errore stampa", str(exc))

    # Esporta la ricevuta in un file PDF sul percorso scelto dall'utente.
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