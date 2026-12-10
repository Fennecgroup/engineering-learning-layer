import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "ulp", Path(__file__).resolve().parent.parent / "scripts" / "learning" / "update-learning-profile.py")
ulp = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ulp)


def ev(result, hints=0, level=3, task="T1", project=""):
    return {"result": result, "hints": hints, "level": level, "task": task, "project": project,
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

    def test_same_task_name_in_different_projects_is_reinforced(self):
        s = ulp.derive_status([ev("correct", task="T1", project="p1"), ev("correct", task="T1", project="p2")])[0]
        self.assertEqual(s, "reinforced")

    def test_regression_needs_reinforcement(self):
        s = ulp.derive_status([ev("correct"), ev("incorrect", task="B")])[0]
        self.assertEqual(s, "needs_reinforcement")

    def test_skip_after_success_keeps_status(self):
        s = ulp.derive_status([ev("correct"), ev("skipped", task="B")])[0]
        self.assertEqual(s, "demonstrated")


class Base(unittest.TestCase):
    """Isolated store + project dir for every test; never touches the real ones."""

    def setUp(self):
        self.store_tmp = tempfile.TemporaryDirectory()
        self.proj_tmp = tempfile.TemporaryDirectory()
        self.store = Path(self.store_tmp.name)
        self.proj = Path(self.proj_tmp.name)
        self._saved = {k: os.environ.get(k) for k in ("ELL_LEARNING_DIR", "ELL_PROJECT_DIR", "ELL_PROJECT", "XDG_CONFIG_HOME", "ELL_REQUIRE_LOCAL_STORE")}
        os.environ["ELL_LEARNING_DIR"] = str(self.store)
        os.environ["ELL_PROJECT_DIR"] = str(self.proj)
        os.environ["ELL_PROJECT"] = "test-proj"
        os.environ.pop("XDG_CONFIG_HOME", None)

    def tearDown(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.store_tmp.cleanup()
        self.proj_tmp.cleanup()

    def run_cli(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ulp.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def record(self, concept, *extra, task="PAY-142", level="3"):
        return self.run_cli("record", "--task", task, "--level", level, "--concept", concept, *extra)

    def profile(self):
        return json.loads((self.store / "profile.json").read_text())

    def overlay(self):
        return self.proj / ".claude" / "learning" / "concepts.json"


class StoreResolution(Base):
    def test_env_override_wins(self):
        self.assertEqual(ulp.resolve_store()[1], "env override")

    def test_project_local_with_marker(self):
        os.environ.pop("ELL_LEARNING_DIR")
        (self.proj / ".learning").mkdir()
        (self.proj / ".learning" / ".local").write_text("")
        d, mode = ulp.resolve_store()
        self.assertEqual((d.resolve(), mode), ((self.proj / ".learning").resolve(), "project-local"))

    def test_default_is_global_per_developer(self):
        os.environ.pop("ELL_LEARNING_DIR")
        os.environ["XDG_CONFIG_HOME"] = str(self.store)
        d, mode = ulp.resolve_store()
        self.assertEqual(mode, "global")
        self.assertEqual(d, self.store / "engineering-learning-layer")

    def test_unmarked_project_learning_dir_is_not_used(self):
        os.environ.pop("ELL_LEARNING_DIR")
        os.environ["XDG_CONFIG_HOME"] = str(self.store)
        (self.proj / ".learning").mkdir()
        self.assertEqual(ulp.resolve_store()[1], "global")


class ProjectRoot(Base):
    def setUp(self):
        super().setUp()
        os.environ.pop("ELL_PROJECT_DIR")
        self._cwd = os.getcwd()
        self.root = Path(self.proj_tmp.name).resolve()

    def tearDown(self):
        os.chdir(self._cwd)
        super().tearDown()

    def at(self, rel):
        d = self.root / rel
        d.mkdir(parents=True, exist_ok=True)
        os.chdir(d)
        return ulp.project_root()

    def test_found_from_a_subdirectory_via_claude_md(self):
        (self.root / "CLAUDE.md").write_text("x")
        self.assertEqual(self.at("src/deep/er"), self.root)

    def test_found_via_git_dir_and_dot_claude(self):
        (self.root / ".git").mkdir()
        self.assertEqual(self.at("a"), self.root)

    def test_nearest_marker_wins_for_nested_projects(self):
        (self.root / ".git").mkdir()
        (self.root / "samples" / "one" / ".claude").mkdir(parents=True)
        self.assertEqual(self.at("samples/one/src"), self.root / "samples" / "one")

    def test_local_marker_counts(self):
        (self.root / "p" / ".learning").mkdir(parents=True)
        (self.root / "p" / ".learning" / ".local").write_text("")
        self.assertEqual(self.at("p/x"), self.root / "p")

    def test_no_marker_falls_back_to_cwd(self):
        self.assertEqual(self.at("lonely"), self.root / "lonely")


class RequireLocalStore(Base):
    def setUp(self):
        super().setUp()
        os.environ.pop("ELL_LEARNING_DIR")
        os.environ["XDG_CONFIG_HOME"] = str(self.store)  # a "global" store we must never touch
        os.environ["ELL_REQUIRE_LOCAL_STORE"] = "1"

    def test_refuses_to_use_global_store(self):
        code, _, err = self.record("idempotency", "--result", "correct")
        self.assertEqual(code, 2)
        self.assertIn("setup-samples.sh", err)
        self.assertFalse((self.store / "engineering-learning-layer").exists())

    def test_where_is_still_available(self):
        self.assertEqual(self.run_cli("where")[0], 0)

    def test_works_with_local_marker(self):
        (self.proj / ".learning").mkdir()
        (self.proj / ".learning" / ".local").write_text("")
        self.assertEqual(self.record("idempotency", "--result", "correct")[0], 0)
        self.assertTrue((self.proj / ".learning" / "checkpoints.jsonl").exists())
        self.assertFalse((self.store / "engineering-learning-layer").exists())


class Record(Base):
    def test_record_appends_and_builds_profile(self):
        code, out, _ = self.record("idempotency", "--hints", "1", "--result", "correct_after_hint")
        self.assertEqual(code, 0)
        self.assertEqual(len((self.store / "checkpoints.jsonl").read_text().splitlines()), 1)
        self.assertEqual(self.profile()["concepts"]["idempotency"]["status"], "developing")
        self.assertIn("idempotency: developing", out)

    def test_project_is_recorded(self):
        self.record("idempotency", "--result", "correct")
        e = json.loads((self.store / "checkpoints.jsonl").read_text().splitlines()[0])
        self.assertEqual(e["project"], "test-proj")
        self.assertEqual(self.profile()["concepts"]["idempotency"]["projects"], ["test-proj"])

    def test_alias_resolves_to_canonical_id(self):
        code, out, _ = self.record("idor", "--result", "correct")
        self.assertEqual(code, 0)
        e = json.loads((self.store / "checkpoints.jsonl").read_text().splitlines()[0])
        self.assertEqual((e["concept"], e["recorded_as"]), ("object_level_authorization", "idor"))

    def test_unknown_concept_rejected_with_suggestion(self):
        code, _, err = self.record("idempotent_retry_of_non_idempotent_calls", "--result", "correct")
        self.assertEqual(code, 2)
        self.assertIn("unknown concept", err)
        self.assertIn("concepts propose", err)
        self.assertFalse((self.store / "checkpoints.jsonl").exists())

    def test_near_miss_gets_suggestion(self):
        _, _, err = self.record("idempotence", "--result", "correct")
        self.assertIn("idempotency", err)

    def test_rejects_correct_with_hints(self):
        self.assertEqual(self.record("idempotency", "--hints", "2", "--result", "correct")[0], 2)
        self.assertFalse((self.store / "checkpoints.jsonl").exists())

    def test_rejects_bad_concept_format(self):
        self.assertEqual(self.record("Bad Name", "--result", "correct")[0], 2)

    def test_corrupt_line_is_skipped(self):
        (self.store / "checkpoints.jsonl").write_text("not json\n")
        self.assertEqual(self.record("idempotency", "--result", "correct")[0], 0)
        self.assertIn("idempotency", self.profile()["concepts"])

    def test_skipped_does_not_create_concept(self):
        self.record("idempotency", "--result", "skipped")
        self.assertNotIn("idempotency", self.profile()["concepts"])

    def test_unrecognised_ids_from_old_logs_are_flagged_not_dropped(self):
        (self.store / "checkpoints.jsonl").write_text(json.dumps(ev("correct") | {"concept": "old_made_up_id"}) + "\n")
        self.run_cli("rebuild")
        self.assertTrue(self.profile()["concepts"]["old_made_up_id"]["unrecognised"])


class Reset(Base):
    def test_requires_confirmation(self):
        self.record("idempotency", "--result", "correct")
        self.assertEqual(self.run_cli("reset")[0], 2)
        self.assertTrue((self.store / "checkpoints.jsonl").exists())

    def test_archives_by_default_and_keeps_concepts(self):
        self.record("idempotency", "--result", "correct")
        (self.store / "concepts.json").write_text('{"version":1,"concepts":[],"aliases":{}}')
        self.assertEqual(self.run_cli("reset", "--yes")[0], 0)
        self.assertFalse((self.store / "checkpoints.jsonl").exists())
        self.assertTrue((self.store / "concepts.json").exists())
        archived = list((self.store / "archive").glob("*/checkpoints.jsonl"))
        self.assertEqual(len(archived), 1)
        self.assertIn("idempotency", archived[0].read_text())

    def test_purge_deletes(self):
        self.record("idempotency", "--result", "correct")
        self.assertEqual(self.run_cli("reset", "--yes", "--purge")[0], 0)
        self.assertFalse((self.store / "archive").exists())

    def test_nothing_to_reset_is_ok(self):
        self.assertEqual(self.run_cli("reset", "--yes")[0], 0)


class Concepts(Base):
    def propose(self, cid="webhook_handling", family="reliability"):
        return self.run_cli("concepts", "propose", "--id", cid, "--name", "Webhook handling",
                            "--family", family, "--description", "Verify and dedupe webhooks")

    def test_list_brief_contains_core(self):
        _, out, _ = self.run_cli("concepts", "list", "--brief")
        for cid in ("idempotency", "race_conditions", "object_level_authorization", "numeric_precision_money"):
            self.assertIn(cid, out)

    def test_propose_rejects_existing_and_alias(self):
        self.assertEqual(self.propose("idempotency")[0], 2)
        self.assertEqual(self.propose("idor")[0], 2)

    def test_propose_is_idempotent(self):
        self.assertEqual(self.propose()[0], 0)
        self.assertIn("already proposed", self.propose()[1])
        self.assertEqual(len((self.store / "proposed.jsonl").read_text().splitlines()), 1)

    def test_provisional_record_against_pending_proposal(self):
        self.propose()
        code, out, _ = self.record("webhook_handling", "--result", "correct_after_hint", "--hints", "1")
        self.assertEqual(code, 0)
        self.assertIn("provisional", out)
        self.assertTrue(self.profile()["concepts"]["webhook_handling"]["provisional"])

    def test_approve_to_project_writes_overlay_and_syncs_to_core(self):
        self.propose()
        code, _, _ = self.run_cli("concepts", "approve", "webhook_handling")
        self.assertEqual(code, 0)
        self.assertIn("webhook_handling", [c["id"] for c in json.loads(self.overlay().read_text())["concepts"]])
        core = json.loads((self.store / "concepts.json").read_text())
        self.assertIn("webhook_handling", [c["id"] for c in core["concepts"]])
        self.assertEqual(self.run_cli("concepts", "approve", "webhook_handling")[0], 2)  # no longer pending
        self.assertIn("webhook_handling", self.run_cli("concepts", "list", "--brief")[1])

    def test_approve_to_core_skips_overlay(self):
        self.propose()
        self.run_cli("concepts", "approve", "webhook_handling", "--to", "core")
        self.assertFalse(self.overlay().exists())
        self.assertIn("webhook_handling", (self.store / "concepts.json").read_text())

    def test_merge_is_retroactive(self):
        self.propose("duplicate_event_handling")
        self.record("duplicate_event_handling", "--result", "correct_after_hint", "--hints", "1", task="WH-1")
        self.record("idempotency", "--result", "correct", task="PAY-9")
        self.assertEqual(self.run_cli("concepts", "approve", "duplicate_event_handling",
                                      "--merge-into", "idempotency")[0], 0)
        prof = self.profile()["concepts"]
        self.assertNotIn("duplicate_event_handling", prof)
        self.assertEqual(prof["idempotency"]["attempts"], 2)
        # and it keeps resolving afterwards
        self.assertEqual(self.record("duplicate_event_handling", "--result", "correct", task="WH-2")[0], 0)

    def test_merge_into_unknown_fails(self):
        self.propose()
        self.assertEqual(self.run_cli("concepts", "approve", "webhook_handling", "--merge-into", "nope")[0], 2)

    def test_alias_remaps_old_invented_id_retroactively(self):
        (self.store / "checkpoints.jsonl").write_text(
            json.dumps(ev("partial", level=2) | {"concept": "concurrent_read_modify_write", "task": "INV-201"}) + "\n")
        self.run_cli("rebuild")
        self.assertTrue(self.profile()["concepts"]["concurrent_read_modify_write"]["unrecognised"])
        self.assertEqual(self.run_cli("concepts", "alias", "concurrent_read_modify_write", "race_conditions")[0], 0)
        prof = self.profile()["concepts"]
        self.assertNotIn("concurrent_read_modify_write", prof)
        self.assertEqual(prof["race_conditions"]["attempts"], 1)

    def test_alias_rejects_unknown_target_and_real_concepts(self):
        self.assertEqual(self.run_cli("concepts", "alias", "some_old_id", "nope")[0], 2)
        self.assertEqual(self.run_cli("concepts", "alias", "idempotency", "race_conditions")[0], 2)

    def test_reject(self):
        self.propose()
        self.assertEqual(self.run_cli("concepts", "reject", "webhook_handling")[0], 0)
        self.assertEqual(self.record("webhook_handling", "--result", "correct")[0], 2)

    def test_overlay_cannot_redefine_core_concept(self):
        self.overlay().parent.mkdir(parents=True)
        self.overlay().write_text(json.dumps({"concepts": [
            {"id": "idempotency", "name": "Hijacked", "description": "something else", "family": "x"}]}))
        concepts, _ = ulp.effective_concepts(self.store)
        self.assertEqual(concepts["idempotency"]["name"], "Idempotency")
        self.assertEqual(concepts["idempotency"]["layer"], "core")

    def test_sync_copies_overlay_into_core_once(self):
        self.overlay().parent.mkdir(parents=True)
        self.overlay().write_text(json.dumps({"concepts": [
            {"id": "double_entry_bookkeeping", "name": "Double entry", "family": "domain",
             "description": "Every movement has equal debits and credits"}]}))
        self.assertIn("double_entry_bookkeeping", self.run_cli("concepts", "sync")[1])
        self.assertIn("synced 0", self.run_cli("concepts", "sync")[1])
        core = json.loads((self.store / "concepts.json").read_text())
        self.assertEqual([c["id"] for c in core["concepts"]].count("double_entry_bookkeeping"), 1)

    def test_summary_syncs_overlay(self):
        self.overlay().parent.mkdir(parents=True)
        self.overlay().write_text(json.dumps({"concepts": [
            {"id": "ledger_invariants", "name": "Ledger invariants", "family": "domain", "description": "d"}]}))
        self.run_cli("summary")
        self.assertIn("ledger_invariants", (self.store / "concepts.json").read_text())

    def test_malformed_overlay_entries_are_ignored(self):
        self.overlay().parent.mkdir(parents=True)
        self.overlay().write_text(json.dumps({"concepts": [{"id": "Bad Id"}, "nonsense"]}))
        self.assertEqual(self.run_cli("concepts", "list", "--brief")[0], 0)


class Scan(Base):
    def test_no_manifest(self):
        self.assertIn("no dependency manifests", self.run_cli("concepts", "scan")[1])

    def test_detects_signals_dry_run_writes_nothing(self):
        (self.proj / "package.json").write_text(json.dumps({"dependencies": {"stripe": "1", "pg": "8"}}))
        code, out, _ = self.run_cli("concepts", "scan")
        self.assertEqual(code, 0)
        self.assertIn("payments library", out)
        self.assertIn("database / ORM", out)
        self.assertIn("webhook_handling", out)
        self.assertFalse(self.overlay().exists())
        self.assertFalse((self.store / "proposed.jsonl").exists())

    def test_write_saves_relevance_and_queues_proposals(self):
        (self.proj / "package.json").write_text(json.dumps({"dependencies": {"stripe": "1"}}))
        self.run_cli("concepts", "scan", "--write")
        self.assertIn("idempotency", json.loads(self.overlay().read_text())["relevant"])
        self.assertIn("webhook_handling", self.run_cli("concepts", "list", "--proposed")[1])
        self.assertIn("Relevant to this project", self.run_cli("summary")[1])

    def test_scan_does_not_requeue_known_or_pending(self):
        (self.proj / "package.json").write_text(json.dumps({"dependencies": {"stripe": "1"}}))
        self.run_cli("concepts", "scan", "--write")
        self.run_cli("concepts", "scan", "--write")
        self.assertEqual(len((self.store / "proposed.jsonl").read_text().splitlines()), 1)

    def test_reads_python_manifests(self):
        (self.proj / "requirements.txt").write_text("celery==5\n")
        self.assertIn("queue / messaging", self.run_cli("concepts", "scan")[1])


class Where(Base):
    def test_where_reports_paths(self):
        out = self.run_cli("where")[1]
        self.assertIn("env override", out)
        self.assertIn(str(self.proj), out)


if __name__ == "__main__":
    unittest.main()
