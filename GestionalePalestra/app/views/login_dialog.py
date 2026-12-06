# Finestra di dialogo di accesso e configurazione primo avvio caricata da login_dialog.ui (RF1, UC1).

from __future__ import annotations

from typing import Optional

from PyQt6 import uic
from PyQt6.QtWidgets import QDialog, QLineEdit, QMessageBox, QWidget

from app.utente.models import Amministratore
from app.views.styles import imposta_icona_pulsante, imposta_variante_pulsante, percorso_ui
from main import ContenitoreServizi


# Dialogo modale split-screen fedele al mockup Figma (caricato da app/views/ui/login_dialog.ui).
class LoginDialog(QDialog):
    # Carica il file .ui di Qt Designer e configura il passaggio tra primo avvio e login ordinario.
    def __init__(self, servizi: ContenitoreServizi, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._servizi = servizi
        uic.loadUi(percorso_ui("login_dialog.ui"), self)

        imposta_variante_pulsante(self.btnAccedi, "primary")
        imposta_variante_pulsante(self.btnCreaAdmin, "primary")
        imposta_icona_pulsante(self.btnMostraPassword, "eye.svg", 18)
        imposta_icona_pulsante(self.btnAccedi, "arrow.svg", 16)
        imposta_icona_pulsante(self.btnCreaAdmin, "arrow.svg", 16)

        self.btnMostraPassword.toggled.connect(self._toggle_visibilita_password)
        self.btnAccedi.clicked.connect(self._esegui_login)
        self.btnCreaAdmin.clicked.connect(self._esegui_primo_avvio)
        self.txtLoginPassword.returnPressed.connect(self._esegui_login)
        self.txtSetupPassword.returnPressed.connect(self._esegui_primo_avvio)

        if self._servizi.autenticazione.verificaPrimoAvvio():
            self._mostra_primo_avvio()
        else:
            self._mostra_login()

    # Mostra o nasconde in chiaro il campo password del modulo di login.
    def _toggle_visibilita_password(self, visibile: bool) -> None:
        modo = QLineEdit.EchoMode.Normal if visibile else QLineEdit.EchoMode.Password
        self.txtLoginPassword.setEchoMode(modo)

    # Attiva la pagina di configurazione del primo Amministratore (UC1 punti 3.1-3.3).
    def _mostra_primo_avvio(self) -> None:
        self.lblTitolo.setText("Primo avvio")
        self.lblSottotitolo.setText("Configura l'account Amministratore principale per iniziare.")
        self.stackedModuli.setCurrentWidget(self.pagePrimoAvvio)
        self.txtSetupNome.setFocus()

    # Attiva la pagina standard di autenticazione con username e password (UC1 punto 1).
    def _mostra_login(self) -> None:
        self.lblTitolo.setText("Bentornato")
        self.lblSottotitolo.setText("Inserisci le tue credenziali per continuare.")
        self.stackedModuli.setCurrentWidget(self.pageLogin)
        self.txtLoginUsername.setFocus()

    # Registra il primo Amministratore e rimanda alla schermata di login come da UC1 punto 3.4.
    def _esegui_primo_avvio(self) -> None:
        try:
            admin = Amministratore(
                nome=self.txtSetupNome.text(),
                cognome=self.txtSetupCognome.text(),
                email=self.txtSetupEmail.text(),
                telefono=self.txtSetupTelefono.text(),
            )
            username = self.txtSetupUsername.text()
            password = self.txtSetupPassword.text()
            self._servizi.autenticazione.configuraAmministratoreIniziale(admin, username, password)
            QMessageBox.information(
                self,
                "Configurazione completata",
                "Account Amministratore registrato con successo. Inserisci ora le credenziali per accedere.",
            )
            self.txtLoginUsername.setText(username.strip())
            self.txtLoginPassword.clear()
            self._mostra_login()
        except Exception as exc:
            QMessageBox.warning(self, "Dati non validi", str(exc))

    # Verifica le credenziali inserite e apre la sessione autenticata in caso di esito positivo.
    def _esegui_login(self) -> None:
        try:
            self._servizi.autenticazione.autentica(
                self.txtLoginUsername.text(),
                self.txtLoginPassword.text(),
            )
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, "Accesso negato", str(exc))
            self.txtLoginPassword.clear()
            self.txtLoginPassword.setFocus()
