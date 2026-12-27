"""Prompt comparison: one prompt, the models the user picks.

Sends the same prompt to every selected model and compares what comes
back: the answer, latency, cost from the registry prices, flags for
invented details or accuracy problems, and a winner with the reason.

In simulated mode the answers are sample data and every result is
labelled ``"simulated": True``. API mode needs a key (see router.py)
and raises an error without one. It never falls back to simulated
answers.
"""

import hashlib
import random
import re

from .models import all_models, get_model
from .router import call_prompt
from .scoring import find_inventions

# Words too common to tell me whether an answer stayed on topic.
_STOPWORDS = {
    "the", "a", "an", "and", "or", "to", "of", "in", "on", "for",
    "with", "is", "are", "was", "were", "be", "please", "write",
    "make", "give", "me", "my", "i", "you", "it", "this", "that",
    "what", "how", "why", "when", "can", "could", "should", "would",
}

# Specifics a model should not invent out of thin air. If one of these
# shows up in an answer but was not in the prompt, flag it.
_CONTACT_PATTERNS = (
    ("url", re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)),
    ("email address", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
    ("phone number", re.compile(r"\+?\d[\d\s-]{7,}\d")),
)


def _keywords(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return {w for w in words if len(w) > 2 and w not in _STOPWORDS}


def _estimate_tokens(text):
    # Rough token estimate for cost only (~4 characters per token).
    # Real routed calls record actual usage from the router instead.
    return max(1, round(len(text) / 4))


def analyse_answer(answer, prompt, must_not_invent=(), expected_terms=()):
    """Check one answer against the prompt it was given.

    This is deliberately simple and explainable. It catches blatant
    inventions, not subtle ones -- an LLM judge is planned.
    """
    lowered_answer = answer.lower()
    lowered_prompt = prompt.lower()

    hallucination_flags = [
        f"invented: {phrase}"
        for phrase in find_inventions(answer, must_not_invent)
    ]
    for label, pattern in _CONTACT_PATTERNS:
        for found in pattern.findall(answer):
            if found.lower() not in lowered_prompt:
                hallucination_flags.append(f"invented {label}: {found}")

    accuracy_flags = []
    if not answer.strip():
        accuracy_flags.append("empty answer")
    elif re.search(r"\b(i (?:cannot|can't|am unable to)|as an ai)\b",
                   lowered_answer):
        accuracy_flags.append("refusal / non-answer")

    for term in expected_terms:
        if term.lower() not in lowered_answer:
            accuracy_flags.append(f"missing expected term: {term}")

    prompt_keywords = _keywords(prompt)
    if prompt_keywords:
        covered = prompt_keywords & _keywords(answer)
        coverage = len(covered) / len(prompt_keywords)
    else:
        coverage = 1.0
    if coverage < 0.15 and answer.strip():
        accuracy_flags.append("off topic: barely mentions the prompt")

    return {
        "coverage": round(coverage, 3),
        "hallucination_flags": hallucination_flags,
        "accuracy_flags": accuracy_flags,
    }


def _seeded_rng(model_id, prompt):
    # Same prompt + model always gives the same simulated answer, so
    # a re-run is never mistaken for new evidence.
    digest = hashlib.sha256(f"compare:{model_id}:{prompt}".encode()).hexdigest()
    return random.Random(int(digest[:16], 16))


def _simulated_answer(model, prompt):
    """One deterministic sample answer shaped by the model profile."""
    rng = _seeded_rng(model.model_id, prompt)
    topic = ", ".join(sorted(_keywords(prompt))[:4]) or "your request"

    if rng.random() < model.sim_skill:
        answer = (
            f"Here is a clear answer about {topic}. "
            "It covers the main points from your prompt, in order, "
            "without adding facts you did not give me."
        )
    else:
        answer = (
            "Thanks for your message. This is a general reply that "
            "does not really get into the details you asked about."
        )
    if rng.random() < model.sim_invent_rate:
        answer += " You can also reach us at www.example-support.com."
    latency = int(model.sim_latency_ms * rng.uniform(0.85, 1.15))
    return answer, latency, None


def _score(analysis, latency_ms, cost_usd, slowest_ms, priciest_usd):
    """One comparable number per model, higher is better.

    Quality dominates on purpose: a fast, cheap invention must not
    beat a correct answer.
    """
    score = analysis["coverage"]
    score -= 0.35 * len(analysis["hallucination_flags"])
    score -= 0.15 * len(analysis["accuracy_flags"])
    if slowest_ms:
        score += 0.05 * (1 - latency_ms / slowest_ms)
    if priciest_usd:
        score += 0.05 * (1 - cost_usd / priciest_usd)
    return round(score, 4)


def compare_prompt(prompt, model_ids=None, mode="simulated", env=None,
                   must_not_invent=(), expected_terms=()):
    """Send one prompt to the selected models and analyse the answers.

    ``model_ids`` are TokenEase ids from the registry; ``None`` means all 14. Returns a dict:

        {
          "prompt": ..., "mode": ..., "simulated": bool,
          "results": [ {model_id, display_name, provider, answer,
                        latency_ms, tokens_in, tokens_out, cost_usd,
                        coverage, hallucination_flags,
                        accuracy_flags, score, simulated}, ... ],
          "winner": {model_id, display_name, score, reason} or None,
        }

    Results are sorted best-first. In API mode the router sends the
    same prompt to each selected model server-side; without a key it
    raises instead of quietly simulating.
    """
    if not prompt or not prompt.strip():
        raise ValueError("prompt must not be empty")
    if mode not in ("simulated", "api"):
        raise ValueError(f"unknown mode {mode!r}; use 'simulated' or 'api'")

    if model_ids is None:
        models = all_models()
    else:
        seen, models = set(), []
        for model_id in model_ids:
            if model_id not in seen:
                seen.add(model_id)
                models.append(get_model(model_id))
    if not models:
        raise ValueError("select at least one model to compare")

    results = []
    for model in models:
        if mode == "simulated":
            answer, latency, usage = _simulated_answer(model, prompt)
        else:
            # Raises without a server-side key / wired router.
            # No silent fallback to simulated answers.
            answer, latency, usage = call_prompt(model, prompt, env=env)

        tokens_in = (usage or {}).get("tokens_in") or _estimate_tokens(prompt)
        tokens_out = (usage or {}).get("tokens_out") or _estimate_tokens(answer)
        # Cost from TokenEase listed prices in the registry.
        cost_usd = (
            tokens_in / 1_000_000 * model.price_in_per_1m_usd
            + tokens_out / 1_000_000 * model.price_out_per_1m_usd
        )
        analysis = analyse_answer(answer, prompt, must_not_invent,
                                  expected_terms)
        results.append({
            "model_id": model.model_id,
            "display_name": model.display_name,
            "provider": model.provider,
            "answer": answer,
            "latency_ms": latency,
            "tokens_in": tokens_in,
            "tokens_out": tokens_out,
            "cost_usd": round(cost_usd, 6),
            "coverage": analysis["coverage"],
            "hallucination_flags": analysis["hallucination_flags"],
            "accuracy_flags": analysis["accuracy_flags"],
            "simulated": mode == "simulated",
        })

    slowest = max(r["latency_ms"] for r in results)
    priciest = max(r["cost_usd"] for r in results)
    for result in results:
        result["score"] = _score(
            result, result["latency_ms"], result["cost_usd"],
            slowest, priciest,
        )
    # Best first; ties go to the cheaper, then faster, model.
    results.sort(key=lambda r: (-r["score"], r["cost_usd"],
                                r["latency_ms"]))

    top = results[0]
    clean = not top["hallucination_flags"] and not top["accuracy_flags"]
    reason = (
        f"highest score ({top['score']:.2f}): "
        f"{top['coverage'] * 100:.0f}% prompt coverage"
        + (", no hallucination or accuracy flags" if clean else
           f", flags: {top['hallucination_flags'] + top['accuracy_flags']}")
        + f", {top['latency_ms']} ms, ${top['cost_usd']:.4f}"
    )
    return {
        "prompt": prompt,
        "mode": mode,
        "simulated": mode == "simulated",
        "results": results,
        "winner": {
            "model_id": top["model_id"],
            "display_name": top["display_name"],
            "score": top["score"],
            "reason": reason,
        },
    }
