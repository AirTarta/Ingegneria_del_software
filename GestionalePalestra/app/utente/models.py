"""Modelli di dominio del package Utente (Cap. 5.1 - Figura 21)."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from abc import ABC
from datetime import date
from enum import Enum
from typing import Optional


class RuoloUtente(str, Enum):
    """Ruoli previsti per gli utilizzatori del sistema (RF1)."""

    AMMINISTRATORE = "AMMINISTRATORE"
    ALLENATORE = "ALLENATORE"
    CLIENTE = "CLIENTE"


class Account:
    """Credenziali di accesso associate a un Utilizzatore con password hashata e salt individuale (RNF4)."""

    _HASH_ALGO = "pbkdf2_sha256"
    _ITERATIONS = 100_000

    def __init__(self, username: str, passwordHash: str) -> None:
        self._username: str = ""
        self._passwordHash: str = ""
        self.setUsername(username)
        self.setPasswordHash(passwordHash)

    @classmethod
    def calcolaHashPassword(cls, password: str, salt: Optional[str] = None) -> str:
        """Calcola l'hash PBKDF2-HMAC-SHA256 con salt individuale per una password in chiaro (RNF4)."""
        if not isinstance(password, str) or len(password.strip()) < 6:
            raise ValueError("La password deve contenere almeno 6 caratteri.")
        eff_salt = salt if salt else secrets.token_hex(16)
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            eff_salt.encode("utf-8"),
            cls._ITERATIONS,
        )
        return f"{cls._HASH_ALGO}${cls._ITERATIONS}${eff_salt}${dk.hex()}"

    @classmethod
    def creaDaPasswordInChiaro(cls, username: str, password: str) -> Account:
        """Factory di supporto per costruire un Account hashando immediatamente la password."""
        return cls(username=username, passwordHash=cls.calcolaHashPassword(password))

    def getUsername(self) -> str:
        return self._username

    def getPasswordHash(self) -> str:
        return self._passwordHash

    def setUsername(self, username: str) -> None:
        if not isinstance(username, str) or not username.strip():
            raise ValueError("Il nome utente (username) e' obbligatorio.")
        self._username = username.strip()

    def setPasswordHash(self, passwordHash: str) -> None:
        if not isinstance(passwordHash, str) or not passwordHash.strip():
            raise ValueError("L'hash della password non puo' essere vuoto.")
        self._passwordHash = passwordHash.strip()

    def verificaPassword(self, password: str) -> bool:
        """Verifica la password in chiaro contro l'hash con salt individuale memorizzato."""
        if not isinstance(password, str) or not password:
            return False
        parti = self._passwordHash.split("$")
        if len(parti) == 4 and parti[0] == self._HASH_ALGO:
            try:
                iterazioni = int(parti[1])
                salt = parti[2]
                hash_atteso = parti[3]
            except ValueError:
                return False
            calcolato = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                salt.encode("utf-8"),
                iterazioni,
            ).hex()
            return hmac.compare_digest(calcolato, hash_atteso)
        return False


class Utilizzatore(ABC):
    """Classe base astratta per tutti i profili che utilizzano il gestionale (Amministratore, Allenatore, Cliente)."""

    def __init__(
        self,
        nome: str,
        cognome: str,
        email: str,
        telefono: str,
        ruolo: RuoloUtente,
    ) -> None:
        if type(self) is Utilizzatore:
            raise TypeError("Utilizzatore e' una classe astratta e non puo' essere istanziata direttamente.")

        self._id: int = 0
        self._nome: str = ""
        self._cognome: str = ""
        self._email: str = ""
        self._telefono: str = ""
        self._dataRegistrazione: date = date.today()
        self._ruolo: RuoloUtente = ruolo
        self._account: Optional[Account] = None

        self.setNome(nome)
        self.setCognome(cognome)
        self.setEmail(email)
        self.setTelefono(telefono)
        self.setRuolo(ruolo)

    def aggiornaRecapiti(self, email: str, telefono: str) -> None:
        """Aggiorna in modo atomico email e telefono validando prima entrambi i valori."""
        nuova_email = self._valida_email(email)
        nuovo_telefono = self._valida_telefono(telefono)
        self._email = nuova_email
        self._telefono = nuovo_telefono

    def getId(self) -> int:
        return self._id

    def getNome(self) -> str:
        return self._nome

    def getCognome(self) -> str:
        return self._cognome

    def getEmail(self) -> str:
        return self._email

    def getTelefono(self) -> str:
        return self._telefono

    def getDataRegistrazione(self) -> date:
        return self._dataRegistrazione

    def getRuolo(self) -> RuoloUtente:
        return self._ruolo

    def getAccount(self) -> Optional[Account]:
        return self._account

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo dell'utilizzatore deve essere un intero non negativo.")
        self._id = id

    def setNome(self, nome: str) -> None:
        if not isinstance(nome, str) or not nome.strip():
            raise ValueError("Il nome e' un campo obbligatorio.")
        self._nome = nome.strip()

    def setCognome(self, cognome: str) -> None:
        if not isinstance(cognome, str) or not cognome.strip():
            raise ValueError("Il cognome e' un campo obbligatorio.")
        self._cognome = cognome.strip()

    def setEmail(self, email: str) -> None:
        self._email = self._valida_email(email)

    def setTelefono(self, telefono: str) -> None:
        self._telefono = self._valida_telefono(telefono)

    def setDataRegistrazione(self, dataRegistrazione: date) -> None:
        if not isinstance(dataRegistrazione, date):
            raise ValueError("La data di registrazione deve essere un oggetto date valido.")
        self._dataRegistrazione = dataRegistrazione

    def setRuolo(self, ruolo: RuoloUtente) -> None:
        if not isinstance(ruolo, RuoloUtente):
            raise ValueError("Il ruolo specificato non e' valido.")
        self._ruolo = ruolo

    def setAccount(self, account: Optional[Account]) -> None:
        if account is not None and not isinstance(account, Account):
            raise ValueError("L'account associato non e' valido.")
        self._account = account

    @staticmethod
    def _valida_email(email: str) -> str:
        if not isinstance(email, str) or not email.strip():
            raise ValueError("L'indirizzo email e' obbligatorio.")
        pulita = email.strip()
        if "@" not in pulita or "." not in pulita.split("@")[-1]:
            raise ValueError("L'indirizzo email inserito non ha un formato valido.")
        return pulita

    @staticmethod
    def _valida_telefono(telefono: str) -> str:
        if not isinstance(telefono, str) or not telefono.strip():
            raise ValueError("Il numero di telefono e' obbligatorio.")
        return telefono.strip()


