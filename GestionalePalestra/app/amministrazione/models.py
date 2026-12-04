"""Modelli di dominio del package Amministrazione (Cap. 5.1 - Figura 23)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum
from typing import Optional

from app.utente.models import Cliente


class StatoAbbonamento(str, Enum):
    """Stati del ciclo di vita di un Abbonamento (RF9, RF10, RF21)."""

    ATTIVO = "ATTIVO"
    SCADUTO = "SCADUTO"
    SOSPESO = "SOSPESO"
    ANNULLATO = "ANNULLATO"


class StatoPagamento(str, Enum):
    """Esiti possibili di una transazione di pagamento (RF12, Figura 27)."""

    COMPLETATO = "COMPLETATO"
    FALLITO = "FALLITO"
    IN_ATTESA = "IN_ATTESA"


@dataclass(frozen=True)
class PDF:
    """Rappresentazione in memoria della ricevuta fiscale generata dinamicamente (RF8).

    Non viene duplicata nel database; puo' essere visualizzata a schermo (HTML/testo)
    o esportata/stampata su file PDF tramite i bytes standard o QPdfWriter di PyQt6.
    """

    idPagamento: int
    nomeFile: str
    testoHtml: str
    contenuto: bytes

    @classmethod
    def generaRicevuta(cls, pagamento: Pagamento) -> PDF:
        """Compone dinamicamente layout HTML e flusso binario PDF-1.4 della ricevuta fiscale."""
        if not pagamento.incassoConfermato():
            raise ValueError("Impossibile generare la ricevuta per un pagamento non completato.")

        cliente = pagamento.getCliente()
        nominativo = f"{cliente.getNome()} {cliente.getCognome()}"
        data_str = pagamento.getDataPagamento().strftime("%d/%m/%Y")
        importo_str = f"{pagamento.getImporto():.2f} EUR"
        id_pag = pagamento.getId()

        html = (
            "<html><body style='font-family: Arial, sans-serif; padding: 24px;'>"
            f"<h2>RICEVUTA DI PAGAMENTO N. {id_pag}</h2>"
            "<hr/>"
            f"<p><b>Data emissione:</b> {data_str}</p>"
            f"<p><b>Cliente:</b> {nominativo} ({cliente.getEmail()})</p>"
            f"<p><b>Causale:</b> {pagamento.getCausale()}</p>"
            f"<p><b>Metodo di pagamento:</b> {pagamento.getMetodoPagamento()}</p>"
            f"<h3>Importo corrisposto: {importo_str}</h3>"
            "</body></html>"
        )

        righe = [
            f"RICEVUTA DI PAGAMENTO N. {id_pag}",
            f"Data: {data_str}",
            f"Cliente: {nominativo}",
            f"Email: {cliente.getEmail()}",
            f"Causale: {pagamento.getCausale()}",
            f"Metodo di pagamento: {pagamento.getMetodoPagamento()}",
            f"Importo: {importo_str}",
        ]
        pdf_bytes = cls._costruisci_pdf_minimale(righe)
        return cls(
            idPagamento=id_pag,
            nomeFile=f"ricevuta_{id_pag}.pdf",
            testoHtml=html,
            contenuto=pdf_bytes,
        )

    def salvaSuFile(self, percorso: str) -> None:
        """Esporta la ricevuta su disco (usa QPdfWriter se PyQt6 e' attivo, altrimenti i byte PDF nativi)."""
        try:
            from PyQt6.QtGui import QPdfWriter, QTextDocument  # type: ignore[import-not-found]
            from PyQt6.QtWidgets import QApplication  # type: ignore[import-not-found]

            if QApplication.instance() is not None:
                writer = QPdfWriter(percorso)
                doc = QTextDocument()
                doc.setHtml(self.testoHtml)
                doc.print(writer)
                return
        except ImportError:
            pass

        with open(percorso, "wb") as file_out:
            file_out.write(self.contenuto)

    @staticmethod
    def _costruisci_pdf_minimale(righe: list[str]) -> bytes:
        """Genera un documento PDF 1.4 valido usando esclusivamente la libreria standard Python."""
        comandi_testo = ["BT", "/F1 12 Tf", "50 760 Td", "18 TL"]
        for indice, riga in enumerate(righe):
            testo_sicuro = (
                riga.encode("latin-1", errors="replace")
                .decode("latin-1")
                .replace("\\", "\\\\")
                .replace("(", "\\(")
                .replace(")", "\\)")
            )
            if indice == 0:
                comandi_testo.append(f"({testo_sicuro}) Tj")
            else:
                comandi_testo.append(f"T* ({testo_sicuro}) Tj")
        comandi_testo.append("ET")
        stream_bytes = "\n".join(comandi_testo).encode("latin-1")

        oggetti = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            (
                b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
                b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >> endobj\n"
            ),
            b"4 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
            f"5 0 obj << /Length {len(stream_bytes)} >> stream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream endobj\n",
        ]

        buffer = bytearray(b"%PDF-1.4\n")
        offsets: list[int] = []
        for obj in oggetti:
            offsets.append(len(buffer))
            buffer.extend(obj)

        xref_pos = len(buffer)
        buffer.extend(f"xref\n0 {len(oggetti) + 1}\n".encode("ascii"))
        buffer.extend(b"0000000000 65535 f \n")
        for off in offsets:
            buffer.extend(f"{off:010d} 00000 n \n".encode("ascii"))
        buffer.extend(
            f"trailer << /Size {len(oggetti) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
                "ascii"
            )
        )
        return bytes(buffer)


