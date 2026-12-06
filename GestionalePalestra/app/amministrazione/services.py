# Servizi applicativi del package Amministrazione: GestoreAbbonamenti e GestorePagamenti.

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import TYPE_CHECKING, Any, Mapping, Optional

from app.amministrazione.models import (
    PDF,
    Abbonamento,
    Pagamento,
    Sospensione,
    StatoAbbonamento,
    StatoPagamento,
    TipologiaAbbonamento,
)
from app.interfaces.amministrazione_interfaces import (
    IAbbonamenti,
    IConsultazioneIncassi,
    IPagamenti,
    IScadenzeAbbonamenti,
)
from app.interfaces.i_archivio import IArchivio
from app.interfaces.utente_interfaces import IConsultazioneProfili
from app.utente.models import RuoloUtente

if TYPE_CHECKING:
    from app.utente.services import GestoreAutenticazione


# Somma un numero intero di mesi a una data gestendo il troncamento a fine mese.
def _aggiungi_mesi(data_base: date, mesi: int) -> date:
    mese_totale = data_base.month - 1 + mesi
    anno = data_base.year + mese_totale // 12
    mese = mese_totale % 12 + 1
    ultimo_giorno = calendar.monthrange(anno, mese)[1]
    return date(anno, mese, min(data_base.day, ultimo_giorno))


