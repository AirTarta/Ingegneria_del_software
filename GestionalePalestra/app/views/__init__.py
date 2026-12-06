# Package Interfaccia Grafica PyQt6 (Step 3).
# Ospita le finestre, tabelle e dialoghi in lingua italiana (RNF3, RNF5)
# per i tre ruoli: Amministratore, Allenatore e Cliente.

from app.views.admin_window import AdminWindow
from app.views.allenatore_window import AllenatoreWindow
from app.views.cliente_window import ClienteWindow
from app.views.login_dialog import LoginDialog
from app.views.profilo_widget import ProfiloWidget
from app.views.ricevuta_dialog import RicevutaDialog
from app.views.styles import TEMA_GLOBALE_QSS

__all__ = [
    "AdminWindow",
    "AllenatoreWindow",
    "ClienteWindow",
    "LoginDialog",
    "ProfiloWidget",
    "RicevutaDialog",
    "TEMA_GLOBALE_QSS",
]
