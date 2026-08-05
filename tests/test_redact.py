import unittest

from bashmind.redact import clean_history, redact


class RedactTests(unittest.TestCase):
    def test_openai_key(self):
        output = redact("export OPENAI_API_KEY=sk-abcdefghijklmnopqrstuv")
        self.assertNotIn("abcdefghijkl", output)

    def test_password_flag(self):
        output = redact("tool --password hunter2")
        self.assertNotIn("hunter2", output)

    def test_quoted_secret_with_spaces(self):
        output = redact('export token="one two three" && echo safe')
        self.assertNotIn("one two three", output)
        self.assertIn("echo safe", output)

    def test_github_fine_grained_token(self):
        output = redact("github_pat_abcdefghijklmnopqrstuvwxyz123456789")
        self.assertNotIn("abcdefghijklmnopqrstuvwxyz", output)

    def test_history_indices_and_duplicates(self):
        self.assertEqual(clean_history("  41  git status\n 42 ls\n43 git status", 5), ["git status", "ls"])


if __name__ == "__main__":
    unittest.main()
