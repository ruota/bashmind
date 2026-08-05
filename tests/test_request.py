import json
import unittest

from bashmind.config import Config
from bashmind.engine import Engine


class _FakeResponse:
    output_text = json.dumps({"command": "git status", "explanation": "Mostra lo stato."})
    model = "fake-model"


class _Responses:
    def __init__(self, error=None):
        self.calls = []
        self.error = error

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error and len(self.calls) == 1:
            raise ValueError(self.error)
        return _FakeResponse()


class _FakeClient:
    def __init__(self, error=None):
        self.responses = _Responses(error)


class RequestTests(unittest.TestCase):
    def test_request_uses_responses_api_and_structured_output(self):
        engine = Engine(Config(model="fake", reasoning_effort="minimal"))
        client = _FakeClient()
        engine._client = client
        suggestion = engine.request("suggest", "mostra stato git", {"cwd": "/tmp"})
        params = client.responses.calls[0]
        self.assertEqual(suggestion.command, "git status")
        self.assertEqual(params["model"], "fake")
        self.assertEqual(params["reasoning"], {"effort": "minimal"})
        self.assertEqual(params["text"]["format"]["type"], "json_schema")
        self.assertTrue(params["text"]["format"]["strict"])
        self.assertFalse(params["store"])

    def test_query_is_redacted(self):
        engine = Engine(Config(model="fake", reasoning_effort="minimal"))
        client = _FakeClient()
        engine._client = client
        engine.request("suggest", "usa sk-abcdefghijklmnopqrstuv", {})
        sent = client.responses.calls[0]["input"]
        self.assertNotIn("abcdefghijkl", sent)

    def test_custom_endpoint_falls_back_without_structured_output(self):
        engine = Engine(Config(model="fake", reasoning_effort="minimal"))
        client = _FakeClient("Unknown parameter: 'text.format' json_schema")
        engine._client = client
        engine.request("suggest", "pwd", {})
        self.assertEqual(len(client.responses.calls), 2)
        self.assertNotIn("text", client.responses.calls[1])

    def test_multiline_command_is_folded_to_one_logical_line(self):
        class Response(_FakeResponse):
            output_text = json.dumps({"command": "cd /tmp\npwd", "explanation": "Cambia directory."})

        client = _FakeClient()
        client.responses.create = lambda **kwargs: Response()
        engine = Engine(Config(model="fake"))
        engine._client = client
        self.assertEqual(engine.request("suggest", "vai", {}).command, "cd /tmp && pwd")

    def test_fallback_can_remove_reasoning_then_structured_output(self):
        class SequentialResponses:
            def __init__(self):
                self.calls = []

            def create(self, **kwargs):
                self.calls.append(kwargs)
                if len(self.calls) == 1:
                    raise ValueError("reasoning is unsupported")
                if len(self.calls) == 2:
                    raise ValueError("text.format json_schema is unsupported")
                return _FakeResponse()

        client = _FakeClient()
        client.responses = SequentialResponses()
        engine = Engine(Config(model="fake", reasoning_effort="minimal"))
        engine._client = client
        engine.request("suggest", "pwd", {})
        self.assertEqual(len(client.responses.calls), 3)
        self.assertNotIn("reasoning", client.responses.calls[1])
        self.assertNotIn("text", client.responses.calls[2])


if __name__ == "__main__":
    unittest.main()
