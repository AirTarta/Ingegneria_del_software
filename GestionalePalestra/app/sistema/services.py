# Servizi applicativi del package Sistema: GestoreBackup, GestoreScadenze, GestoreStatistiche.

from __future__ import annotations

import calendar
import os
from datetime import date, datetime, time
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Mapping, Optional

from app.amministrazione.models import StatoAbbonamento, StatoPagamento
from app.attivita.models import StatoPrenotazione
from app.interfaces.amministrazione_interfaces import (
    IConsultazioneIncassi,
    IScadenzeAbbonamenti,
)
from app.interfaces.attivita_interfaces import IConsultazioneOccupazione
from app.interfaces.i_archivio import IArchivio
from app.interfaces.sistema_interfaces import IBackup, IStatistiche
from app.interfaces.utente_interfaces import ICertificati
from app.sistema.models import Avviso, CopiaBackup, Esito, TipoAvviso
from app.utente.models import RuoloUtente

if TYPE_CHECKING:
    from app.utente.services import GestoreAutenticazione


# Gestisce la pianificazione automatica giornaliera, l'esecuzione e il ripristino dei backup (RF23).
class GestoreBackup(IBackup):

    # Inizializza la configurazione backup caricandola dall'archivio se gia' persistita (RF23).
    def __init__(
        self,
        percorsoDestinazione: str,
        orarioPianificato: time,
        automatico: bool = True,
        archivio: Optional[IArchivio] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        self._percorsoDestinazione: str = ""
        self._orarioPianificato: time = time(23, 0)
        self._automatico: bool = True
        self._archivio: Optional[IArchivio] = archivio
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

        self.setPercorsoDestinazione(percorsoDestinazione)
        self.setOrarioPianificato(orarioPianificato)
        self.setAutomatico(automatico)

        if self._archivio is not None:
            cfg = self._archivio.caricaConfigurazioneBackup()
            if cfg is not None:
                self._percorsoDestinazione = str(cfg["percorsoDestinazione"])
                self._orarioPianificato = cfg["orarioPianificato"]
                self._automatico = bool(cfg["automatico"])

    # Collega l'archivio SQLite per le operazioni di backup e ripristino.
    def setArchivio(self, archivio: IArchivio) -> None:
        self._archivio = archivio

    # Collega il gestore autenticazione per riservare il backup all'Amministratore.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Verifica che la sessione corrente appartenga a un Amministratore.
    def _verifica_admin(self) -> None:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE)

    # RF23: aggiorna l'orario del backup giornaliero (mantiene il precedente se la validazione fallisce).
    def configuraOrario(self, orario: time) -> None:
        self._verifica_admin()
        self.setOrarioPianificato(orario)
        if self._archivio is not None:
            self._archivio.salvaConfigurazioneBackup(
                self._percorsoDestinazione,
                self._orarioPianificato,
                self._automatico,
            )

    # RF23: esegue una copia coerente di palestra.sqlite (tramite SQLite Backup API).
    def eseguiBackupPianificato(self, adesso: datetime) -> CopiaBackup:
        if not isinstance(adesso, datetime):
            raise ValueError("Il timestamp corrente deve essere un oggetto datetime valido.")
        if self._archivio is None:
            raise ValueError("Archivio non collegato al gestore backup.")
        os.makedirs(self._percorsoDestinazione, exist_ok=True)
        nome_file = f"palestra_backup_{adesso.strftime('%Y%m%d_%H%M%S')}.sqlite"
        dest_path = os.path.join(self._percorsoDestinazione, nome_file)
        try:
            copia = self._archivio.eseguiBackupDatabase(dest_path)
            if copia.getDataOraEsecuzione() != adesso:
                copia.setDataOraEsecuzione(adesso)
                self._archivio.salvaCopiaBackup(copia)
            return copia
        except Exception:
            copia_fallita = CopiaBackup(
                nomeFile=nome_file,
                dataOraEsecuzione=adesso,
                dimensione=0,
                esito=Esito.FALLITO,
            )
            self._archivio.salvaCopiaBackup(copia_fallita)
            raise

    # RF23: esegue il backup automatico giornaliero una sola volta al giorno, indipendentemente dal ruolo autenticato.
    def eseguiBackupSeDovuto(self, adesso: datetime) -> Optional[CopiaBackup]:
        if not isinstance(adesso, datetime):
            raise ValueError("Il timestamp corrente deve essere un oggetto datetime valido.")
        if not self._automatico or self._archivio is None:
            return None
        if adesso.time() < self._orarioPianificato:
            return None
        gia_eseguito = any(
            c.getEsito() == Esito.COMPLETATO and c.getDataOraEsecuzione().date() == adesso.date()
            for c in self._archivio.elencaCopieBackup()
        )
        if gia_eseguito:
            return None
        return self.eseguiBackupPianificato(adesso)

    # RF23: verifica la copia selezionata, esegue il ripristino e riallinea la configurazione in memoria.
    def ripristinaCopia(self, copia: CopiaBackup) -> None:
        self._verifica_admin()
        if not isinstance(copia, CopiaBackup):
            raise ValueError("E' richiesto un oggetto CopiaBackup valido.")
        if copia.getEsito() != Esito.COMPLETATO:
            raise ValueError("Impossibile ripristinare una copia di backup fallita o incompleta.")
        if self._archivio is None:
            raise ValueError("Archivio non collegato al gestore backup.")
        sorgente = os.path.join(self._percorsoDestinazione, copia.getNomeFile())
        self._archivio.ripristinaBackupDatabase(sorgente)
        # Ricarica dal database ripristinato percorso, orario e stato del backup automatico.
        cfg = self._archivio.caricaConfigurazioneBackup()
        if cfg is not None:
            self._percorsoDestinazione = str(cfg["percorsoDestinazione"])
            self._orarioPianificato = cfg["orarioPianificato"]
            self._automatico = bool(cfg["automatico"])

    # Restituisce lo storico delle copie di backup registrate nel database (RF23).
    def elencaCopie(self) -> list[CopiaBackup]:
        self._verifica_admin()
        if self._archivio is None:
            return []
        return self._archivio.elencaCopieBackup()

    # Accessori (getter e setter) della configurazione di backup.
    def getAutomatico(self) -> bool:
        return self._automatico

    # Restituisce l'orario giornaliero pianificato per il backup automatico.
    def getOrarioPianificato(self) -> time:
        return self._orarioPianificato

    # Restituisce la cartella di destinazione delle copie di backup.
    def getPercorsoDestinazione(self) -> str:
        return self._percorsoDestinazione

    # Abilita o disabilita l'esecuzione automatica del backup.
    def setAutomatico(self, automatico: bool) -> None:
        if not isinstance(automatico, bool):
            raise ValueError("Il flag di backup automatico deve essere un valore booleano.")
        self._automatico = automatico

    # Aggiorna l'orario pianificato per il backup giornaliero.
    def setOrarioPianificato(self, orarioPianificato: time) -> None:
        if not isinstance(orarioPianificato, time):
            raise ValueError("L'orario pianificato del backup deve essere un oggetto time valido.")
        self._orarioPianificato = orarioPianificato

    # Aggiorna la cartella di destinazione delle copie di backup.
    def setPercorsoDestinazione(self, percorsoDestinazione: str) -> None:
        if not isinstance(percorsoDestinazione, str) or not percorsoDestinazione.strip():
            raise ValueError("Il percorso di destinazione dei backup e' obbligatorio.")
        self._percorsoDestinazione = percorsoDestinazione.strip()


