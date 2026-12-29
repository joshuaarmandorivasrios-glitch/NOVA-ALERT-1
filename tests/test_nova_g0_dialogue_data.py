import json
import tempfile
import unittest
from pathlib import Path

from nova_g0.batching import train_batch_step
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam

from nova_g0.byte_tokenizer import ByteTokenizer
from nova_g0.dialogue_data import (
    ApprovedDialogue,
    build_dialogue_training_examples,
    load_approved_dialogues,
    to_training_arrays,
)


def record(example_id="sample-1", *, review="approved", license_review="approved", privacy="approved", messages=None):
    return {
        "schema_version": "nova-own-data-v1",
        "example_id": example_id,
        "messages": messages or [
            {"role": "user", "content": "Hola"},
            {"role": "assistant", "content": "¡Hola!"},
        ],
        "quality": {"review_status": review, "privacy_status": privacy, "synthetic": True},
        "provenance": {"license_review": license_review},
    }


class ApprovedDialogueLoaderTests(unittest.TestCase):
    def write_jsonl(self, records):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "data.jsonl"
        path.write_text("\n".join(json.dumps(item, ensure_ascii=False) for item in records) + "\n", encoding="utf-8")
        return path

    def test_loads_fully_approved_dialogue(self):
        dialogues = load_approved_dialogues(self.write_jsonl([record()]))
        self.assertEqual(len(dialogues), 1)
        self.assertEqual(dialogues[0].example_id, "sample-1")
        self.assertEqual(dialogues[0].messages[0], ("user", "Hola"))

    def test_rejects_pending_editorial_review(self):
        with self.assertRaisesRegex(ValueError, "no aprobado editorialmente"):
            load_approved_dialogues(self.write_jsonl([record(review="needs_revision")]))

    def test_rejects_pending_license_review(self):
        with self.assertRaisesRegex(ValueError, "licencia no aprobada"):
            load_approved_dialogues(self.write_jsonl([record(license_review="pending")]))

    def test_rejects_pending_privacy_review(self):
        with self.assertRaisesRegex(ValueError, "privacidad no aprobada"):
            load_approved_dialogues(self.write_jsonl([record(privacy="pending")]))

    def test_rejects_missing_privacy_review(self):
        item = record()
        del item["quality"]["privacy_status"]
        with self.assertRaisesRegex(ValueError, "privacidad no aprobada"):
            load_approved_dialogues(self.write_jsonl([item]))

    def test_rejects_malformed_json(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / "bad.jsonl"
        path.write_text("{bad json}\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "JSON inválido"):
            load_approved_dialogues(path)

    def test_rejects_duplicate_ids(self):
        with self.assertRaisesRegex(ValueError, "duplicado"):
            load_approved_dialogues(self.write_jsonl([record(), record()]))

    def test_rejects_wrong_schema(self):
        item = record()
        item["schema_version"] = "other"
        with self.assertRaisesRegex(ValueError, "schema_version"):
            load_approved_dialogues(self.write_jsonl([item]))

    def test_rejects_non_alternating_roles(self):
        item = record(messages=[
            {"role": "user", "content": "Hola"},
            {"role": "user", "content": "Otra pregunta"},
        ])
        with self.assertRaisesRegex(ValueError, "se esperaba role=assistant"):
            load_approved_dialogues(self.write_jsonl([item]))

    def test_rejects_dialogue_not_ending_with_assistant(self):
        item = record(messages=[
            {"role": "user", "content": "Hola"},
            {"role": "assistant", "content": "Buenas"},
            {"role": "user", "content": "Adiós"},
        ])
        with self.assertRaisesRegex(ValueError, "debe terminar con assistant"):
            load_approved_dialogues(self.write_jsonl([item]))

    def test_rejects_empty_dataset(self):
        with self.assertRaisesRegex(ValueError, "no contiene"):
            load_approved_dialogues(self.write_jsonl([]))

    def test_rejects_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            load_approved_dialogues("/ruta/que/no/existe/nova.jsonl")


class DialogueTargetMaskTests(unittest.TestCase):
    def setUp(self):
        self.tokenizer = ByteTokenizer()
        self.dialogue = ApprovedDialogue(
            "dialog-1",
            (("user", "¿Cuánto es 2+2?"), ("assistant", "Es 4.")),
        )

    def test_only_assistant_content_is_supervised(self):
        examples = build_dialogue_training_examples(
            [self.dialogue], self.tokenizer, max_context=32, target_chunk_size=8
        )
        self.assertEqual(len(examples), 1)
        example = examples[0]
        self.assertGreater(example.supervised_tokens, 0)
        self.assertEqual(sum(example.target_mask), len(self.tokenizer.encode("Es 4.")))
        first_target = len(example.token_ids) - example.supervised_tokens
        self.assertTrue(all(not flag for flag in example.target_mask[:first_target - 1]))
        self.assertTrue(all(example.target_mask[first_target - 1:]))

    def test_inputs_fit_model_context(self):
        examples = build_dialogue_training_examples(
            [self.dialogue], self.tokenizer, max_context=16, target_chunk_size=6
        )
        self.assertTrue(all(len(item.token_ids) - 1 <= 16 for item in examples))

    def test_long_response_is_chunked_without_losing_target_bytes(self):
        text = "Respuesta larga con acentos: áéíóú y más contenido."
        dialogue = ApprovedDialogue("long", (("user", "Pregunta"), ("assistant", text)))
        examples = build_dialogue_training_examples(
            [dialogue], self.tokenizer, max_context=24, target_chunk_size=7
        )
        self.assertEqual(
            sum(item.supervised_tokens for item in examples),
            len(self.tokenizer.encode(text)),
        )
        self.assertGreater(len(examples), 1)

    def test_every_target_mask_is_aligned_with_next_token_targets(self):
        examples = build_dialogue_training_examples(
            [self.dialogue], self.tokenizer, max_context=32, target_chunk_size=8
        )
        item = examples[0]
        self.assertEqual(len(item.target_mask), len(item.token_ids) - 1)
        self.assertEqual(sum(item.target_mask), len(self.tokenizer.encode("Es 4.")))

    def test_multiple_turns_use_previous_dialogue_as_context(self):
        dialogue = ApprovedDialogue(
            "multi",
            (
                ("user", "Me llamo Ana."),
                ("assistant", "Hola, Ana."),
                ("user", "¿Cómo me llamo?"),
                ("assistant", "Te llamas Ana."),
            ),
        )
        examples = build_dialogue_training_examples(
            [dialogue], self.tokenizer, max_context=48, target_chunk_size=12
        )
        self.assertEqual(
            sum(item.supervised_tokens for item in examples),
            len(self.tokenizer.encode("Hola, Ana."))
            + len(self.tokenizer.encode("Te llamas Ana.")),
        )

    def test_utf8_context_trimming_does_not_start_with_continuation_byte(self):
        dialogue = ApprovedDialogue(
            "utf8",
            (("user", "á" * 30), ("assistant", "ok")),
        )
        examples = build_dialogue_training_examples(
            [dialogue], self.tokenizer, max_context=12, target_chunk_size=2
        )
        for item in examples:
            context = bytes(item.token_ids[:len(item.token_ids) - item.supervised_tokens])
            if context:
                self.assertFalse(0x80 <= context[0] <= 0xBF)

    def test_rejects_invalid_context(self):
        with self.assertRaises(ValueError):
            build_dialogue_training_examples(
                [self.dialogue], self.tokenizer, max_context=1
            )

    def test_rejects_target_chunk_that_consumes_all_context(self):
        with self.assertRaises(ValueError):
            build_dialogue_training_examples(
                [self.dialogue], self.tokenizer, max_context=8, target_chunk_size=8
            )

    def test_rejects_duplicate_dialogue_ids(self):
        with self.assertRaisesRegex(ValueError, "duplicado"):
            build_dialogue_training_examples(
                [self.dialogue, self.dialogue], self.tokenizer, max_context=32
            )

    def test_rejects_non_dialogue_items(self):
        with self.assertRaises(TypeError):
            build_dialogue_training_examples(
                [object()], self.tokenizer, max_context=32
            )

    def test_arrays_are_ready_for_existing_batch_trainer(self):
        examples = build_dialogue_training_examples(
            [self.dialogue], self.tokenizer, max_context=32
        )
        sequences, masks = to_training_arrays(examples)
        self.assertEqual(len(sequences), len(masks))
        self.assertEqual(len(masks[0]), len(sequences[0]) - 1)
        self.assertTrue(any(masks[0]))

    def test_arrays_reject_empty_input(self):
        with self.assertRaises(ValueError):
            to_training_arrays([])

    def test_prepared_dialogue_batch_connects_to_real_g0_trainer(self):
        examples = build_dialogue_training_examples(
            [self.dialogue], self.tokenizer, max_context=32, target_chunk_size=8
        )
        sequences, masks = to_training_arrays(examples)
        model = TransformerG0(
            TransformerConfig(
                vocab_size=256, max_context=32, d_model=8,
                num_heads=2, num_layers=1, d_ff=16,
            ),
            seed=17,
        )
        optimizer = Adam(learning_rate=0.001)
        metrics = train_batch_step(
            model, optimizer, sequences, target_masks=masks
        )
        self.assertEqual(metrics["tokens"], sum(sum(mask) for mask in masks))
        self.assertEqual(metrics["optimizer_step"], 1)
        self.assertGreater(metrics["tokens"], 0)

    def test_current_v3_pilot_is_blocked_until_review_and_license_approval(self):
        pilot = (
            Path(__file__).resolve().parents[1]
            / "data/own_data/pilot/nova_es_general_pilot_v3_draft.jsonl"
        )
        if not pilot.is_file():
            self.skipTest("el piloto V3 no está presente en este checkout")
        with self.assertRaisesRegex(ValueError, "no aprobado editorialmente"):
            load_approved_dialogues(pilot)


if __name__ == "__main__":
    unittest.main()
