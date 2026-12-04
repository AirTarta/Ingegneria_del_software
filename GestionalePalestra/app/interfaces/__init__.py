"""Esportazione unificata di tutte le interfacce architetturali dei componenti."""

from app.interfaces.amministrazione_interfaces import (
    IAbbonamenti,
    IConsultazioneIncassi,
    IPagamenti,
    IScadenzeAbbonamenti,
)
from app.interfaces.attivita_interfaces import (
    IConsultazioneOccupazione,
    ICorsiTurni,
    IPrenotazioni,
    ISchede,
)
from app.interfaces.i_archivio import IArchivio
from app.interfaces.sistema_interfaces import IBackup, IStatistiche
from app.interfaces.utente_interfaces import (
    IAnagrafica,
    IAutenticazione,
    ICertificati,
    IConsultazioneProfili,
)

__all__ = [
    "IArchivio",
    "IAutenticazione",
    "IAnagrafica",
    "IConsultazioneProfili",
    "ICertificati",
    "IAbbonamenti",
    "IScadenzeAbbonamenti",
    "IPagamenti",
    "IConsultazioneIncassi",
    "ICorsiTurni",
    "IPrenotazioni",
    "IConsultazioneOccupazione",
    "ISchede",
    "IBackup",
    "IStatistiche",
]
