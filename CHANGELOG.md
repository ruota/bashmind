# Changelog

The format follows [Keep a Changelog](https://keepachangelog.com/) and the project uses
semantic versioning where possible.

## [0.2.0] - 2026-08-05

### Added

- structured JSON output for the Responses API;
- interactive pseudo-TTY tests for `Ctrl-G` and `Ctrl-X Ctrl-G`;
- daemon, configuration, context, installer and packaging tests;
- GitHub Actions CI across Python 3.10-3.14;
- complete installation, privacy and troubleshooting documentation.

### Fixed

- the fix now really uses the last failed command even from an empty prompt;
- `PROMPT_COMMAND` preserves the exit status for pre-existing hooks;
- `rm -r -f /` and long flags are recognized as critical risk;
- redaction of quoted secrets and GitHub fine-grained tokens;
- TOML loading on Python 3.10;
- the daemon now properly waits for the ping during startup;
- uninstall works even when `~/.local/bin` is not in `PATH`;
- default model is now `gpt-5-nano`;
- `reasoning_effort = "none"` is no longer sent (unsupported by some models) and the
  default is `minimal`;
- default `max_output_tokens` raised to 1024 so structured JSON output is not truncated
  by the model's reasoning block;
- new output validation layer: commands are syntax-checked with `bash -n`, hygiene-normalized
  (control chars, `$ ` prefix, newline folding), and rejected on injection patterns such as
  `curl | sh`, `eval`, decode-to-shell or destructive commands (including recursive/root
  `rm`, `mkfs`, `dd` to a device, `shred`, `git reset --hard`, `terraform destroy`, and
  system shutdown, whether alone or chained);
- extended destructive-pattern coverage in the risk classifier (`shred`, `/etc` overwrite,
  `kubeadm reset`, firewall/systemctl and inline-rewrite rules).

## [0.1.0] - 2026-08-05

### Added

- first Bash/Readline prototype;
- local daemon;
- command generation, explanation and fixing;
- Git, directory and history context;
- secret redaction and local risk classification.
