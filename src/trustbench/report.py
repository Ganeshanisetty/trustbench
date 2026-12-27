"""Markdown report export.

The report leads with whether the data is simulated. If that line is
ever missing, the report is not trustworthy and should not be shared.
"""

from .runner import failures_of


def _pct(value):
    return f"{value * 100:.1f}%"


def render_report(results, suite_name="support-tickets"):
    """Build the leaderboard + failure list as Markdown."""
    simulated = bool(results) and all(r["simulated"] for r in results)
    lines = ["# TrustBench report", ""]
    lines.append(f"Suite: `{suite_name}`  ")
    if simulated:
        lines.append(
            "**Simulated data.** These numbers come from sample replies, "
            "not real model calls. Do not quote them as results."
        )
    else:
        lines.append("Real routed model calls. See run metadata for router and date.")
    lines += ["", "## Leaderboard", ""]
    lines.append(
        "| Rank | Model | Accuracy | Macro F1 | Urgent recall | "
        "Hallucination | Mean latency | Est. cost / 1k |"
    )
    lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for rank, result in enumerate(results, start=1):
        s = result["scorecard"]
        lines.append(
            f"| {rank} | {result['display_name']} | {_pct(s['accuracy'])} | "
            f"{s['macro_f1']:.3f} | {_pct(s['urgent_recall'])} | "
            f"{_pct(s['hallucination_rate'])} | {s['mean_latency_ms']:.0f} ms | "
            f"${s['est_cost_per_1k_usd']:.2f} |"
        )

    lines += ["", "## Failures", ""]
    for result in results:
        failures = failures_of(result)
        lines.append(f"### {result['display_name']} — {len(failures)} failure(s)")
        lines.append("")
        if not failures:
            lines.append("No failures on this suite.")
            lines.append("")
            continue
        for case in failures:
            lines.append(f"- **{case['case_id']}** — expected "
                         f"`{case['expected_label']}`, got `{case['predicted_label']}`")
            lines.append(f"  - Case: {case['case_text']}")
            if case["inventions"]:
                lines.append(f"  - Invented: {', '.join(case['inventions'])}")
            lines.append(f"  - Reply: {case['reply']}")
        lines.append("")

    lines += [
        "## How to read this",
        "",
        "- The sample suite is small and hand-written. It catches obvious",
        "  failures; it does not rank frontier models in general.",
        "- Costs are estimates from registry price assumptions, not invoices.",
        "- Urgent recall and hallucination rate matter more than a small",
        "  accuracy gap for support work. Read the failures before choosing.",
        "",
    ]
    return "\n".join(lines)