class TipologiaAbbonamento:
    """Tipologia di abbonamento a catalogo della palestra (RF5)."""

    def __init__(self, nomeTipologia: str, durataGiorni: int, prezzo: float) -> None:
        self._id: int = 0
        self._nomeTipologia: str = ""
        self._durataGiorni: int = 1
        self._prezzo: float = 0.0

        self.setNomeTipologia(nomeTipologia)
        self.setDurataGiorni(durataGiorni)
        self.setPrezzo(prezzo)

    def calcolaScadenza(self, dataInizio: date) -> date:
        """Calcola la data di scadenza a partire dalla data di inizio sommando la durata in giorni."""
        if not isinstance(dataInizio, date):
            raise ValueError("La data di inizio deve essere un oggetto date valido.")
        return dataInizio + timedelta(days=self._durataGiorni)

    def getId(self) -> int:
        return self._id

    def getNomeTipologia(self) -> str:
        return self._nomeTipologia

    def getDurataGiorni(self) -> int:
        return self._durataGiorni

    def getPrezzo(self) -> float:
        return self._prezzo

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero non negativo.")
        self._id = id

    def setNomeTipologia(self, nomeTipologia: str) -> None:
        if not isinstance(nomeTipologia, str) or not nomeTipologia.strip():
            raise ValueError("Il nome della tipologia di abbonamento e' obbligatorio.")
        self._nomeTipologia = nomeTipologia.strip()

    def setDurataGiorni(self, durataGiorni: int) -> None:
        if not isinstance(durataGiorni, int) or isinstance(durataGiorni, bool) or durataGiorni <= 0:
            raise ValueError("La durata in giorni della tipologia deve essere un intero positivo.")
        self._durataGiorni = durataGiorni

    def setPrezzo(self, prezzo: float) -> None:
        if not isinstance(prezzo, (int, float)) or isinstance(prezzo, bool) or float(prezzo) < 0.0:
            raise ValueError("Il prezzo della tipologia non puo' essere negativo.")
        self._prezzo = float(prezzo)


