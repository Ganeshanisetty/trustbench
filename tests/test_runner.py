import unittest
from pathlib import Path

from trustbench.cases import load_cases
from trustbench.models import all_models, get_model
from trustbench.report import render_report
from trustbench.router import RouterError, RouterNotWired, call_model, require_key
from trustbench.runner import failures_of, run_evaluation

SUITE = Path(__file__).resolve().parents[1] / "examples" / "sample_tickets.json"


class TestRegistry(unittest.TestCase):
    def test_fourteen_tokenease_models(self):
        models = all_models()
        self.assertEqual(len(models), 14)
        ids = [m.model_id for m in models]
        self.assertEqual(len(set(ids)), 14)  # no duplicate router ids
        # Muse Wonder is not offered on TokenEase, so it is not compared.
        self.assertNotIn("Muse Wonder", [m.display_name for m in models])
        # Opus 5.6 is listed on TokenEase only as the Eco variant.
        opus = get_model("anthropic/claude-opus-5-6-eco")
        self.assertEqual(opus.display_name, "Claude Opus 5.6 Eco")
        self.assertEqual(get_model("anthropic/claude-fable-5-2").display_name,
                         "Claude Fable 5.2")
        self.assertEqual(get_model("openai/gpt-6.3-astra").provider, "OpenAI")
        for model in models:
            self.assertIn("/", model.model_id)  # provider/model standard id
            self.assertGreater(model.price_in_per_1m_usd, 0)
            self.assertGreater(model.price_out_per_1m_usd, 0)
            self.assertGreater(model.est_cost_per_1k_usd, 0)

    def test_unknown_model_lists_known_ones(self):
        with self.assertRaises(KeyError):
            get_model("gpt-2")


class TestSimulatedRun(unittest.TestCase):
    def setUp(self):
        self.cases = load_cases(SUITE)
        self.results = run_evaluation(all_models(), self.cases, mode="simulated")

    def test_every_model_sees_every_case(self):
        self.assertEqual(len(self.results), 14)
        for result in self.results:
            self.assertEqual(len(result["case_results"]), len(self.cases))
            self.assertTrue(result["simulated"])
            self.assertTrue(all(c["simulated"] for c in result["case_results"]))

    def test_simulated_run_is_deterministic(self):
        again = run_evaluation(all_models(), self.cases, mode="simulated")
        self.assertEqual(
            [r["scorecard"]["accuracy"] for r in self.results],
            [r["scorecard"]["accuracy"] for r in again],
        )

    def test_report_labels_simulated_data(self):
        report = render_report(self.results)
        self.assertIn("Simulated data", report)
        self.assertIn("Claude Fable 5.2", report)
        self.assertIn("## Failures", report)

    def test_failures_match_scorecard(self):
        for result in self.results:
            wrong = sum(
                1 for c in result["case_results"]
                if c["predicted_label"] != c["expected_label"]
            )
            self.assertGreaterEqual(len(failures_of(result)), wrong)


class TestRouterSafety(unittest.TestCase):
    def test_api_mode_without_key_refuses(self):
        cases = load_cases(SUITE)
        with self.assertRaises(RouterError):
            run_evaluation(all_models()[:1], cases, mode="api", env={})

    def test_require_key_names_the_missing_variable(self):
        with self.assertRaises(RouterError) as ctx:
            require_key(env={"TRUSTBENCH_ROUTER": "openrouter"})
        self.assertIn("OPENROUTER_API_KEY", str(ctx.exception))

    def test_unknown_router_is_refused(self):
        with self.assertRaises(RouterError):
            require_key(env={"TRUSTBENCH_ROUTER": "somewhere-else"})

    def test_wired_check_never_leaks_the_key(self):
        model = all_models()[0]
        case = load_cases(SUITE)[0]
        env = {"TRUSTBENCH_ROUTER": "tokenease", "TOKENEASE_API_KEY": "test-key-not-real"}
        with self.assertRaises(RouterNotWired) as ctx:
            call_model(model, case, env=env)
        self.assertNotIn("test-key-not-real", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
