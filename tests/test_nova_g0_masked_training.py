import unittest

import numpy as np

from nova_g0.loss import next_token_cross_entropy
from nova_g0.model import TransformerConfig, TransformerG0
from nova_g0.optimizer import Adam
from nova_g0.training import train_step


class MaskedTrainingTests(unittest.TestCase):
    def make_model(self):
        return TransformerG0(
            TransformerConfig(
                vocab_size=12, max_context=8, d_model=8,
                num_heads=2, num_layers=1, d_ff=12,
            ),
            seed=41,
        )

    def test_masked_step_counts_only_selected_targets(self):
        model = self.make_model()
        optimizer = Adam(learning_rate=0.01)
        metrics = train_step(
            model, optimizer, [1, 2, 3, 4, 5],
            target_mask=np.array([False, True, False, True], dtype=bool),
        )
        self.assertEqual(metrics["tokens"], 2)
        self.assertEqual(metrics["optimizer_step"], 1)
        self.assertTrue(np.isfinite(metrics["loss"]))

    def test_masked_loss_matches_only_selected_positions(self):
        model = self.make_model()
        ids = np.array([1, 2, 3, 4, 5], dtype=np.int64)
        mask = np.array([False, True, False, True], dtype=bool)
        logits = model.forward(ids[:-1])
        expected = next_token_cross_entropy(logits[mask], ids[1:][mask])
        metrics = train_step(
            model, Adam(learning_rate=0.01), ids, target_mask=mask
        )
        self.assertAlmostEqual(metrics["loss"], expected, places=6)

    def test_unmasked_behavior_counts_every_next_token(self):
        metrics = train_step(
            self.make_model(), Adam(), [1, 2, 3, 4, 5]
        )
        self.assertEqual(metrics["tokens"], 4)

    def test_rejects_mask_with_wrong_length_without_update(self):
        model = self.make_model()
        optimizer = Adam()
        before = {k: v.copy() for k, v in model.parameter_arrays().items()}
        with self.assertRaises(ValueError):
            train_step(model, optimizer, [1, 2, 3], target_mask=[True])
        self.assertEqual(optimizer.step_count, 0)
        for key, value in model.parameter_arrays().items():
            np.testing.assert_array_equal(value, before[key])

    def test_rejects_non_boolean_mask(self):
        with self.assertRaises(TypeError):
            train_step(self.make_model(), Adam(), [1, 2, 3], target_mask=[1, 0])

    def test_rejects_all_false_mask(self):
        with self.assertRaises(ValueError):
            train_step(
                self.make_model(), Adam(), [1, 2, 3],
                target_mask=np.array([False, False], dtype=bool),
            )


if __name__ == "__main__":
    unittest.main()
