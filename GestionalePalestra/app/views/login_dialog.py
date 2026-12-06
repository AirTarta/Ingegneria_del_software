# Finestra di dialogo per Login e configurazione iniziale al primo avvio (RF1, UC1, Figura 31).

from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFormLayout,
    QFrame,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.utente.models import Amministratore
from app.views.styles import imposta_variante_pulsante
from main import ContenitoreServizi


# Dialog modale che gestisce sia il primo avvio (creazione admin) sia il login ordinario (UC1).
class LoginDialog(QDialog):
    # Inizializza il dialogo di accesso adattandolo al primo avvio (setup admin) o al login standard.
    def __init__(self, servizi: ContenitoreServizi, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._servizi = servizi
        self.setWindowTitle("Gestionale Palestra - Accesso")
        self.setMinimumWidth(420)

        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(18, 18, 18, 18)
        self._layout.setSpacing(14)

        banner = QFrame(self)
        banner.setObjectName("LoginBanner")
        banner_layout = QVBoxLayout(banner)
        banner_layout.setContentsMargins(18, 16, 18, 16)
        banner_layout.setSpacing(4)

        self._titolo = QLabel(banner)
        self._titolo.setObjectName("LoginTitle")
        self._titolo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._sottotitolo = QLabel("Sistema gestionale desktop per palestre", banner)
        self._sottotitolo.setObjectName("LoginSubtitle")
        self._sottotitolo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        banner_layout.addWidget(self._titolo)
        banner_layout.addWidget(self._sottotitolo)
        self._layout.addWidget(banner)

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
        self._titolo.setText("Configurazione Primo Avvio")
        self._sottotitolo.setText("Crea l'account Amministratore principale del sistema")
        contenitore = QFrame(self)
        contenitore.setObjectName("LoginCard")
        box = QVBoxLayout(contenitore)
        box.setContentsMargins(18, 18, 18, 18)
        box.setSpacing(12)
        form = QFormLayout()
        form.setSpacing(10)

        self._nome = QLineEdit(contenitore)
        self._nome.setPlaceholderText("Es. Mario")
        self._cognome = QLineEdit(contenitore)
        self._cognome.setPlaceholderText("Es. Rossi")
        self._email = QLineEdit(contenitore)
        self._email.setPlaceholderText("admin@palestra.it")
        self._telefono = QLineEdit(contenitore)
        self._telefono.setPlaceholderText("3331234567")
        self._username = QLineEdit(contenitore)
        self._username.setPlaceholderText("admin")
        self._password = QLineEdit(contenitore)
        self._password.setPlaceholderText("Minimo 8 caratteri")
        self._password.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Nome:", self._nome)
        form.addRow("Cognome:", self._cognome)
        form.addRow("Email:", self._email)
        form.addRow("Telefono:", self._telefono)
        form.addRow("Username:", self._username)
        form.addRow("Password:", self._password)
        box.addLayout(form)

        btn = QPushButton("Crea Amministratore", contenitore)
        imposta_variante_pulsante(btn, "primary")
        btn.setMinimumHeight(36)
        btn.setDefault(True)
        btn.clicked.connect(self._esegui_primo_avvio)
        box.addWidget(btn)
        self._imposta_contenitore(contenitore)

    # Costruisce la schermata standard di autenticazione tramite username e password (UC1 punto 1).
    def _costruisci_login(self) -> None:
        self._titolo.setText("Gestionale Palestra")
        self._sottotitolo.setText("Accedi con le tue credenziali personali")
        contenitore = QFrame(self)
        contenitore.setObjectName("LoginCard")
        box = QVBoxLayout(contenitore)
        box.setContentsMargins(18, 18, 18, 18)
        box.setSpacing(12)
        form = QFormLayout()
        form.setSpacing(10)

        self._username = QLineEdit(contenitore)
        self._username.setPlaceholderText("Inserisci username")
        self._password = QLineEdit(contenitore)
        self._password.setPlaceholderText("Inserisci password")
        self._password.setEchoMode(QLineEdit.EchoMode.Password)

        form.addRow("Username:", self._username)
        form.addRow("Password:", self._password)
        box.addLayout(form)

        btn = QPushButton("Accedi", contenitore)
        imposta_variante_pulsante(btn, "primary")
        btn.setMinimumHeight(36)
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