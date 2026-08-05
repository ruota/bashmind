# BashMind

BashMind porta un assistente GPT a bassa latenza direttamente nella riga di comando di Bash.
Premi una scorciatoia, descrivi ciò che vuoi fare e il comando proposto viene inserito nel
buffer Readline **senza essere eseguito automaticamente**.

> Stato: **alpha utilizzabile**. Il progetto è pensato per Linux e per macOS con Bash 4 o
> successivo. Dentro tmux e byobu funziona senza plugin aggiuntivi.

## In breve

| Scorciatoia | Azione |
| --- | --- |
| `Ctrl-G` | Genera un comando o completa la riga corrente |
| `Alt-G` | Spiega la riga corrente |
| `Ctrl-X Ctrl-G` | Corregge la riga oppure l'ultimo comando fallito |

Esempio:

```text
$ <Ctrl-G>
AI> mostra i cinque file più grandi modificati questa settimana
```

BashMind inserisce una proposta simile a questa:

```bash
find . -type f -mtime -7 -printf '%s %p\n' | sort -nr | head -n 5
```

A questo punto sei ancora dentro Readline: puoi modificare il comando, cancellarlo o premere
`Invio` per eseguirlo.

## Caratteristiche

- daemon locale con socket Unix per mantenere pronto il client OpenAI e riusare le connessioni;
- Responses API con output JSON strutturato;
- modello predefinito `gpt-5.6-luna`, configurabile;
- contesto limitato della sessione: directory, strumenti installati, Git, history ed exit status;
- redazione locale di API key, token, password, credenziali URL e chiavi private;
- classificazione locale del rischio per operazioni distruttive;
- nessuna lettura del contenuto dei file e nessun invio dei valori delle variabili d'ambiente;
- installazione e disinstallazione idempotenti;
- test unitari, daemon, packaging, installer e test interattivi pseudo‑TTY.

## Requisiti

