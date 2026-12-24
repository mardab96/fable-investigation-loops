#!/usr/bin/env python3
"""Row-by-row comparison of two conversion sources.

Owner skill: `measurement-contradiction-fable` (Work step 2, Decision
rules). This script computes the one number that skill's Decision rules
actually judge: the relative gap between two sources counting what should
be the same thing, for the same key, over the same period. It exists so
that gap is computed the same way every time, rather than eyeballed from
two totals.

Threshold implemented: `signal.material_gap`, parsed from
`references/fable-thresholds.md` at run time rather than hardcoded, so a change
to that file changes what this script flags without anyone touching this
file.

Input: two CSV files, each with a `key` column and a `value` column. `key`
identifies the thing being compared (a campaign, a day, a source id);
`value` is the numeric count from that source for that key.

Output: one row per key present in either file, the relative gap, and
whether it clears `signal.material_gap`. Keys present in only one file are
reported with the missing side marked, never silently dropped.

Run:
    python3 scripts/compare_conversion_sources.py source_a.csv source_b.csv
"""

from __future__ import annotations

import csv
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
THRESHOLDS = ROOT / "references" / "fable-thresholds.md"


def read_threshold_percent(key: str, thresholds_text: str) -> float:
    """Pull the bolded percentage for `key` out of fable-thresholds.md.

    Matches the row's key column exactly, then reads the first percentage
    figure in that row's bolded value. Raises if the key or a percentage
    inside it cannot be found, because a silent fallback here would mean
    this script quietly stopped tracking a change to the one file that is
    supposed to control it.
    """
    pattern = rf"^\|\s*`{re.escape(key)}`\s*\|\s*\*\*(.+?)\*\*"
    match = re.search(pattern, thresholds_text, re.M)
    if not match:
        raise ValueError(f"threshold key `{key}` not found in {THRESHOLDS}")
    value_text = match.group(1)
    percent_match = re.search(r"(\d+(?:\.\d+)?)\s*%", value_text)
    if not percent_match:
        raise ValueError(f"threshold `{key}` has no percentage figure: {value_text!r}")
    return float(percent_match.group(1)) / 100.0


def load_rows(path: Path) -> dict[str, float]:
    """One value per key. Stops on input that would change the gap quietly: a
    blank or invalid value, a key on two rows, a missing column."""
    rows: dict[str, float] = {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        missing = [c for c in ("key", "value") if c not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name}: missing column(s): {', '.join(missing)}")
        for row_number, row in enumerate(reader, start=2):
            key = (row["key"] or "").strip()
            if not key:
                raise ValueError(f"{path.name} row {row_number}: key is blank")
            label = key.casefold()
            if label in {"total", "totals", "grand total"} or label.startswith("total:"):
                print(f"NOTE: totals row left out: {path.name} row {row_number}", file=sys.stderr)
                continue
            try:
                value = float(row["value"] or "")
            except ValueError:
                raise ValueError(
                    f"{path.name} row {row_number}: value is blank or not a number; a blank is not a zero"
                ) from None
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{path.name} row {row_number}: value must be finite and not negative")
            if key in rows:
                raise ValueError(
                    f"{path.name} row {row_number}: key {key!r} is on more than one row; sum it into one row first"
                )
            rows[key] = value
    if not rows:
        raise ValueError(f"{path.name}: no data rows")
    return rows


def relative_gap(a: float, b: float) -> float:
    """Relative gap between two counts of the same thing.

    abs(a - b) / max(a, b), with both zero treated as zero gap rather than
    an undefined division. This is the "how far apart, as a share of the
    bigger number" reading `measurement-contradiction-fable`'s Decision
    rules assume; `selftest.py` recomputes the same figure through the
    algebraically equivalent 1 - min(a, b) / max(a, b) route and asserts
    the two agree.
    """
    top = max(a, b)
    if top == 0:
        return 0.0
    return abs(a - b) / top


def compare(rows_a: dict[str, float], rows_b: dict[str, float], material_gap: float):
    results = []
    for key in sorted(set(rows_a) | set(rows_b)):
        a = rows_a.get(key)
        b = rows_b.get(key)
        if a is None or b is None:
            results.append(
                {
                    "key": key,
                    "a": a,
                    "b": b,
                    "gap": None,
                    "material": None,
                    "note": "present in only one source",
                }
            )
            continue
        gap = relative_gap(a, b)
        results.append(
            {
                "key": key,
                "a": a,
                "b": b,
                "gap": gap,
                "material": gap > material_gap,
                "note": "",
            }
        )
    return results


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: compare_conversion_sources.py <source_a.csv> <source_b.csv>")
        return 2
    thresholds_text = THRESHOLDS.read_text(encoding="utf-8")
    material_gap = read_threshold_percent("signal.material_gap", thresholds_text)

    try:
        rows_a = load_rows(Path(argv[1]))
        rows_b = load_rows(Path(argv[2]))
    except (OSError, ValueError) as exc:
        print(f"needs_data: {exc}")
        return 2
    results = compare(rows_a, rows_b, material_gap)

    print(f"signal.material_gap = {material_gap:.0%}")
    print(f"{'key':<20} {'source_a':>10} {'source_b':>10} {'gap':>8}  material  note")
    any_material = False
    for row in results:
        gap_text = f"{row['gap']:.1%}" if row["gap"] is not None else "-"
        material_text = "yes" if row["material"] else ("no" if row["material"] is not None else "-")
        if row["material"]:
            any_material = True
        a_text = f"{row['a']:.1f}" if row["a"] is not None else "MISSING"
        b_text = f"{row['b']:.1f}" if row["b"] is not None else "MISSING"
        print(
            f"{row['key']:<20} {a_text:>10} {b_text:>10} {gap_text:>8}  "
            f"{material_text:<8}  {row['note']}"
        )

    print()
    if not set(rows_a) & set(rows_b):
        print("needs_data: the two files share no key, so no gap was measured")
        return 2
    print(
        "material rows found"
        if any_material
        else "no row exceeds signal.material_gap"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
