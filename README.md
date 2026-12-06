# Gestionale Palestra

Progetto di **Ingegneria del Software** — Università Politecnica delle Marche (Anno Accademico 2025/2026).  
**Autori:** Michele Tartabini, Francesco Napoli, Michele Raganini.

---

## Descrizione Progetto

Il progetto consiste nella realizzazione di un sistema gestionale desktop dedicato alle palestre. L'obiettivo principale è quello di digitalizzare e semplificare i processi amministrativi, riducendo gli errori legati alla gestione manuale e offrendo ai clienti un servizio maggiormente personalizzato.

Il gestionale desktop prevede tre ruoli. L'amministratore gestisce clienti, account, abbonamenti, pagamenti e report. Per svolgere le mansioni assegnate in palestra, gli allenatori possono consultare il calendario dei corsi e i propri turni e gestire le schede di allenamento dei clienti. I clienti accedono alle funzioni a loro riservate dalla stessa applicazione desktop installata sui terminali della palestra.

Rispetto a un gestionale standard, il sistema presenta alcune particolarità pensate per le esigenze specifiche delle strutture sportive:

- **Architettura leggera e portatile**: I dati applicativi sono conservati in un database SQLite locale, senza un server di database separato.
- **Gestione degli abbonamenti**: L'amministratore può aggiungere mesi a un abbonamento attivo, passare a una tipologia annuale, sospenderlo o annullarlo. Il sistema aggiorna lo stato e, se necessario, ricalcola la scadenza.
- **Gestione anti-sovraffollamento**: Ogni lezione ha una capienza massima. Il sistema controlla i posti disponibili prima di confermare una prenotazione.
- **Automazione delle manutenzioni e avvisi**: All'avvio e al cambio di data mentre l'app è aperta, il gestionale verifica le scadenze di abbonamenti e certificati medici e genera gli avvisi previsti. Il backup dei dati è automatico e giornaliero, all'ora impostata dall'amministratore, che può anche ripristinare i dati.

---

## Tecnologie Utilizzate

- **Python 3.12** (logica di dominio, servizi applicativi e gestione permessi per ruolo)
- **PyQt6** (interfaccia grafica desktop in lingua italiana)
- **SQLite (`sqlite3` + SQLite Backup API)** (database locale `palestra.sqlite` e copie di sicurezza coerenti comprensive di allegati)
- **`unittest`** (suite di test unitari e di integrazione su database SQLite temporaneo)

---

## Struttura del Progetto

```text
GestionalePalestra/
├── main.py                      # Punto di ingresso dell'applicazione e assemblaggio servizi
├── environment.yml              # Definizione ambiente Conda (Python 3.12 + PyQt6)
├── requirements.txt             # Dipendenze pip
├── data/                        # Database locale palestra.sqlite e cartella backup (generati a runtime)
├── app/
│   ├── utente/                  # Modelli e gestori autenticazione/anagrafica
│   ├── amministrazione/         # Abbonamenti, tipologie, sospensioni, pagamenti e ricevute PDF
│   ├── attivita/                # Corsi, lezioni, prenotazioni, turni e schede di allenamento
│   ├── sistema/                 # Backup automatico, controllo scadenze, avvisi e statistiche
│   ├── interfaces/              # Contratti inter-componente e interfaccia IArchivio
│   ├── persistence/             # Implementazione ArchivioSQLite
│   └── views/                   # Finestre PyQt6 (Login, Amministratore, Allenatore, Cliente) e stile QSS
└── tests/
    ├── test_domain.py           # Unit test del dominio e del cablaggio componenti
    └── test_integration_sqlite.py  # Test di integrazione end-to-end su SQLite
```

---

## Installazione e Avvio

### Opzione 1 — Conda (consigliata)

```bash
conda env create -f GestionalePalestra/environment.yml
conda activate gestionale-palestra
python GestionalePalestra/main.py
```

### Opzione 2 — Ambiente virtuale `venv` + `pip`

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r GestionalePalestra/requirements.txt
python GestionalePalestra/main.py
```

Al primo avvio, rilevando l'assenza di account nel database locale `GestionalePalestra/data/palestra.sqlite`, il gestionale guida automaticamente alla creazione dell'account **Amministratore** principale.

---

## Esecuzione dei Test

Dalla cartella principale del repository:

```bash
python -m unittest discover -s GestionalePalestra/tests -v
```
