import unittest

from bashmind.risk import assess


class RiskTests(unittest.TestCase):
    def test_low(self):
        self.assertEqual(assess("git status").level, "low")

    def test_medium(self):
        self.assertEqual(assess("rm old.log").level, "medium")

    def test_high(self):
        self.assertEqual(assess("sudo apt install jq").level, "high")
        self.assertEqual(assess("rm -r -f /tmp/cache").level, "high")

    def test_critical_combined_split_and_long_flags(self):
        for command in ("rm -rf /", "rm -r -f /", "rm --recursive --force /"):
            with self.subTest(command=command):
                self.assertEqual(assess(command).level, "critical")


if __name__ == "__main__":
    unittest.main()
