import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from nova_g0.dialogue_data import load_approved_dialogues
from scripts.review_nova_original_corpus import (
    DEFAULT_DECISIONS, GATES, STATES, DECISION_SCHEMA, _load_decisions,
    build_report, edit_record_message, export_approved, load_effective_records,
    load_source_records, review_records,
)


class OriginalCorpusReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.decisions = self.root / "decisions.jsonl"
        self.overrides = self.root / "overrides-default.jsonl"
        self.records, self.hashes = load_source_records()

    def tearDown(self):
        self.temp.cleanup()

    def write_decisions(self, *, approved=True, count=None, source_hash_override=None):
        selected = self.records if count is None else self.records[:count]
        rows = []
        for item in selected:
            rows.append({
                "schema": DECISION_SCHEMA,
                "record_id": item["record_id"],
                "source_pack": item["source_pack"],
                "source_sha256": source_hash_override or self.hashes[item["source_pack"]],
                "reviewer_id": "test-reviewer",
                "reviewed_at": "2026-12-29T12:00:00+00:00",
                "gates": {gate: ("approved" if approved else "pending") for gate in GATES},
                "note": "Decisión sintética exclusiva de la prueba.",
            })
        self.decisions.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
            encoding="utf-8",
        )

    def test_loads_all_original_first_drafts_without_approving_them(self):
        self.assertEqual(len(self.records), 64)
        self.assertEqual(len(self.hashes), 3)
        self.assertTrue(all(item["content_origin"] == "ai_assisted_original_pending_human_review"
                            for item in self.records))
        self.assertTrue(all(item["messages"][-1]["role"] == "assistant" for item in self.records))

    def test_cli_report_runs_as_a_script_from_repository_root(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, str(root / "scripts/review_nova_original_corpus.py"),
             "report", "--decisions", str(self.decisions), "--overrides", str(self.overrides)],
            cwd=root, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"records_total": 64', result.stdout)
        self.assertIn('"training_started": false', result.stdout)

    def test_empty_report_keeps_all_records_unreviewed(self):
        report = build_report(self.records, {})
        self.assertEqual(report["records_total"], 64)
        self.assertEqual(report["status_counts"]["not_reviewed"], 64)
        self.assertFalse(report["training_enabled"])
        self.assertFalse(report["training_started"])

    def test_rejects_unknown_duplicate_and_stale_decisions(self):
        self.write_decisions(count=1, source_hash_override="0" * 64)
        with self.assertRaisesRegex(ValueError, "fuente cambió"):
            _load_decisions(self.decisions, self.records, self.hashes)

    def test_review_requires_explicit_gate_answers_and_saves_outside_repo(self):
        with patch("builtins.input", side_effect=["a", "a", "a", "a", "a", "revisado"]):
            result = review_records(
                decisions_path=self.decisions,
                reviewer_id="test-reviewer",
                limit=1,
                overrides_path=self.overrides,
            )
        self.assertEqual(result["reviewed_now"], 1)
        saved = _load_decisions(self.decisions, self.records, self.hashes)
        row = next(iter(saved.values()))
        self.assertTrue(all(row["gates"][gate] == "approved" for gate in GATES))
        self.assertEqual(row["note"], "revisado")


    def test_skip_does_not_create_or_overwrite_a_decision(self):
        history = self.root / "history.jsonl"
        with patch("builtins.input", side_effect=["s"]):
            result = review_records(
                decisions_path=self.decisions,
                reviewer_id="test-reviewer",
                limit=1,
                history_path=history,
                overrides_path=self.overrides,
            )
        self.assertEqual(result["reviewed_now"], 0)
        self.assertEqual(result["records_skipped"], 1)
        self.assertFalse(self.decisions.exists())
        self.assertFalse(history.exists())

    def test_targeted_review_can_reopen_a_rejected_record_and_keeps_history(self):
        self.write_decisions(approved=False, count=1)
        initial = json.loads(self.decisions.read_text(encoding="utf-8").splitlines()[0])
        initial["gates"]["editorial"] = "rejected"
        self.decisions.write_text(json.dumps(initial, ensure_ascii=False) + "\n", encoding="utf-8")
        history = self.root / "history.jsonl"
        with patch("builtins.input", side_effect=["a", "a", "a", "a", "a", "corregido"]):
            result = review_records(
                decisions_path=self.decisions,
                reviewer_id="test-reviewer",
                limit=1,
                record_id=self.records[0]["record_id"],
                history_path=history,
                overrides_path=self.overrides,
            )
        saved = _load_decisions(self.decisions, self.records, self.hashes)
        row = saved[self.records[0]["record_id"]]
        self.assertTrue(all(row["gates"][gate] == "approved" for gate in GATES))
        events = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["schema"], "nova-human-review-history-event-v1")
        self.assertEqual(events[0]["previous_gates"]["editorial"], "rejected")
        self.assertTrue(all(events[0]["previous_gates"][gate] == "pending" for gate in GATES if gate != "editorial"))
        self.assertEqual(result["reviewed_now"], 1)

    def test_export_requires_explicit_confirmation(self):
        self.write_decisions()
        with self.assertRaisesRegex(ValueError, "confirm-export"):
            export_approved(
                decisions_path=self.decisions,
                output_dir=self.root / "out",
                seed=19,
                confirm=False,
                overrides_path=self.overrides,
            )

    def test_export_refuses_records_with_pending_gates(self):
        self.write_decisions(approved=False)
        with self.assertRaisesRegex(ValueError, "seis registros totalmente aprobados"):
            export_approved(
                decisions_path=self.decisions,
                output_dir=self.root / "out",
                seed=19,
                confirm=True,
                overrides_path=self.overrides,
            )
        self.assertFalse((self.root / "out").exists())

    def test_export_is_grouped_disjoint_and_compatible_with_private_loader(self):
        self.write_decisions(approved=True)
        output = self.root / "approved"
        report = export_approved(
            decisions_path=self.decisions,
            output_dir=output,
            seed=20261229,
            confirm=True,
            overrides_path=self.overrides,
        )
        self.assertEqual(report["records_approved"], 64)
        self.assertEqual(sum(report["splits"].values()), 64)
        self.assertTrue(all(report["splits"][name] > 0 for name in ("train", "validation", "test")))
        loaded = {
            name: load_approved_dialogues(output / f"{name}.approved.jsonl")
            for name in ("train", "validation", "test")
        }
        ids = {name: {item.example_id for item in rows} for name, rows in loaded.items()}
        self.assertFalse(ids["train"] & ids["validation"])
        self.assertFalse(ids["train"] & ids["test"])
        self.assertFalse(ids["validation"] & ids["test"])
        split_by_family = {}
        for split, rows in loaded.items():
            for row in rows:
                source = next(item for item in self.records if item["record_id"] == row.example_id)
                group = f"{source['phase']}:{source['task_family']}"
                split_by_family.setdefault(group, set()).add(split)
        self.assertTrue(all(len(splits) == 1 for splits in split_by_family.values()))
        manifest = json.loads((output / "run_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema"], "nova-original-reviewed-run-v1")
        self.assertFalse(report["training_started"])

    def test_export_refuses_existing_output(self):
        self.write_decisions()
        output = self.root / "already-there"
        output.mkdir()
        with self.assertRaises(FileExistsError):
            export_approved(
                decisions_path=self.decisions,
                output_dir=output,
                seed=19,
                confirm=True,
                overrides_path=self.overrides,
            )



    def test_cli_edit_command_creates_local_versioned_override(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [
                sys.executable, str(root / "scripts/review_nova_original_corpus.py"),
                "edit", "--record-id", self.records[0]["record_id"],
                "--message-index", "0", "--editor-id", "test-editor",
                "--replacement", "¿Qué diferencia hay entre ahorrar e invertir?",
                "--reason", "Corrección gramatical",
                "--overrides", str(self.overrides),
                "--decisions", str(self.decisions),
                "--history", str(self.root / "history.jsonl"),
            ],
            cwd=root, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('"override_version": 1', result.stdout)
        effective, hashes, versions = load_effective_records(self.overrides)
        self.assertEqual(versions[self.records[0]["record_id"]], 1)


    def test_versioned_correction_keeps_original_pack_immutable(self):
        overrides = self.root / "overrides.jsonl"
        history = self.root / "history.jsonl"
        original = self.records[0]["messages"][0]["content"]
        result = edit_record_message(
            record_id=self.records[0]["record_id"],
            message_index=0,
            replacement="¿Qué diferencia hay entre ahorrar e invertir?",
            editor_id="test-editor",
            reason="Corrección gramatical",
            overrides_path=overrides,
            decisions_path=self.decisions,
            history_path=history,
        )
        effective, hashes, versions = load_effective_records(overrides)
        corrected = next(row for row in effective if row["record_id"] == self.records[0]["record_id"])
        self.assertEqual(corrected["messages"][0]["content"], "¿Qué diferencia hay entre ahorrar e invertir?")
        self.assertEqual(self.records[0]["messages"][0]["content"], original)
        self.assertEqual(versions[self.records[0]["record_id"]], 1)
        self.assertFalse(result["approval_invalidated"])
        self.assertTrue(overrides.is_file())
        self.assertTrue(history.is_file())

    def test_correction_invalidates_previous_human_approval(self):
        self.write_decisions(approved=True, count=1)
        history = self.root / "history.jsonl"
        overrides = self.root / "overrides.jsonl"
        record_id = self.records[0]["record_id"]
        result = edit_record_message(
            record_id=record_id,
            message_index=0,
            replacement="Respuesta corregida y pendiente de nueva revisión.",
            editor_id="test-editor",
            reason="Mejora editorial",
            overrides_path=overrides,
            decisions_path=self.decisions,
            history_path=history,
        )
        self.assertTrue(result["approval_invalidated"])
        effective, hashes, versions = load_effective_records(overrides)
        decisions = _load_decisions(self.decisions, effective, hashes)
        self.assertNotIn(record_id, decisions)
        events = [json.loads(line) for line in history.read_text(encoding="utf-8").splitlines()]
        self.assertTrue(events[-1]["approval_invalidated"])
        self.assertEqual(events[-1]["event_type"], "dialogue_content_corrected")

    def test_override_chain_rejects_tampered_previous_text_hash(self):
        overrides = self.root / "overrides.jsonl"
        edit_record_message(
            record_id=self.records[0]["record_id"],
            message_index=0,
            replacement="Primera corrección.",
            editor_id="test-editor",
            reason="Prueba",
            overrides_path=overrides,
            decisions_path=self.decisions,
            history_path=self.root / "history.jsonl",
        )
        event = json.loads(overrides.read_text(encoding="utf-8").splitlines()[0])
        event["previous_text_sha256"] = "0" * 64
        overrides.write_text(json.dumps(event, ensure_ascii=False) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Cadena de correcciones rota"):
            load_effective_records(overrides)

    def test_review_and_export_use_corrected_content_and_bind_approval_hash(self):
        overrides = self.root / "overrides.jsonl"
        record_id = self.records[0]["record_id"]
        self.write_decisions(approved=True)
        edit_record_message(
            record_id=record_id,
            message_index=0,
            replacement="¿Qué diferencia hay entre ahorrar e invertir?",
            editor_id="test-editor",
            reason="Corrección gramatical",
            overrides_path=overrides,
            decisions_path=self.decisions,
            history_path=self.root / "history.jsonl",
        )
        # Las decisiones sintéticas legacy solo son válidas antes de una corrección;
        # re-revisamos el registro corregido con las cinco puertas explícitas.
        with patch("builtins.input", side_effect=["a", "a", "a", "a", "a", "revisado"]):
            review_records(
                decisions_path=self.decisions,
                reviewer_id="test-reviewer",
                limit=1,
                record_id=record_id,
                history_path=self.root / "history.jsonl",
                overrides_path=overrides,
            )
        effective, hashes, versions = load_effective_records(overrides)
        saved = _load_decisions(self.decisions, effective, hashes)
        self.assertEqual(saved[record_id]["content_sha256"], __import__(
            "nova_g0.review_overlays", fromlist=["content_sha256"]
        ).content_sha256(next(row for row in effective if row["record_id"] == record_id)["messages"]))
        output = self.root / "approved-overrides"
        report = export_approved(
            decisions_path=self.decisions,
            output_dir=output,
            seed=20261229,
            confirm=True,
            overrides_path=overrides,
        )
        exported = []
        for split_name in ("train", "validation", "test"):
            exported.extend(json.loads(line) for line in (output / f"{split_name}.approved.jsonl").read_text(encoding="utf-8").splitlines())
        corrected = next(row for row in exported if row["example_id"] == record_id)
        self.assertEqual(corrected["messages"][0]["content"], "¿Qué diferencia hay entre ahorrar e invertir?")
        self.assertEqual(corrected["provenance"]["override_version"], 1)
        manifest = json.loads((output / "run_manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(len(manifest["overrides_sha256"]), 64)
        self.assertEqual(report["overrides_sha256"], manifest["overrides_sha256"])
        self.assertFalse(report["training_started"])


if __name__ == "__main__":
    unittest.main()
