#!/usr/bin/env python3
"""Self-test for the fable-investigation-loops pack.

Earns its name the way `../../ad-creative-claude-skills/scripts/
selftest.py` does: it does not re-run the helper scripts and check they
produced *some* output, it recomputes their results by an independent
algebraic route and asserts the two agree. It also re-parses
`references/fable-thresholds.md` on its own, separately from how each helper
script parses it, and asserts every parse landed on the same value, so a
number changing in that file and nowhere else is what is supposed to
happen, while a number changing in one script and not the other is what
this test exists to catch.

Run:
    python3 scripts/selftest.py
"""

from __future__ import annotations

import csv
import importlib.util
import re
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
THRESHOLDS = ROOT / "references" / "fable-thresholds.md"

FAILURES: list[str] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        FAILURES.append(message)


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


compare_mod = load_module("compare_conversion_sources", SCRIPTS / "compare_conversion_sources.py")
window_mod = load_module("attribution_window_check", SCRIPTS / "attribution_window_check.py")


# ---------------------------------------------------------------------------
# 1. references/fable-thresholds.md parses to the same values from both scripts'
#    own parsing functions, independently of each other.
# ---------------------------------------------------------------------------

thresholds_text = THRESHOLDS.read_text(encoding="utf-8")

material_gap_from_compare = compare_mod.read_threshold_percent(
    "signal.material_gap", thresholds_text
)
# Independent re-parse: pull the same figure with a different regex path
# than compare_conversion_sources.read_threshold_percent uses, so a bug
# shared by both parsers would not silently agree with itself.
independent_match = re.search(
    r"signal\.material_gap.{0,40}?(\d+(?:\.\d+)?)%", thresholds_text, re.S
)
check(independent_match is not None, "could not independently locate signal.material_gap in fable-thresholds.md")
if independent_match:
    independent_value = float(independent_match.group(1)) / 100.0
    check(
        abs(material_gap_from_compare - independent_value) < 1e-9,
        f"signal.material_gap parsed as {material_gap_from_compare} by the script but "
        f"{independent_value} by an independent re-parse of the same file",
    )
check(
    abs(material_gap_from_compare - 0.15) < 1e-9,
    f"signal.material_gap resolved to {material_gap_from_compare}, expected 0.15 "
    "(15%); update this test if the threshold genuinely changed",
)

window_note = window_mod.read_threshold_note("drop.window_rule", thresholds_text)
check(
    "7-day" in window_note,
    f"drop.window_rule note no longer mentions the 7-day window: {window_note!r}",
)


# ---------------------------------------------------------------------------
# 2. compare_conversion_sources.relative_gap agrees with an independently
#    written formula: 1 - min(a, b) / max(a, b), which is algebraically the
#    same quantity taken a different route.
# ---------------------------------------------------------------------------

def independent_relative_gap(a: float, b: float) -> float:
    top, bottom = max(a, b), min(a, b)
    if top == 0:
        return 0.0
    return 1.0 - (bottom / top)


CASES = [
    (100.0, 100.0),
    (100.0, 85.0),
    (85.0, 100.0),
    (0.0, 0.0),
    (0.0, 10.0),
    (210.0, 178.0),
    (41.0, 41.0),
    (3.0, 1.0),
]

for a, b in CASES:
    got = compare_mod.relative_gap(a, b)
    want = independent_relative_gap(a, b)
    check(
        abs(got - want) < 1e-9,
        f"relative_gap({a}, {b}) = {got}, independent route gives {want}",
    )


# ---------------------------------------------------------------------------
# 3. compare_conversion_sources end-to-end: run it on a small CSV pair and
#    confirm the "material" flag matches a from-scratch computation, and
#    that a key present in only one file is reported rather than dropped.
# ---------------------------------------------------------------------------

