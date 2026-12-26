import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

import rar
from rar_os.core.paths import Stop
from rar_os.services import decision_intelligence as engine

FIXTURES = json.loads((Path(__file__).parent / "fixtures/decision-v1.json").read_text())


class DecisionIntelligenceTests(unittest.TestCase):
    def test_contract_vectors(self):
        for row in FIXTURES:
            with self.subTest(row=row["name"]):
                if row["expected"] is None:
                    with self.assertRaises(Stop):
                        engine.evaluate(row["input"])
                else:
                    self.assertEqual(engine.evaluate(row["input"]), row["expected"])

    def test_reject_duplicate_json_and_size(self):
        with self.assertRaises(Stop):
            engine.evaluate_bytes(b'{"schema":1,"schema":1}')
        with self.assertRaises(Stop):
            engine.evaluate_bytes(b" " * (engine.MAX_INPUT + 1))

    def test_cli_read_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "case.json"
            original = json.dumps(FIXTURES[0]["input"])
            path.write_text(original)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(rar.main(["--root", folder, "decision", "--input", "case.json"]), 0)
            self.assertEqual(json.loads(out.getvalue()), FIXTURES[0]["expected"])
            self.assertEqual(path.read_text(), original)