# Esegue la verifica quotidiana delle scadenze e la generazione degli avvisi automatici (RF21, RF22).
class GestoreScadenze:

    PREAVVISO_CERTIFICATO_GIORNI = 14
    TOLLERANZA_SOSPESIONE_CERTIFICATO_GIORNI = 7

    # Inizializza il gestore scadenze con archivio, porte collaboratrici e autenticazione opzionale.
    def __init__(
        self,
        archivio: IArchivio,
        certificati: Optional[ICertificati] = None,
        scadenzeAbbonamenti: Optional[IScadenzeAbbonamenti] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        if archivio is None:
            raise ValueError("Il riferimento a IArchivio e' obbligatorio.")
        self._archivio: IArchivio = archivio
        self._certificati: Optional[ICertificati] = certificati
        self._scadenzeAbbonamenti: Optional[IScadenzeAbbonamenti] = scadenzeAbbonamenti
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Collega il gestore autenticazione per riservare la lettura degli avvisi al cliente destinatario.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Collega le porte ICertificati e IScadenzeAbbonamenti richieste dal componente.
    def setCollaboratori(
        self,
        certificati: ICertificati,
        scadenzeAbbonamenti: IScadenzeAbbonamenti,
    ) -> None:
        self._certificati = certificati
        self._scadenzeAbbonamenti = scadenzeAbbonamenti

    # RF21: scansiona clienti, abbonamenti e certificati aggiornando stati e sospensioni mediche.
    def verificaScadenze(self, oggi: date) -> None:
        if not isinstance(oggi, date):
            raise ValueError("La data di riferimento per la verifica scadenze non e' valida.")
        for cliente in self._archivio.elencaClienti():
            id_cliente = cliente.getId()
            cert = self._archivio.trovaUltimoCertificatoMedico(id_cliente)
            scadenza_cert = cert.getDataScadenza() if cert is not None else None
            if self._scadenzeAbbonamenti is not None:
                self._scadenzeAbbonamenti.aggiornaPerScadenze(id_cliente, oggi, scadenza_cert)
            self.generaAvvisi(id_cliente, oggi)

    # RF22: genera senza duplicazioni gli avvisi dovuti per il cliente (es. -14 giorni o scaduto).
    def generaAvvisi(self, idCliente: int, oggi: date) -> int:
        if not isinstance(idCliente, int) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if not isinstance(oggi, date):
            raise ValueError("La data di riferimento non e' valida.")

        cliente = self._archivio.trovaCliente(idCliente)
        if cliente is None:
            return 0

        creati = 0

        # Crea e salva l'avviso solo se non esiste gia' un avviso identico emesso fino alla data corrente.
        def _crea_se_nuovo(tipo: TipoAvviso, oggetto: str, messaggio: str) -> None:
            nonlocal creati
            if not self._archivio.esisteAvvisoSimile(idCliente, tipo, oggetto, oggi):
                avv = Avviso(cliente=cliente, tipo=tipo, oggetto=oggetto, messaggio=messaggio)
                avv.setDataEmissione(oggi)
                self._archivio.salvaAvviso(avv)
                creati += 1

        # 1) Avvisi certificato medico: 14 giorni prima della scadenza e al rilevamento della scadenza (RF22).
        cert = self._archivio.trovaUltimoCertificatoMedico(idCliente)
        scad_cert = cert.getDataScadenza() if cert is not None else None
        if scad_cert is not None:
            scad_cert_str = scad_cert.strftime('%d/%m/%Y')
            giorni_cert = (scad_cert - oggi).days
            if 0 <= giorni_cert <= self.PREAVVISO_CERTIFICATO_GIORNI:
                _crea_se_nuovo(
                    TipoAvviso.PROMEMORIA,
                    f"Certificato medico in scadenza ({scad_cert_str})",
                    f"Il tuo certificato medico scadra' il {scad_cert_str}. Ti invitiamo a rinnovarlo.",
                )
            elif oggi > scad_cert:
                _crea_se_nuovo(
                    TipoAvviso.SCADENZA,
                    f"Certificato medico scaduto ({scad_cert_str})",
                    f"Il tuo certificato medico e' scaduto il {scad_cert_str}. Si prega di consegnare il rinnovo.",
                )

        # 2) Avvisi abbonamenti in scadenza (entro 7 giorni) o scaduti (RF22).
        for abb in self._archivio.elencaAbbonamentiCliente(idCliente):
            scad_abb_str = abb.getDataScadenza().strftime('%d/%m/%Y')
            nome_tip = abb.getTipologia().getNomeTipologia()
            if abb.getStato() == StatoAbbonamento.ATTIVO:
                giorni_abb = (abb.getDataScadenza() - oggi).days
                if 0 <= giorni_abb <= 7:
                    _crea_se_nuovo(
                        TipoAvviso.PROMEMORIA,
                        f"Abbonamento in scadenza ({nome_tip} - {scad_abb_str})",
                        f"Il tuo abbonamento {nome_tip} scadra' il {scad_abb_str}.",
                    )
            elif abb.getStato() == StatoAbbonamento.SCADUTO:
                _crea_se_nuovo(
                    TipoAvviso.SCADENZA,
                    f"Abbonamento scaduto ({nome_tip} - {scad_abb_str})",
                    f"Il tuo abbonamento {nome_tip} e' scaduto il {scad_abb_str}.",
                )

        # 3) Promemoria lezioni prenotate confermate previste oggi o domani (RF22, UC22).
        for pren in self._archivio.elencaPrenotazioniCliente(idCliente):
            if pren.getStato() != StatoPrenotazione.CONFERMATA:
                continue
            lez = pren.getLezione()
            giorni_lez = (lez.getDataOra().date() - oggi).days
            if 0 <= giorni_lez <= 1:
                data_ora_str = lez.getDataOra().strftime('%d/%m/%Y %H:%M')
                nome_corso = lez.getCorso().getNomeCorso()
                _crea_se_nuovo(
                    TipoAvviso.PROMEMORIA,
                    f"Promemoria lezione: {nome_corso} ({data_ora_str})",
                    f"Ricorda la tua prenotazione per il corso {nome_corso} del {data_ora_str}.",
                )

        # 4) Solleciti di pagamento per transazioni in attesa o fallite (RF22, UC22).
        for pag in self._archivio.elencaPagamenti(idCliente):
            if pag.getEsito() in (StatoPagamento.IN_ATTESA, StatoPagamento.FALLITO):
                data_pag_str = pag.getDataPagamento().strftime('%d/%m/%Y')
                _crea_se_nuovo(
                    TipoAvviso.PROMEMORIA,
                    f"Sollecito pagamento #{pag.getId()} ({data_pag_str})",
                    f"Il pagamento di EUR {pag.getImporto():.2f} ({pag.getCausale()}) risulta {pag.getEsito().value}. Si invita a regolarizzarlo.",
                )

        return creati

    # Restituisce gli avvisi destinati al cliente in sessione in ordine cronologico inverso (RF1, RF22).
    def elencaAvvisiCliente(self, idCliente: int) -> list[Avviso]:
        if not isinstance(idCliente, int) or isinstance(idCliente, bool) or idCliente <= 0:
            raise ValueError("L'identificativo del cliente deve essere un intero positivo.")
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.CLIENTE)
            if u.getId() != idCliente:
                raise PermissionError("Non puoi consultare gli avvisi destinati a un altro cliente.")
        return self._archivio.elencaAvvisiCliente(idCliente)

    # Marca un avviso salvato come letto verificando che appartenga al cliente autenticato (RF1, RF22).
    def segnaAvvisoLetto(self, avviso: Avviso) -> Avviso:
        if not isinstance(avviso, Avviso) or avviso.getId() <= 0:
            raise ValueError("E' richiesto un avviso salvato valido.")
        salvato = self._archivio.trovaAvviso(avviso.getId())
        if salvato is None:
            raise LookupError(f"Avviso {avviso.getId()} non trovato.")
        if self._autenticazione is not None:
            u = self._autenticazione.verificaRuolo(RuoloUtente.CLIENTE)
            if salvato.getCliente().getId() != u.getId():
                raise PermissionError("Non puoi modificare un avviso destinato a un altro cliente.")
        salvato.segnaLetto()
        avviso.segnaLetto()
        return self._archivio.salvaAvviso(salvato)