class Abbonamento:
    """Sottoscrizione temporale associata a un Cliente e a una TipologiaAbbonamento (RF9, RF10, RF11)."""

    _TRANSIZIONI_AMMESSE: dict[StatoAbbonamento, set[StatoAbbonamento]] = {
        StatoAbbonamento.ATTIVO: {
            StatoAbbonamento.ATTIVO,
            StatoAbbonamento.SOSPESO,
            StatoAbbonamento.SCADUTO,
            StatoAbbonamento.ANNULLATO,
        },
        StatoAbbonamento.SOSPESO: {
            StatoAbbonamento.SOSPESO,
            StatoAbbonamento.ATTIVO,
            StatoAbbonamento.SCADUTO,
            StatoAbbonamento.ANNULLATO,
        },
        StatoAbbonamento.SCADUTO: {
            StatoAbbonamento.SCADUTO,
            StatoAbbonamento.ATTIVO,
            StatoAbbonamento.ANNULLATO,
        },
        StatoAbbonamento.ANNULLATO: {
            StatoAbbonamento.ANNULLATO,
        },
    }

    def __init__(
        self,
        cliente: Cliente,
        tipologia: TipologiaAbbonamento,
        dataInizio: date,
    ) -> None:
        if not isinstance(cliente, Cliente):
            raise ValueError("L'abbonamento richiede un profilo Cliente valido.")
        if not isinstance(tipologia, TipologiaAbbonamento):
            raise ValueError("L'abbonamento richiede una TipologiaAbbonamento valida.")
        if not isinstance(dataInizio, date):
            raise ValueError("La data di inizio deve essere un oggetto date valido.")

        self._id: int = 0
        self._cliente: Cliente = cliente
        self._tipologia: TipologiaAbbonamento = tipologia
        self._dataInizio: date = dataInizio
        self._dataScadenza: date = tipologia.calcolaScadenza(dataInizio)
        self._stato: StatoAbbonamento = StatoAbbonamento.ATTIVO

    def aggiornaStato(self, stato: StatoAbbonamento) -> None:
        """Aggiorna lo stato dell'abbonamento consentendo soltanto le transizioni ammesse."""
        if not isinstance(stato, StatoAbbonamento):
            raise ValueError("Lo stato dell'abbonamento specificato non e' valido.")
        ammesse = self._TRANSIZIONI_AMMESSE.get(self._stato, set())
        if stato not in ammesse:
            raise ValueError(
                f"Transizione di stato non ammessa per l'abbonamento: da {self._stato.value} a {stato.value}."
            )
        self.setStato(stato)

    def prorogaScadenza(self, nuovaScadenza: date) -> None:
        """Posticipa o ricalcola la data di scadenza verificando che non preceda la data di inizio."""
        if not isinstance(nuovaScadenza, date):
            raise ValueError("La nuova scadenza deve essere un oggetto date valido.")
        if self._stato == StatoAbbonamento.ANNULLATO:
            raise ValueError("Impossibile modificare la scadenza di un abbonamento annullato.")
        if nuovaScadenza < self._dataInizio:
            raise ValueError("La nuova data di scadenza non puo' precedere la data di inizio.")
        self.setDataScadenza(nuovaScadenza)

    def validoAl(self, al: date) -> bool:
        """Restituisce True se lo stato registrato e' ATTIVO e dataInizio <= al <= dataScadenza."""
        if not isinstance(al, date):
            raise ValueError("La data di verifica deve essere un oggetto date valido.")
        return self._stato == StatoAbbonamento.ATTIVO and self._dataInizio <= al <= self._dataScadenza

    def getId(self) -> int:
        return self._id

    def getCliente(self) -> Cliente:
        return self._cliente

    def getTipologia(self) -> TipologiaAbbonamento:
        return self._tipologia

    def getDataInizio(self) -> date:
        return self._dataInizio

    def getDataScadenza(self) -> date:
        return self._dataScadenza

    def getStato(self) -> StatoAbbonamento:
        return self._stato

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero non negativo.")
        self._id = id

    def setTipologia(self, tipologia: TipologiaAbbonamento) -> None:
        if not isinstance(tipologia, TipologiaAbbonamento):
            raise ValueError("La tipologia di abbonamento non e' valida.")
        self._tipologia = tipologia

    def setDataInizio(self, dataInizio: date) -> None:
        if not isinstance(dataInizio, date):
            raise ValueError("La data di inizio deve essere un oggetto date valido.")
        if hasattr(self, "_dataScadenza") and self._dataScadenza < dataInizio:
            raise ValueError("La data di inizio non puo' essere successiva alla data di scadenza.")
        self._dataInizio = dataInizio

    def setDataScadenza(self, dataScadenza: date) -> None:
        if not isinstance(dataScadenza, date):
            raise ValueError("La data di scadenza deve essere un oggetto date valido.")
        if dataScadenza < self._dataInizio:
            raise ValueError("La data di scadenza non puo' precedere la data di inizio.")
        self._dataScadenza = dataScadenza

    def setStato(self, stato: StatoAbbonamento) -> None:
        if not isinstance(stato, StatoAbbonamento):
            raise ValueError("Lo stato dell'abbonamento non e' valido.")
        self._stato = stato


