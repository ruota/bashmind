# Architettura

## Componenti

1. **Widget Readline** — raccoglie richiesta, riga, posizione del cursore, history limitata e
   ultimo exit status.
2. **CLI** — carica la configurazione, raccoglie il contesto e parla con il daemon.
3. **Daemon Unix** — mantiene un `OpenAI` client persistente e gestisce richieste concorrenti.
4. **Engine** — costruisce il payload Responses API, applica Structured Outputs e normalizza
   il risultato.
5. **Safety layer locale** — redige il contesto e classifica il comando restituito.

## Protocollo locale

Il client apre un socket Unix, invia un oggetto JSON terminato da newline e legge una sola
risposta JSON terminata da newline. Messaggi oltre 1 MiB vengono rifiutati. La directory del
runtime è `0700` e il socket è `0600`.

## Flusso

```text
keypress
  -> funzione bind -x
  -> bashmind CLI
  -> raccolta contesto
  -> socket Unix
  -> daemon / Engine
  -> OpenAI Responses API
  -> parse JSON + risk assessment
  -> stdout: solo comando
  -> READLINE_LINE
```

Metadati e avvisi vanno su `stderr`, così `stdout` rimane adatto all'inserimento nel buffer.

## Scelte

### Daemon invece di un processo per richiesta

L'import del client, la configurazione TLS e il connection pooling hanno un costo percepibile
in uno shortcut interattivo. Il daemon mantiene questi oggetti vivi senza modificare tmux o
il terminal emulator.

### Nessuna esecuzione automatica

La UI mantiene due azioni separate: generare e poi eseguire. Anche i comandi a rischio basso
richiedono l'Invio dell'utente.

### Contesto limitato

I nomi dei file e la history aiutano il modello ma aumentano il rischio privacy. Per questo
sono limitati, redatti, documentati e disattivabili.
