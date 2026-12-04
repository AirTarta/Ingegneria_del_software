"""Interfaccia del componente di persistenza IArchivio (stub preliminare)."""

from __future__ import annotations

from abc import ABC


class IArchivio(ABC):
    """Contratto di accesso ai dati persistenti, alle transazioni e al backup SQLite.

    Nota: I metodi specifici di persistenza verranno definiti e implementati
    nella fase successiva insieme al componente Persistenza SQLite (palestra.sqlite).
    """
