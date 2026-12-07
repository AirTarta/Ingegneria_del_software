# Implementazione SQLite di IArchivio per il database locale palestra.sqlite (Cap. 5.4, Cap. 6.2).

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, time
from typing import Any, Iterator, Mapping, Optional

from app.amministrazione.models import (
    Abbonamento,
    Pagamento,
    Sospensione,
    StatoAbbonamento,
    StatoPagamento,
    TipologiaAbbonamento,
)
from app.attivita.models import (
    Corso,
    GiornoSettimana,
    Lezione,
    Prenotazione,
    SchedaAllenamento,
    StatoPrenotazione,
    Turno,
)
from app.interfaces.i_archivio import IArchivio
from app.sistema.models import Avviso, CopiaBackup, Esito, TipoAvviso
from app.utente.models import (
    Account,
    Allenatore,
    Amministratore,
    Cliente,
    DocumentoCliente,
    RuoloUtente,
    Utilizzatore,
)


# Implementazione locale su SQLite dell'interfaccia IArchivio (RNF2, schema Cap. 5.5).
class ArchivioSQLite(IArchivio):

    # Apre il database SQLite sul percorso indicato e inizializza lo schema relazionale se assente.
    def __init__(self, percorso_db: str) -> None:
        if not isinstance(percorso_db, str) or not percorso_db.strip():
            raise ValueError("Il percorso del database SQLite e' obbligatorio.")
        self._percorso_db = os.path.abspath(percorso_db)
        os.makedirs(os.path.dirname(self._percorso_db), exist_ok=True)
        self._conn = self._apri_connessione()
        self._tx_depth = 0
        self._inizializza_schema()

    # Crea una connessione SQLite con row_factory dict-like e vincoli di chiave esterna attivi.
    def _apri_connessione(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._percorso_db, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    # Chiude la connessione aperta verso il database SQLite.
    def chiudi(self) -> None:
        if self._conn is not None:
            self._conn.close()

    @property
    # Restituisce il percorso su disco del file database attivo.
    def percorso_db(self) -> str:
        return self._percorso_db

    # Crea tutte le tabelle e gli indici del database gestionale in modo idempotente.
    def _inizializza_schema(self) -> None:
        with self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS Utilizzatore (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    cognome TEXT NOT NULL,
                    email TEXT NOT NULL COLLATE NOCASE UNIQUE,
                    telefono TEXT NOT NULL,
                    dataRegistrazione TEXT NOT NULL,
                    ruolo TEXT NOT NULL CHECK(ruolo IN ('AMMINISTRATORE', 'ALLENATORE', 'CLIENTE')),
                    qualifica TEXT,
                    percorsoFotografia TEXT NOT NULL DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS Account (
                    idUtilizzatore INTEGER PRIMARY KEY REFERENCES Utilizzatore(id) ON DELETE CASCADE,
                    username TEXT NOT NULL UNIQUE,
                    passwordHash TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS DocumentoCliente (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idCliente INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE CASCADE,
                    tipo TEXT NOT NULL,
                    contenuto BLOB NOT NULL,
                    dataCaricamento TEXT NOT NULL,
                    dataScadenza TEXT
                );

                CREATE TABLE IF NOT EXISTS TipologiaAbbonamento (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nomeTipologia TEXT NOT NULL,
                    durataGiorni INTEGER NOT NULL CHECK(durataGiorni > 0),
                    prezzo REAL NOT NULL CHECK(prezzo >= 0)
                );

                CREATE TABLE IF NOT EXISTS Abbonamento (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idCliente INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE CASCADE,
                    idTipologia INTEGER NOT NULL REFERENCES TipologiaAbbonamento(id) ON DELETE RESTRICT,
                    dataInizio TEXT NOT NULL,
                    dataScadenza TEXT NOT NULL,
                    stato TEXT NOT NULL CHECK(stato IN ('ATTIVO', 'SCADUTO', 'SOSPESO', 'ANNULLATO'))
                );

                CREATE TABLE IF NOT EXISTS Sospensione (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idAbbonamento INTEGER NOT NULL REFERENCES Abbonamento(id) ON DELETE CASCADE,
                    dataInizio TEXT NOT NULL,
                    dataFine TEXT NOT NULL,
                    causale TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS Pagamento (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idCliente INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE RESTRICT,
                    idAbbonamento INTEGER REFERENCES Abbonamento(id) ON DELETE SET NULL,
                    importo REAL NOT NULL CHECK(importo > 0),
                    metodoPagamento TEXT NOT NULL,
                    causale TEXT NOT NULL,
                    dataPagamento TEXT NOT NULL,
                    esito TEXT NOT NULL CHECK(esito IN ('COMPLETATO', 'FALLITO', 'IN_ATTESA'))
                );

                CREATE TABLE IF NOT EXISTS Corso (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idAllenatore INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE RESTRICT,
                    nomeCorso TEXT NOT NULL,
                    descrizione TEXT NOT NULL DEFAULT '',
                    capienzaMassima INTEGER NOT NULL CHECK(capienzaMassima > 0)
                );

                CREATE TABLE IF NOT EXISTS Lezione (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idCorso INTEGER NOT NULL REFERENCES Corso(id) ON DELETE CASCADE,
                    dataOra TEXT NOT NULL,
                    postiPrenotati INTEGER NOT NULL DEFAULT 0 CHECK(postiPrenotati >= 0)
                );

                CREATE TABLE IF NOT EXISTS Prenotazione (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idCliente INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE CASCADE,
                    idLezione INTEGER NOT NULL REFERENCES Lezione(id) ON DELETE CASCADE,
                    dataPrenotazione TEXT NOT NULL,
                    stato TEXT NOT NULL CHECK(stato IN ('ANNULLATA', 'CONFERMATA', 'EROGATA'))
                );

                CREATE UNIQUE INDEX IF NOT EXISTS idx_prenotazione_confermata_unica
                    ON Prenotazione(idCliente, idLezione)
                    WHERE stato = 'CONFERMATA';

                CREATE TABLE IF NOT EXISTS Turno (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idAllenatore INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE CASCADE,
                    giorno TEXT NOT NULL,
                    oraInizio TEXT NOT NULL,
                    oraFine TEXT NOT NULL,
                    mansione TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS SchedaAllenamento (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idCliente INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE CASCADE,
                    idAllenatore INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE RESTRICT,
                    dataCreazione TEXT NOT NULL,
                    esercizi TEXT NOT NULL,
                    durataSettimane INTEGER NOT NULL CHECK(durataSettimane > 0)
                );

                CREATE TABLE IF NOT EXISTS Avviso (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    idCliente INTEGER NOT NULL REFERENCES Utilizzatore(id) ON DELETE CASCADE,
                    dataEmissione TEXT NOT NULL,
                    oggetto TEXT NOT NULL,
                    messaggio TEXT NOT NULL,
                    statoLettura INTEGER NOT NULL DEFAULT 0 CHECK(statoLettura IN (0, 1)),
                    tipo TEXT NOT NULL CHECK(tipo IN ('GENERICO', 'PROMEMORIA', 'SCADENZA'))
                );

                CREATE TABLE IF NOT EXISTS ConfigurazioneBackup (
                    id INTEGER PRIMARY KEY CHECK(id = 1),
                    percorsoDestinazione TEXT NOT NULL,
                    orarioPianificato TEXT NOT NULL,
                    automatico INTEGER NOT NULL CHECK(automatico IN (0, 1))
                );

                CREATE TABLE IF NOT EXISTS CopiaBackup (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nomeFile TEXT NOT NULL,
                    dataOraEsecuzione TEXT NOT NULL,
                    dimensione INTEGER NOT NULL CHECK(dimensione >= 0),
                    esito TEXT NOT NULL CHECK(esito IN ('COMPLETATO', 'FALLITO'))
                );
                """
            )

    # --- Transazioni ---

    @contextmanager
    # Gestore di contesto per transazioni atomiche annidabili con rollback automatico su errore (RNF2).
    def transazione(self) -> Iterator[None]:
        esterna = self._tx_depth == 0
        if esterna:
            self._conn.execute("BEGIN IMMEDIATE")
        self._tx_depth += 1
        try:
            yield
            if esterna:
                self._conn.execute("COMMIT")
        except Exception:
            if esterna:
                self._conn.execute("ROLLBACK")
            raise
        finally:
            self._tx_depth -= 1

    # --- Helper di idratazione ---

    # Ricostruisce l'istanza concreta Amministratore, Allenatore o Cliente da una riga SQLite.
    def _row_to_utilizzatore(self, row: sqlite3.Row) -> Utilizzatore:
        ruolo = RuoloUtente(row["ruolo"])
        if ruolo == RuoloUtente.AMMINISTRATORE:
            u: Utilizzatore = Amministratore(
                nome=row["nome"],
                cognome=row["cognome"],
                email=row["email"],
                telefono=row["telefono"],
            )
        elif ruolo == RuoloUtente.ALLENATORE:
            u = Allenatore(
                nome=row["nome"],
                cognome=row["cognome"],
                email=row["email"],
                telefono=row["telefono"],
                qualifica=row["qualifica"] or "Generale",
            )
        else:
            c = Cliente(
                nome=row["nome"],
                cognome=row["cognome"],
                email=row["email"],
                telefono=row["telefono"],
            )
            c.setPercorsoFotografia(row["percorsoFotografia"] or "")
            u = c
        u.setId(int(row["id"]))
        u.setDataRegistrazione(date.fromisoformat(row["dataRegistrazione"]))
        acc_row = self._conn.execute(
            "SELECT username, passwordHash FROM Account WHERE idUtilizzatore = ?",
            (u.getId(),),
        ).fetchone()
        if acc_row is not None:
            u.setAccount(Account(acc_row["username"], acc_row["passwordHash"]))
        return u

    # Ricostruisce un oggetto DocumentoCliente da una riga della tabella DocumentoCliente.
    def _row_to_documento(self, row: sqlite3.Row, cliente: Cliente) -> DocumentoCliente:
        scad = date.fromisoformat(row["dataScadenza"]) if row["dataScadenza"] else None
        doc = DocumentoCliente(
            cliente=cliente,
            tipo=row["tipo"],
            contenuto=bytes(row["contenuto"]),
            dataScadenza=scad,
        )
        doc.setId(int(row["id"]))
        doc.setDataCaricamento(date.fromisoformat(row["dataCaricamento"]))
        return doc

    # Ricostruisce un oggetto TipologiaAbbonamento da una riga SQLite.
    def _row_to_tipologia(self, row: sqlite3.Row) -> TipologiaAbbonamento:
        t = TipologiaAbbonamento(
            nomeTipologia=row["nomeTipologia"],
            durataGiorni=int(row["durataGiorni"]),
            prezzo=float(row["prezzo"]),
        )
        t.setId(int(row["id"]))
        return t

    # Ricostruisce un oggetto Abbonamento risolvendo cliente e tipologia collegati.
    def _row_to_abbonamento(self, row: sqlite3.Row) -> Abbonamento:
        cliente = self.trovaCliente(int(row["idCliente"]))
        tipologia = self.trovaTipologiaAbbonamento(int(row["idTipologia"]))
        if cliente is None or tipologia is None:
            raise ValueError("Riferimento cliente o tipologia mancante nell'abbonamento.")
        abb = Abbonamento(
            cliente=cliente,
            tipologia=tipologia,
            dataInizio=date.fromisoformat(row["dataInizio"]),
        )
        abb.setId(int(row["id"]))
        abb.setDataScadenza(date.fromisoformat(row["dataScadenza"]))
        abb.setStato(StatoAbbonamento(row["stato"]))
        return abb

    # Ricostruisce un oggetto Corso caricando l'allenatore titolare.
    def _row_to_corso(self, row: sqlite3.Row) -> Corso:
        allenatore = self.trovaAllenatore(int(row["idAllenatore"]))
        if allenatore is None:
            raise ValueError("Allenatore associato al corso non trovato.")
        corso = Corso(
            allenatore=allenatore,
            nomeCorso=row["nomeCorso"],
            descrizione=row["descrizione"],
            capienzaMassima=int(row["capienzaMassima"]),
        )
        corso.setId(int(row["id"]))
        return corso

    # Ricostruisce un oggetto Lezione associato al proprio Corso.
    def _row_to_lezione(self, row: sqlite3.Row) -> Lezione:
        corso = self.trovaCorso(int(row["idCorso"]))
        if corso is None:
            raise ValueError("Corso associato alla lezione non trovato.")
        lez = Lezione(
            corso=corso,
            dataOra=datetime.fromisoformat(row["dataOra"]),
        )
        lez.setId(int(row["id"]))
        lez.setPostiPrenotati(int(row["postiPrenotati"]))
        return lez

    # --- PACKAGE UTENTE ---

    # Restituisce il numero totale di account registrati per rilevare il primo avvio (UC1).
    def contaAccount(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS cnt FROM Account").fetchone()
        return int(row["cnt"]) if row else 0

    # Cerca un account per username e restituisce l'istanza con hash salvato.
    def trovaAccountPerUsername(self, username: str) -> Optional[Account]:
        row = self._conn.execute(
            "SELECT username, passwordHash FROM Account WHERE username = ?",
            (username.strip(),),
        ).fetchone()
        if row is None:
            return None
        return Account(row["username"], row["passwordHash"])

    # Recupera il profilo utilizzatore collegato a un dato username.
    def trovaUtilizzatorePerUsername(self, username: str) -> Optional[Utilizzatore]:
        row = self._conn.execute(
            """
            SELECT u.*
            FROM Utilizzatore u
            JOIN Account a ON a.idUtilizzatore = u.id
            WHERE a.username = ?
            """,
            (username.strip(),),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_utilizzatore(row)

    # Inserisce o aggiorna un utilizzatore gestendo in italiano i vincoli di unicita' email (RNF5).
    def salvaUtilizzatore(self, utilizzatore: Utilizzatore) -> Utilizzatore:
        qualifica = utilizzatore.getQualifica() if isinstance(utilizzatore, Allenatore) else None
        foto = utilizzatore.getPercorsoFotografia() if isinstance(utilizzatore, Cliente) else ""
        try:
            with self.transazione():
                esistente_email = self._conn.execute(
                    "SELECT id FROM Utilizzatore WHERE LOWER(email) = LOWER(?) AND id != ?",
                    (utilizzatore.getEmail(), utilizzatore.getId()),
                ).fetchone()
                if esistente_email is not None:
                    raise ValueError("L'indirizzo email inserito e' gia' associato a un altro utilizzatore.")
                if utilizzatore.getId() == 0:
                    cur = self._conn.execute(
                        """
                        INSERT INTO Utilizzatore (nome, cognome, email, telefono, dataRegistrazione, ruolo, qualifica, percorsoFotografia)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            utilizzatore.getNome(),
                            utilizzatore.getCognome(),
                            utilizzatore.getEmail(),
                            utilizzatore.getTelefono(),
                            utilizzatore.getDataRegistrazione().isoformat(),
                            utilizzatore.getRuolo().value,
                            qualifica,
                            foto,
                        ),
                    )
                    utilizzatore.setId(int(cur.lastrowid or 0))
                else:
                    self._conn.execute(
                        """
                        UPDATE Utilizzatore
                        SET nome = ?, cognome = ?, email = ?, telefono = ?, dataRegistrazione = ?, ruolo = ?, qualifica = ?, percorsoFotografia = ?
                        WHERE id = ?
                        """,
                        (
                            utilizzatore.getNome(),
                            utilizzatore.getCognome(),
                            utilizzatore.getEmail(),
                            utilizzatore.getTelefono(),
                            utilizzatore.getDataRegistrazione().isoformat(),
                            utilizzatore.getRuolo().value,
                            qualifica,
                            foto,
                            utilizzatore.getId(),
                        ),
                    )
        except sqlite3.IntegrityError as exc:
            raise ValueError("L'indirizzo email inserito e' gia' associato a un altro utilizzatore.") from exc
        return utilizzatore

    # Salva o aggiorna l'account di un utilizzatore traducendo eventuali violazioni SQLite in italiano (RNF5).
    def salvaAccount(self, idUtilizzatore: int, account: Account) -> Account:
        try:
            with self.transazione():
                esistente_username = self._conn.execute(
                    "SELECT idUtilizzatore FROM Account WHERE username = ? AND idUtilizzatore != ?",
                    (account.getUsername(), idUtilizzatore),
                ).fetchone()
                if esistente_username is not None:
                    raise ValueError(f"Username '{account.getUsername()}' gia' in uso.")
                self._conn.execute(
                    """
                    INSERT INTO Account (idUtilizzatore, username, passwordHash)
                    VALUES (?, ?, ?)
                    ON CONFLICT(idUtilizzatore) DO UPDATE SET
                        username = excluded.username,
                        passwordHash = excluded.passwordHash
                    """,
                    (idUtilizzatore, account.getUsername(), account.getPasswordHash()),
                )
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                f"Impossibile salvare l'account: username '{account.getUsername()}' gia' in uso o profilo inesistente."
            ) from exc
        return account

    # Carica un singolo profilo Cliente per identificativo.
    def trovaCliente(self, idCliente: int) -> Optional[Cliente]:
        row = self._conn.execute(
            "SELECT * FROM Utilizzatore WHERE id = ? AND ruolo = 'CLIENTE'",
            (idCliente,),
        ).fetchone()
        if row is None:
            return None
        u = self._row_to_utilizzatore(row)
        return u if isinstance(u, Cliente) else None

    # Restituisce tutti i clienti ordinati alfabeticamente per cognome e nome.
    def elencaClienti(self) -> list[Cliente]:
        rows = self._conn.execute(
            "SELECT * FROM Utilizzatore WHERE ruolo = 'CLIENTE' ORDER BY cognome, nome"
        ).fetchall()
        return [u for r in rows if isinstance((u := self._row_to_utilizzatore(r)), Cliente)]

    # Carica un singolo profilo Allenatore per identificativo.
    def trovaAllenatore(self, idAllenatore: int) -> Optional[Allenatore]:
        row = self._conn.execute(
            "SELECT * FROM Utilizzatore WHERE id = ? AND ruolo = 'ALLENATORE'",
            (idAllenatore,),
        ).fetchone()
        if row is None:
            return None
        u = self._row_to_utilizzatore(row)
        return u if isinstance(u, Allenatore) else None

    # Restituisce tutti gli allenatori ordinati alfabeticamente per cognome e nome.
    def elencaAllenatori(self) -> list[Allenatore]:
        rows = self._conn.execute(
            "SELECT * FROM Utilizzatore WHERE ruolo = 'ALLENATORE' ORDER BY cognome, nome"
        ).fetchall()
        return [u for r in rows if isinstance((u := self._row_to_utilizzatore(r)), Allenatore)]

    # Elimina un utilizzatore liberando prima i posti delle sue prenotazioni confermate e traducendo eventuali errori FK (RNF5).
    def eliminaUtilizzatore(self, idUtilizzatore: int) -> bool:
        try:
            with self.transazione():
                # Prima della cancellazione a cascata delle prenotazioni, decrementa i posti prenotati delle lezioni coinvolte.
                rows_pren = self._conn.execute(
                    """
                    SELECT idLezione, COUNT(*) AS totale
                    FROM Prenotazione
                    WHERE idCliente = ? AND stato = 'CONFERMATA'
                    GROUP BY idLezione
                    """,
                    (idUtilizzatore,),
                ).fetchall()
                for r in rows_pren:
                    self._conn.execute(
                        "UPDATE Lezione SET postiPrenotati = MAX(0, postiPrenotati - ?) WHERE id = ?",
                        (int(r["totale"]), int(r["idLezione"])),
                    )
                cur = self._conn.execute("DELETE FROM Utilizzatore WHERE id = ?", (idUtilizzatore,))
                return cur.rowcount > 0
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                "Impossibile eliminare l'utilizzatore: risulta ancora associato a pagamenti registrati, corsi o schede di allenamento."
            ) from exc

    # Inserisce o aggiorna un documento binario (es. certificato medico) per il cliente.
    def salvaDocumentoCliente(self, idCliente: int, documento: DocumentoCliente) -> DocumentoCliente:
        scad = documento.getDataScadenza()
        scad_str = scad.isoformat() if scad is not None else None
        with self.transazione():
            if documento.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO DocumentoCliente (idCliente, tipo, contenuto, dataCaricamento, dataScadenza)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        idCliente,
                        documento.getTipo(),
                        sqlite3.Binary(documento.getContenuto()),
                        documento.getDataCaricamento().isoformat(),
                        scad_str,
                    ),
                )
                documento.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE DocumentoCliente
                    SET tipo = ?, contenuto = ?, dataCaricamento = ?, dataScadenza = ?
                    WHERE id = ? AND idCliente = ?
                    """,
                    (
                        documento.getTipo(),
                        sqlite3.Binary(documento.getContenuto()),
                        documento.getDataCaricamento().isoformat(),
                        scad_str,
                        documento.getId(),
                        idCliente,
                    ),
                )
        return documento

    # Elenca i documenti di un cliente dal piu' recente al meno recente.
    def elencaDocumentiCliente(self, idCliente: int) -> list[DocumentoCliente]:
        cliente = self.trovaCliente(idCliente)
        if cliente is None:
            return []
        rows = self._conn.execute(
            "SELECT * FROM DocumentoCliente WHERE idCliente = ? ORDER BY dataCaricamento DESC, id DESC",
            (idCliente,),
        ).fetchall()
        return [self._row_to_documento(r, cliente) for r in rows]

    # Recupera il certificato medico (CERTIFICATO_MEDICO) caricato piu' di recente con data di scadenza valorizzata.
    def trovaUltimoCertificatoMedico(self, idCliente: int) -> Optional[DocumentoCliente]:
        cliente = self.trovaCliente(idCliente)
        if cliente is None:
            return None
        row = self._conn.execute(
            """
            SELECT * FROM DocumentoCliente
            WHERE idCliente = ?
              AND UPPER(REPLACE(TRIM(tipo), ' ', '_')) = ?
              AND dataScadenza IS NOT NULL
            ORDER BY dataCaricamento DESC, id DESC
            LIMIT 1
            """,
            (idCliente, DocumentoCliente.TIPO_CERTIFICATO_MEDICO),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_documento(row, cliente)

    # --- PACKAGE AMMINISTRAZIONE ---

    # Inserisce o aggiorna una tipologia di abbonamento nel catalogo.
    def salvaTipologiaAbbonamento(self, tipologia: TipologiaAbbonamento) -> TipologiaAbbonamento:
        with self.transazione():
            if tipologia.getId() == 0:
                cur = self._conn.execute(
                    "INSERT INTO TipologiaAbbonamento (nomeTipologia, durataGiorni, prezzo) VALUES (?, ?, ?)",
                    (tipologia.getNomeTipologia(), tipologia.getDurataGiorni(), tipologia.getPrezzo()),
                )
                tipologia.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    "UPDATE TipologiaAbbonamento SET nomeTipologia = ?, durataGiorni = ?, prezzo = ? WHERE id = ?",
                    (
                        tipologia.getNomeTipologia(),
                        tipologia.getDurataGiorni(),
                        tipologia.getPrezzo(),
                        tipologia.getId(),
                    ),
                )
        return tipologia

    # Carica una tipologia di abbonamento per identificativo.
    def trovaTipologiaAbbonamento(self, idTipologia: int) -> Optional[TipologiaAbbonamento]:
        row = self._conn.execute("SELECT * FROM TipologiaAbbonamento WHERE id = ?", (idTipologia,)).fetchone()
        return self._row_to_tipologia(row) if row else None

    # Restituisce l'elenco alfabetico di tutte le tipologie di abbonamento.
    def elencaTipologieAbbonamento(self) -> list[TipologiaAbbonamento]:
        rows = self._conn.execute("SELECT * FROM TipologiaAbbonamento ORDER BY nomeTipologia").fetchall()
        return [self._row_to_tipologia(r) for r in rows]

    # Elimina una tipologia di abbonamento traducendo il vincolo FK in un messaggio chiaro in italiano (RNF5).
    def eliminaTipologiaAbbonamento(self, idTipologia: int) -> bool:
        try:
            with self.transazione():
                cur = self._conn.execute("DELETE FROM TipologiaAbbonamento WHERE id = ?", (idTipologia,))
                return cur.rowcount > 0
        except sqlite3.IntegrityError as exc:
            raise ValueError(
                "Impossibile eliminare la tipologia di abbonamento: e' collegata ad abbonamenti esistenti."
            ) from exc

    # Inserisce o aggiorna un abbonamento cliente nel database.
    def salvaAbbonamento(self, abbonamento: Abbonamento) -> Abbonamento:
        with self.transazione():
            if abbonamento.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO Abbonamento (idCliente, idTipologia, dataInizio, dataScadenza, stato)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        abbonamento.getCliente().getId(),
                        abbonamento.getTipologia().getId(),
                        abbonamento.getDataInizio().isoformat(),
                        abbonamento.getDataScadenza().isoformat(),
                        abbonamento.getStato().value,
                    ),
                )
                abbonamento.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE Abbonamento
                    SET idCliente = ?, idTipologia = ?, dataInizio = ?, dataScadenza = ?, stato = ?
                    WHERE id = ?
                    """,
                    (
                        abbonamento.getCliente().getId(),
                        abbonamento.getTipologia().getId(),
                        abbonamento.getDataInizio().isoformat(),
                        abbonamento.getDataScadenza().isoformat(),
                        abbonamento.getStato().value,
                        abbonamento.getId(),
                    ),
                )
        return abbonamento

    # Carica un singolo abbonamento per identificativo.
    def trovaAbbonamento(self, idAbbonamento: int) -> Optional[Abbonamento]:
        row = self._conn.execute("SELECT * FROM Abbonamento WHERE id = ?", (idAbbonamento,)).fetchone()
        return self._row_to_abbonamento(row) if row else None

    # Elenca gli abbonamenti del cliente ordinati dal piu' recente.
    def elencaAbbonamentiCliente(self, idCliente: int) -> list[Abbonamento]:
        rows = self._conn.execute(
            "SELECT * FROM Abbonamento WHERE idCliente = ? ORDER BY dataInizio DESC, id DESC",
            (idCliente,),
        ).fetchall()
        return [self._row_to_abbonamento(r) for r in rows]

    # Inserisce o aggiorna un record di sospensione legato a un abbonamento.
    def salvaSospensione(self, sospensione: Sospensione) -> Sospensione:
        with self.transazione():
            if sospensione.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO Sospensione (idAbbonamento, dataInizio, dataFine, causale)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        sospensione.getAbbonamento().getId(),
                        sospensione.getDataInizio().isoformat(),
                        sospensione.getDataFine().isoformat(),
                        sospensione.getCausale(),
                    ),
                )
                sospensione.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE Sospensione
                    SET idAbbonamento = ?, dataInizio = ?, dataFine = ?, causale = ?
                    WHERE id = ?
                    """,
                    (
                        sospensione.getAbbonamento().getId(),
                        sospensione.getDataInizio().isoformat(),
                        sospensione.getDataFine().isoformat(),
                        sospensione.getCausale(),
                        sospensione.getId(),
                    ),
                )
        return sospensione

    # Elenca le sospensioni di un abbonamento dalla piu' recente.
    def elencaSospensioniAbbonamento(self, idAbbonamento: int) -> list[Sospensione]:
        abb = self.trovaAbbonamento(idAbbonamento)
        if abb is None:
            return []
        rows = self._conn.execute(
            "SELECT * FROM Sospensione WHERE idAbbonamento = ? ORDER BY dataInizio DESC, id DESC",
            (idAbbonamento,),
        ).fetchall()
        risultato: list[Sospensione] = []
        for r in rows:
            s = Sospensione(
                abbonamento=abb,
                dataInizio=date.fromisoformat(r["dataInizio"]),
                dataFine=date.fromisoformat(r["dataFine"]),
                causale=r["causale"],
            )
            s.setId(int(r["id"]))
            risultato.append(s)
        return risultato

    # Rimuove i record di sospensione automatica per certificato medico scaduto di un abbonamento.
    def eliminaSospensioniMedicheAbbonamento(self, idAbbonamento: int) -> int:
        with self.transazione():
            cur = self._conn.execute(
                "DELETE FROM Sospensione WHERE idAbbonamento = ? AND causale = ?",
                (idAbbonamento, Sospensione.CAUSALE_CERTIFICATO_SCADUTO),
            )
            return int(cur.rowcount or 0)

    # Ricostruisce un oggetto Pagamento risolvendo cliente ed eventuale abbonamento.
    def _row_to_pagamento(self, row: sqlite3.Row) -> Pagamento:
        cliente = self.trovaCliente(int(row["idCliente"]))
        if cliente is None:
            raise ValueError("Cliente associato al pagamento non trovato.")
        abb = self.trovaAbbonamento(int(row["idAbbonamento"])) if row["idAbbonamento"] else None
        pag = Pagamento(
            cliente=cliente,
            importo=float(row["importo"]),
            metodoPagamento=row["metodoPagamento"],
            causale=row["causale"],
            dataPagamento=date.fromisoformat(row["dataPagamento"]),
            esito=StatoPagamento(row["esito"]),
            abbonamento=abb,
        )
        pag.setId(int(row["id"]))
        return pag

    # Inserisce o aggiorna un pagamento nel database.
    def salvaPagamento(self, pagamento: Pagamento) -> Pagamento:
        id_abb = pagamento.getAbbonamento().getId() if pagamento.getAbbonamento() else None
        with self.transazione():
            if pagamento.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO Pagamento (idCliente, idAbbonamento, importo, metodoPagamento, causale, dataPagamento, esito)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        pagamento.getCliente().getId(),
                        id_abb,
                        pagamento.getImporto(),
                        pagamento.getMetodoPagamento(),
                        pagamento.getCausale(),
                        pagamento.getDataPagamento().isoformat(),
                        pagamento.getEsito().value,
                    ),
                )
                pagamento.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE Pagamento
                    SET idCliente = ?, idAbbonamento = ?, importo = ?, metodoPagamento = ?, causale = ?, dataPagamento = ?, esito = ?
                    WHERE id = ?
                    """,
                    (
                        pagamento.getCliente().getId(),
                        id_abb,
                        pagamento.getImporto(),
                        pagamento.getMetodoPagamento(),
                        pagamento.getCausale(),
                        pagamento.getDataPagamento().isoformat(),
                        pagamento.getEsito().value,
                        pagamento.getId(),
                    ),
                )
        return pagamento

    # Carica un pagamento per identificativo.
    def trovaPagamento(self, idPagamento: int) -> Optional[Pagamento]:
        row = self._conn.execute("SELECT * FROM Pagamento WHERE id = ?", (idPagamento,)).fetchone()
        return self._row_to_pagamento(row) if row else None

    # Restituisce lo storico cronologico dei pagamenti, filtrabile per cliente.
    def elencaPagamenti(self, idCliente: Optional[int] = None) -> list[Pagamento]:
        if idCliente is None:
            rows = self._conn.execute("SELECT * FROM Pagamento ORDER BY dataPagamento DESC, id DESC").fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM Pagamento WHERE idCliente = ? ORDER BY dataPagamento DESC, id DESC",
                (idCliente,),
            ).fetchall()
        return [self._row_to_pagamento(r) for r in rows]

    # Estrae i pagamenti completati nell'intervallo di date per i report incassi.
    def elencaPagamentiCompletatiNelPeriodo(self, inizio: date, fine: date) -> list[Pagamento]:
        rows = self._conn.execute(
            """
            SELECT * FROM Pagamento
            WHERE esito = 'COMPLETATO' AND dataPagamento >= ? AND dataPagamento <= ?
            ORDER BY dataPagamento ASC, id ASC
            """,
            (inizio.isoformat(), fine.isoformat()),
        ).fetchall()
        return [self._row_to_pagamento(r) for r in rows]

    # --- PACKAGE ATTIVITA' ---

    # Inserisce o aggiorna un corso collettivo nel database.
    def salvaCorso(self, corso: Corso) -> Corso:
        with self.transazione():
            if corso.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO Corso (idAllenatore, nomeCorso, descrizione, capienzaMassima)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        corso.getAllenatore().getId(),
                        corso.getNomeCorso(),
                        corso.getDescrizione(),
                        corso.getCapienzaMassima(),
                    ),
                )
                corso.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE Corso
                    SET idAllenatore = ?, nomeCorso = ?, descrizione = ?, capienzaMassima = ?
                    WHERE id = ?
                    """,
                    (
                        corso.getAllenatore().getId(),
                        corso.getNomeCorso(),
                        corso.getDescrizione(),
                        corso.getCapienzaMassima(),
                        corso.getId(),
                    ),
                )
        return corso

    # Carica un corso per identificativo.
    def trovaCorso(self, idCorso: int) -> Optional[Corso]:
        row = self._conn.execute("SELECT * FROM Corso WHERE id = ?", (idCorso,)).fetchone()
        return self._row_to_corso(row) if row else None

    # Elenca tutti i corsi ordinati alfabeticamente per nome.
    def elencaCorsi(self) -> list[Corso]:
        rows = self._conn.execute("SELECT * FROM Corso ORDER BY nomeCorso").fetchall()
        return [self._row_to_corso(r) for r in rows]

    # Elimina un corso verificando che non esistano lezioni con prenotazioni confermate (RNF5).
    def eliminaCorso(self, idCorso: int) -> bool:
        with self.transazione():
            occupata = self._conn.execute(
                """
                SELECT 1
                FROM Lezione l
                LEFT JOIN Prenotazione p ON p.idLezione = l.id AND p.stato = 'CONFERMATA'
                WHERE l.idCorso = ? AND (l.postiPrenotati > 0 OR p.id IS NOT NULL)
                LIMIT 1
                """,
                (idCorso,),
            ).fetchone()
            if occupata is not None:
                raise ValueError("Impossibile eliminare il corso: esistono lezioni con prenotazioni confermate.")
            cur = self._conn.execute("DELETE FROM Corso WHERE id = ?", (idCorso,))
            return cur.rowcount > 0

    # Inserisce o aggiorna una lezione e il relativo contatore posti prenotati.
    def salvaLezione(self, lezione: Lezione) -> Lezione:
        with self.transazione():
            if lezione.getId() == 0:
                cur = self._conn.execute(
                    "INSERT INTO Lezione (idCorso, dataOra, postiPrenotati) VALUES (?, ?, ?)",
                    (
                        lezione.getCorso().getId(),
                        lezione.getDataOra().isoformat(),
                        lezione.getPostiPrenotati(),
                    ),
                )
                lezione.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    "UPDATE Lezione SET idCorso = ?, dataOra = ?, postiPrenotati = ? WHERE id = ?",
                    (
                        lezione.getCorso().getId(),
                        lezione.getDataOra().isoformat(),
                        lezione.getPostiPrenotati(),
                        lezione.getId(),
                    ),
                )
        return lezione

    # Carica una lezione per identificativo.
    def trovaLezione(self, idLezione: int) -> Optional[Lezione]:
        row = self._conn.execute("SELECT * FROM Lezione WHERE id = ?", (idLezione,)).fetchone()
        return self._row_to_lezione(row) if row else None

    # Restituisce le lezioni programmate nell'intervallo di date indicato.
    def elencaLezioniNelPeriodo(self, inizio: date, fine: date) -> list[Lezione]:
        inizio_dt = datetime.combine(inizio, time.min).isoformat()
        fine_dt = datetime.combine(fine, time.max).isoformat()
        rows = self._conn.execute(
            "SELECT * FROM Lezione WHERE dataOra >= ? AND dataOra <= ? ORDER BY dataOra ASC",
            (inizio_dt, fine_dt),
        ).fetchall()
        return [self._row_to_lezione(r) for r in rows]

    # Ricostruisce un oggetto Prenotazione associando cliente e lezione.
    def _row_to_prenotazione(self, row: sqlite3.Row) -> Prenotazione:
        cliente = self.trovaCliente(int(row["idCliente"]))
        lezione = self.trovaLezione(int(row["idLezione"]))
        if cliente is None or lezione is None:
            raise ValueError("Cliente o lezione mancanti nella prenotazione.")
        pren = Prenotazione(cliente=cliente, lezione=lezione)
        pren.setId(int(row["id"]))
        pren.setDataPrenotazione(date.fromisoformat(row["dataPrenotazione"]))
        pren.setStato(StatoPrenotazione(row["stato"]))
        return pren

    # Salva una prenotazione traducendo eventuali violazioni dell'indice unico in italiano (RNF5).
    def salvaPrenotazione(self, prenotazione: Prenotazione) -> Prenotazione:
        try:
            with self.transazione():
                if prenotazione.getId() == 0:
                    cur = self._conn.execute(
                        """
                        INSERT INTO Prenotazione (idCliente, idLezione, dataPrenotazione, stato)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            prenotazione.getCliente().getId(),
                            prenotazione.getLezione().getId(),
                            prenotazione.getDataPrenotazione().isoformat(),
                            prenotazione.getStato().value,
                        ),
                    )
                    prenotazione.setId(int(cur.lastrowid or 0))
                else:
                    self._conn.execute(
                        """
                        UPDATE Prenotazione
                        SET idCliente = ?, idLezione = ?, dataPrenotazione = ?, stato = ?
                        WHERE id = ?
                        """,
                        (
                            prenotazione.getCliente().getId(),
                            prenotazione.getLezione().getId(),
                            prenotazione.getDataPrenotazione().isoformat(),
                            prenotazione.getStato().value,
                            prenotazione.getId(),
                        ),
                    )
        except sqlite3.IntegrityError as exc:
            raise ValueError("Esiste gia' una prenotazione confermata per questa lezione.") from exc
        return prenotazione

    # Carica una prenotazione per identificativo.
    def trovaPrenotazione(self, idPrenotazione: int) -> Optional[Prenotazione]:
        row = self._conn.execute("SELECT * FROM Prenotazione WHERE id = ?", (idPrenotazione,)).fetchone()
        return self._row_to_prenotazione(row) if row else None

    # Controlla se esiste gia' una prenotazione confermata del cliente per la lezione.
    def esistePrenotazioneConfermata(self, idCliente: int, idLezione: int) -> bool:
        row = self._conn.execute(
            "SELECT 1 FROM Prenotazione WHERE idCliente = ? AND idLezione = ? AND stato = 'CONFERMATA' LIMIT 1",
            (idCliente, idLezione),
        ).fetchone()
        return row is not None

    # Elenca tutte le prenotazioni registrate per una specifica lezione.
    def elencaPrenotazioniLezione(self, idLezione: int) -> list[Prenotazione]:
        rows = self._conn.execute(
            "SELECT * FROM Prenotazione WHERE idLezione = ? ORDER BY id ASC",
            (idLezione,),
        ).fetchall()
        return [self._row_to_prenotazione(r) for r in rows]

    # Elenca le prenotazioni di un cliente ordinate dalla piu' recente.
    def elencaPrenotazioniCliente(self, idCliente: int) -> list[Prenotazione]:
        rows = self._conn.execute(
            "SELECT * FROM Prenotazione WHERE idCliente = ? ORDER BY id DESC",
            (idCliente,),
        ).fetchall()
        return [self._row_to_prenotazione(r) for r in rows]

    # Ricostruisce un oggetto Turno associando l'allenatore titolare.
    def _row_to_turno(self, row: sqlite3.Row) -> Turno:
        allenatore = self.trovaAllenatore(int(row["idAllenatore"]))
        if allenatore is None:
            raise ValueError("Allenatore associato al turno non trovato.")
        t = Turno(
            allenatore=allenatore,
            giorno=GiornoSettimana(row["giorno"]),
            oraInizio=time.fromisoformat(row["oraInizio"]),
            oraFine=time.fromisoformat(row["oraFine"]),
            mansione=row["mansione"],
        )
        t.setId(int(row["id"]))
        return t

    # Inserisce o aggiorna un turno settimanale di un allenatore.
    def salvaTurno(self, turno: Turno) -> Turno:
        with self.transazione():
            if turno.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO Turno (idAllenatore, giorno, oraInizio, oraFine, mansione)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        turno.getAllenatore().getId(),
                        turno.getGiorno().value,
                        turno.getOraInizio().isoformat(),
                        turno.getOraFine().isoformat(),
                        turno.getMansione(),
                    ),
                )
                turno.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE Turno
                    SET idAllenatore = ?, giorno = ?, oraInizio = ?, oraFine = ?, mansione = ?
                    WHERE id = ?
                    """,
                    (
                        turno.getAllenatore().getId(),
                        turno.getGiorno().value,
                        turno.getOraInizio().isoformat(),
                        turno.getOraFine().isoformat(),
                        turno.getMansione(),
                        turno.getId(),
                    ),
                )
        return turno

    # Carica un turno lavorativo per identificativo.
    def trovaTurno(self, idTurno: int) -> Optional[Turno]:
        row = self._conn.execute("SELECT * FROM Turno WHERE id = ?", (idTurno,)).fetchone()
        return self._row_to_turno(row) if row else None

    # Elenca i turni settimanali assegnati a un allenatore ordinati per giorno e ora.
    def elencaTurniAllenatore(self, idAllenatore: int) -> list[Turno]:
        rows = self._conn.execute(
            "SELECT * FROM Turno WHERE idAllenatore = ? ORDER BY id ASC",
            (idAllenatore,),
        ).fetchall()
        return [self._row_to_turno(r) for r in rows]

    # Elimina un turno lavorativo dal database.
    def eliminaTurno(self, idTurno: int) -> bool:
        with self.transazione():
            cur = self._conn.execute("DELETE FROM Turno WHERE id = ?", (idTurno,))
            return cur.rowcount > 0

    # Ricostruisce un oggetto SchedaAllenamento con cliente e allenatore associati.
    def _row_to_scheda(self, row: sqlite3.Row) -> SchedaAllenamento:
        cliente = self.trovaCliente(int(row["idCliente"]))
        allenatore = self.trovaAllenatore(int(row["idAllenatore"]))
        if cliente is None or allenatore is None:
            raise ValueError("Cliente o allenatore mancanti nella scheda di allenamento.")
        s = SchedaAllenamento(
            cliente=cliente,
            allenatore=allenatore,
            esercizi=row["esercizi"],
            durataSettimane=int(row["durataSettimane"]),
        )
        s.setId(int(row["id"]))
        s.setDataCreazione(date.fromisoformat(row["dataCreazione"]))
        return s

    # Inserisce o aggiorna la scheda di allenamento di un cliente.
    def salvaSchedaAllenamento(self, scheda: SchedaAllenamento) -> SchedaAllenamento:
        with self.transazione():
            if scheda.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO SchedaAllenamento (idCliente, idAllenatore, dataCreazione, esercizi, durataSettimane)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        scheda.getCliente().getId(),
                        scheda.getAllenatore().getId(),
                        scheda.getDataCreazione().isoformat(),
                        scheda.getEsercizi(),
                        scheda.getDurataSettimane(),
                    ),
                )
                scheda.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE SchedaAllenamento
                    SET idCliente = ?, idAllenatore = ?, dataCreazione = ?, esercizi = ?, durataSettimane = ?
                    WHERE id = ?
                    """,
                    (
                        scheda.getCliente().getId(),
                        scheda.getAllenatore().getId(),
                        scheda.getDataCreazione().isoformat(),
                        scheda.getEsercizi(),
                        scheda.getDurataSettimane(),
                        scheda.getId(),
                    ),
                )
        return scheda

    # Restituisce la scheda di allenamento piu' recente assegnata al cliente.
    def trovaSchedaCliente(self, idCliente: int) -> Optional[SchedaAllenamento]:
        row = self._conn.execute(
            "SELECT * FROM SchedaAllenamento WHERE idCliente = ? ORDER BY dataCreazione DESC, id DESC LIMIT 1",
            (idCliente,),
        ).fetchone()
        return self._row_to_scheda(row) if row else None

    # --- PACKAGE SISTEMA ---

    # Ricostruisce un oggetto Avviso associato al cliente destinatario.
    def _row_to_avviso(self, row: sqlite3.Row) -> Avviso:
        cliente = self.trovaCliente(int(row["idCliente"]))
        if cliente is None:
            raise ValueError("Cliente associato all'avviso non trovato.")
        a = Avviso(
            cliente=cliente,
            tipo=TipoAvviso(row["tipo"]),
            oggetto=row["oggetto"],
            messaggio=row["messaggio"],
        )
        a.setId(int(row["id"]))
        a.setDataEmissione(date.fromisoformat(row["dataEmissione"]))
        a.setStatoLettura(bool(row["statoLettura"]))
        return a

    # Inserisce un nuovo avviso o aggiorna lo stato di lettura di un avviso esistente.
    def salvaAvviso(self, avviso: Avviso) -> Avviso:
        with self.transazione():
            if avviso.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO Avviso (idCliente, dataEmissione, oggetto, messaggio, statoLettura, tipo)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        avviso.getCliente().getId(),
                        avviso.getDataEmissione().isoformat(),
                        avviso.getOggetto(),
                        avviso.getMessaggio(),
                        1 if avviso.getStatoLettura() else 0,
                        avviso.getTipo().value,
                    ),
                )
                avviso.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE Avviso
                    SET idCliente = ?, dataEmissione = ?, oggetto = ?, messaggio = ?, statoLettura = ?, tipo = ?
                    WHERE id = ?
                    """,
                    (
                        avviso.getCliente().getId(),
                        avviso.getDataEmissione().isoformat(),
                        avviso.getOggetto(),
                        avviso.getMessaggio(),
                        1 if avviso.getStatoLettura() else 0,
                        avviso.getTipo().value,
                        avviso.getId(),
                    ),
                )
        return avviso

    # Carica un singolo avviso per identificativo.
    def trovaAvviso(self, idAvviso: int) -> Optional[Avviso]:
        row = self._conn.execute("SELECT * FROM Avviso WHERE id = ?", (idAvviso,)).fetchone()
        return self._row_to_avviso(row) if row else None

    # Restituisce gli avvisi destinati al cliente in ordine cronologico inverso.
    def elencaAvvisiCliente(self, idCliente: int) -> list[Avviso]:
        rows = self._conn.execute(
            "SELECT * FROM Avviso WHERE idCliente = ? ORDER BY dataEmissione DESC, id DESC",
            (idCliente,),
        ).fetchall()
        return [self._row_to_avviso(r) for r in rows]

    # Verifica se e' gia' stato registrato un avviso equivalente fino alla data indicata per evitare duplicazioni giornaliere (RF22).
    def esisteAvvisoSimile(
        self,
        idCliente: int,
        tipo: TipoAvviso,
        oggetto: str,
        dataEmissione: date,
    ) -> bool:
        row = self._conn.execute(
            """
            SELECT 1 FROM Avviso
            WHERE idCliente = ? AND tipo = ? AND oggetto = ? AND dataEmissione <= ?
            LIMIT 1
            """,
            (idCliente, tipo.value, oggetto.strip(), dataEmissione.isoformat()),
        ).fetchone()
        return row is not None

    # Salva nella tabella singleton ConfigurazioneBackup percorso, orario e modalita' automatica.
    def salvaConfigurazioneBackup(
        self,
        percorsoDestinazione: str,
        orarioPianificato: time,
        automatico: bool,
    ) -> None:
        with self.transazione():
            self._conn.execute(
                """
                INSERT INTO ConfigurazioneBackup (id, percorsoDestinazione, orarioPianificato, automatico)
                VALUES (1, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    percorsoDestinazione = excluded.percorsoDestinazione,
                    orarioPianificato = excluded.orarioPianificato,
                    automatico = excluded.automatico
                """,
                (
                    percorsoDestinazione.strip(),
                    orarioPianificato.isoformat(),
                    1 if automatico else 0,
                ),
            )

    # Carica la configurazione persistita del backup pianificato, se presente.
    def caricaConfigurazioneBackup(self) -> Optional[Mapping[str, Any]]:
        row = self._conn.execute("SELECT * FROM ConfigurazioneBackup WHERE id = 1").fetchone()
        if row is None:
            return None
        return {
            "percorsoDestinazione": row["percorsoDestinazione"],
            "orarioPianificato": time.fromisoformat(row["orarioPianificato"]),
            "automatico": bool(row["automatico"]),
        }

    # Inserisce o aggiorna i metadati di una copia di backup nello storico.
    def salvaCopiaBackup(self, copia: CopiaBackup) -> CopiaBackup:
        with self.transazione():
            if copia.getId() == 0:
                cur = self._conn.execute(
                    """
                    INSERT INTO CopiaBackup (nomeFile, dataOraEsecuzione, dimensione, esito)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        copia.getNomeFile(),
                        copia.getDataOraEsecuzione().isoformat(),
                        copia.getDimensione(),
                        copia.getEsito().value,
                    ),
                )
                copia.setId(int(cur.lastrowid or 0))
            else:
                self._conn.execute(
                    """
                    UPDATE CopiaBackup
                    SET nomeFile = ?, dataOraEsecuzione = ?, dimensione = ?, esito = ?
                    WHERE id = ?
                    """,
                    (
                        copia.getNomeFile(),
                        copia.getDataOraEsecuzione().isoformat(),
                        copia.getDimensione(),
                        copia.getEsito().value,
                        copia.getId(),
                    ),
                )
        return copia

    # Elenca le copie di backup registrate dalla piu' recente.
    def elencaCopieBackup(self) -> list[CopiaBackup]:
        rows = self._conn.execute("SELECT * FROM CopiaBackup ORDER BY dataOraEsecuzione DESC, id DESC").fetchall()
        risultato: list[CopiaBackup] = []
        for r in rows:
            c = CopiaBackup(
                nomeFile=r["nomeFile"],
                dataOraEsecuzione=datetime.fromisoformat(r["dataOraEsecuzione"]),
                dimensione=int(r["dimensione"]),
                esito=Esito(r["esito"]),
            )
            c.setId(int(r["id"]))
            risultato.append(c)
        return risultato

    # Esegue una copia coerente del database e registra la CopiaBackup sia nel DB live sia nello snapshot (RF23).
    def eseguiBackupDatabase(self, percorsoFileDestinazione: str) -> CopiaBackup:
        dest = os.path.abspath(percorsoFileDestinazione)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        adesso = datetime.now()
        dest_conn = sqlite3.connect(dest)
        try:
            self._conn.backup(dest_conn)
            dest_conn.commit()
        finally:
            dest_conn.close()
        dimensione = os.path.getsize(dest)
        copia = CopiaBackup(
            nomeFile=os.path.basename(dest),
            dataOraEsecuzione=adesso,
            dimensione=dimensione,
            esito=Esito.COMPLETATO,
        )
        copia = self.salvaCopiaBackup(copia)
        # Registra la stessa riga CopiaBackup anche nello snapshot cosi' che un eventuale ripristino ne conservi lo storico.
        dest_conn = sqlite3.connect(dest)
        try:
            dest_conn.execute(
                """
                INSERT OR REPLACE INTO CopiaBackup (id, nomeFile, dataOraEsecuzione, dimensione, esito)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    copia.getId(),
                    copia.getNomeFile(),
                    copia.getDataOraEsecuzione().isoformat(),
                    copia.getDimensione(),
                    copia.getEsito().value,
                ),
            )
            dest_conn.commit()
        finally:
            dest_conn.close()
        return copia

    # Ripristina il database live da un file di backup valido tramite SQLite Backup API.
    def ripristinaBackupDatabase(self, percorsoFileSorgente: str) -> None:
        src = os.path.abspath(percorsoFileSorgente)
        if not os.path.isfile(src):
            raise FileNotFoundError(f"File di backup non trovato: {src}")
        src_conn = sqlite3.connect(src)
        try:
            src_conn.backup(self._conn)
        finally:
            src_conn.close()
        self._conn.execute("PRAGMA foreign_keys = ON;")