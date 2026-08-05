import unittest

from bashmind.engine import Engine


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


if __name__ == "__main__":
    unittest.main()