# Gestisce il catalogo tipologie, le sottoscrizioni, le proroghe e le sospensioni (RF5, RF9, RF10, RF11, RF21).
class GestoreAbbonamenti(IAbbonamenti, IScadenzeAbbonamenti):

    # Inizializza il gestore associando il riferimento obbligatorio all'archivio e l'autenticazione opzionale.
    def __init__(
        self,
        archivio: IArchivio,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Inietta il gestore autenticazione per il controllo dei permessi.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Verifica che la sessione corrente appartenga a un Amministratore.
    def _verifica_admin(self) -> None:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE)

    # --- CRUD TipologiaAbbonamento (RF5) ---

    # Crea una nuova tipologia di abbonamento nel catalogo (RF5, UC5).
    def creaTipologiaAbbonamento(
        self,
        nomeTipologia: str,
        durataGiorni: int,
        prezzo: float,
    ) -> TipologiaAbbonamento:
        self._verifica_admin()
        tipologia = TipologiaAbbonamento(
            nomeTipologia=nomeTipologia,
            durataGiorni=durataGiorni,
            prezzo=prezzo,
        )
        return self._archivio.salvaTipologiaAbbonamento(tipologia)

    # Aggiorna nome, durata e prezzo di una tipologia di abbonamento esistente (RF5).
    def modificaTipologiaAbbonamento(
        self,
        idTipologia: int,
        nomeTipologia: str,
        durataGiorni: int,
        prezzo: float,
    ) -> TipologiaAbbonamento:
        self._verifica_admin()
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        esistente = self._archivio.trovaTipologiaAbbonamento(idTipologia)
        if esistente is None:
            raise LookupError(f"Tipologia di abbonamento {idTipologia} non trovata.")
        esistente.setNomeTipologia(nomeTipologia)
        esistente.setDurataGiorni(durataGiorni)
        esistente.setPrezzo(prezzo)
        return self._archivio.salvaTipologiaAbbonamento(esistente)

    # Elimina una tipologia di abbonamento se non e' riferita da sottoscrizioni (RF5).
    def eliminaTipologiaAbbonamento(self, idTipologia: int) -> bool:
        self._verifica_admin()
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        return self._archivio.eliminaTipologiaAbbonamento(idTipologia)

    # Recupera una tipologia di abbonamento per identificativo.
    def consultaTipologiaAbbonamento(self, idTipologia: int) -> Optional[TipologiaAbbonamento]:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo()
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        return self._archivio.trovaTipologiaAbbonamento(idTipologia)

    # Restituisce l'elenco ordinato di tutte le tipologie di abbonamento.
    def elencaTipologieAbbonamento(self) -> list[TipologiaAbbonamento]:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo()
        return self._archivio.elencaTipologieAbbonamento()

    # --- Attivazione, rinnovo, modifica e consultazione Abbonamento (RF9, RF10, RF11) ---

    # Attiva un nuovo abbonamento per un cliente calcolandone la data di scadenza (RF10).
    def attivaAbbonamento(self, idCliente: int, idTipologia: int, dataInizio: date) -> Abbonamento:
        self._verifica_admin()
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")
        if not isinstance(dataInizio, date):
            raise ValueError("La data di inizio deve essere un oggetto date valido.")

        cliente = self._archivio.trovaCliente(idCliente)
        if cliente is None:
            raise LookupError(f"Cliente con id {idCliente} non trovato.")
        tipologia = self._archivio.trovaTipologiaAbbonamento(idTipologia)
        if tipologia is None:
            raise LookupError(f"Tipologia di abbonamento {idTipologia} non trovata.")

        abbonamento = Abbonamento(cliente=cliente, tipologia=tipologia, dataInizio=dataInizio)
        return self._archivio.salvaAbbonamento(abbonamento)

    # Rinnova un abbonamento: se attivo e non scaduto estende la scadenza, altrimenti riattiva da oggi (RF10).
    def rinnovaAbbonamento(self, idAbbonamento: int, idTipologia: int) -> Abbonamento:
        self._verifica_admin()
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(idTipologia, int) or idTipologia <= 0:
            raise ValueError("L'identificativo della tipologia deve essere un intero positivo.")

        with self._archivio.transazione():
            abb = self._archivio.trovaAbbonamento(idAbbonamento)
            if abb is None:
                raise LookupError(f"Abbonamento {idAbbonamento} non trovato.")
            if abb.getStato() == StatoAbbonamento.ANNULLATO:
                raise ValueError("Impossibile rinnovare un abbonamento annullato.")
            tipologia = self._archivio.trovaTipologiaAbbonamento(idTipologia)
            if tipologia is None:
                raise LookupError(f"Tipologia di abbonamento {idTipologia} non trovata.")

            oggi = date.today()
            abb.setTipologia(tipologia)
            if abb.getStato() == StatoAbbonamento.ATTIVO and abb.getDataScadenza() >= oggi:
                nuova_scadenza = abb.getDataScadenza() + timedelta(days=tipologia.getDurataGiorni())
                abb.prorogaScadenza(nuova_scadenza)
            else:
                # Aggiorna stato e date rispettando sempre l'invariante dataInizio <= dataScadenza.
                abb.aggiornaStato(StatoAbbonamento.ATTIVO)
                nuova_scadenza = tipologia.calcolaScadenza(oggi)
                if oggi < abb.getDataInizio():
                    abb.setDataInizio(oggi)
                    abb.prorogaScadenza(nuova_scadenza)
                else:
                    abb.prorogaScadenza(nuova_scadenza)
                    abb.setDataInizio(oggi)
            return self._archivio.salvaAbbonamento(abb)

    # Estende la scadenza di un abbonamento attivo del numero di mesi indicato (RF10).
    def prorogaAbbonamento(self, idAbbonamento: int, mesi: int) -> Abbonamento:
        self._verifica_admin()
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(mesi, int) or isinstance(mesi, bool) or mesi <= 0:
            raise ValueError("Il numero di mesi da aggiungere deve essere un intero positivo.")

        abb = self._archivio.trovaAbbonamento(idAbbonamento)
        if abb is None:
            raise LookupError(f"Abbonamento {idAbbonamento} non trovato.")
        if abb.getStato() != StatoAbbonamento.ATTIVO:
            raise ValueError("Solo un abbonamento attivo puo' essere prorogato.")

        nuova_scadenza = _aggiungi_mesi(abb.getDataScadenza(), mesi)
        abb.prorogaScadenza(nuova_scadenza)
        return self._archivio.salvaAbbonamento(abb)

    # Cambia la tipologia di un abbonamento attivo ricalcolandone la scadenza (RF10).
    def cambiaTipologiaAbbonamento(self, idAbbonamento: int, idNuovaTipologia: int) -> Abbonamento:
        self._verifica_admin()
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(idNuovaTipologia, int) or idNuovaTipologia <= 0:
            raise ValueError("L'identificativo della nuova tipologia deve essere un intero positivo.")

        abb = self._archivio.trovaAbbonamento(idAbbonamento)
        if abb is None:
            raise LookupError(f"Abbonamento {idAbbonamento} non trovato.")
        if abb.getStato() != StatoAbbonamento.ATTIVO:
            raise ValueError("Solo un abbonamento attivo puo' cambiare tipologia.")
        nuova_tip = self._archivio.trovaTipologiaAbbonamento(idNuovaTipologia)
        if nuova_tip is None:
            raise LookupError(f"Tipologia di abbonamento {idNuovaTipologia} non trovata.")

        abb.setTipologia(nuova_tip)
        nuova_scadenza = nuova_tip.calcolaScadenza(abb.getDataInizio())
        abb.prorogaScadenza(nuova_scadenza)
        return self._archivio.salvaAbbonamento(abb)

    # Porta un abbonamento nello stato ANNULLATO (RF10).
    def annullaAbbonamento(self, idAbbonamento: int) -> Abbonamento:
        self._verifica_admin()
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        abb = self._archivio.trovaAbbonamento(idAbbonamento)
        if abb is None:
            raise LookupError(f"Abbonamento {idAbbonamento} non trovato.")
        abb.aggiornaStato(StatoAbbonamento.ANNULLATO)
        return self._archivio.salvaAbbonamento(abb)

    # Recupera un singolo abbonamento verificando che il cliente acceda solo ai propri (RF11).
    def consultaAbbonamento(self, idAbbonamento: int) -> Optional[Abbonamento]:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        abb = self._archivio.trovaAbbonamento(idAbbonamento)
        if abb is not None and self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE, RuoloUtente.CLIENTE)
            if u.getRuolo() == RuoloUtente.CLIENTE and abb.getCliente().getId() != u.getId():
                raise PermissionError("Non puoi consultare l'abbonamento di un altro cliente.")
        return abb

    # Elenca tutti gli abbonamenti sottoscritti da un cliente (RF10, RF11).
    def cercaAbbonamenti(self, idCliente: int) -> list[Abbonamento]:
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE, RuoloUtente.CLIENTE)
            if u.getRuolo() == RuoloUtente.CLIENTE and u.getId() != idCliente:
                raise PermissionError("Non puoi consultare gli abbonamenti di un altro cliente.")
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        return self._archivio.elencaAbbonamentiCliente(idCliente)

    # --- Sospensioni manuali e automatiche (RF9, RF21) ---

    # Verifica che l'abbonamento sia attivo, il periodo ricada nella sua validita' e non si sovrapponga ad altre sospensioni.
    def valutaIdoneitaEPeriodo(self, idAbbonamento: int, inizio: date, fine: date) -> bool:
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            return False
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            return False
        abb = self._archivio.trovaAbbonamento(idAbbonamento)
        if abb is None or abb.getStato() != StatoAbbonamento.ATTIVO:
            return False
        if inizio < abb.getDataInizio() or inizio > abb.getDataScadenza():
            return False
        for s in self._archivio.elencaSospensioniAbbonamento(idAbbonamento):
            if s.getCausale() != Sospensione.CAUSALE_CERTIFICATO_SCADUTO:
                if inizio <= s.getDataFine() and s.getDataInizio() <= fine:
                    return False
        return True

    # Sospende temporaneamente un abbonamento attivo e ne posticipa la scadenza dei giorni di sospensione (RF9).
    def sospendi(self, idAbbonamento: int, inizio: date, fine: date, causale: str) -> Sospensione:
        self._verifica_admin()
        if not isinstance(idAbbonamento, int) or idAbbonamento <= 0:
            raise ValueError("L'identificativo dell'abbonamento deve essere un intero positivo.")
        if not isinstance(inizio, date) or not isinstance(fine, date):
            raise ValueError("Le date di inizio e fine sospensione sono obbligatorie.")
        if fine < inizio:
            raise ValueError("La data di fine sospensione non puo' precedere la data di inizio.")
        if not isinstance(causale, str) or not causale.strip():
            raise ValueError("La causale della sospensione e' obbligatoria.")

        with self._archivio.transazione():
            abb = self._archivio.trovaAbbonamento(idAbbonamento)
            if abb is None:
                raise LookupError(f"Abbonamento {idAbbonamento} non trovato.")
            if abb.getStato() != StatoAbbonamento.ATTIVO:
                raise ValueError("Solo un abbonamento attivo puo' essere sospeso.")
            if inizio < abb.getDataInizio() or inizio > abb.getDataScadenza():
                raise ValueError(
                    "La data di inizio sospensione deve essere compresa nel periodo di validita' dell'abbonamento."
                )
            for s in self._archivio.elencaSospensioniAbbonamento(idAbbonamento):
                if s.getCausale() != Sospensione.CAUSALE_CERTIFICATO_SCADUTO:
                    if inizio <= s.getDataFine() and s.getDataInizio() <= fine:
                        raise ValueError(
                            "Il periodo selezionato si sovrappone a una sospensione gia' registrata per questo abbonamento."
                        )
            sospensione = Sospensione(abbonamento=abb, dataInizio=inizio, dataFine=fine, causale=causale)
            abb.aggiornaStato(StatoAbbonamento.SOSPESO)
            nuova_scadenza = abb.getDataScadenza() + timedelta(days=sospensione.durataGiorni())
            abb.prorogaScadenza(nuova_scadenza)
            self._archivio.salvaAbbonamento(abb)
            return self._archivio.salvaSospensione(sospensione)

    # RF21. Riattiva le sospensioni manuali concluse, segna gli abbonamenti scaduti e sospende per certificato scaduto da >= 7 gg.
    def aggiornaPerScadenze(
        self,
        idCliente: int,
        oggi: date,
        scadenzaCertificato: Optional[date],
    ) -> None:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(oggi, date):
            raise ValueError("La data di controllo deve essere un oggetto date valido.")

        blocco_medico = scadenzaCertificato is not None and (oggi - scadenzaCertificato).days >= 7

        with self._archivio.transazione():
            abbonamenti = self._archivio.elencaAbbonamentiCliente(idCliente)
            for abb in abbonamenti:
                # Gestisce gli abbonamenti attualmente sospesi distinguendo sospensioni manuali e blocco medico.
                if abb.getStato() == StatoAbbonamento.SOSPESO:
                    sospensioni = self._archivio.elencaSospensioniAbbonamento(abb.getId())
                    manuale_non_conclusa = any(
                        s.getCausale() != Sospensione.CAUSALE_CERTIFICATO_SCADUTO and oggi <= s.getDataFine()
                        for s in sospensioni
                    )
                    ha_sospensione_medica = any(
                        s.getCausale() == Sospensione.CAUSALE_CERTIFICATO_SCADUTO for s in sospensioni
                    )

                    if not blocco_medico and ha_sospensione_medica:
                        self._archivio.eliminaSospensioniMedicheAbbonamento(abb.getId())

                    if manuale_non_conclusa:
                        if blocco_medico and not ha_sospensione_medica and oggi <= abb.getDataScadenza():
                            self._archivio.salvaSospensione(
                                Sospensione(
                                    abbonamento=abb,
                                    dataInizio=oggi,
                                    dataFine=oggi,
                                    causale=Sospensione.CAUSALE_CERTIFICATO_SCADUTO,
                                )
                            )
                        continue

                    if blocco_medico:
                        if oggi > abb.getDataScadenza() and not ha_sospensione_medica:
                            abb.aggiornaStato(StatoAbbonamento.SCADUTO)
                            self._archivio.salvaAbbonamento(abb)
                        elif not ha_sospensione_medica:
                            self._archivio.salvaSospensione(
                                Sospensione(
                                    abbonamento=abb,
                                    dataInizio=oggi,
                                    dataFine=oggi,
                                    causale=Sospensione.CAUSALE_CERTIFICATO_SCADUTO,
                                )
                            )
                        continue

                    nuovo_stato = (
                        StatoAbbonamento.SCADUTO
                        if oggi > abb.getDataScadenza()
                        else StatoAbbonamento.ATTIVO
                    )
                    abb.aggiornaStato(nuovo_stato)
                    self._archivio.salvaAbbonamento(abb)
                    continue

                if abb.getStato() != StatoAbbonamento.ATTIVO:
                    continue
                if oggi > abb.getDataScadenza():
                    abb.aggiornaStato(StatoAbbonamento.SCADUTO)
                    self._archivio.salvaAbbonamento(abb)
                elif blocco_medico:
                    abb.aggiornaStato(StatoAbbonamento.SOSPESO)
                    sosp = Sospensione(
                        abbonamento=abb,
                        dataInizio=oggi,
                        dataFine=oggi,
                        causale=Sospensione.CAUSALE_CERTIFICATO_SCADUTO,
                    )
                    self._archivio.salvaAbbonamento(abb)
                    self._archivio.salvaSospensione(sosp)

    # RF21. Rimuove la sospensione per certificato scaduto e riattiva l'abbonamento se non restano sospensioni manuali in corso.
    def rimuoviSospensioneMedica(self, idCliente: int) -> None:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")

        oggi = date.today()
        with self._archivio.transazione():
            for abb in self._archivio.elencaAbbonamentiCliente(idCliente):
                if abb.getStato() != StatoAbbonamento.SOSPESO:
                    continue
                sospensioni = self._archivio.elencaSospensioniAbbonamento(abb.getId())
                ha_sospensione_medica = any(
                    s.getCausale() == Sospensione.CAUSALE_CERTIFICATO_SCADUTO for s in sospensioni
                )
                if not ha_sospensione_medica:
                    continue
                self._archivio.eliminaSospensioniMedicheAbbonamento(abb.getId())
                altra_sospensione_attiva = any(
                    s.getCausale() != Sospensione.CAUSALE_CERTIFICATO_SCADUTO
                    and oggi <= s.getDataFine()
                    for s in sospensioni
                )
                if not altra_sospensione_attiva:
                    nuovo_stato = (
                        StatoAbbonamento.SCADUTO
                        if oggi > abb.getDataScadenza()
                        else StatoAbbonamento.ATTIVO
                    )
                    abb.aggiornaStato(nuovo_stato)
                    self._archivio.salvaAbbonamento(abb)


