import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from jsondiff.cli import main
from jsondiff.diff import ADDED, CHANGED, REMOVED, diff_values


class DiffValuesTest(unittest.TestCase):
    def test_identical_documents_have_no_changes(self):
        doc = {"jobs": [{"name": "backup", "at": "0 3 * * *"}]}
        self.assertEqual(diff_values(doc, json.loads(json.dumps(doc))), [])

    def test_added_and_removed_keys(self):
        left = {"schedule": {"keep": 3}}
        right = {"schedule": {"keep": 3, "prune": True}, "owner": "ops"}
        kinds = {(change.path, change.kind) for change in diff_values(left, right)}
        self.assertIn(("schedule.prune", ADDED), kinds)
        self.assertIn(("owner", ADDED), kinds)
        reverse = {(change.path, change.kind) for change in diff_values(right, left)}
        self.assertIn(("owner", REMOVED), reverse)

    def test_scalar_change_keeps_both_sides(self):
        changes = diff_values({"retries": 2}, {"retries": 5})
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0].kind, CHANGED)
        self.assertEqual(changes[0].path, "retries")
        self.assertEqual((changes[0].old, changes[0].new), (2, 5))

    def test_ignore_keys_skips_every_occurrence(self):
        left = {"ts": 1, "nested": {"ts": 2, "value": 1}}
        right = {"ts": 9, "nested": {"ts": 8, "value": 1}}
        self.assertEqual(diff_values(left, right, ignore=frozenset({"ts"})), [])

    def test_list_length_changes_are_indexed(self):
        changes = diff_values({"crons": [1, 2]}, {"crons": [1, 2, 3]})
        self.assertEqual([(c.path, c.kind) for c in changes], [("crons[2]", ADDED)])

    def test_type_swap_is_not_equal(self):
        changes = diff_values({"enabled": 1}, {"enabled": True})
        self.assertEqual([change.kind for change in changes], [CHANGED])


class CliTest(unittest.TestCase):
    def run_cli(self, left, right, *extra):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "a.json").write_text(json.dumps(left), encoding="utf-8")
            (base / "b.json").write_text(json.dumps(right), encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                code = main([str(base / "a.json"), str(base / "b.json"), *extra])
            return code, out.getvalue()

    def test_exit_code_zero_when_equal(self):
        code, output = self.run_cli({"a": 1}, {"a": 1})
        self.assertEqual(code, 0)
        self.assertEqual(output, "")

    def test_exit_code_one_when_different(self):
        code, output = self.run_cli({"a": 1}, {"a": 2})
        self.assertEqual(code, 1)
        self.assertIn("~ a: 1 -> 2", output)

    def test_ignore_keys_flag(self):
        code, _ = self.run_cli({"ts": 1, "a": 1}, {"ts": 2, "a": 1}, "--ignore-keys", "ts")
        self.assertEqual(code, 0)

    def test_json_output_is_parsable(self):
        code, output = self.run_cli({"a": 1}, {"a": 2}, "--json")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(output)[0]["path"], "a")

    def test_invalid_json_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text("{", encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                code = main([str(path), str(path)])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
