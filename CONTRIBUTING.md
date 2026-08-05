# Contribuire a BashMind

Grazie per l'interesse. BashMind modifica direttamente l'esperienza della shell, quindi le
modifiche devono privilegiare sicurezza, prevedibilità e compatibilità con configurazioni
Bash esistenti.

## Ambiente di sviluppo

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
make check
```

## Regole per le modifiche

- Il modello non deve mai eseguire comandi direttamente.
- Il risultato deve essere inserito nel buffer Readline e richiedere un Invio esplicito.
- Nuovo contesto inviato all'API deve essere documentato e disattivabile.
- Nuovi pattern sensibili richiedono test di redazione.
- Nuove operazioni distruttive richiedono test di classificazione del rischio.
- Gli hook Bash devono preservare `PROMPT_COMMAND`, exit status e configurazioni preesistenti.
- Evita dipendenze runtime non necessarie.

## Test

Aggiungi almeno un test che fallisce prima della correzione. Per modifiche ai keybinding o
agli hook usa un test pseudo‑TTY in `tests/test_shell_integration.py`.

I test non devono usare una vera chiave OpenAI né consumare API.

## Commit

Preferisci commit piccoli e descrittivi, in forma imperativa. Non includere segreti, log non
redatti, ambienti virtuali o artefatti di build.

## Segnalazioni di sicurezza

Non pubblicare credenziali o exploit funzionanti in una issue pubblica. Segui le indicazioni
in [SECURITY.md](SECURITY.md).
