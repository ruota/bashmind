# BashMind

BashMind brings a low-latency GPT assistant directly into your Bash command line.
Press a shortcut, describe what you want, and the proposed command is inserted into
the Readline buffer **without being executed automatically**.

> Status: **usable alpha**. Linux and macOS with Bash 4 or later are supported. It works
> inside tmux and byobu without any additional plugin.

## At a glance

| Shortcut | Action |
| --- | --- |
| `Ctrl-G` | Generate a command or complete the current line |
| `Alt-G` | Explain the current line |
| `Ctrl-X Ctrl-G` | Fix the current line or the last failed command |

Example:

```text
$ <Ctrl-G>
AI> show the five largest files modified this week
```

BashMind inserts a suggestion like:

```bash
find . -type f -mtime -7 -printf '%s %p\n' | sort -nr | head -n 5
```

You are still inside Readline: edit the command, clear it, or press `Enter` to run it.

## Features

- local daemon over a Unix socket to keep the OpenAI client warm and reuse connections;
- Responses API with structured JSON output;
- default model `gpt-5-nano`, configurable;
- bounded session context: directory, installed tools, Git, history and exit status;
- local redaction of API keys, tokens, passwords, URL credentials and private keys;
- local risk classification for destructive operations;
- output validation: generated commands are hygiene-normalized, checked with `bash -n` for
  valid syntax, and rejected when they try to inject a remote/destructive second command
  (e.g. `curl | sh`, `eval`, decode-to-shell), before being inserted into the buffer;
- no file content is read and no environment variable values are sent;
- idempotent install and uninstall;
- unit, daemon, packaging, installer and interactive pseudo-TTY tests.

## Requirements