with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    source_a = tmp_path / "source_a.csv"
    source_b = tmp_path / "source_b.csv"
    with source_a.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["key", "value"])
        writer.writerow(["campaign_1", "210"])
        writer.writerow(["campaign_2", "50"])
        writer.writerow(["campaign_only_a", "12"])
    with source_b.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["key", "value"])
        writer.writerow(["campaign_1", "178"])
        writer.writerow(["campaign_2", "48"])
        writer.writerow(["campaign_only_b", "9"])

    rows_a = compare_mod.load_rows(source_a)
    rows_b = compare_mod.load_rows(source_b)
    results = compare_mod.compare(rows_a, rows_b, 0.15)
    by_key = {row["key"]: row for row in results}

    check(
        by_key["campaign_1"]["material"] is True,
        "campaign_1 (210 vs 178, ~15.2% gap) should exceed a 15% material gap",
    )
    check(
        by_key["campaign_2"]["material"] is False,
        "campaign_2 (50 vs 48, 4% gap) should NOT exceed a 15% material gap",
    )
    check(
        by_key["campaign_only_a"]["note"] == "present in only one source",
        "a key present in only one source must be reported, not dropped",
    )
    check(
        by_key["campaign_only_b"]["note"] == "present in only one source",
        "a key present in only one source must be reported, not dropped",
    )

    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "compare_conversion_sources.py"), str(source_a), str(source_b)],
        capture_output=True,
        text=True,
        check=False,
    )
    check(proc.returncode == 0, f"compare_conversion_sources.py exited {proc.returncode}: {proc.stderr}")
    check("campaign_only_a" in proc.stdout, "CLI output dropped the source-a-only row")
    check("material rows found" in proc.stdout, "CLI output did not flag the material row")


# ---------------------------------------------------------------------------
# 4. attribution_window_check.check() agrees with an independent
#    recomputation using calendar arithmetic written a different way.
# ---------------------------------------------------------------------------

def independent_window_check(period_end: date, pull_date: date, window_days: int) -> dict:
    delta_days = 0
    cursor = period_end
    step = 1 if pull_date >= period_end else -1
    while cursor != pull_date:
        cursor = cursor.fromordinal(cursor.toordinal() + step)
        delta_days += step
    is_closed = delta_days >= window_days
    remaining = window_days - delta_days
    remaining = 0 if remaining < 0 else remaining
    ratio = delta_days / window_days
    ratio = 0.0 if ratio < 0 else (1.0 if ratio > 1 else ratio)
    return {
        "days_elapsed": delta_days,
        "is_closed": is_closed,
        "days_remaining": remaining,
        "fill_ratio": ratio,
    }


WINDOW_CASES = [
    (date(2026, 8, 23), date(2026, 8, 30), 7),   # exactly closed
    (date(2026, 8, 23), date(2026, 8, 28), 7),   # still open
    (date(2026, 8, 30), date(2026, 9, 2), 7),    # 3 days elapsed, open
    (date(2026, 8, 1), date(2026, 8, 1), 1),     # same day
    (date(2026, 8, 1), date(2026, 9, 15), 30),   # long closed
]

for period_end, pull_date, window_days in WINDOW_CASES:
    got = window_mod.check(period_end, pull_date, window_days)
    want = independent_window_check(period_end, pull_date, window_days)
    for field in ("days_elapsed", "is_closed", "days_remaining"):
        check(
            got[field] == want[field],
            f"attribution_window_check.check({period_end}, {pull_date}, {window_days})"
            f"[{field}] = {got[field]!r}, independent route gives {want[field]!r}",
        )
    check(
        abs(got["fill_ratio"] - want["fill_ratio"]) < 1e-9,
        f"fill_ratio mismatch for ({period_end}, {pull_date}, {window_days}): "
        f"{got['fill_ratio']} vs {want['fill_ratio']}",
    )

# The two worked cases used in AGENTS.md-adjacent reasoning and in the
# performance-drop example: a period exactly at the window boundary is
# closed, and a period inside it is open, never the reverse.
exact_boundary = window_mod.check(date(2026, 8, 23), date(2026, 8, 30), 7)
check(exact_boundary["is_closed"], "a period exactly at the window boundary must read as closed")
still_open = window_mod.check(date(2026, 8, 23), date(2026, 8, 28), 7)
check(not still_open["is_closed"], "a period inside its own window must read as open")