class Sospensione:
    """Periodo di congelamento temporaneo associato a un Abbonamento (RF9, RF21)."""

    CAUSALE_CERTIFICATO_SCADUTO = "CERTIFICATO_MEDICO_SCADUTO"

    def __init__(
        self,
        abbonamento: Abbonamento,
        dataInizio: date,
        dataFine: date,
        causale: str,
    ) -> None:
        if not isinstance(abbonamento, Abbonamento):
            raise ValueError("La sospensione deve essere associata a un Abbonamento valido.")
        if not isinstance(dataInizio, date) or not isinstance(dataFine, date):
            raise ValueError("Le date di inizio e fine sospensione devono essere oggetti date validi.")

        self._id: int = 0
        self._abbonamento: Abbonamento = abbonamento
        self._dataInizio: date = dataInizio
        self._dataFine: date = dataFine
        self._causale: str = ""

        if not self.periodoValido():
            raise ValueError("La data di fine sospensione non puo' precedere la data di inizio.")
        self.setCausale(causale)

    def periodoValido(self) -> bool:
        """Verifica che la data di fine sospensione non preceda la data di inizio."""
        return isinstance(self._dataInizio, date) and isinstance(self._dataFine, date) and (
            self._dataFine >= self._dataInizio
        )

    def durataGiorni(self) -> int:
        """Restituisce il numero di giorni compresi nel periodo di sospensione."""
        return (self._dataFine - self._dataInizio).days + 1

    def getId(self) -> int:
        return self._id

    def getAbbonamento(self) -> Abbonamento:
        return self._abbonamento

    def getDataInizio(self) -> date:
        return self._dataInizio

    def getDataFine(self) -> date:
        return self._dataFine

    def getCausale(self) -> str:
        return self._causale

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo della sospensione deve essere un intero non negativo.")
        self._id = id

    def setDataInizio(self, dataInizio: date) -> None:
        if not isinstance(dataInizio, date):
            raise ValueError("La data di inizio sospensione non e' valida.")
        if hasattr(self, "_dataFine") and self._dataFine < dataInizio:
            raise ValueError("La data di inizio non puo' superare la data di fine sospensione.")
        self._dataInizio = dataInizio

    def setDataFine(self, dataFine: date) -> None:
        if not isinstance(dataFine, date):
            raise ValueError("La data di fine sospensione non e' valida.")
        if dataFine < self._dataInizio:
            raise ValueError("La data di fine sospensione non puo' precedere la data di inizio.")
        self._dataFine = dataFine

    def setCausale(self, causale: str) -> None:
        if not isinstance(causale, str) or not causale.strip():
            raise ValueError("La causale della sospensione e' obbligatoria.")
        self._causale = causale.strip()