class Amministratore(Utilizzatore):
    """Gestore della struttura con accesso amministrativo completo."""

    def __init__(self, nome: str, cognome: str, email: str, telefono: str) -> None:
        super().__init__(
            nome=nome,
            cognome=cognome,
            email=email,
            telefono=telefono,
            ruolo=RuoloUtente.AMMINISTRATORE,
        )


class Allenatore(Utilizzatore):
    """Membro tecnico dello staff con qualifica professionale."""

    def __init__(
        self,
        nome: str,
        cognome: str,
        email: str,
        telefono: str,
        qualifica: str,
    ) -> None:
        super().__init__(
            nome=nome,
            cognome=cognome,
            email=email,
            telefono=telefono,
            ruolo=RuoloUtente.ALLENATORE,
        )
        self._qualifica: str = ""
        self.setQualifica(qualifica)

    def getQualifica(self) -> str:
        return self._qualifica

    def setQualifica(self, qualifica: str) -> None:
        if not isinstance(qualifica, str) or not qualifica.strip():
            raise ValueError("La qualifica professionale dell'allenatore e' obbligatoria.")
        self._qualifica = qualifica.strip()


class Cliente(Utilizzatore):
    """Iscritto della palestra che sottoscrive abbonamenti e prenota lezioni."""

    def __init__(self, nome: str, cognome: str, email: str, telefono: str) -> None:
        super().__init__(
            nome=nome,
            cognome=cognome,
            email=email,
            telefono=telefono,
            ruolo=RuoloUtente.CLIENTE,
        )
        self._percorsoFotografia: str = ""

    def getPercorsoFotografia(self) -> str:
        return self._percorsoFotografia

    def setPercorsoFotografia(self, percorsoFotografia: str) -> None:
        if not isinstance(percorsoFotografia, str):
            raise ValueError("Il percorso della fotografia deve essere una stringa.")
        self._percorsoFotografia = percorsoFotografia.strip()


class DocumentoCliente:
    """Documento o certificato medico allegato in formato binario al profilo Cliente (RF2, RF21)."""

    TIPO_CERTIFICATO_MEDICO = "CERTIFICATO_MEDICO"

    def __init__(
        self,
        cliente: Cliente,
        tipo: str,
        contenuto: bytes,
        dataScadenza: Optional[date] = None,
    ) -> None:
        if not isinstance(cliente, Cliente):
            raise ValueError("Il documento deve essere associato a un profilo Cliente valido.")

        self._id: int = 0
        self._cliente: Cliente = cliente
        self._tipo: str = ""
        self._contenuto: bytes = b""
        self._dataCaricamento: date = date.today()
        self._dataScadenza: Optional[date] = None

        self.setTipo(tipo)
        self.setContenuto(contenuto)
        self.setDataScadenza(dataScadenza)

    def getId(self) -> int:
        return self._id

    def getCliente(self) -> Cliente:
        return self._cliente

    def getTipo(self) -> str:
        return self._tipo

    def getContenuto(self) -> bytes:
        return self._contenuto

    def getDataCaricamento(self) -> date:
        return self._dataCaricamento

    def getDataScadenza(self) -> Optional[date]:
        return self._dataScadenza

    def setId(self, id: int) -> None:
        if not isinstance(id, int) or isinstance(id, bool) or id < 0:
            raise ValueError("L'identificativo del documento deve essere un intero non negativo.")
        self._id = id

    def setTipo(self, tipo: str) -> None:
        if not isinstance(tipo, str) or not tipo.strip():
            raise ValueError("Il tipo di documento e' obbligatorio.")
        self._tipo = tipo.strip()

    def setContenuto(self, contenuto: bytes) -> None:
        if not isinstance(contenuto, (bytes, bytearray)) or len(contenuto) == 0:
            raise ValueError("Il contenuto binario del documento non puo' essere vuoto.")
        self._contenuto = bytes(contenuto)

    def setDataCaricamento(self, dataCaricamento: date) -> None:
        if not isinstance(dataCaricamento, date):
            raise ValueError("La data di caricamento deve essere un oggetto date valido.")
        self._dataCaricamento = dataCaricamento

    def setDataScadenza(self, dataScadenza: Optional[date]) -> None:
        if "certificato" in self._tipo.lower() and dataScadenza is None:
            raise ValueError("Per un certificato medico la data di scadenza e' obbligatoria.")
        if dataScadenza is not None and not isinstance(dataScadenza, date):
            raise ValueError("La data di scadenza deve essere un oggetto date valido oppure None.")
        self._dataScadenza = dataScadenza

    def validoAl(self, data: date) -> bool:
        """Restituisce True se il documento non prevede scadenza oppure non e' ancora scaduto alla data indicata."""
        if not isinstance(data, date):
            raise ValueError("La data di verifica deve essere un oggetto date valido.")
        if self._dataScadenza is None:
            return True
        return data <= self._dataScadenza