# Aggrega i dati operativi e contabili per i report mensili e l'occupazione dei corsi (RF20).
class GestoreStatistiche(IStatistiche):

    # Inizializza il gestore statistiche con le porte di consultazione incassi e occupazione.
    def __init__(
        self,
        archivio: Optional[IArchivio] = None,
        consultazioneIncassi: Optional[IConsultazioneIncassi] = None,
        consultazioneOccupazione: Optional[IConsultazioneOccupazione] = None,
        autenticazione: Optional[GestoreAutenticazione] = None,
    ) -> None:
        self._archivio: Optional[IArchivio] = archivio
        self._consultazioneIncassi: Optional[IConsultazioneIncassi] = consultazioneIncassi
        self._consultazioneOccupazione: Optional[IConsultazioneOccupazione] = consultazioneOccupazione
        self._autenticazione: Optional[GestoreAutenticazione] = autenticazione

    # Collega le porte di consultazione verso Amministrazione e Attivita'.
    def setCollaboratori(
        self,
        consultazioneIncassi: IConsultazioneIncassi,
        consultazioneOccupazione: IConsultazioneOccupazione,
    ) -> None:
        self._consultazioneIncassi = consultazioneIncassi
        self._consultazioneOccupazione = consultazioneOccupazione

    # Collega il gestore autenticazione per riservare i report all'Amministratore.
    def setAutenticazione(self, autenticazione: GestoreAutenticazione) -> None:
        self._autenticazione = autenticazione

    # Verifica che la sessione corrente appartenga a un Amministratore.
    def _verifica_admin(self) -> None:
        if self._autenticazione is not None:
            self._autenticazione.verificaRuolo(RuoloUtente.AMMINISTRATORE)

    # Calcola il totale degli incassi confermati nel mese e anno indicati (RF20, UC20).
    def reportIncassiMensili(self, anno: int, mese: int) -> Decimal:
        self._verifica_admin()
        if not isinstance(anno, int) or isinstance(anno, bool) or anno < 2000 or anno > 9999:
            raise ValueError("L'anno di riferimento non e' valido.")
        if not isinstance(mese, int) or isinstance(mese, bool) or mese < 1 or mese > 12:
            raise ValueError("Il mese di riferimento deve essere compreso tra 1 e 12.")

        if self._consultazioneIncassi is None:
            raise NotImplementedError("Collegare IConsultazioneIncassi per estrarre i pagamenti.")

        ultimo_giorno = calendar.monthrange(anno, mese)[1]
        inizio = date(anno, mese, 1)
        fine = date(anno, mese, ultimo_giorno)
        pagamenti = self._consultazioneIncassi.consultaIncassiCompletati(inizio, fine)

        totale = Decimal("0.00")
        for pag in pagamenti:
            if pag.incassoConfermato():
                totale += Decimal(f"{pag.getImporto():.2f}")
        return totale

    # Calcola lezioni totali, posti e tasso medio di occupazione nell'intervallo richiesto (RF20, UC20).
    def statisticheOccupazione(self, inizio: date, fine: date) -> Mapping[str, Any]:
        self._verifica_admin()
        if not isinstance(inizio, date) or not isinstance(fine, date) or fine < inizio:
            raise ValueError("Intervallo di date per le statistiche non valido.")

        if self._consultazioneOccupazione is None:
            raise NotImplementedError("Collegare IConsultazioneOccupazione per estrarre l'occupazione.")

        dati_lezioni = self._consultazioneOccupazione.consultaOccupazione(inizio, fine)
        totale_lezioni = len(dati_lezioni)
        posti_totali = 0
        prenotazioni_totali = 0

        for voce in dati_lezioni.values():
            if isinstance(voce, Mapping):
                posti_totali += int(voce.get("capienzaMassima", 0))
                prenotazioni_totali += int(voce.get("postiPrenotati", 0))

        tasso_medio = (prenotazioni_totali / posti_totali * 100.0) if posti_totali > 0 else 0.0
        return {
            "inizio": inizio,
            "fine": fine,
            "totaleLezioni": totale_lezioni,
            "postiTotali": posti_totali,
            "prenotazioniConfermate": prenotazioni_totali,
            "percentualeOccupazioneMedia": round(tasso_medio, 2),
            "dettaglioLezioni": dict(dati_lezioni),
        }