# Sicurezza

## Modello di sicurezza

BashMind non esegue il comando generato dal modello. Lo inserisce nel buffer Readline e
richiede una pressione esplicita di `Invio`. Questa separazione è la principale barriera di
sicurezza, ma non sostituisce la revisione umana.

Prima dell'invio, BashMind redige pattern comuni di API key, token, password, credenziali
incorporate negli URL e blocchi di chiavi private. Non invia valori delle variabili
d'ambiente né contenuti dei file. Possono essere inviati nomi di file, percorso corrente,
metadati Git, riga corrente e una porzione della history.

History, directory listing e contesto Git possono essere disabilitati in
`~/.config/bashmind/config.toml`.

Socket Unix e configurazione sono creati con permessi riservati all'utente. I comandi
proposti vengono classificati localmente per pattern distruttivi. La classificazione e la
redazione sono euristiche: possono non riconoscere ogni caso.

## Ambito non coperto

BashMind non è:

- un sandbox;
- un sistema di autorizzazione;
- un validatore formale dei comandi shell;
- una protezione contro un account utente locale già compromesso;
- una garanzia che un modello o endpoint OpenAI compatibile sia affidabile.

## Segnalare una vulnerabilità

Usa una segnalazione privata tramite GitHub Security Advisories quando il repository è
pubblicato. Non inserire segreti reali, dati personali o exploit completi in issue pubbliche.
Indica versione, sistema operativo, Bash, Python e una riproduzione minima redatta.
