import io
import tempfile
import unittest
from pathlib import Path
from rar_os.services.acceptance_coverage import parse, reconcile, read, main

CORE = "test_a (test_sample.Sample.test_a) ... ok\ntest_b (test_sample.Sample.test_b) ... skipped 'optional'\n\nRan 2 tests in 0.001s\n\nOK (skipped=1)\n"
DEDICATED = "test_b (tests.test_sample.Sample.test_b) ... ok\n\nRan 1 test in 0.001s\n\nOK\n"


class CoverageTests(unittest.TestCase):
    def test_exact_identity_normalization(self):
        report = reconcile(CORE, [DEDICATED])
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(report["covered_skips"], 1)
        self.assertFalse(report["release_authorized"])

    def test_unrelated_pass_does_not_cover_skip(self):
        report = reconcile(CORE, [DEDICATED.replace("test_sample", "test_other")])
        self.assertEqual(report["status"], "INCOMPLETE")
        self.assertEqual(report["uncovered"], ["test_sample.Sample.test_b"])

    def test_incomplete_logs_fail_closed(self):
        for log in (CORE.replace("skipped=1", "skipped=2"), CORE + CORE, CORE.replace("Ran 2", "Ran 3"), CORE.replace("OK (skipped=1)", "FAILED (failures=1)")):
            with self.assertRaises(ValueError):
                parse(log)
        with self.assertRaises(ValueError):
            reconcile(CORE, [CORE])

    def test_actual_unittest_output(self):
        class Sample(unittest.TestCase):
            def test_pass(self):
                self.assertTrue(True)
            @unittest.skip("fixture")
            def test_skip(self):
                pass
        # A module-level qualified class identity is required by the log parser.
        Sample.__qualname__ = "Sample"
        stream = io.StringIO()
        unittest.TextTestRunner(stream=stream, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Sample))
        passed, skipped = parse(stream.getvalue())
        self.assertEqual(len(passed), 1)
        self.assertEqual(len(skipped), 1)

    def test_bom_crlf_and_cli(self):
        from contextlib import redirect_stdout
        with tempfile.TemporaryDirectory() as tmp:
            core = Path(tmp) / "core.log"
            dedicated = Path(tmp) / "dedicated.log"
            core.write_bytes(CORE.replace("\n", "\r\n").encode("utf-8-sig"))
            dedicated.write_text(DEDICATED, encoding="utf-8")
            self.assertEqual(read(core), CORE)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--core", str(core), "--dedicated", str(dedicated)]), 0)
                self.assertEqual(main(["--core", str(core), "--dedicated", str(core)]), 3)


if __name__ == "__main__":
    unittest.main()
