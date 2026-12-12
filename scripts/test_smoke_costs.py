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

    def test_stage_rates_and_missing_call_breakdown(self):
        sample = dict(usage_complete=True, n=3, completed=2, model_calls=5,
                      input_and_output_tokens=50, kg_tokens=30, online_tokens=20, limitation="sample")
        result = summarize({**sample, "kg_extraction_calls": 3})
        self.assertEqual(result["tokens_per_completed"], 25)
        self.assertEqual(result["graph_tokens_per_call"], 10)
        self.assertEqual(result["online_calls"], 2)
        self.assertEqual(result["online_tokens_per_call"], 10)
        self.assertIsNone(summarize(sample)["online_calls"])
        for count in (True, None, -1, 6, 2.5):
            with self.subTest(count=count), self.assertRaises(ValueError):
                summarize({**sample, "kg_extraction_calls": count})

    def test_zero_denominators_are_not_reported_as_zero_cost(self):
        result = summarize(dict(usage_complete=True, n=1, completed=0, model_calls=0,
                                input_and_output_tokens=0, kg_tokens=0, online_tokens=0,
                                kg_extraction_calls=0, limitation="sample"))
        for key in ("online_tokens_per_call", "graph_tokens_per_call", "tokens_per_completed"):
            self.assertIsNone(result[key])
