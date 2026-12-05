# Finestra di dialogo per Login e configurazione iniziale al primo avvio (RF1, UC1, Figura 31).

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.utente.models import Amministratore
from main import ContenitoreServizi


# Dialog modale che gestisce sia il primo avvio (creazione admin) sia il login ordinario (UC1).
class LoginDialog(QDialog):
    # Inizializza il dialogo di accesso adattandolo al primo avvio (setup admin) o al login standard.
    def __init__(self, servizi: ContenitoreServizi, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._servizi = servizi
        self.setWindowTitle("Gestionale Palestra - Accesso")
        self.setMinimumWidth(380)

        self._layout = QVBoxLayout(self)
        self._titolo = QLabel(self)
        self._titolo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._titolo.setStyleSheet("font-size: 16px; font-weight: bold; margin-bottom: 8px;")
        self._layout.addWidget(self._titolo)

        # Contenitore dinamico per passare dalla configurazione iniziale alla schermata di login (UC1 punto 3.4).
        self._contenitore: Optional[QWidget] = None

        if self._servizi.autenticazione.verificaPrimoAvvio():
            self._costruisci_primo_avvio()
        else:
            self._costruisci_login()

    # Rimuove l'eventuale form precedente prima di montare la nuova vista.
    def _imposta_contenitore(self, widget: QWidget) -> None:
        if self._contenitore is not None:
            self._layout.removeWidget(self._contenitore)
            self._contenitore.deleteLater()
        self._contenitore = widget
        self._layout.addWidget(widget)
        self.adjustSize()

    # Costruisce il modulo di primo avvio per registrare il primo Amministratore (UC1 punti 3.1-3.3).
    def _costruisci_primo_avvio(self) -> None:
        self._titolo.setText("Primo Avvio - Configura Amministratore")
        contenitore = QWidget(self)
        box = QVBoxLayout(contenitore)
        box.setContentsMargins(0, 0, 0, 0)
        form = QFormLayout()

        self._nome = QLineEdit(contenitore)
        self._cognome = QLineEdit(contenitore)
        self._email = QLineEdit(contenitore)
        self._telefono = QLineEdit(contenitore)
        self._username = QLineEdit(contenitore)
        self._password = QLineEdit(contenitore)
        self._password.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Nome:", self._nome)
        form.addRow("Cognome:", self._cognome)
        form.addRow("Email:", self._email)
        form.addRow("Telefono:", self._telefono)
        form.addRow("Username:", self._username)
        form.addRow("Password:", self._password)
        box.addLayout(form)

        btn = QPushButton("Crea Amministratore", contenitore)
        btn.setDefault(True)
        btn.clicked.connect(self._esegui_primo_avvio)
        box.addWidget(btn)
        self._imposta_contenitore(contenitore)

    # Costruisce la schermata standard di autenticazione tramite username e password (UC1 punto 1).
    def _costruisci_login(self) -> None:
        self._titolo.setText("Accesso al Gestionale Palestra")
        contenitore = QWidget(self)
        box = QVBoxLayout(contenitore)
        box.setContentsMargins(0, 0, 0, 0)
        form = QFormLayout()

        self._username = QLineEdit(contenitore)
        self._password = QLineEdit(contenitore)
        self._password.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Username:", self._username)
        form.addRow("Password:", self._password)
        box.addLayout(form)

        btn = QPushButton("Accedi", contenitore)
        btn.setDefault(True)
        btn.clicked.connect(self._esegui_login)
        box.addWidget(btn)
        self._imposta_contenitore(contenitore)
        self._username.setFocus()

    # Salva l'account Amministratore principale e rimanda alla schermata di login come da UC1 punto 3.4.
    def _esegui_primo_avvio(self) -> None:
        try:
            admin = Amministratore(
                nome=self._nome.text(),
                cognome=self._cognome.text(),
                email=self._email.text(),
                telefono=self._telefono.text(),
            )
            username = self._username.text()
            password = self._password.text()
            self._servizi.autenticazione.configuraAmministratoreIniziale(admin, username, password)
            QMessageBox.information(
                self,
                "Configurazione completata",
                "Account Amministratore registrato con successo. Inserisci ora le credenziali per accedere.",
            )
            self._costruisci_login()
        except Exception as exc:
            QMessageBox.warning(self, "Dati non validi", str(exc))

    # Verifica le credenziali tramite GestoreAutenticazione e avvia la sessione in caso di successo.
    def _esegui_login(self) -> None:
        try:
            self._servizi.autenticazione.autentica(
                self._username.text(),
                self._password.text(),
            )
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, "Accesso negato", str(exc))
            self._password.clear()
            self._password.setFocus()