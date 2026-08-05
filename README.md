# BashMind

BashMind porta un assistente GPT a bassa latenza dentro Bash.

- **Ctrl-G**: descrivi il comando in linguaggio naturale o completa la riga.
- **Alt-G**: spiega la riga corrente.
- **Ctrl-X Ctrl-G**: prova a correggere la riga corrente.
- Il risultato viene **solo inserito** nel buffer Readline: non parte mai automaticamente.
- Un daemon locale mantiene pronto il client OpenAI e riusa le connessioni.
- Segreti comuni vengono rimossi da history e contesto prima della richiesta.
- I comandi rischiosi ricevono un avviso locale indipendente dal modello.

## Requisiti

- Linux o macOS con Bash e socket Unix.
- Python 3.10 o successivo.
- Una chiave API OpenAI in `OPENAI_API_KEY`.

## Installazione rapida

```bash
cd bashmind
./install.sh
export OPENAI_API_KEY='la-tua-chiave'
source ~/.bashrc
```

La chiave non viene salvata da BashMind. L’uso dell’API è fatturato separatamente da ChatGPT. Per renderla persistente, usa il tuo
password manager, un keyring o un file protetto che esporta la variabile.

## Uso

Premi `Ctrl-G` da una riga vuota e scrivi:

```text
mostra i cinque file più grandi in questa cartella
```

BashMind potrebbe inserire:

```bash
find . -maxdepth 1 -type f -printf '%s %p\n' | sort -nr | head -n 5
```

Puoi anche preparare la richiesta direttamente nella riga:

```text
?? trova il processo che usa la porta 8080
```

poi premere `Ctrl-G`.

Da CLI:

```bash
bashmind suggest -q "mostra i branch Git già uniti"
bashmind explain -c "find . -type f -mtime -7 -print"
bashmind fix -c "git chekout main" --exit-code 1
bashmind doctor
bashmind daemon status
```

## Configurazione

```bash
bashmind config init
bashmind config path
```

File predefinito: `~/.config/bashmind/config.toml`.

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
```

Dopo aver cambiato il file, riavvia il daemon con `bashmind daemon stop`; si riavvierà automaticamente alla richiesta successiva.

Il modello è configurabile anche temporaneamente:

```bash
BASHMIND_MODEL=gpt-5-mini bashmind suggest -q "..."
```

## Perché non usa la Realtime API

Per inserire un comando serve comunque una risposta testuale completa e valida.
BashMind riduce la latenza con un modello rapido, output molto corto, reasoning
minimo e un daemon persistente. La Realtime API diventa utile soprattutto per
un'interfaccia vocale o una sessione WebSocket continua.

## Privacy

Per impostazione predefinita possono essere inviati:

- richiesta e riga corrente;
- directory corrente e un elenco limitato di nomi presenti;
- branch/stato Git;
- una piccola porzione della history, dopo redazione locale.

Non vengono inviati valori delle variabili d'ambiente o contenuti dei file.
Disattiva le sezioni non desiderate nel file di configurazione.

## Sviluppo e test

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
make check
```

I test non chiamano l'API.

## Limiti attuali

- Bash/Readline soltanto; tmux e byobu funzionano perché ospitano Bash, senza plugin dedicato.
- La correzione usa comando ed exit status, non cattura automaticamente tutto `stderr`.
- Il controllo del rischio è euristico e non sostituisce la revisione umana.
