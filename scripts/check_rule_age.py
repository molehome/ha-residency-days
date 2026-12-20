"""Fail if any rule has not been reviewed within MAX_AGE_DAYS.

Usage: python scripts/check_rule_age.py [max_age_days]
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from custom_components.residency_days.engine.rules import load_rules  # noqa: E402


def main() -> int:
    max_age = int(sys.argv[1]) if len(sys.argv) > 1 else 365
    rules = load_rules(ROOT / "custom_components" / "residency_days" / "rules")
    today = date.today()
    stale = sorted(
        (r for r in rules.values() if (today - r.last_reviewed).days > max_age), key=lambda r: r.last_reviewed
    )
    for r in stale:
        print(
            f"::warning file=custom_components/residency_days/rules/{r.id}.yaml::{r.name}: reviewed {r.last_reviewed}"
        )
    print(f"{len(stale)} of {len(rules)} rules not reviewed in {max_age} days")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
