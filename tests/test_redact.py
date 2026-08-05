import unittest

from bashmind.redact import clean_history, redact


class RedactTests(unittest.TestCase):
    def test_openai_key(self):
        output = redact("export OPENAI_API_KEY=sk-abcdefghijklmnopqrstuv")
        self.assertNotIn("abcdefghijkl", output)

    def test_password_flag(self):
        output = redact("tool --password hunter2")
        self.assertNotIn("hunter2", output)

    def test_history_indices(self):
        self.assertEqual(clean_history("  41  git status\n 42 ls", 5), ["git status", "ls"])


if __name__ == "__main__":
    unittest.main()
