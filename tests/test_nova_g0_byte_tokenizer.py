import unittest

from nova_g0.byte_tokenizer import ByteTokenizer


class ByteTokenizerTests(unittest.TestCase):
    def setUp(self):
        self.tokenizer = ByteTokenizer()

    def test_round_trip_spanish_and_emoji(self):
        samples = [
            "¡Hola, niño! ¿Cómo estás?",
            "áéíóú ü ñ Ñ",
            "Nova 😼🚀 — prueba UTF-8.",
            "",
            "ASCII only",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(self.tokenizer.decode(self.tokenizer.encode(sample)), sample)

    def test_ids_are_utf8_bytes(self):
        self.assertEqual(self.tokenizer.encode("A"), [65])
        self.assertEqual(self.tokenizer.vocab_size, 256)
        self.assertTrue(all(0 <= token_id <= 255 for token_id in self.tokenizer.encode("ñ😼")))

    def test_incomplete_utf8_is_safe_by_default(self):
        self.assertEqual(self.tokenizer.decode([0xC3]), "�")

    def test_strict_decode_reports_incomplete_utf8(self):
        with self.assertRaises(UnicodeDecodeError):
            self.tokenizer.decode([0xC3], errors="strict")

    def test_rejects_invalid_token_ids(self):
        for token_id in (-1, 256):
            with self.subTest(token_id=token_id):
                with self.assertRaises(ValueError):
                    self.tokenizer.decode([token_id])
        with self.assertRaises(TypeError):
            self.tokenizer.decode([True])
        with self.assertRaises(TypeError):
            self.tokenizer.encode(123)

    def test_batch_encoding(self):
        self.assertEqual(
            self.tokenizer.encode_batch(["hola", "ñ"]),
            [[104, 111, 108, 97], [195, 177]],
        )


if __name__ == "__main__":
    unittest.main()
