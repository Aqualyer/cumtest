import json
import unittest
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from candidates import render
from main import chat
from model import Model, ModelError, ModelResponseError
from search import Search
from task_spec import load_task


TASKS = Path(__file__).with_name("tasks")
STDIN = {"stdin": "1 1 1 1 1\n", "reason": "test"}
ROWS = {
    "rows": [
        {"line": [{"value": 1, "repeat": 2}, {"cycle": [2, 3], "repeat": 1}]},
        {"line": [{"range": [4, 6]}, {"index_offset": 1}], "repeat": 2, "start": 5},
    ],
    "reason": "test",
}


def reply(content, finish="stop"):
    choice = SimpleNamespace(
        message=SimpleNamespace(content=content, refusal=None),
        finish_reason=finish,
    )
    usage = SimpleNamespace(prompt_tokens=3, completion_tokens=4, total_tokens=7)
    return SimpleNamespace(choices=[choice], usage=usage)


class APIError(Exception):
    def __init__(self, status_code, message):
        super().__init__(message)
        self.status_code = status_code


class ModelJSONTests(unittest.TestCase):
    def setUp(self):
        self.task = load_task(TASKS / "01" / "task.json")
        self.target = next(iter(self.task.solutions))
        self.create = Mock()
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=self.create)))
        with patch("model.token", return_value="stub"), patch("openai.OpenAI", return_value=client):
            self.model = Model()
        self.model.api_error = APIError

    def test_accepts_both_candidate_forms_for_all_tasks(self):
        self.create.return_value = reply(json.dumps({"candidates": [STDIN, ROWS]}))
        for path in sorted(TASKS.glob("*/task.json")):
            task = load_task(path)
            for name in task.solutions:
                for phase in ("boundaries", "blocks"):
                    with self.subTest(task=path.parent.name, target=name, phase=phase):
                        candidates = self.model.propose(task, name, [{"phase": phase}], 2)
                        self.assertEqual(candidates, [STDIN, ROWS])
        self.assertEqual(render(ROWS, 1024), b"1 1 2 3\n4 5 6\n4 5 7\n")
        schema = self.create.call_args.kwargs["response_format"]["json_schema"]
        self.assertTrue(schema["strict"])
        candidate_list = schema["schema"]["properties"]["candidates"]
        self.assertEqual(candidate_list["maxItems"], 2)
        branches = candidate_list["items"]["anyOf"]
        self.assertEqual([set(branch["required"]) for branch in branches],
                         [{"reason", "stdin"}, {"reason", "rows"}])
        self.assertTrue(all(branch["additionalProperties"] is False for branch in branches))

    def test_rejects_invalid_documents_and_candidates(self):
        valid = json.dumps({"candidates": [STDIN]})
        invalid = {
            "prefix": "Here's JSON: " + valid,
            "fence with extra text": "```json\n" + valid + "\n```\nExplanation",
            "trailing": valid + "{}",
            "truncated": valid[:-2],
            "literal newline": valid.replace("\\n", "\n"),
            "wrong envelope": '{"tests":[]}',
            "bare list": '["1"]',
            "too many": json.dumps({"candidates": [STDIN, STDIN]}),
            "both fields": json.dumps({"candidates": [{**STDIN, "rows": []}]}),
            "duplicate keys": '{"candidates":[{"stdin":"1","stdin":"2","reason":"test"}]}',
            "NaN": '{"candidates":[{"stdin":"1","reason":NaN}]}',
            "invalid Unicode": r'{"candidates":[{"stdin":"\ud800","reason":"test"}]}',
            "unknown field": json.dumps({"candidates": [{**STDIN, "extra": True}]}),
        }
        for label, content in invalid.items():
            with self.subTest(label=label):
                self.create.return_value = reply(content)
                with self.assertRaises(ModelResponseError) as caught:
                    self.model.propose(self.task, self.target, [], 1)
                self.assertEqual(caught.exception.code, "invalid_json")

    def test_normalizes_a_single_markdown_block(self):
        candidate = {"stdin": "1\n2\n", "reason": "preserve separator \u2028 in a JSON string"}
        document = json.dumps({"candidates": [candidate]}, ensure_ascii=False)
        self.create.return_value = reply(f"\r\n```JSON\r\n{document}\r\n```\r\n")
        self.assertEqual(self.model.propose(self.task, self.target, [], 1), [candidate])
        for content, finish in [("```json\n{}\n```", "stop"), (document, "length")]:
            with self.subTest(content=content, finish=finish):
                self.create.return_value = reply(content, finish)
                with self.assertRaises(ModelResponseError):
                    self.model.propose(self.task, self.target, [], 1)

    def test_reports_nested_type_error(self):
        malformed = {"rows": [{"line": [{"value": 1, "repeat": "2"}]}], "reason": "test"}
        self.create.return_value = reply(json.dumps({"candidates": [malformed]}))
        with self.assertRaises(ModelResponseError) as caught:
            self.model.propose(self.task, self.target, [], 1)
        self.assertEqual(caught.exception.path, "$.candidates[0].rows[0].line[0].repeat")

    def test_search_falls_back_and_reduces_batch_within_round_budget(self):
        self.create.side_effect = [
            APIError(400, "response_format of type json_schema is not supported"),
            reply(json.dumps({"candidates": [STDIN]}), "length"),
            reply(json.dumps({"candidates": [STDIN]})),
        ]
        options = SimpleNamespace(replay=False, max_tests=1, input_bytes=1024, rounds=3, per_request=8)
        search = Search(self.task, options)
        search.model_mode = True
        search.check = Mock(side_effect=lambda *a, **kw: search.counts.update({"search_inputs": 1}))

        search.ask(self.model)

        self.assertEqual(self.model.requests, 3)
        self.assertEqual(self.model.tokens, {"prompt": 6, "completion": 8})
        errors = search.report()["qwen_response_errors"]
        self.assertEqual([e["code"] for e in errors], ["schema_unsupported", "length"])
        self.assertEqual([e["round"] for e in errors], [1, 2])
        self.assertEqual(errors[1]["finish_reason"], "length")
        self.assertIn("response_format", self.create.call_args_list[0].kwargs)
        self.assertNotIn("response_format", self.create.call_args.kwargs)
        context = json.loads(self.create.call_args.kwargs["messages"][1]["content"])
        self.assertEqual(context["max_candidates"], 4)
        search.check.assert_called_once()

    def test_does_not_treat_other_api_errors_as_unsupported_schema(self):
        self.create.side_effect = APIError(429, "response_format json_schema is not supported now")
        with self.assertRaises(ModelError) as caught:
            self.model.propose(self.task, self.target, [], 1)
        self.assertNotIsInstance(caught.exception, ModelResponseError)
        self.assertTrue(self.model.use_response_schema)

    def test_chat_uses_known_file_names_and_string_values(self):
        messages = [{"role": "system", "content": "chat"}, {"role": "user", "content": "Generate"}]
        self.create.return_value = reply(json.dumps({self.target: "1\n"}))
        self.assertEqual(self.model.chat_tests(messages, self.task.solutions), {self.target: "1\n"})
        for content in ({self.target: "1\n", "unknown.in": "1"}, {self.target: [1]}):
            with self.subTest(content=content):
                self.create.return_value = reply(json.dumps(content))
                with self.assertRaises(ModelResponseError):
                    self.model.chat_tests(messages, self.task.solutions)
        self.create.return_value = reply("Free text")
        self.assertEqual(self.model.complete(messages), "Free text")
        self.assertNotIn("response_format", self.create.call_args.kwargs)

    def test_cli_checks_only_explicit_file_requests(self):
        document = json.dumps({self.target: "1\n"})
        self.create.side_effect = [
            reply(document),
            reply(json.dumps({self.target: "1\n", "unknown.in": "1"})),
            reply(document),
        ]
        options = SimpleNamespace(task=self.task.path, output=None)
        inputs = ["Обычный вопрос", f"/tests {self.target}", f"/tests {self.target}", "exit"]
        with (
            patch("main.Model", return_value=self.model),
            patch("main.check_chat_reply", return_value=[]) as check,
            patch("builtins.input", side_effect=inputs),
            patch("sys.stdout", new_callable=StringIO),
            patch("sys.stderr", new_callable=StringIO) as stderr,
        ):
            self.assertEqual(chat(options), 0)
        check.assert_called_once()
        self.assertEqual(check.call_args.args[1], {self.target: "1\n"})
        self.assertIn("есть поля, которых нет в схеме", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
