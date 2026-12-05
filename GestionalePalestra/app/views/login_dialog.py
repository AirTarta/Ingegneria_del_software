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


class LoginDialog(QDialog):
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

        if self._servizi.autenticazione.verificaPrimoAvvio():
            self._costruisci_primo_avvio()
        else:
            self._costruisci_login()

    def _costruisci_primo_avvio(self) -> None:
        self._titolo.setText("Primo Avvio - Configura Amministratore")
        form = QFormLayout()

        self._nome = QLineEdit(self)
        self._cognome = QLineEdit(self)
        self._email = QLineEdit(self)
        self._telefono = QLineEdit(self)
        self._username = QLineEdit(self)
        self._password = QLineEdit(self)
        self._password.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Nome:", self._nome)
        form.addRow("Cognome:", self._cognome)
        form.addRow("Email:", self._email)
        form.addRow("Telefono:", self._telefono)
        form.addRow("Username:", self._username)
        form.addRow("Password:", self._password)
        self._layout.addLayout(form)

        btn = QPushButton("Crea Amministratore e Accedi", self)
        btn.clicked.connect(self._esegui_primo_avvio)
        self._layout.addWidget(btn)

    def _costruisci_login(self) -> None:
        self._titolo.setText("Accesso al Gestionale Palestra")
        form = QFormLayout()

        self._username = QLineEdit(self)
        self._password = QLineEdit(self)
        self._password.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Username:", self._username)
        form.addRow("Password:", self._password)
        self._layout.addLayout(form)

        btn = QPushButton("Accedi", self)
        btn.setDefault(True)
        btn.clicked.connect(self._esegui_login)
        self._layout.addWidget(btn)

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
            self._servizi.autenticazione.autentica(username, password)
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, "Dati non validi", str(exc))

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