proc = subprocess.run(
    [
        sys.executable,
        str(SCRIPTS / "attribution_window_check.py"),
        "--period-end", "2026-08-23",
        "--pull-date", "2026-08-28",
        "--window-days", "7",
    ],
    capture_output=True,
    text=True,
    check=False,
)
check(proc.returncode == 0, f"attribution_window_check.py exited {proc.returncode}: {proc.stderr}")
check("status: OPEN" in proc.stdout, "CLI did not report the open status for a still-open window")


# ---------------------------------------------------------------------------
# 5. The examples referenced from the pack exist and show the loop
#    behaviour they are cited for: two labelled passes, and the specific
#    verdict sequence each example is supposed to demonstrate.
# ---------------------------------------------------------------------------

measurement_example = ROOT / "examples" / "measurement-contradiction-two-cycles.md"
drop_example = ROOT / "examples" / "performance-drop-window-artifact.md"

check(measurement_example.exists(), f"missing {measurement_example.relative_to(ROOT)}")
check(drop_example.exists(), f"missing {drop_example.relative_to(ROOT)}")

if measurement_example.exists():
    text = measurement_example.read_text(encoding="utf-8")
    check("**Pass 1" in text and "**Pass 2" in text, "measurement example must show two labelled passes")
    check("verdict: needs_data" in text, "measurement example must show a needs_data cycle")
    check("verdict: action" in text, "measurement example must show an action cycle after needs_data")

if drop_example.exists():
    text = drop_example.read_text(encoding="utf-8")
    check("drop.window_rule" in text, "drop example must cite drop.window_rule as the resolving mechanism")
    check("verdict: action" in text, "drop example must end in a verdict, not a bare description")


# ---------------------------------------------------------------------------
# 5b. Input that would change the gap quietly stops the run. 60 + 40 on two
#     rows for one key used to be read as 40.
# ---------------------------------------------------------------------------

with tempfile.TemporaryDirectory() as _tmp:
    good = Path(_tmp) / "b.csv"
    good.write_text("key,value\na,80\nb,50\n", encoding="utf-8")
    for label, body, code, expected in (
        ("repeated key", "key,value\na,60\na,40\nb,50\n", 2, "more than one row"),
        ("blank value", "key,value\na,\nb,50\n", 2, "blank is not a zero"),
        ("missing column", "campaign,value\na,1\n", 2, "missing column"),
        ("no shared key", "key,value\nx,1\n", 2, "share no key"),
        ("totals row", "key,value\na,100\nb,50\nTotal,150\n", 0, "20.0%  yes"),
    ):
        bad = Path(_tmp) / "a.csv"
        bad.write_text(body, encoding="utf-8")
        run_result = subprocess.run(
            [sys.executable, str(SCRIPTS / "compare_conversion_sources.py"), str(bad), str(good)],
            capture_output=True, text=True, check=False,
        )
        check(
            run_result.returncode == code
            and expected in run_result.stdout
            and "MISSING" not in (run_result.stdout if label == "totals row" else ""),
            f"compare_conversion_sources.py on a {label}: exit {run_result.returncode}, {run_result.stdout}",
        )

# ---------------------------------------------------------------------------
# 6. The structural validator itself passes on the pack as shipped. This is
#    a real run, not a re-implementation of its checks.
# ---------------------------------------------------------------------------

proc = subprocess.run(
    [sys.executable, str(SCRIPTS / "validate-skills.py")],
    capture_output=True,
    text=True,
    cwd=ROOT,
    check=False,
)
check(proc.returncode == 0, f"validate-skills.py did not pass on the shipped pack: {proc.stdout}\n{proc.stderr}")


# ---------------------------------------------------------------------------

if FAILURES:
    print(f"FAIL: {len(FAILURES)} assertion(s) failed\n")
    for failure in FAILURES:
        print(f"- {failure}")
    sys.exit(1)

print("OK: all self-test assertions passed")
sys.exit(0)
