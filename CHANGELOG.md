# Changelog

Il formato segue [Keep a Changelog](https://keepachangelog.com/) e il progetto usa versioni
semantiche finché possibile.

## [0.2.0] - 2026-08-05

### Aggiunto

- output JSON strutturato per la Responses API;
- test interattivi pseudo‑TTY per `Ctrl-G` e `Ctrl-X Ctrl-G`;
- test di daemon, configurazione, contesto, installer e packaging;
- CI GitHub Actions su Python 3.10–3.14;
- documentazione completa di installazione, privacy e troubleshooting.

### Corretto

- la correzione ora usa davvero l'ultimo comando fallito anche dal prompt vuoto;
- `PROMPT_COMMAND` conserva l'exit status per hook preesistenti;
- riconoscimento di `rm -r -f /` e flag lunghi come rischio critico;
- redazione di segreti quotati e token GitHub fine-grained;
- caricamento TOML su Python 3.10;
- attesa effettiva del ping durante l'avvio del daemon;
- disinstallazione anche quando `~/.local/bin` non è nel `PATH`.

## [0.1.0] - 2026-08-05

### Aggiunto

- primo prototipo Bash/Readline;
- daemon locale;
- generazione, spiegazione e correzione dei comandi;
- contesto Git, directory e history;
- redazione dei segreti e classificazione locale del rischio.
