import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class MergeCLI(unittest.TestCase):
    def run_merge(self, base, left, right):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory, s) for s in ("base", "left", "right")]
            original = [item if isinstance(item, str) else json.dumps(item)
                        for item in (base, left, right)]
            for path, raw in zip(paths, original):
                path.write_text(raw)
            run = subprocess.run([sys.executable, ROOT / "merge_preview.py", *paths],
                                 capture_output=True, text=True)
            self.assertEqual(original, [path.read_text() for path in paths])
            return run, json.loads(run.stdout) if run.stdout else None

    def test_disjoint(self):
        run, doc = self.run_merge({"a":{"x":1,"y":2}}, {"a":{"x":3,"y":2}},
                                  {"a":{"x":1,"y":4}})
        self.assertEqual(run.returncode, 0)
        self.assertEqual(doc["records"], {"a":{"x":3,"y":4}})

    def test_delete_edit(self):
        run, doc = self.run_merge({"a":{"x":1}}, {}, {"a":{"x":4}})
        self.assertEqual(run.returncode, 1)
        self.assertEqual(doc["records"], {})
        self.assertEqual(doc["conflicts"][0]["reason"], "delete-edit")

    def test_delete_against_unchanged(self):
        run, doc = self.run_merge({"a":{"x":1}}, {}, {"a":{"x":1}})
        self.assertEqual(run.returncode, 0)
        self.assertEqual(doc["records"], {})

    def test_missing_and_null_differ(self):
        run, doc = self.run_merge({"a":{"x":4}}, {"a":{}}, {"a":{"x":None}})
        self.assertEqual(run.returncode, 1)
        problem = doc["conflicts"][0]
        self.assertEqual(problem["left"], {"present":False})
        self.assertEqual(problem["right"], {"present":True,"value":None})

    def test_boolean_not_number(self):
        run, doc = self.run_merge({"a":{"x":2}}, {"a":{"x":True}}, {"a":{"x":1}})
        self.assertEqual(run.returncode, 1)
        self.assertEqual(doc["conflicts"][0]["field"], "x")

    def test_add_disjoint(self):
        run, doc = self.run_merge({}, {"a":{"x":1}}, {"a":{"y":2}})
        self.assertEqual(run.returncode, 0)
        self.assertEqual(doc["records"], {"a":{"x":1,"y":2}})

    def test_nested_atomic(self):
        run, doc = self.run_merge({"a":{"x":{"a":0,"b":0}}},
                                  {"a":{"x":{"a":1,"b":0}}},
                                  {"a":{"x":{"a":0,"b":1}}})
        self.assertEqual(run.returncode, 1)
        self.assertEqual(doc["conflicts"][0]["field"], "x")

    def test_invalid_duplicate(self):
        run, doc = self.run_merge('{"a":{},"a":{}}', {}, {})
        self.assertEqual(run.returncode, 2)
        self.assertIsNone(doc)
        self.assertIn("duplicate object key", run.stderr)


if __name__ == "__main__":
    unittest.main()
