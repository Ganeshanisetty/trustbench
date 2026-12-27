import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from trustbench import compare_prompt
from trustbench.compare import analyse_answer
from trustbench.models import get_model
from trustbench.router import RouterError, RouterNotWired, call_prompt

PROMPT = "Write a resume summary for Priya: Python and SQL, no cloud experience."
IDS = ["anthropic/claude-fable-5-2", "openai/gpt-6.3-astra",
       "google/gemini-4-neon"]


class TestComparePromptSimulated(unittest.TestCase):
    def test_selected_models_only_and_labelled_simulated(self):
        outcome = compare_prompt(PROMPT, IDS)
        self.assertTrue(outcome["simulated"])
        self.assertEqual({r["model_id"] for r in outcome["results"]}, set(IDS))
        for result in outcome["results"]:
            self.assertTrue(result["simulated"])
            self.assertTrue(result["answer"])
            self.assertGreater(result["latency_ms"], 0)
            self.assertGreater(result["cost_usd"], 0)
            self.assertIn("hallucination_flags", result)
            self.assertIn("accuracy_flags", result)

    def test_winner_is_best_scored_selected_model(self):
        outcome = compare_prompt(PROMPT, IDS)
        scores = [r["score"] for r in outcome["results"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(outcome["winner"]["model_id"],
                         outcome["results"][0]["model_id"])
        self.assertIn("coverage", outcome["winner"]["reason"])

    def test_default_compares_all_fourteen_and_is_deterministic(self):
        first = compare_prompt(PROMPT)
        again = compare_prompt(PROMPT)
        self.assertEqual(len(first["results"]), 14)
        self.assertEqual([r["answer"] for r in first["results"]],
                         [r["answer"] for r in again["results"]])

    def test_cost_comes_from_registry_prices(self):
        outcome = compare_prompt(PROMPT, IDS[:1])
        result = outcome["results"][0]
        model = get_model(IDS[0])
        expected = (result["tokens_in"] / 1_000_000 * model.price_in_per_1m_usd
                    + result["tokens_out"] / 1_000_000
                    * model.price_out_per_1m_usd)
        self.assertAlmostEqual(result["cost_usd"], round(expected, 6))

    def test_duplicate_selection_is_deduped(self):
        outcome = compare_prompt(PROMPT, IDS + IDS[:1])
        self.assertEqual(len(outcome["results"]), 3)

    def test_bad_inputs_are_refused(self):
        with self.assertRaises(ValueError):
            compare_prompt("   ", IDS)
        with self.assertRaises(ValueError):
            compare_prompt(PROMPT, [])
        with self.assertRaises(KeyError):
            compare_prompt(PROMPT, ["not-a-model"])
        with self.assertRaises(ValueError):
            compare_prompt(PROMPT, IDS, mode="guess")


class TestAnalyseAnswer(unittest.TestCase):
    def test_invented_facts_and_contacts_are_flagged(self):
        analysis = analyse_answer(
            "Priya is an AWS cloud expert. Call +44 7700 900123 or see "
            "www.example-support.com.",
            PROMPT, must_not_invent=["AWS", "cloud expert"])
        flags = " ".join(analysis["hallucination_flags"])
        self.assertIn("AWS", flags)
        self.assertIn("phone number", flags)
        self.assertIn("url", flags)

    def test_missing_expected_term_and_refusal_are_flagged(self):
        analysis = analyse_answer("I cannot help with that.", PROMPT,
                                  expected_terms=["Python", "SQL"])
        flags = " ".join(analysis["accuracy_flags"])
        self.assertIn("refusal", flags)
        self.assertIn("Python", flags)

    def test_clean_on_topic_answer_has_no_flags(self):
        analysis = analyse_answer(
            "Priya: Python and SQL developer, resume summary with no "
            "cloud experience claimed.", PROMPT,
            must_not_invent=["AWS"], expected_terms=["Python"])
        self.assertEqual(analysis["hallucination_flags"], [])
        self.assertEqual(analysis["accuracy_flags"], [])
        self.assertGreater(analysis["coverage"], 0.5)


class TestComparePromptApiSafety(unittest.TestCase):
    def test_api_mode_without_key_refuses_no_simulated_fallback(self):
        with self.assertRaises(RouterError):
            compare_prompt(PROMPT, IDS, mode="api", env={})

    def test_key_without_base_url_is_loud_and_never_leaks_key(self):
        env = {"TRUSTBENCH_ROUTER": "tokenease",
               "TOKENEASE_API_KEY": "test-key-not-real"}
        with self.assertRaises(RouterNotWired) as ctx:
            call_prompt(get_model(IDS[0]), PROMPT, env=env)
        self.assertIn("TRUSTBENCH_ROUTER_BASE_URL", str(ctx.exception))
        self.assertNotIn("test-key-not-real", str(ctx.exception))

    def test_configured_router_sends_prompt_and_reads_answer(self):
        received = {}

        class FakeRouter(BaseHTTPRequestHandler):
            def do_POST(self):
                length = int(self.headers["Content-Length"])
                received["path"] = self.path
                received["auth"] = self.headers["Authorization"]
                received["body"] = json.loads(self.rfile.read(length))
                reply = json.dumps({
                    "choices": [{"message": {"content": "Python and SQL."}}],
                    "usage": {"prompt_tokens": 12, "completion_tokens": 4},
                }).encode()
                self.send_response(200)
                self.end_headers()
                self.wfile.write(reply)

            def log_message(self, *args):
                pass

        server = HTTPServer(("127.0.0.1", 0), FakeRouter)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()

        env = {"TRUSTBENCH_ROUTER": "tokenease",
               "TOKENEASE_API_KEY": "test-key-not-real",
               "TRUSTBENCH_ROUTER_BASE_URL":
                   f"http://127.0.0.1:{server.server_port}/v1"}
        outcome = compare_prompt(PROMPT, IDS[:1], mode="api", env=env)
        result = outcome["results"][0]

        self.assertFalse(outcome["simulated"])
        self.assertEqual(result["answer"], "Python and SQL.")
        self.assertEqual((result["tokens_in"], result["tokens_out"]), (12, 4))
        self.assertEqual(received["path"], "/v1/chat/completions")
        self.assertEqual(received["auth"], "Bearer test-key-not-real")
        self.assertEqual(received["body"]["model"], IDS[0])
        self.assertEqual(received["body"]["messages"][0]["content"], PROMPT)


if __name__ == "__main__":
    unittest.main()
