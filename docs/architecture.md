# Architecture

## Components

1. **Readline widget** — collects the request, current line, cursor position, a bounded
   history and the last exit status.
2. **CLI** — loads the configuration, gathers the context and talks to the daemon.
3. **Unix daemon** — keeps a persistent `OpenAI` client and handles concurrent requests.
4. **Engine** — builds the Responses API payload, applies Structured Outputs and
   normalizes the result.
5. **Local safety layer** — redacts the context and classifies the returned command.

## Local protocol

The client opens a Unix socket, sends a newline-terminated JSON object and reads a single
newline-terminated JSON response. Messages over 1 MiB are rejected. The runtime directory
is `0700` and the socket is `0600`.

## Flow

```text
keypress
  -> bind -x function
  -> bashmind CLI
  -> context collection
  -> Unix socket
  -> daemon / Engine
  -> OpenAI Responses API
  -> JSON parse + risk assessment
  -> stdout: command only
  -> READLINE_LINE
```

Metadata and warnings go to `stderr`, so `stdout` stays suitable for insertion into the
buffer.

## Choices

### Daemon instead of a per-request process

The client import, TLS configuration, and connection pooling have a noticeable cost in an
interactive shortcut. The daemon keeps these objects alive without modifying tmux or the
terminal emulator.

### No automatic execution

The UI keeps two separate actions: generate and then run. Even low-risk commands require
an explicit `Enter` from the user.

### Bounded context

File names and history help the model but increase privacy risk. That is why they are
bounded, redacted, documented and disableable.
