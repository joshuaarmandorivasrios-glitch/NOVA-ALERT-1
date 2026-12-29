import json
import tempfile
import unittest
from pathlib import Path

from nova_g0.private_training import train_private_dialogues
from nova_g0.private_runtime import NovaPrivateAssistant


def approved_record(example_id, question, answer):
    return {
        "schema_version": "nova-own-data-v1",
        "example_id": example_id,
        "messages": [
            {"role": "user", "content": question},
            {"role": "assistant", "content": answer},
        ],
        "quality": {
            "review_status": "approved",
            "privacy_status": "approved",
            "synthetic": True,
        },
        "provenance": {"license_review": "approved"},
    }


class PrivateNovaTrainingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.train_path = self.root / "train.jsonl"
        self.validation_path = self.root / "validation.jsonl"
        self.checkpoint = self.root / "nova-private.npz"
        self.train_path.write_text(
            json.dumps(approved_record("train-1", "Hola", "Hola, ¿cómo estás?"), ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        self.validation_path.write_text(
            json.dumps(approved_record("validation-1", "Buenos días", "Buenos días, ¿en qué te ayudo?"), ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def train_once(self):
        return train_private_dialogues(
            self.train_path, self.validation_path, self.checkpoint,
            confirm_training=True, epochs=1, batch_size=1, learning_rate=0.002,
            seed=9, max_context=32, d_model=8, num_layers=1, d_ff=16,
            target_chunk_size=8, overwrite=True,
        )

    def test_training_requires_explicit_confirmation(self):
        with self.assertRaises(PermissionError):
            train_private_dialogues(
                self.train_path, self.validation_path, self.checkpoint,
                confirm_training=False, epochs=1, max_context=32,
                d_model=8, num_layers=1, d_ff=16,
            )
        self.assertFalse(self.checkpoint.exists())

    def test_training_creates_latest_and_best_checkpoints(self):
        history = self.train_once()
        self.assertEqual(len(history), 1)
        self.assertTrue(self.checkpoint.is_file())
        self.assertTrue(self.checkpoint.with_name("nova-private.best.npz").is_file())
        self.assertIn("validation_loss", history[0])
        self.assertGreater(history[0]["optimizer_step"], 0)

    def test_resume_continues_to_requested_total_epochs(self):
        self.train_once()
        history = train_private_dialogues(
            self.train_path, self.validation_path, self.checkpoint,
            confirm_training=True, epochs=2, batch_size=1, learning_rate=0.002,
            seed=9, max_context=32, d_model=8, num_layers=1, d_ff=16,
            target_chunk_size=8, resume=True,
        )
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["epoch"], 2)

    def test_train_and_validation_ids_must_be_disjoint(self):
        self.validation_path.write_text(self.train_path.read_text(encoding="utf-8"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "compartidos"):
            self.train_once()

    def test_runtime_generates_and_persists_conversation_separately(self):
        self.train_once()
        assistant = NovaPrivateAssistant.from_checkpoint(self.checkpoint)
        answer = assistant.reply("Hola", max_new_tokens=4, top_k=2, seed=5)
        self.assertIsInstance(answer, str)
        self.assertEqual(len(assistant.history), 2)
        session = self.root / "session.json"
        assistant.save_session(session)

        restored = NovaPrivateAssistant.from_checkpoint(self.checkpoint)
        restored.load_session(session)
        self.assertEqual(restored.history, assistant.history)
        restored.clear_history()
        self.assertEqual(restored.history, [])

    def test_runtime_rejects_checkpoint_without_training_metadata(self):
        from nova_g0.checkpoint import save_checkpoint
        from nova_g0.model import TransformerConfig, TransformerG0
        from nova_g0.optimizer import Adam

        path = self.root / "random.npz"
        save_checkpoint(
            TransformerG0(TransformerConfig(vocab_size=256, max_context=16, d_model=8,
                                             num_heads=4, num_layers=1, d_ff=16)),
            Adam(), path, metadata={"purpose": "random"},
        )
        with self.assertRaisesRegex(ValueError, "no procede"):
            NovaPrivateAssistant.from_checkpoint(path)


if __name__ == "__main__":
    unittest.main()
