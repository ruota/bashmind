import json
import unittest

from bashmind.config import Config
from bashmind.engine import Engine


class _FakeResponse:
    output_text = json.dumps({"command": "git status", "explanation": "Mostra lo stato."})
    model = "fake-model"


class _Responses:
    def __init__(self):
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return _FakeResponse()


class _FakeClient:
    def __init__(self):
        self.responses = _Responses()


class RequestTests(unittest.TestCase):
    def test_request_uses_responses_api_shape(self):
        engine = Engine(Config(model="fake", reasoning_effort="none"))
        client = _FakeClient()
        engine._client = client
        suggestion = engine.request("suggest", "mostra stato git", {"cwd": "/tmp"})
        self.assertEqual(suggestion.command, "git status")
        self.assertEqual(client.responses.kwargs["model"], "fake")
        self.assertEqual(client.responses.kwargs["reasoning"], {"effort": "none"})
        self.assertFalse(client.responses.kwargs["store"])

    def test_query_is_redacted(self):
        engine = Engine(Config(model="fake", reasoning_effort="none"))
        client = _FakeClient()
        engine._client = client
        engine.request("suggest", "usa sk-abcdefghijklmnopqrstuv", {})
        sent = client.responses.kwargs["input"]
        self.assertNotIn("abcdefghijkl", sent)


if __name__ == "__main__":
    unittest.main()
