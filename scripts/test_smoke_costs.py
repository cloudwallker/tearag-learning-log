import unittest

from smoke_costs import summarize


class SmokeCostTests(unittest.TestCase):
    def test_only_complete_boolean_usage_is_counted(self):
        sample = dict(usage_complete=True, n=2, completed=2, model_calls=3,
                      input_and_output_tokens=4, kg_tokens=1, online_tokens=3, limitation="sample")
        result = summarize(sample)
        self.assertEqual(result["model_calls_per_completed"], 1.5)
        self.assertEqual(result["graph_token_share"], .25)
        for marker in (False, "false", "true", None, 0, 1):
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                summarize({**sample, "usage_complete": marker})