- Bash **4.0 or later**;
- Python **3.10 or later**;
- Linux or macOS with Unix sockets;
- an [OpenAI API](https://platform.openai.com/api-keys) key.

A ChatGPT subscription does not automatically include API consumption. On macOS the
system Bash is often too old; install a recent version, for example with Homebrew, and
run it as your interactive shell.

## Installation

```bash
git clone https://github.com/sheetstreetsound/bashmind.git
cd bashmind
./install.sh
```

Then configure your key in your password manager or in your shell config:

```bash
export OPENAI_API_KEY='...'
source ~/.bashrc
bashmind doctor
```

The installer creates a virtual environment in `~/.local/share/bashmind`, links the
executables into `~/.local/bin` and appends a delimited block to `~/.bashrc`.

### Manual installation with pip

```bash
python3 -m pip install --user .
bashmind install
source ~/.bashrc
```

## Usage

### Generate a command

From an empty line press `Ctrl-G`:

```text
AI> find which process is using port 8080
```

### Inline request

Write a request prefixed with `??` and press `Ctrl-G`:

```text
?? show the already-merged Git branches
```

### Complete a line

Type a partial command, press `Ctrl-G` and then simply press `Enter` at the
`AI [...]` prompt. BashMind uses the `complete` mode and keeps the intent of the
current line.

### Fix an error

```text
$ git chekout main
bash: ...
$ <Ctrl-X Ctrl-G>
```

The shortcut uses the last recorded command and its exit status even on an empty
line. The corrected command is only inserted.

### Explain a command

Type or recall a command and press `Alt-G`. The explanation appears above the prompt
without modifying the line.

## CLI

```bash
bashmind suggest -q "show the processes consuming the most memory"
bashmind complete -q "find . -type"
bashmind explain -c "find . -type f -mtime -7 -print"
bashmind fix -c "git chekout main" --exit-code 1
bashmind doctor
bashmind daemon status
bashmind config show
```

For structured metadata:

```bash
bashmind suggest -q "show the Git status" --json
```

## Configuration

```bash
bashmind config init
bashmind config path
```

The default file is `~/.config/bashmind/config.toml` and is created with `0600`
permissions.

```toml
[bashmind]
model = "gpt-5-nano"
reasoning_effort = "minimal"
timeout_seconds = 15.0
max_output_tokens = 1024
history_lines = 12
directory_entries = 35
include_history = true
include_directory_listing = true
include_git_context = true
daemon_enabled = true
# api_base = "https://api.openai.com/v1"
```

Supported environment variables:

| Variable | Meaning |
| --- | --- |
| `OPENAI_API_KEY` | API key |
| `OPENAI_BASE_URL` | OpenAI-compatible endpoint |
| `BASHMIND_MODEL` | temporary model override |
| `BASHMIND_REASONING_EFFORT` | `none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max` |
| `BASHMIND_TIMEOUT` | request timeout |
| `BASHMIND_DAEMON` | enable or disable the daemon |
| `BASHMIND_HISTORY_LINES` | number of history lines to include |

After changing the configuration, restart the daemon:

```bash
bashmind daemon stop
```

It will restart automatically on the next request.

## How latency is reduced

```text
Bash / Readline
      │ Ctrl-G
      ▼
Light CLI ── Unix socket ── persistent daemon ── OpenAI Responses API
      │
      └── bounded, redacted local context
```

The daemon avoids importing Python and initializing the client on every keypress. In
addition, BashMind uses very short output, `none` reasoning by default, and a
constrained JSON response. Total latency still depends on the network, the model, the
service load, and your API plan.

The Realtime API is not required for this flow: the result must be a single complete
line before it can be inserted into Readline. It remains a possible evolution for
voice input or visual streaming.

## Privacy and security

By default the following may be sent:

- the request and the current line;
- the current directory path and a limited list of names;
- the Git branch, status and remote names;
- a bounded portion of the history;
- exit status and available tools.

File contents and environment variable values are never sent. Before the request,
BashMind strips common secret patterns. Redaction is a heuristic defense, not an
absolute guarantee: disable history or directory listing when working with sensitive
data.

Commands with patterns such as `sudo`, `rm -rf`, `mkfs`, `curl | sh`,
`git reset --hard`, `kubectl delete` or `terraform destroy` receive a local warning.
This classification is not a sandbox and can produce false positives or negatives.

See [SECURITY.md](SECURITY.md) for the full security model.

## tmux and byobu

No dedicated plugin is needed. BashMind integrates with Readline, so it keeps working
inside tmux and byobu. If `Ctrl-G` is already captured by your multiplexer config,
change the binding generated by `bashmind init bash` or free that combination.

## Troubleshooting

### `bashmind: command not found`

Add `~/.local/bin` to your `PATH`:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

### The shortcut does not respond

```bash
bash --version
bind -X | grep bashmind
bashmind doctor
```

Check that your current shell is Bash 4+ and that `~/.bashrc` is actually loaded.

### The daemon does not start

```bash
bashmind daemon stop
bashmind daemon start
cat ~/.cache/bashmind/bashmind.log
```

When `XDG_RUNTIME_DIR` is available, the socket, PID and log are created there instead
of in the user cache.

### The model does not exist for my account

Choose an available model:

```bash
BASHMIND_MODEL='gpt-4o-mini' bashmind suggest -q "pwd"
```

or edit `config.toml`.

## Uninstall

```bash
./uninstall.sh
```

The configuration in `~/.config/bashmind` is intentionally kept.

## Development

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
make check
```

Main targets:

```bash
make test          # unit and pseudo-TTY tests
make check         # tests, compileall and Bash syntax
make package       # build the wheel
make smoke-install # install/uninstall in a temporary HOME
```

The tests make no real API requests. The pseudo-TTY test explicitly verifies that the
command is inserted but not executed, and that the fix recovers the correct command
and exit status.

## Current limitations

- Bash/Readline only;
- no full automatic capture of `stderr`;
- no persistent semantic history search;
- redaction and risk classification are heuristic;
- no guarantee that the generated command is correct or safe.

## Roadmap

- optional, bounded capture of the last `stderr`;
- local semantic history search;
- non-blocking ghost text suggestions;
- Zsh and Fish adapters;
- configurable policies to block command categories;
- latency benchmarks across different models.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md). Bugs and suggestions should include the Bash
version, operating system, Python version, and a redacted `bashmind doctor` output.

## License

[MIT](LICENSE)
