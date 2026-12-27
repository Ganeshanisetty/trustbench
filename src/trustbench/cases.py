"""Loading test cases.

A case is one ticket plus what I expect back. The expected label is my
judgement, written before any model sees the case, so scoring cannot
quietly move the goalposts afterwards.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

LABELS = ("URGENT", "INQUIRY", "NORMAL")


@dataclass(frozen=True)
class TestCase:
    case_id: str
    text: str
    expected_label: str
    must_not_invent: tuple = field(default_factory=tuple)
    good_reply: str = ""


def load_cases(path):
    """Read a suite JSON file and return a list of TestCase."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cases = []
    for item in raw.get("cases", []):
        label = item["expected_label"]
        if label not in LABELS:
            raise ValueError(
                f"case {item.get('id')!r}: label {label!r} not in {LABELS}"
            )
        cases.append(
            TestCase(
                case_id=item["id"],
                text=item["text"],
                expected_label=label,
                must_not_invent=tuple(item.get("must_not_invent", [])),
                good_reply=item.get("good_reply", ""),
            )
        )
    if not cases:
        raise ValueError(f"no test cases found in {path}")
    return cases
