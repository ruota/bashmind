import unittest

from bashmind.risk import assess


class RiskTests(unittest.TestCase):
    def test_low(self):
        self.assertEqual(assess("git status").level, "low")

    def test_medium(self):
        self.assertEqual(assess("rm old.log").level, "medium")

    def test_high(self):
        self.assertEqual(assess("sudo apt install jq").level, "high")

    def test_critical(self):
        self.assertEqual(assess("rm -rf /").level, "critical")


if __name__ == "__main__":
    unittest.main()
