import unittest
import numpy as np
from scripts.run_nova_g0_7_regularization import (
    CONDITIONS, apply_decoupled_weight_decay, build_report, build_splits, transition_set,
)


class NovaG07RegularizationTests(unittest.TestCase):
    def test_split_uses_disjoint_starts_and_heldout_rule_is_separate(self):
        train, validation, heldout = build_splits(3)
        self.assertEqual((len(train), len(validation), len(heldout)), (36, 12, 8))
        self.assertEqual({seq[0] for seq in train}, set(range(6)))
        self.assertEqual({seq[0] for seq in validation}, {6, 7})
        self.assertFalse(transition_set(train) & transition_set(heldout))
        self.assertEqual({(seq[1] - seq[0]) % 8 for seq in heldout}, {3})

    def test_decay_changes_weights_but_not_bias_or_layer_norm(self):
        matrix = np.ones((2, 2), dtype=np.float32)
        vector = np.ones(2, dtype=np.float32)
        params = {"token_embedding": matrix.copy(), "layers.0.wq": matrix.copy(),
                  "layers.0.bq": vector.copy(), "layers.0.ln1_gamma": vector.copy(),
                  "lm_bias": vector.copy()}
        count = apply_decoupled_weight_decay(params, learning_rate=0.01, weight_decay=0.1)
        self.assertEqual(count, 2)
        np.testing.assert_allclose(params["token_embedding"], 0.999)
        np.testing.assert_allclose(params["layers.0.wq"], 0.999)
        np.testing.assert_array_equal(params["layers.0.bq"], vector)
        np.testing.assert_array_equal(params["layers.0.ln1_gamma"], vector)
        np.testing.assert_array_equal(params["lm_bias"], vector)

    def test_decay_rejects_invalid_values(self):
        params = {"lm_head": np.ones((2, 2), dtype=np.float32)}
        for lr, decay in ((0, 0.1), (0.1, -1), (10, 0.1)):
            with self.subTest(lr=lr, decay=decay), self.assertRaises(ValueError):
                apply_decoupled_weight_decay(params, learning_rate=lr, weight_decay=decay)

    def test_report_is_reproducible_and_compares_four_conditions(self):
        kwargs = {"epochs": 1, "patience": 1, "heldout_increments": (1,)}
        first = build_report((11,), **kwargs)
        second = build_report((11,), **kwargs)
        self.assertEqual(first, second)
        self.assertEqual(len(first["conditions_report"]), 4)
        self.assertEqual({row["condition"] for row in first["conditions_report"]}, set(CONDITIONS))
        for item in first["conditions_report"]:
            result = item["per_seed"][0]
            self.assertEqual(result["shared_transitions"], 0)
            self.assertLessEqual(result["updates"], 36)
            self.assertEqual(result["heldout"]["oracle_accuracy"], 1.0)

    def test_rejects_invalid_configuration(self):
        base = {"seeds": (11,), "epochs": 1, "patience": 1, "heldout_increments": (1,)}
        invalid = ({"seeds": ()}, {"seeds": (11, 11)}, {"seeds": (True,)},
                   {"epochs": 0}, {"patience": 0}, {"weight_decay": 0},
                   {"heldout_increments": ()}, {"heldout_increments": (1, 1)},
                   {"heldout_increments": (8,)})
        for changes in invalid:
            kwargs = dict(base)
            kwargs.update(changes)
            with self.subTest(changes=changes), self.assertRaises((TypeError, ValueError)):
                build_report(**kwargs)


if __name__ == "__main__":
    unittest.main()
