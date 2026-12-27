"""Scoring one model's run.

I care about four things, in this order:
  1. Did it catch the urgent cases? (urgent recall)
  2. Did it invent facts? (hallucination rate)
  3. Overall label quality (accuracy + macro F1)
  4. What it costs in time and money (latency + estimated cost)

A model that is cheap and fast but misses a hacked account is not a
good model for support work, whatever its average says.
"""

from collections import Counter

from .cases import LABELS


def find_inventions(reply_text, must_not_invent):
    """Return the forbidden phrases that appear in a reply.

    Simple substring matching on purpose: it is easy to explain, easy
    to test, and it catches the blatant inventions (a made-up phone
    number, an AWS skill nobody claimed). Subtler cases need a judge
    model later, and I would rather say that plainly than pretend a
    regex is an evaluation.
    """
    lowered = reply_text.lower()
    return [phrase for phrase in must_not_invent if phrase.lower() in lowered]


def _f1_for_label(expected, predicted, label):
    tp = sum(1 for e, p in zip(expected, predicted) if e == label and p == label)
    fp = sum(1 for e, p in zip(expected, predicted) if e != label and p == label)
    fn = sum(1 for e, p in zip(expected, predicted) if e == label and p != label)
    if tp == 0:
        return 0.0
    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    return 2 * precision * recall / (precision + recall)


def score_run(case_results):
    """Roll per-case results into one model's scorecard.

    Each item in case_results is a dict with: expected_label,
    predicted_label, inventions (list), latency_ms.
    """
    if not case_results:
        raise ValueError("cannot score an empty run")

    expected = [r["expected_label"] for r in case_results]
    predicted = [r["predicted_label"] for r in case_results]
    total = len(case_results)

    correct = sum(1 for e, p in zip(expected, predicted) if e == p)
    urgent_total = Counter(expected)["URGENT"]
    urgent_caught = sum(
        1 for e, p in zip(expected, predicted) if e == "URGENT" and p == "URGENT"
    )
    invented = sum(1 for r in case_results if r["inventions"])

    return {
        "cases": total,
        "accuracy": correct / total,
        "macro_f1": sum(_f1_for_label(expected, predicted, l) for l in LABELS) / len(LABELS),
        "urgent_recall": (urgent_caught / urgent_total) if urgent_total else 1.0,
        "hallucination_rate": invented / total,
        "mean_latency_ms": sum(r["latency_ms"] for r in case_results) / total,
    }
