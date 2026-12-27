"""Command line:

  python -m trustbench run --mode simulated [--report FILE]
  python -m trustbench compare "your prompt" --models id,id
"""

import argparse
import sys
from pathlib import Path

from .cases import load_cases
from .compare import compare_prompt
from .models import all_models, get_model
from .report import render_report
from .router import RouterError
from .runner import run_evaluation

DEFAULT_SUITE = Path(__file__).resolve().parents[2] / "examples" / "sample_tickets.json"


def _compare(args):
    model_ids = [m.strip() for m in args.models.split(",") if m.strip()] or None
    try:
        outcome = compare_prompt(args.prompt, model_ids, mode=args.mode)
    except (RouterError, KeyError, ValueError) as exc:
        print(f"trustbench: {exc}", file=sys.stderr)
        return 2
    if outcome["simulated"]:
        print("Simulated data -- sample answers, not real model results.\n")
    winner = outcome["winner"]
    print(f"Winner: {winner['display_name']} -- {winner['reason']}\n")
    for rank, r in enumerate(outcome["results"], start=1):
        flags = r["hallucination_flags"] + r["accuracy_flags"]
        print(f"{rank:>2}. {r['display_name']:<22} score {r['score']:.2f}  "
              f"{r['latency_ms']} ms  ${r['cost_usd']:.4f}  "
              f"flags: {'; '.join(flags) if flags else 'none'}")
        print(f"    {r['answer']}")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="trustbench", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="run an evaluation")
    run.add_argument("--mode", choices=["simulated", "api"], default="simulated")
    run.add_argument("--suite", default=str(DEFAULT_SUITE), help="test-case JSON file")
    run.add_argument("--models", default="", help="comma-separated TokenEase model ids (default: all 14)")
    run.add_argument("--report", default="", help="also write a Markdown report to this path")

    compare = sub.add_parser(
        "compare", help="type a prompt, pick models, compare their answers")
    compare.add_argument("prompt", help="the prompt to send to every selected model")
    compare.add_argument("--mode", choices=["simulated", "api"], default="simulated")
    compare.add_argument("--models", default="",
                         help="comma-separated TokenEase model ids (default: all 14)")

    args = parser.parse_args(argv)

    if args.command == "compare":
        return _compare(args)

    try:
        cases = load_cases(args.suite)
        if args.models:
            models = [get_model(m.strip()) for m in args.models.split(",") if m.strip()]
        else:
            models = all_models()
        results = run_evaluation(models, cases, mode=args.mode)
    except (RouterError, KeyError, ValueError, OSError) as exc:
        print(f"trustbench: {exc}", file=sys.stderr)
        return 2

    if args.mode == "simulated":
        print("Simulated data -- sample replies, not real model results.\n")
    for rank, result in enumerate(results, start=1):
        s = result["scorecard"]
        print(
            f"{rank:>2}. {result['display_name']:<22} "
            f"acc {s['accuracy'] * 100:5.1f}%  "
            f"F1 {s['macro_f1']:.3f}  "
            f"urgent {s['urgent_recall'] * 100:5.1f}%  "
            f"halluc {s['hallucination_rate'] * 100:4.1f}%  "
            f"{s['mean_latency_ms']:.0f} ms  "
            f"~${s['est_cost_per_1k_usd']:.2f}/1k"
        )

    if args.report:
        Path(args.report).write_text(render_report(results), encoding="utf-8")
        print(f"\nReport written to {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
