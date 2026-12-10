import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "ulp", Path(__file__).resolve().parent.parent / "scripts" / "learning" / "update-learning-profile.py")
ulp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ulp)


def ev(result, hints=0, level=3, task="T1"):
    return {"result": result, "hints": hints, "level": level, "task": task,
            "concept": "c", "ts": "t", "activity": "a", "verification": "none"}


class DeriveStatus(unittest.TestCase):
    def test_no_events(self):
        self.assertEqual(ulp.derive_status([])[0], "not_assessed")

    def test_only_skipped_is_not_evidence(self):
        self.assertEqual(ulp.derive_status([ev("skipped")])[0], "not_assessed")

    def test_incorrect_only_is_introduced(self):
        self.assertEqual(ulp.derive_status([ev("incorrect")])[0], "introduced")

    def test_hinted_success_is_developing(self):
        self.assertEqual(ulp.derive_status([ev("correct_after_hint", hints=1)])[0], "developing")

    def test_independent_success_is_demonstrated(self):
        self.assertEqual(ulp.derive_status([ev("correct")])[0], "demonstrated")

    def test_level1_independent_is_not_enough(self):
        self.assertEqual(ulp.derive_status([ev("correct", level=1)])[0], "developing")

    def test_two_tasks_is_reinforced(self):
        s = ulp.derive_status([ev("correct", task="A"), ev("correct", task="B")])[0]
        self.assertEqual(s, "reinforced")

    def test_same_task_twice_is_not_reinforced(self):
        s = ulp.derive_status([ev("correct", task="A"), ev("correct", task="A")])[0]
        self.assertEqual(s, "demonstrated")

    def test_regression_needs_reinforcement(self):
        s = ulp.derive_status([ev("correct"), ev("incorrect", task="B")])[0]
        self.assertEqual(s, "needs_reinforcement")

    def test_skip_after_success_keeps_status(self):
        s = ulp.derive_status([ev("correct"), ev("skipped", task="B")])[0]
        self.assertEqual(s, "demonstrated")


class Cli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["ELL_LEARNING_DIR"] = self.tmp.name

    def tearDown(self):
        os.environ.pop("ELL_LEARNING_DIR", None)
        self.tmp.cleanup()

    def record(self, *extra):
        return ulp.main(["record", "--task", "PAY-142", "--level", "3", *extra])

    def test_record_appends_and_builds_profile(self):
        self.assertEqual(self.record("--concept", "payment_idempotency",
                                     "--hints", "1", "--result", "correct_after_hint"), 0)
        lines = (Path(self.tmp.name) / "checkpoints.jsonl").read_text().splitlines()
        self.assertEqual(len(lines), 1)
        prof = json.loads((Path(self.tmp.name) / "profile.json").read_text())
        self.assertEqual(prof["concepts"]["payment_idempotency"]["status"], "developing")

    def test_rejects_correct_with_hints(self):
        self.assertEqual(self.record("--concept", "x_y", "--hints", "2", "--result", "correct"), 2)
        self.assertFalse((Path(self.tmp.name) / "checkpoints.jsonl").exists())

    def test_rejects_bad_concept_name(self):
        self.assertEqual(self.record("--concept", "Bad Name", "--result", "correct"), 2)

    def test_corrupt_line_is_skipped(self):
        p = Path(self.tmp.name) / "checkpoints.jsonl"
        p.write_text("not json\n")
        self.assertEqual(self.record("--concept", "ok_concept", "--result", "correct"), 0)
        prof = json.loads((Path(self.tmp.name) / "profile.json").read_text())
        self.assertIn("ok_concept", prof["concepts"])

    def test_skipped_does_not_create_concept(self):
        self.record("--concept", "idle_concept", "--result", "skipped")
        prof = json.loads((Path(self.tmp.name) / "profile.json").read_text())
        self.assertNotIn("idle_concept", prof["concepts"])

    def test_reset_requires_confirmation(self):
        self.record("--concept", "keep_me", "--result", "correct")
        self.assertEqual(ulp.main(["reset"]), 2)
        self.assertTrue((Path(self.tmp.name) / "checkpoints.jsonl").exists())

    def test_reset_archives_by_default(self):
        self.record("--concept", "keep_me", "--result", "correct")
        self.assertEqual(ulp.main(["reset", "--yes"]), 0)
        d = Path(self.tmp.name)
        self.assertFalse((d / "checkpoints.jsonl").exists())
        self.assertFalse((d / "profile.json").exists())
        archived = list((d / "archive").glob("*/checkpoints.jsonl"))
        self.assertEqual(len(archived), 1)
        self.assertIn("keep_me", archived[0].read_text())
        # after a reset the profile starts empty
        self.assertEqual(ulp.build_profile(ulp.load_events(d))["concepts"], {})

    def test_reset_purge_deletes(self):
        self.record("--concept", "gone", "--result", "correct")
        self.assertEqual(ulp.main(["reset", "--yes", "--purge"]), 0)
        self.assertFalse((Path(self.tmp.name) / "archive").exists())

    def test_reset_with_nothing_is_ok(self):
        self.assertEqual(ulp.main(["reset", "--yes"]), 0)


if __name__ == "__main__":
    unittest.main()