# Gestisce la validazione e registrazione dei pagamenti, lo storico e le ricevute (RF8, RF12, RF19).
class GestorePagamenti(IPagamenti, IConsultazioneIncassi):

    # Inizializza il gestore pagamenti con archivio, consultazione profili e autenticazione.
    def __init__(
        self,
        archivio: IArchivio,
        consultazioneProfili: Optional[IConsultazioneProfili] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._consultazioneProfili: Optional[IConsultazioneProfili] = consultazioneProfili
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Inietta la porta di consultazione profili del package Utente.
    def setConsultazioneProfili(self, consultazioneProfili: IConsultazioneProfili) -> None:
        self._consultazioneProfili = consultazioneProfili

    # Inietta il gestore autenticazione per il controllo dei permessi.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Controlla completezza e validita' di cliente, importo, metodo, causale e data (RF12).
    def validaDatiPagamento(self, dati: Mapping[str, Any]) -> bool:
        if not isinstance(dati, Mapping):
            return False

        id_cliente = dati.get("idCliente")
        importo = dati.get("importo")
        metodo = dati.get("metodoPagamento")
        causale = dati.get("causale")
        data_pag = dati.get("dataPagamento", date.today())

        if not isinstance(id_cliente, int) or isinstance(id_cliente, bool) or id_cliente <= 0:
            return False
        if not isinstance(importo, (int, float)) or isinstance(importo, bool) or float(importo) <= 0.0:
            return False
        if not isinstance(metodo, str) or not metodo.strip():
            return False
        if not isinstance(causale, str) or not causale.strip():
            return False
        if not isinstance(data_pag, date):
            return False
        return True

    # Indica se per l'abbonamento esiste gia' un pagamento completato del cliente (evita doppi pagamenti).
    def abbonamentoGiaSaldato(self, idCliente: int, idAbbonamento: int) -> bool:
        for p in self._archivio.elencaPagamenti(idCliente):
            abb = p.getAbbonamento()
            if abb is not None and abb.getId() == idAbbonamento and p.getEsito() == StatoPagamento.COMPLETATO:
                return True
        return False

    # Valida e registra un pagamento in archivio (accessibile a cliente per se stesso e amministratore, RF12).
    def registraPagamento(self, dati: Mapping[str, Any]) -> Pagamento:
        if not self.validaDatiPagamento(dati):
            raise ValueError("Dati di pagamento incompleti o importo non valido.")

        id_cliente = int(dati["idCliente"])
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE, RuoloUtente.CLIENTE)
            if u.getRuolo() == RuoloUtente.CLIENTE and u.getId() != id_cliente:
                raise PermissionError("Non puoi registrare pagamenti per un altro cliente.")

        cliente = self._archivio.trovaCliente(id_cliente)
        if cliente is None:
            raise LookupError(f"Cliente con id {id_cliente} non trovato.")

        abbonamento = None
        id_abbonamento = dati.get("idAbbonamento")
        if id_abbonamento is not None:
            abbonamento = self._archivio.trovaAbbonamento(int(id_abbonamento))
            if abbonamento is None:
                raise LookupError(f"Abbonamento {id_abbonamento} non trovato.")
            if abbonamento.getCliente().getId() != id_cliente:
                raise ValueError("L'abbonamento selezionato non appartiene al cliente indicato.")

        esito = dati.get("esito", StatoPagamento.COMPLETATO)
        if not isinstance(esito, StatoPagamento):
            esito = StatoPagamento(str(esito))

        if (
            abbonamento is not None
            and esito in (StatoPagamento.COMPLETATO, StatoPagamento.IN_ATTESA)
            and self.abbonamentoGiaSaldato(id_cliente, abbonamento.getId())
        ):
            raise ValueError("Questo abbonamento risulta gia' saldato con un pagamento completato.")

        pagamento = Pagamento(
            cliente=cliente,
            importo=float(dati["importo"]),
            metodoPagamento=str(dati["metodoPagamento"]),
            causale=str(dati["causale"]),
            dataPagamento=dati.get("dataPagamento", date.today()),
            esito=esito,
            abbonamento=abbonamento,
        )
        return self._archivio.salvaPagamento(pagamento)

    # Restituisce lo storico cronologico dei pagamenti di un cliente o dell'intera palestra (RF19).
    def storicoCronologico(self, idCliente: int) -> list[Pagamento]:
        if not isinstance(idCliente, int) or isinstance(idCliente, bool) or idCliente < 0:
            raise ValueError("L'identificativo del cliente non e' valido.")
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE, RuoloUtente.CLIENTE)
            if u.getRuolo() == RuoloUtente.CLIENTE:
                if idCliente == 0:
                    idCliente = u.getId()
                elif u.getId() != idCliente:
                    raise PermissionError("Non puoi consultare lo storico pagamenti di un altro cliente.")
        return self._archivio.elencaPagamenti(None if idCliente == 0 else idCliente)

    # Fornisce al package Sistema i pagamenti completati nel periodo per i report (RF20).
    def consultaIncassiCompletati(self, inizio: date, fine: date) -> list[Pagamento]:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE)
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per la consultazione incassi non valido.")
        return self._archivio.elencaPagamentiCompletatiNelPeriodo(inizio, fine)

    # Compone dinamicamente la ricevuta PDF di un pagamento completato (RF8, UC8).
    def componiRicevuta(self, idPagamento: int) -> PDF:
        if not isinstance(idPagamento, int) or idPagamento <= 0:
            raise ValueError("L'identificativo del pagamento deve essere un intero positivo.")
        pagamento = self._archivio.trovaPagamento(idPagamento)
        if pagamento is None:
            raise LookupError(f"Pagamento {idPagamento} non trovato.")
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE, RuoloUtente.CLIENTE)
            if u.getRuolo() == RuoloUtente.CLIENTE and pagamento.getCliente().getId() != u.getId():
                raise PermissionError("Non puoi generare la ricevuta per un pagamento di un altro cliente.")
        return PDF.generaRicevuta(pagamento)
