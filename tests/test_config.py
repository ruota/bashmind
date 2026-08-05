import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bashmind.config import Config, config_path, ensure_default_config, load_config


class ConfigTests(unittest.TestCase):
    def test_default_config_is_private_and_loadable(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
            os.environ, {"HOME": tmp}, clear=True
        ):
            path = ensure_default_config()
            self.assertEqual(path, Path(tmp) / ".config/bashmind/config.toml")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(load_config().model, "gpt-5.6-luna")

    def test_environment_overrides_and_clamps_values(self):
        env = {
            "HOME": "/tmp",
            "BASHMIND_TIMEOUT": "0.1",
            "BASHMIND_MAX_OUTPUT_TOKENS": "99999",
            "BASHMIND_HISTORY_LINES": "-5",
            "BASHMIND_MODEL": " custom-model ",
        }
        with mock.patch.dict(os.environ, env, clear=True):
            cfg = load_config()
        self.assertEqual(cfg.timeout_seconds, 1.0)
        self.assertEqual(cfg.max_output_tokens, 2048)
        self.assertEqual(cfg.history_lines, 0)
        self.assertEqual(cfg.model, "custom-model")

    def test_invalid_reasoning_effort_is_rejected(self):
        with mock.patch.dict(
            os.environ,
            {"HOME": "/tmp", "BASHMIND_REASONING_EFFORT": "turbo"},
            clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "reasoning_effort"):
                load_config()


if __name__ == "__main__":
    unittest.main()