class Pagamento:
    """Transazione di pagamento effettuata da un Cliente (RF12, RF19, Figura 27)."""

    def __init__(
        self,
        cliente: Cliente,
        importo: float,
        metodoPagamento: str,
        causale: str,
        dataPagamento: date,
        esito: StatoPagamento = StatoPagamento.IN_ATTESA,
        abbonamento: Optional[Abbonamento] = None,
    ) -> None:
        self._id: int = 0
        self._cliente: Cliente = cliente
        self._abbonamento: Optional[Abbonamento] = None
        self._importo: float = 0.0
        self._metodoPagamento: str = ""
        self._causale: str = ""
        self._dataPagamento: date = dataPagamento
        self._esito: StatoPagamento = esito

        self.setCliente(cliente)
        self.setImporto(importo)
        self.setMetodoPagamento(metodoPagamento)
        self.setCausale(causale)
        self.setDataPagamento(dataPagamento)
        self.setEsito(esito)
        self.setAbbonamento(abbonamento)

    def incassoConfermato(self) -> bool:
        """Restituisce True solo se la transazione si trova nello stato COMPLETATO."""
        return self._esito == StatoPagamento.COMPLETATO

    def registraEsito(self, esito: StatoPagamento) -> None:
        """Aggiorna l'esito del pagamento secondo la macchina a stati (Figura 27)."""
        if not isinstance(esito, StatoPagamento):
            raise ValueError("Lo stato del pagamento specificato non e' valido.")
        if self._esito == StatoPagamento.COMPLETATO and esito != StatoPagamento.COMPLETATO:
            raise ValueError("Un pagamento gia' completato non puo' cambiare stato.")
        self.setEsito(esito)

    def getId(self) -> int:
        return self._id

    def getCliente(self) -> Cliente:
        return self._cliente

    def getAbbonamento(self) -> Optional[Abbonamento]:
        return self._abbonamento

    def getImporto(self) -> float:
        return self._importo

    def getMetodoPagamento(self) -> str:
        return self._metodoPagamento

    def getCausale(self) -> str:
        return self._causale

    def getDataPagamento(self) -> date:
        return self._dataPagamento

    def getEsito(self) -> StatoPagamento:
        return self._esito

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo del pagamento deve essere un intero non negativo.")
        self._id = id

    def setCliente(self, cliente: Cliente) -> None:
        if not isinstance(cliente, Cliente):
            raise ValueError("Il pagamento richiede un profilo Cliente valido.")
        self._cliente = cliente

    def setAbbonamento(self, abbonamento: Optional[Abbonamento]) -> None:
        if abbonamento is not None and not isinstance(abbonamento, Abbonamento):
            raise ValueError("Il riferimento all'abbonamento non e' valido.")
        self._abbonamento = abbonamento

    def setImporto(self, importo: float) -> None:
        if not isinstance(importo, (int, float)) or isinstance(importo, bool) or float(importo) <= 0.0:
            raise ValueError("L'importo del pagamento deve essere un numero strettamente positivo.")
        self._importo = float(importo)

    def setMetodoPagamento(self, metodoPagamento: str) -> None:
        if not isinstance(metodoPagamento, str) or not metodoPagamento.strip():
            raise ValueError("Il metodo di pagamento e' obbligatorio.")
        self._metodoPagamento = metodoPagamento.strip()

    def setCausale(self, causale: str) -> None:
        if not isinstance(causale, str) or not causale.strip():
            raise ValueError("La causale del pagamento e' obbligatoria.")
        self._causale = causale.strip()

    def setDataPagamento(self, dataPagamento: date) -> None:
        if not isinstance(dataPagamento, date):
            raise ValueError("La data di pagamento deve essere un oggetto date valido.")
        self._dataPagamento = dataPagamento

    def setEsito(self, esito: StatoPagamento) -> None:
        if not isinstance(esito, StatoPagamento):
            raise ValueError("Lo stato del pagamento non e' valido.")
        self._esito = esito
