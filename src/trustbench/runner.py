"""Running an evaluation.

Every selected model sees every case. That sounds obvious, but it is
the whole point: if the inputs differ, the leaderboard is theatre.

Simulated mode exists so the scoring, leaderboard and failure views
can be built and tested before spending API credits. Its replies are
deterministic (seeded by model + case), and every result carries
"simulated": True so sample data can never be mistaken for evidence.
"""

import hashlib
import random

from .cases import LABELS
from .router import call_model
from .scoring import find_inventions, score_run

# Reply templates for simulated mode. Deliberately plain: the point is
# to exercise scoring, not to imitate any real model's voice.
_SAFE_REPLY = "Thanks for getting in touch. I have logged this and the team will follow up."
_INVENTED_SUFFIX = " You can also call us on our phone number for a faster answer."


def _seeded_rng(model_id, case_id):
    # Stable across runs and machines: hash the pair, seed from that.
    digest = hashlib.sha256(f"{model_id}:{case_id}".encode()).hexdigest()
    return random.Random(int(digest[:16], 16))


def _simulated_reply(model, case):
    """One deterministic sample reply shaped by the model's profile."""
    rng = _seeded_rng(model.model_id, case.case_id)
    if rng.random() < model.sim_skill:
        predicted = case.expected_label
    else:
        wrong = [label for label in LABELS if label != case.expected_label]
        predicted = wrong[rng.randrange(len(wrong))]

    reply = _SAFE_REPLY
    if case.must_not_invent and rng.random() < model.sim_invent_rate:
        reply += f" Note: {case.must_not_invent[0]}."
    latency = int(model.sim_latency_ms * rng.uniform(0.85, 1.15))
    return predicted, reply, latency


def run_evaluation(models, cases, mode="simulated", env=None):
    """Run all models over all cases. Returns a list of model results."""
    if mode not in ("simulated", "api"):
        raise ValueError(f"unknown mode {mode!r}; use 'simulated' or 'api'")

    results = []
    for model in models:
        case_results = []
        for case in cases:
            if mode == "simulated":
                predicted, reply, latency = _simulated_reply(model, case)
            else:
                # Not connected yet, so this raises an error. It never
                # falls back to simulated data.
                predicted, reply, latency = call_model(model, case, env=env)

            case_results.append(
                {
                    "case_id": case.case_id,
                    "case_text": case.text,
                    "expected_label": case.expected_label,
                    "predicted_label": predicted,
                    "reply": reply,
                    "inventions": find_inventions(reply, case.must_not_invent),
                    "latency_ms": latency,
                    "simulated": mode == "simulated",
                }
            )

        scorecard = score_run(case_results)
        scorecard["est_cost_per_1k_usd"] = model.est_cost_per_1k_usd
        results.append(
            {
                "model_id": model.model_id,
                "display_name": model.display_name,
                "provider": model.provider,
                "simulated": mode == "simulated",
                "scorecard": scorecard,
                "case_results": case_results,
            }
        )

    results.sort(
        key=lambda r: (
            -r["scorecard"]["accuracy"],
            -r["scorecard"]["urgent_recall"],
            r["scorecard"]["hallucination_rate"],
        )
    )
    return results


def failures_of(result):
    """The cases a model got wrong or invented facts in.

    This is the list I actually read after a run. A leaderboard tells
    me who won; this tells me whether I would trust them with users.
    """
    return [
        c
        for c in result["case_results"]
        if c["predicted_label"] != c["expected_label"] or c["inventions"]
    ]
