# Contributing to BashMind

Thanks for your interest. BashMind changes the shell experience directly, so changes must
prioritize safety, predictability, and compatibility with existing Bash configurations.

## Development environment

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
make check
```

## Rules for changes

- The model must never execute commands directly.
- The result must be inserted into the Readline buffer and require an explicit `Enter`.
- New context sent to the API must be documented and disableable.
- New sensitive patterns require redaction tests.
- New destructive operations require risk-classification tests.
- Bash hooks must preserve `PROMPT_COMMAND`, exit status and pre-existing configurations.
- Avoid unnecessary runtime dependencies.

## Tests

Add at least one test that fails before your fix. For keybinding or hook changes use a
pseudo-TTY test in `tests/test_shell_integration.py`.

Tests must not use a real OpenAI key or consume API resources.

## Commits

Prefer small, descriptive commits in the imperative mood. Do not include secrets,
unredacted logs, virtual environments, or build artifacts.

## Security reports

Do not publish credentials or working exploits in a public issue. Follow the guidance in
[SECURITY.md](SECURITY.md).
