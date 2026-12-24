#!/usr/bin/env python3
"""Check whether a comparison window is still open for conversions.

Owner skills: `attribution-window-contradiction-fable` and
`performance-drop-investigation-fable` (both cite `drop.window_rule`, in
`references/fable-thresholds.md`, before reading a period-over-period
comparison). This script computes, deterministically, whether a reporting
period has actually finished filling in relative to a stated attribution
window, so "the current period looks down" never gets read as a real
decline while conversions for it are still arriving.

The attribution window length itself is account- and platform-specific
(a 7-day click window, a 30-day view window, a CRM's own lag) and is
supplied as an argument rather than pulled from `references/fable-thresholds.md`,
because `drop.window_rule` states the COMPARISON rule (same-weekday 7-day
windows, never compare open against closed) and does not, and should not,
pin one account's attribution setting as if it were a pack-wide constant.
This script prints `drop.window_rule`'s own note alongside its result so
the two are never read apart from each other.

Run:
    python3 scripts/attribution_window_check.py \\
        --period-end 2026-08-30 --pull-date 2026-09-02 --window-days 7
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THRESHOLDS = ROOT / "references" / "fable-thresholds.md"


def read_threshold_note(key: str, thresholds_text: str) -> str:
    """Pull the bolded value for `key` out of fable-thresholds.md, for display only."""
    pattern = rf"^\|\s*`{re.escape(key)}`\s*\|\s*\*\*(.+?)\*\*"
    match = re.search(pattern, thresholds_text, re.M)
    if not match:
        raise ValueError(f"threshold key `{key}` not found in {THRESHOLDS}")
    return match.group(1)


def check(period_end: date, pull_date: date, window_days: int) -> dict:
    """Determine open/closed status and how much of the window remains.

    days_elapsed: whole days between the period's own end date and the
    date the comparison is being pulled on.
    is_closed: the stated attribution window has elapsed. This does not prove
    every late conversion or data refresh has arrived.
    days_remaining: 0 once elapsed; otherwise how many more days remain before
    the stated window has elapsed.
    fill_ratio: days_elapsed / window_days, capped at 1.0, as a rough
    deterministic measure of elapsed window time. It is not a claim about how
    many conversions have actually landed.
    """
    if window_days <= 0:
        raise ValueError("window_days must be a positive integer")
    days_elapsed = (pull_date - period_end).days
    is_closed = days_elapsed >= window_days
    days_remaining = max(window_days - days_elapsed, 0)
    fill_ratio = min(max(days_elapsed / window_days, 0.0), 1.0)
    return {
        "days_elapsed": days_elapsed,
        "window_days": window_days,
        "is_closed": is_closed,
        "days_remaining": days_remaining,
        "fill_ratio": fill_ratio,
    }


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--period-end", type=parse_date, required=True)
    parser.add_argument("--pull-date", type=parse_date, required=True)
    parser.add_argument("--window-days", type=int, required=True)
    return parser


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv[1:])
    if args.window_days < 1:
        print("window-days must be 1 or more")
        return 2
    if args.pull_date < args.period_end:
        print("pull-date is before period-end; nothing to check yet")
        return 2

    thresholds_text = THRESHOLDS.read_text(encoding="utf-8")
    note = read_threshold_note("drop.window_rule", thresholds_text)

    result = check(args.period_end, args.pull_date, args.window_days)

    print(f"drop.window_rule: {note}")
    print(f"period end:    {args.period_end.isoformat()}")
    print(f"pull date:     {args.pull_date.isoformat()}")
    print(f"window length: {result['window_days']} days")
    print(f"days elapsed:  {result['days_elapsed']}")
    print(f"fill ratio:    {result['fill_ratio']:.0%}")
    if result["is_closed"]:
        print("status: WINDOW ELAPSED - inspect data freshness before calling the count final")
    else:
        print(
            f"status: OPEN - {result['days_remaining']} day(s) remaining "
            "before the stated attribution window elapses"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
