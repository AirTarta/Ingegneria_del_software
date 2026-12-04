# Interfaccia del componente di persistenza IArchivio (stub preliminare).

from __future__ import annotations

from abc import ABC


# Contratto di accesso ai dati persistenti, alle transazioni e al backup SQLite.
# I metodi specifici di persistenza verranno definiti successivamente con Persistenza SQLite (palestra.sqlite).
class IArchivio(ABC):
    pass
