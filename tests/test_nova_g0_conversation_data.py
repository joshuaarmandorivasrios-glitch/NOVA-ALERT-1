import unittest

from nova_g0.conversation_data import encode_conversation
from nova_g0.byte_tokenizer import ByteTokenizer


class ConversationEncodingTests(unittest.TestCase):
    def test_only_assistant_content_is_targeted(self):
        messages = [
            {"role": "system", "content": "Sé claro."},
            {"role": "user", "content": "¿Qué es una IP?"},
            {"role": "assistant", "content": "Es un identificador."},
        ]
        encoded = encode_conversation(messages)
        ids = encoded["input_ids"]
        mask = encoded["target_mask"]
        self.assertEqual(len(mask), len(ids) - 1)
        decoded = ByteTokenizer().decode(ids)
        selected = bytes(
            ids[index + 1] for index, selected in enumerate(mask) if selected
        ).decode("utf-8")
        self.assertEqual(selected, "Es un identificador.")
        self.assertIn("<|user|>", decoded)
        self.assertIn("<|assistant|>", decoded)

    def test_can_keep_incorrect_assistant_message_as_context_only(self):
        messages = [
            {"role": "user", "content": "¿Cuánto es 18 dividido entre 3?"},
            {"role": "assistant", "content": "Es 5.", "train_target": False},
            {"role": "assistant", "content": "Corrijo: es 6.", "train_target": True},
        ]
        encoded = encode_conversation(messages)
        selected = bytes(
            encoded["input_ids"][index + 1]
            for index, flag in enumerate(encoded["target_mask"]) if flag
        ).decode("utf-8")
        self.assertEqual(selected, "Corrijo: es 6.")
        self.assertNotIn("Es 5.", selected)
        self.assertIn("Es 5.", ByteTokenizer().decode(encoded["input_ids"]))

    def test_utf8_accents_and_emoji_are_preserved(self):
        messages = [
            {"role": "user", "content": "¿Qué tal?"},
            {"role": "assistant", "content": "¡Muy bien! 😊"},
        ]
        encoded = encode_conversation(messages)
        selected = bytes(
            encoded["input_ids"][index + 1]
            for index, flag in enumerate(encoded["target_mask"]) if flag
        ).decode("utf-8")
        self.assertEqual(selected, "¡Muy bien! 😊")

    def test_rejects_target_on_user_message(self):
        with self.assertRaises(ValueError):
            encode_conversation([
                {"role": "user", "content": "Hola", "train_target": True},
                {"role": "assistant", "content": "Hola."},
            ])

    def test_rejects_non_boolean_target_flag(self):
        with self.assertRaises(TypeError):
            encode_conversation([
                {"role": "user", "content": "Hola"},
                {"role": "assistant", "content": "Hola.", "train_target": "yes"},
            ])

    def test_requires_at_least_one_selected_assistant_target(self):
        with self.assertRaises(ValueError):
            encode_conversation([
                {"role": "user", "content": "Hola"},
                {"role": "assistant", "content": "Respuesta no objetivo.", "train_target": False},
            ])

    def test_rejects_empty_or_invalid_messages(self):
        with self.assertRaises(ValueError):
            encode_conversation([])
        with self.assertRaises(ValueError):
            encode_conversation([{"role": "assistant", "content": " "}])

    def test_rejects_wrong_tokenizer_type(self):
        with self.assertRaises(TypeError):
            encode_conversation(
                [{"role": "assistant", "content": "Hola"}], tokenizer=object()
            )


if __name__ == "__main__":
    unittest.main()