- Bash **4.0 o successivo**;
- Python **3.10 o successivo**;
- Linux oppure macOS con socket Unix;
- una chiave per la [OpenAI API](https://platform.openai.com/api-keys).

L'abbonamento ChatGPT non include automaticamente il consumo delle API. Su macOS il Bash di
sistema è spesso troppo vecchio; installa una versione recente, per esempio con Homebrew, e
avviala come shell interattiva.

## Installazione

```bash
git clone https://github.com/sheetstreetsound/bashmind.git
cd bashmind
./install.sh
```

Poi configura la chiave nel tuo password manager o nella configurazione della shell:

```bash
export OPENAI_API_KEY='...'
source ~/.bashrc
bashmind doctor
```

L'installer crea un ambiente virtuale in `~/.local/share/bashmind`, collega gli eseguibili in
`~/.local/bin` e aggiunge un blocco delimitato a `~/.bashrc`.

### Installazione manuale con pip

```bash
python3 -m pip install --user .
bashmind install
source ~/.bashrc
```

## Uso

### Generare un comando

Da una riga vuota premi `Ctrl-G`:

```text
AI> trova quale processo sta usando la porta 8080
```

### Richiesta inline

Scrivi una richiesta con il prefisso `??` e premi `Ctrl-G`:

```text
?? mostra i branch Git già uniti
```

### Completare una riga

Scrivi un comando parziale, premi `Ctrl-G` e poi premi semplicemente `Invio` alla richiesta
`AI [...]`. BashMind usa la modalità `complete` e mantiene l'intenzione della riga corrente.

### Correggere un errore

```text
$ git chekout main
bash: ...
$ <Ctrl-X Ctrl-G>
```

La scorciatoia usa l'ultimo comando registrato e il suo exit status anche quando la riga è
vuota. Il comando corretto viene soltanto inserito.

### Spiegare un comando

Scrivi o richiama un comando e premi `Alt-G`. La spiegazione appare sopra il prompt senza
modificare la riga.

## CLI

```bash
bashmind suggest -q "mostra i processi che consumano più memoria"
bashmind complete -q "find . -type"
bashmind explain -c "find . -type f -mtime -7 -print"
bashmind fix -c "git chekout main" --exit-code 1
bashmind doctor
bashmind daemon status
bashmind config show
```

Per ottenere metadati strutturati:

```bash
bashmind suggest -q "mostra lo stato Git" --json
```

## Configurazione

```bash
bashmind config init
bashmind config path
```

Il file predefinito è `~/.config/bashmind/config.toml` e viene creato con permessi `0600`.

```toml
[bashmind]
model = "gpt-5.6-luna"
reasoning_effort = "none"
timeout_seconds = 15.0
max_output_tokens = 220
history_lines = 12
directory_entries = 35
include_history = true
include_directory_listing = true
include_git_context = true
daemon_enabled = true
# api_base = "https://api.openai.com/v1"
```

Variabili d'ambiente supportate:

| Variabile | Significato |
| --- | --- |
| `OPENAI_API_KEY` | chiave API |
| `OPENAI_BASE_URL` | endpoint OpenAI compatibile |
| `BASHMIND_MODEL` | override temporaneo del modello |
| `BASHMIND_REASONING_EFFORT` | `none`, `low`, `medium`, `high`, `xhigh`, `max` |
| `BASHMIND_TIMEOUT` | timeout della richiesta |
| `BASHMIND_DAEMON` | abilita o disabilita il daemon |
| `BASHMIND_HISTORY_LINES` | numero di righe di history incluse |

Dopo una modifica alla configurazione, riavvia il daemon:

```bash
bashmind daemon stop
```

Si riavvierà automaticamente alla richiesta successiva.

## Come viene ridotta la latenza

```text
Bash / Readline
      │ Ctrl-G
      ▼
CLI leggera ── socket Unix ── daemon persistente ── OpenAI Responses API
      │
      └── contesto locale limitato e redatto
```

Il daemon evita di importare Python e inizializzare il client a ogni pressione. Inoltre
BashMind usa output molto corto, reasoning `none` per impostazione predefinita e una risposta
JSON vincolata. La latenza totale dipende comunque dalla rete, dal modello, dal carico del
servizio e dal piano API.

La Realtime API non è necessaria per questo flusso: il risultato deve essere una singola riga
completa prima di poterla inserire in Readline. Rimane una possibile evoluzione per input
vocale o streaming visivo.

## Privacy e sicurezza

Per impostazione predefinita possono essere inviati:

- la richiesta e la riga corrente;
- il percorso della directory corrente e un elenco limitato di nomi;
- branch, stato e nomi dei remote Git;
- una porzione limitata della history;
- exit status e strumenti disponibili.

Non vengono inviati contenuti dei file né valori delle variabili d'ambiente. Prima della
richiesta, BashMind rimuove pattern comuni di segreti. La redazione è una difesa euristica,
non una garanzia assoluta: disabilita history o directory listing quando lavori con dati
sensibili.

Comandi con pattern come `sudo`, `rm -rf`, `mkfs`, `curl | sh`, `git reset --hard`,
`kubectl delete` o `terraform destroy` ricevono un avviso locale. Questa classificazione non
è un sandbox e può produrre falsi positivi o falsi negativi.

Consulta [SECURITY.md](SECURITY.md) per il modello di sicurezza completo.

## tmux e byobu

Non serve un plugin dedicato. BashMind si integra con Readline, quindi continua a funzionare
all'interno di tmux e byobu. Se `Ctrl-G` è già intercettato dalla configurazione del
multiplexer, cambia il binding generato da `bashmind init bash` oppure libera la combinazione.

## Risoluzione dei problemi

### `bashmind: command not found`

Aggiungi `~/.local/bin` al `PATH`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

### La scorciatoia non risponde

```bash
bash --version
bind -X | grep bashmind
bashmind doctor
```

Controlla che la shell corrente sia Bash 4+ e che `~/.bashrc` venga realmente caricato.

### Il daemon non parte

```bash
bashmind daemon stop
bashmind daemon start
cat ~/.cache/bashmind/bashmind.log
```

Quando `XDG_RUNTIME_DIR` è disponibile, socket, PID e log vengono creati lì invece che nella
cache utente.

### Il modello non esiste per il mio account

Scegli un modello disponibile:

```bash
BASHMIND_MODEL='gpt-5.6-terra' bashmind suggest -q "pwd"
```

oppure modifica `config.toml`.

## Disinstallazione

```bash
./uninstall.sh
```

La configurazione in `~/.config/bashmind` viene conservata intenzionalmente.

## Sviluppo

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
make check
```

Target principali:

```bash
make test          # unit e pseudo-TTY
make check         # test, compileall e sintassi Bash
make package       # crea il wheel
make smoke-install # installazione/disinstallazione in HOME temporanea
```

I test non fanno richieste reali all'API. Il test pseudo‑TTY verifica esplicitamente che il
comando sia inserito ma non eseguito e che la correzione recuperi comando ed exit status
corretti.

## Limiti attuali

- solo Bash/Readline;
- niente cattura automatica completa di `stderr`;
- nessuna ricerca semantica persistente nella history;
- redazione e classificazione del rischio euristiche;
- nessuna garanzia che il comando generato sia corretto o sicuro.

## Roadmap

- cattura opzionale e limitata dell'ultimo `stderr`;
- ricerca semantica locale nella history;
- suggerimenti ghost text non bloccanti;
- adapter Zsh e Fish;
- policy configurabili per bloccare categorie di comandi;
- benchmark di latenza con diversi modelli.

## Contribuire

Leggi [CONTRIBUTING.md](CONTRIBUTING.md). Bug e proposte dovrebbero includere versione di
Bash, sistema operativo, versione Python e output redatto di `bashmind doctor`.

## Licenza

[MIT](LICENSE)
