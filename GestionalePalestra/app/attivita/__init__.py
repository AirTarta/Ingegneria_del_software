"""Package Attivita': corsi, lezioni, prenotazioni, schede allenamento, turni e gestori."""

from app.attivita.models import (
    Corso,
    GiornoSettimana,
    Lezione,
    Prenotazione,
    SchedaAllenamento,
    StatoPrenotazione,
    Turno,
)
from app.attivita.services import (
    GestoreCorsiTurni,
    GestorePrenotazioni,
    GestoreSchede,
)

__all__ = [
    "GiornoSettimana",
    "StatoPrenotazione",
    "Corso",
    "Lezione",
    "Prenotazione",
    "SchedaAllenamento",
    "Turno",
    "GestoreCorsiTurni",
    "GestorePrenotazioni",
    "GestoreSchede",
]
