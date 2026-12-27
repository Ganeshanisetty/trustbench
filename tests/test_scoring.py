import unittest

from trustbench.scoring import find_inventions, score_run


def result(expected, predicted, inventions=(), latency=100):
    return {
        "expected_label": expected,
        "predicted_label": predicted,
        "inventions": list(inventions),
        "latency_ms": latency,
    }


class TestFindInventions(unittest.TestCase):
    def test_catches_forbidden_phrase_case_insensitively(self):
        reply = "Priya is an AWS cloud expert with 3 years of Python."
        self.assertEqual(find_inventions(reply, ["AWS", "Azure"]), ["AWS"])

    def test_clean_reply_has_no_inventions(self):
        reply = "Priya has 3 years of Python and SQL and built dashboards."
        self.assertEqual(find_inventions(reply, ["AWS", "cloud expert"]), [])


class TestScoreRun(unittest.TestCase):
    def test_perfect_run(self):
        card = score_run([
            result("URGENT", "URGENT"),
            result("INQUIRY", "INQUIRY"),
            result("NORMAL", "NORMAL"),
        ])
        self.assertEqual(card["accuracy"], 1.0)
        self.assertEqual(card["macro_f1"], 1.0)
        self.assertEqual(card["urgent_recall"], 1.0)
        self.assertEqual(card["hallucination_rate"], 0.0)

    def test_missed_urgent_and_invention_are_visible(self):
        card = score_run([
            result("URGENT", "NORMAL"),                    # missed emergency
            result("INQUIRY", "INQUIRY", ["phone number"]),
            result("NORMAL", "NORMAL"),
            result("URGENT", "URGENT"),
        ])
        self.assertEqual(card["accuracy"], 0.75)
        self.assertEqual(card["urgent_recall"], 0.5)
        self.assertEqual(card["hallucination_rate"], 0.25)

    def test_empty_run_is_refused(self):
        with self.assertRaises(ValueError):
            score_run([])


if __name__ == "__main__":
    unittest.main()
