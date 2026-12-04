"""Modelli di dominio del package Sistema (Cap. 5.1 - Figura 24)."""

from __future__ import annotations

from datetime import date, datetime
from enum import Enum

from app.utente.models import Cliente


class TipoAvviso(str, Enum):
    """Tipologie di notifiche/avvisi destinati ai clienti (RF22)."""

    GENERICO = "GENERICO"
    PROMEMORIA = "PROMEMORIA"
    SCADENZA = "SCADENZA"


class Esito(str, Enum):
    """Esiti di esecuzione di una copia di backup (RF23)."""

    COMPLETATO = "COMPLETATO"
    FALLITO = "FALLITO"


# Alias fedele al naming minuscolo presente nel diagramma UML (Figura 24)
esito = Esito


class Avviso:
    """Notifica generata dal sistema o dallo staff per informare un Cliente (RF22)."""

    def __init__(
        self,
        cliente: Cliente,
        tipo: TipoAvviso,
        oggetto: str,
        messaggio: str,
    ) -> None:
        if not isinstance(cliente, Cliente):
            raise ValueError("L'avviso deve essere associato a un profilo Cliente valido.")

        self._id: int = 0
        self._cliente: Cliente = cliente
        self._dataEmissione: date = date.today()
        self._oggetto: str = ""
        self._messaggio: str = ""
        self._statoLettura: bool = False
        self._tipo: TipoAvviso = tipo

        self.setTipo(tipo)
        self.setOggetto(oggetto)
        self.setMessaggio(messaggio)

    def segnaLetto(self) -> None:
        """Contrassegna l'avviso come letto dal destinatario."""
        self.setStatoLettura(True)

    def getId(self) -> int:
        return self._id

    def getCliente(self) -> Cliente:
        return self._cliente

    def getDataEmissione(self) -> date:
        return self._dataEmissione

    def getOggetto(self) -> str:
        return self._oggetto

    def getMessaggio(self) -> str:
        return self._messaggio

    def getStatoLettura(self) -> bool:
        return self._statoLettura

    def getTipo(self) -> TipoAvviso:
        return self._tipo

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo dell'avviso deve essere un intero non negativo.")
        self._id = id

    def setDataEmissione(self, dataEmissione: date) -> None:
        if not isinstance(dataEmissione, date):
            raise ValueError("La data di emissione deve essere un oggetto date valido.")
        self._dataEmissione = dataEmissione

    def setOggetto(self, oggetto: str) -> None:
        if not isinstance(oggetto, str) or not oggetto.strip():
            raise ValueError("L'oggetto dell'avviso e' obbligatorio.")
        self._oggetto = oggetto.strip()

    def setMessaggio(self, messaggio: str) -> None:
        if not isinstance(messaggio, str) or not messaggio.strip():
            raise ValueError("Il testo del messaggio dell'avviso e' obbligatorio.")
        self._messaggio = messaggio.strip()

    def setStatoLettura(self, statoLettura: bool) -> None:
        if not isinstance(statoLettura, bool):
            raise ValueError("Lo stato di lettura dell'avviso deve essere un valore booleano.")
        self._statoLettura = statoLettura

    def setTipo(self, tipo: TipoAvviso) -> None:
        if not isinstance(tipo, TipoAvviso):
            raise ValueError("Il tipo di avviso specificato non e' valido.")
        self._tipo = tipo


class CopiaBackup:
    """Metadati ed esito di una copia di sicurezza del database SQLite e degli allegati (RF23)."""

    def __init__(
        self,
        nomeFile: str,
        dataOraEsecuzione: datetime,
        dimensione: int,
        esito: Esito,
    ) -> None:
        self._id: int = 0
        self._nomeFile: str = ""
        self._dataOraEsecuzione: datetime = dataOraEsecuzione
        self._dimensione: int = 0
        self._esito: Esito = esito

        self.setNomeFile(nomeFile)
        self.setDataOraEsecuzione(dataOraEsecuzione)
        self.setDimensione(dimensione)
        self.setEsito(esito)

    def getId(self) -> int:
        return self._id

    def getNomeFile(self) -> str:
        return self._nomeFile

    def getDataOraEsecuzione(self) -> datetime:
        return self._dataOraEsecuzione

    def getDimensione(self) -> int:
        return self._dimensione

    def getEsito(self) -> Esito:
        return self._esito

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo della copia di backup deve essere un intero non negativo.")
        self._id = id

    def setNomeFile(self, nomeFile: str) -> None:
        if not isinstance(nomeFile, str) or not nomeFile.strip():
            raise ValueError("Il nome del file di backup e' obbligatorio.")
        self._nomeFile = nomeFile.strip()

    def setDataOraEsecuzione(self, dataOraEsecuzione: datetime) -> None:
        if not isinstance(dataOraEsecuzione, datetime):
            raise ValueError("La data e ora di esecuzione devono essere un oggetto datetime valido.")
        self._dataOraEsecuzione = dataOraEsecuzione

    def setDimensione(self, dimensione: int) -> None:
        if not isinstance(dimensione, int) or isinstance(dimensione, bool) or dimensione < 0:
            raise ValueError("La dimensione del file di backup non puo' essere negativa.")
        self._dimensione = dimensione

    def setEsito(self, esito_val: Esito) -> None:
        if not isinstance(esito_val, Esito):
            raise ValueError("L'esito del backup specificato non e' valido.")
        self._esito = esito_val
