import unittest

from bashmind.engine import Engine, _clean_model_text


class EngineParseTests(unittest.TestCase):
    def test_parse_plain_json(self):
        value = Engine._parse_json('{"command":"ls","explanation":"lista"}')
        self.assertEqual(value["command"], "ls")

    def test_parse_fenced_json(self):
        value = Engine._parse_json('```json\n{"command":"pwd","explanation":"cwd"}\n```')
        self.assertEqual(value["command"], "pwd")

    def test_reject_text(self):
        with self.assertRaises(ValueError):
            Engine._parse_json("use ls")

    def test_control_characters_are_removed(self):
        self.assertEqual(_clean_model_text("echo\x1b[31m bad\x00", 100), "echo[31m bad")


if __name__ == "__main__":
    unittest.main()
