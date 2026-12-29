import unittest

from nova_g0.subword_tokenizer import SubwordTokenizer, TokenizerTrainingRecord


def approved(record_id: str, text: str) -> TokenizerTrainingRecord:
    return TokenizerTrainingRecord(
        record_id=record_id,
        text=text,
        provenance_id=f"source:{record_id}",
        review_status="approved",
        license_status="approved",
        privacy_status="approved",
    )


class SubwordTokenizerTests(unittest.TestCase):
    def test_byte_fallback_round_trips_spanish_and_emoji(self):
        tokenizer = SubwordTokenizer()
        samples = ["¡Hola, español!", "acción, pingüino y corazón", "🙂🚀", ""]
        for sample in samples:
            self.assertEqual(tokenizer.decode(tokenizer.encode(sample)), sample)

    def test_training_creates_merges_and_reduces_repeated_text_tokens(self):
        records = [approved("a", "hola hola hola"), approved("b", "hola hola")]
        tokenizer = SubwordTokenizer.train_from_records(records, vocab_size=280)
        self.assertGreater(tokenizer.vocab_size, 256)
        sample = "hola hola"
        self.assertLess(len(tokenizer.encode(sample)), len(sample.encode("utf-8")))
        self.assertEqual(tokenizer.decode(tokenizer.encode(sample)), sample)

    def test_training_is_deterministic_and_fingerprint_is_stable(self):
        records = [approved("a", "la casa azul"), approved("b", "la casa verde")]
        first = SubwordTokenizer.train_from_records(records, vocab_size=280)
        second = SubwordTokenizer.train_from_records(records, vocab_size=280)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertEqual(first.fingerprint, second.fingerprint)

    def test_tie_breaking_is_deterministic(self):
        records = [approved("a", "ab ab"), approved("b", "ac ac")]
        first = SubwordTokenizer.train_from_records(records, vocab_size=257)
        second = SubwordTokenizer.train_from_records(records, vocab_size=257)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertEqual(first.merges[0], (ord("a"), ord(" "),) if False else (ord("a"), ord("b")) )

    def test_round_trip_serialization_preserves_encoding(self):
        tokenizer = SubwordTokenizer.train_from_records(
            [approved("a", "NOVA genera español"), approved("b", "NOVA aprende")],
            vocab_size=275,
        )
        restored = SubwordTokenizer.from_json(tokenizer.to_json())
        self.assertEqual(restored.to_dict(), tokenizer.to_dict())
        self.assertEqual(restored.encode("NOVA genera español 🚀"), tokenizer.encode("NOVA genera español 🚀"))

    def test_serialization_rejects_fingerprint_tampering(self):
        tokenizer = SubwordTokenizer.train_from_records([approved("a", "hola hola")], vocab_size=260)
        payload = tokenizer.to_dict()
        payload["fingerprint"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            SubwordTokenizer.from_dict(payload)

    def test_serialization_rejects_vocab_size_mismatch(self):
        payload = SubwordTokenizer().to_dict()
        payload["vocab_size"] = 257
        with self.assertRaisesRegex(ValueError, "vocab_size"):
            SubwordTokenizer.from_dict(payload)

    def test_pending_editorial_review_is_rejected(self):
        record = approved("a", "texto")
        pending = TokenizerTrainingRecord(**{**record.__dict__, "review_status": "pending"})
        with self.assertRaisesRegex(ValueError, "review_status"):
            SubwordTokenizer.train_from_records([pending])

    def test_pending_license_review_is_rejected(self):
        record = approved("a", "texto")
        pending = TokenizerTrainingRecord(**{**record.__dict__, "license_status": "pending"})
        with self.assertRaisesRegex(ValueError, "license_status"):
            SubwordTokenizer.train_from_records([pending])

    def test_pending_privacy_review_is_rejected(self):
        record = approved("a", "texto")
        pending = TokenizerTrainingRecord(**{**record.__dict__, "privacy_status": "pending"})
        with self.assertRaisesRegex(ValueError, "privacy_status"):
            SubwordTokenizer.train_from_records([pending])

    def test_duplicate_record_ids_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicado"):
            SubwordTokenizer.train_from_records([approved("same", "uno"), approved("same", "dos")])

    def test_missing_provenance_is_rejected(self):
        record = TokenizerTrainingRecord("a", "texto", " ", "approved", "approved", "approved")
        with self.assertRaisesRegex(ValueError, "provenance_id"):
            SubwordTokenizer.train_from_records([record])

    def test_untyped_records_are_rejected(self):
        with self.assertRaisesRegex(TypeError, "TokenizerTrainingRecord"):
            SubwordTokenizer.train_from_records([{"record_id": "a", "text": "texto"}])

    def test_invalid_training_configuration_is_rejected(self):
        records = [approved("a", "hola hola")]
        with self.assertRaises(TypeError):
            SubwordTokenizer.train_from_records(records, vocab_size=True)
        with self.assertRaises(ValueError):
            SubwordTokenizer.train_from_records(records, vocab_size=255)
        with self.assertRaises(ValueError):
            SubwordTokenizer.train_from_records(records, min_pair_frequency=1)

    def test_empty_training_input_and_empty_text_are_rejected(self):
        with self.assertRaises(ValueError):
            SubwordTokenizer.train_from_records([])
        with self.assertRaises(ValueError):
            SubwordTokenizer.train_from_records([approved("a", "")])

    def test_decode_rejects_invalid_ids_and_error_modes(self):
        tokenizer = SubwordTokenizer()
        with self.assertRaises(TypeError):
            tokenizer.decode([True])
        with self.assertRaises(ValueError):
            tokenizer.decode([256])
        with self.assertRaises(ValueError):
            tokenizer.decode([65], errors="unknown")

    def test_encode_requires_string(self):
        with self.assertRaises(TypeError):
            SubwordTokenizer().encode(b"hola")

    def test_batch_encoding(self):
        tokenizer = SubwordTokenizer.train_from_records([approved("a", "hola hola")], vocab_size=265)
        samples = ["hola", "adiós", "🙂"]
        self.assertEqual(tokenizer.encode_batch(samples), [tokenizer.encode(item) for item in samples])


if __name__ == "__main__":
    unittest.main()
