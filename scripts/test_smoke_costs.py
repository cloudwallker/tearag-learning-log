import unittest

from smoke_costs import reuse_scenario, summarize


class SmokeCostTests(unittest.TestCase):
    def test_refresh_schedule_handles_partial_groups_and_missing_calls(self):
        from smoke_costs import refresh_scenario
        data = dict(usage_complete=True, n=1, completed=1, model_calls=3,
                    input_and_output_tokens=5, kg_tokens=3, online_tokens=2, limitation="example")
        result = refresh_scenario(data, 5, 2)["refresh_scenario"]
        self.assertEqual((result["graph_builds"], result["total_tokens"]), (3, 19))
        self.assertEqual((result["saved_vs_rebuild"], result["extra_vs_reuse"]), (6, 6))
        self.assertIsNone(result["calls_saved_vs_rebuild"])
        data["kg_extraction_calls"] = 2
        self.assertEqual(refresh_scenario(data, 5, 9)["refresh_scenario"]["calls_saved_vs_rebuild"], 8)
        self.assertEqual(refresh_scenario(data, 5, 1)["refresh_scenario"]["total_tokens"], 25)
        for interval in (False, 0, -1, 1.5):
            with self.assertRaises(ValueError):
                refresh_scenario(data, 5, interval)

    def test_capacity_accounts_for_one_time_graph(self):
        from smoke_costs import budget_capacity
        data = dict(usage_complete=True, n=1, completed=1, model_calls=2,
                    input_and_output_tokens=5, kg_tokens=3, online_tokens=2, limitation="smoke")
        self.assertEqual(budget_capacity(data, 9)["capacity"],
                         {"budget": 9, "rebuild_runs": 1, "reuse_runs": 3})
        data.update(input_and_output_tokens=3, online_tokens=0)
        self.assertIsNone(budget_capacity(data, 3)["capacity"]["reuse_runs"])
        self.assertEqual(budget_capacity(data, 2)["capacity"]["reuse_runs"], 0)
        with self.assertRaises(ValueError):
            budget_capacity(data, -1)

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

    def test_graph_reuse_keeps_actuals_and_counts_only_repeated_graph_work(self):
        sample = dict(usage_complete=True, n=3, completed=2, model_calls=5,
                      input_and_output_tokens=50, kg_tokens=30, online_tokens=20,
                      kg_extraction_calls=3, limitation="sample")
        result = reuse_scenario(sample, 3)
        scenario = result.pop("reuse_scenario")
        self.assertEqual(result, summarize(sample))
        self.assertEqual(scenario["rebuild_tokens"], 150)
        self.assertEqual(scenario["reuse_tokens"], 90)
        self.assertEqual(scenario["tokens_saved"], 60)
        self.assertEqual(scenario["fraction_saved"], .4)
        self.assertEqual(scenario["calls_saved"], 6)
        self.assertEqual(reuse_scenario(sample, 1)["reuse_scenario"]["tokens_saved"], 0)
        for runs in (True, 0, -1, 1.2):
            with self.assertRaises(ValueError):
                reuse_scenario(sample, runs)
        with self.assertRaises(ValueError):
            reuse_scenario(dict(sample, usage_complete=False), 2)

    def test_legacy_zero_usage_has_no_call_or_fraction_estimate(self):
        sample = dict(usage_complete=True, n=0, completed=0, model_calls=0,
                      input_and_output_tokens=0, kg_tokens=0, online_tokens=0, limitation="sample")
        scenario = reuse_scenario(sample, 2)["reuse_scenario"]
        self.assertIsNone(scenario["calls_saved"])
        self.assertIsNone(scenario["fraction_saved"])
