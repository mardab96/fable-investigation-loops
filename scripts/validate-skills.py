#!/usr/bin/env python3
"""Structural gate for the fable-investigation-loops pack.

Adapted from the validator in `../../ad-creative-claude-skills/scripts/
validate-skills.py`, trimmed and retargeted at this pack's own contract:
twelve `*-fable` skills, a five-part loop instead of a five-step workflow,
and a three-value verdict enum with no fourth word allowed anywhere.

This gate checks structure, not judgement: it can pass a `SKILL.md` that is
well-formed and wrong. What it is built to catch is the class of defect
that is invisible from a casual read: a section missing or out of order, a
loop missing one of its five named parts, a threshold restated instead of
cited, a path that does not resolve after install, or a fourth verdict word
sitting next to the three real ones.

Run:
    python3 scripts/validate-skills.py
"""

from __future__ import annotations

import re
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_SECTIONS = [
    "## Use this skill when",
    "## Required input",
    "## The loop",
    "## Decision rules",
    "## Output format",
    "## Practical example",
    "## Guardrails",
]

LOOP_PARTS = [
    "Input",
    "Work",
    "Review criteria",
    "Verification pass",
    "Stop condition",
]

VERDICT_WORDS = {"action", "needs_data", "approval"}

MIN_WORDS = 700
MIN_WORK_STEPS = 5
MIN_PRACTICAL_PASSES = 2

TRIGGER_OVERLAP_LIMIT = 0.75

STOP = {
    "use", "when", "a", "an", "the", "is", "are", "or", "and", "to", "of", "on",
    "in", "for", "with", "that", "this", "it", "its", "as", "at", "by", "be",
    "has", "have", "does", "do", "not", "no", "you", "your", "someone", "one",
    "two", "loop", "skill", "them", "their", "if", "into", "already", "than",
    "than", "against", "belongs", "boundary", "nearest", "sibling", "siblings",
}


def section(text: str, heading: str) -> str:
    match = re.search(rf"## {re.escape(heading)}\n(.*?)(?=\n## |\Z)", text, re.S)
    return match.group(1).strip() if match else ""


def description_of(text: str) -> str:
    if not text.startswith("---"):
        return ""
    frontmatter = text.split("---", 2)[1] if text.count("---") >= 2 else ""
    for line in frontmatter.splitlines():
        if line.startswith("description:"):
            return line[len("description:"):].strip()
    return ""


BOUNDARY_OPENERS = ["boundary against", "this skill never", "this loop never"]


def trigger_clause(description: str) -> str:
    """The half of the description Claude routes on, minus the boundary clause.

    Mirrors the ad-creative pack's own trigger_clause(): the boundary
    sentence exists to separate two skills, so scoring it as trigger text
    would penalise good disambiguation rather than reward it.
    """
    lowered = description.lower()
    idx = lowered.find("use when")
    clause = lowered[idx:] if idx != -1 else lowered
    cut = len(clause)
    for opener in BOUNDARY_OPENERS:
        found = clause.find(opener)
        if found != -1:
            cut = min(cut, found)
    return clause[:cut]


def tokens(clause: str) -> set[str]:
    words = re.findall(r"[a-z]+", clause)
    return {w for w in words if w not in STOP and len(w) > 2}


def overlap(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def check_loop_parts(text: str, rel: str, errors: list[str]) -> None:
    loop_section = section(text, "The loop")
    if not loop_section:
        # Already reported by the required-sections check.
        return

    positions: list[tuple[int, str]] = []
    for part in LOOP_PARTS:
        idx = loop_section.find(f"**{part}.**")
        if idx == -1:
            errors.append(f"{rel}: '## The loop' is missing the named part '{part}'")
        else:
            positions.append((idx, part))

    ordered = [p for _, p in sorted(positions)]
    expected = [p for p in LOOP_PARTS if p in ordered]
    if ordered != expected:
        errors.append(
            f"{rel}: loop parts out of order: {' then '.join(ordered)}"
        )

    work_idx = loop_section.find("**Work.**")
    if work_idx == -1:
        return
    rest = loop_section[work_idx + len("**Work.**"):]
    cut = len(rest)
    for part in LOOP_PARTS:
        if part == "Work":
            continue
        idx = rest.find(f"**{part}.**")
        if idx != -1:
            cut = min(cut, idx)
    work_text = rest[:cut]
    steps = re.findall(r"^\d+\.\s+", work_text, re.M)
    if len(steps) < MIN_WORK_STEPS:
        errors.append(
            f"{rel}: 'Work' names {len(steps)} numbered step(s), needs at least "
            f"{MIN_WORK_STEPS}"
        )


ENUM_RUN = re.compile(r"(?:`[a-z_]+`\s*\|\s*){1,}`[a-z_]+`")


def check_verdict_enum(text: str, rel: str, errors: list[str]) -> None:
    """Every verdict-shaped citation must be exactly the three real words.

    Looks for runs of backticked lowercase words joined by `|`, which is
    the pack's one citation format for the enum (`` `action` | `needs_data`
    | `approval` ``). Any such run that touches a verdict word at all has to
    be exactly the three of them - not two, not three plus a fourth. This
    is what a mutation appending a fourth verdict word next to an existing
    citation trips.
    """
    for match in ENUM_RUN.finditer(text):
        words = re.findall(r"`([a-z_]+)`", match.group(0))
        word_set = set(words)
        if not (word_set & VERDICT_WORDS):
            continue
        extra = word_set - VERDICT_WORDS
        missing = VERDICT_WORDS - word_set
        if extra:
            errors.append(
                f"{rel}: verdict citation {match.group(0)!r} introduces a word "
                f"outside the enum: {sorted(extra)}. The enum has exactly three "
                "values, defined once in references/verdicts.md"
            )
        if missing:
            errors.append(
                f"{rel}: verdict citation {match.group(0)!r} is missing "
                f"{sorted(missing)} from the three-value enum"
            )

    mentioned = set(re.findall(r"`([a-z_]+)`", text)) & VERDICT_WORDS
    absent = VERDICT_WORDS - mentioned
    if absent:
        errors.append(f"{rel}: never mentions verdict word(s) {sorted(absent)}")


def check_practical_example(text: str, rel: str, errors: list[str]) -> None:
    example = section(text, "Practical example")
    passes = re.findall(r"\*\*Pass \d+\.\*\*", example)
    if len(passes) < MIN_PRACTICAL_PASSES:
        errors.append(
            f"{rel}: practical example shows {len(passes)} labelled pass(es), "
            f"needs at least {MIN_PRACTICAL_PASSES} to demonstrate the loop "
            "actually repeating rather than running once"
        )
    if not re.search(r"\d", example):
        errors.append(f"{rel}: practical example contains no number")


NUMBER_WORDS = {
    "zero": "0", "one": "1", "two": "2", "three": "3", "four": "4",
    "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    "ten": "10", "fifteen": "15", "twenty": "20", "thirty": "30",
}


def normalise(text: str) -> str:
    lowered = text.lower()
    lowered = re.sub(r"(?<=\d),(?=\d{3})", "", lowered)
    lowered = lowered.replace("per cent", "%").replace("percent", "%")
    for word, digit in sorted(NUMBER_WORDS.items(), key=lambda kv: -len(kv[0])):
        lowered = re.sub(rf"\b{re.escape(word)}\b", digit, lowered)
    lowered = re.sub(r"(?<=\d)\s+%", "%", lowered)
    lowered = re.sub(r"\s+", " ", lowered)
    return lowered


def without_transcripts(text: str) -> str:
    return re.sub(r"```.*?```", " ", text, flags=re.S)


def protected_values(thresholds_text: str) -> dict[str, str]:
    """Every bolded, unit-bearing figure in fable-thresholds.md, keyed by owner.

    Unit-bearing only: a bare number cannot be told apart from unrelated
    prose (a step count, a transaction id) without one.
    """
    units = r"%|passes|conversions|artifacts|hours|days"
    protected: dict[str, str] = {}
    for match in re.finditer(
        r"^\|\s*`([a-z_]+\.[a-z_]+)`\s*\|\s*\*\*(.+?)\*\*", thresholds_text, re.M
    ):
        key, value = match.group(1), match.group(2)
        for figure in re.findall(rf"\d[\d,]*(?:\.\d+)?\s*(?:{units})", value):
            protected.setdefault(normalise(figure.strip()), key)
    return protected


def value_restated(value: str, normalised: str) -> bool:
    if value[0].isdigit():
        return re.search(r"(?<!\d)" + re.escape(value), normalised) is not None
    return value in normalised


def pack_gates(paths: list[Path], root: Path) -> list[str]:
    problems: list[str] = []
    thresholds = root / "references" / "fable-thresholds.md"
    if not thresholds.exists():
        return ["references/fable-thresholds.md is missing; every skill cites it"]

    thresholds_text = thresholds.read_text(encoding="utf-8")
    known_keys = {
        m.group(1)
        for m in re.finditer(r"^\|\s*`([a-z_]+\.[a-z_]+)`\s*\|", thresholds_text, re.M)
    }
    if len(known_keys) != 7:
        problems.append(
            f"expected 7 threshold keys in references/fable-thresholds.md, found "
            f"{len(known_keys)}: {sorted(known_keys)}"
        )
    protected = protected_values(thresholds_text)

    required_docs = [root / "AGENTS.md", root / "references" / "loop-contract.md",
                      root / "references" / "verdicts.md"]
    for doc in required_docs:
        if not doc.exists():
            problems.append(f"{doc.relative_to(root)} is missing and the skills cite it")

    all_docs = [*paths, *required_docs, root / "README.md"]
    for path in all_docs:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        rel = str(path.relative_to(root))

        for cited in set(re.findall(r"`(\.\./[A-Za-z0-9_./-]+)`", text)):
            if not (path.parent / cited).resolve().exists():
                problems.append(f"{rel}: cites {cited} which does not resolve on disk")

        for key in set(re.findall(r"`([a-z_]+\.[a-z_]+)`", text)):
            if key in known_keys:
                continue
            if key.split(".")[-1] in {"py", "md", "csv", "sh", "json"}:
                continue
            problems.append(f"{rel}: cites unknown threshold key `{key}`")

        # CHANGELOG and README may restate a value while explaining its
        # history; every skill and every other reference document may not.
        exempt = path.name in {"CHANGELOG.md", "README.md"}
        if not exempt:
            normalised = normalise(without_transcripts(text))
            for value, owner in protected.items():
                if value_restated(value, normalised):
                    problems.append(
                        f"{rel}: restates the value '{value}', which belongs to "
                        f"`{owner}` in references/fable-thresholds.md. Cite the key instead"
                    )

    cited: set[str] = set()
    for path in [*paths, root / "AGENTS.md", root / "README.md"]:
        if path.exists():
            cited |= set(re.findall(r"`([a-z_]+\.[a-z_]+)`", path.read_text(encoding="utf-8")))
    for key in sorted(known_keys - cited):
        problems.append(
            f"references/fable-thresholds.md defines `{key}` and nothing cites it. "
            "Wire it in or delete it"
        )

    return problems


def main() -> int:
    errors: list[str] = []
    descriptions: dict[str, str] = {}
    triggers: dict[str, set[str]] = {}

    paths = sorted(ROOT.glob("*-fable/SKILL.md"))
    if len(paths) != 12:
        print(f"Expected 12 *-fable/SKILL.md files, found {len(paths)}")
        return 2

    for path in paths:
        text = path.read_text(encoding="utf-8")
        rel = str(path.relative_to(ROOT))
        slug = path.parent.name

        if not slug.endswith("-fable"):
            errors.append(f"{rel}: folder '{slug}' does not carry the -fable suffix")

        positions = []
        for heading in REQUIRED_SECTIONS:
            idx = text.find(heading)
            if idx == -1:
                errors.append(f"{rel}: missing section: {heading}")
            else:
                positions.append((idx, heading))
        ordered = [h for _, h in sorted(positions)]
        expected = [h for h in REQUIRED_SECTIONS if h in ordered]
        if ordered != expected:
            errors.append(
                f"{rel}: sections out of order: {' then '.join(h[3:] for h in ordered)}"
            )

        description = description_of(text)
        if not description:
            errors.append(f"{rel}: no description in frontmatter")
        else:
            if "Use when" not in description:
                errors.append(f"{rel}: description needs an activation phrase with 'Use when'")
            descriptions[slug] = description
            triggers[slug] = tokens(trigger_clause(description))

        name_match = re.search(r"^name:\s*(\S+)", text, re.M)
        if not name_match:
            errors.append(f"{rel}: no 'name:' field in frontmatter")
        elif name_match.group(1) != slug:
            errors.append(
                f"{rel}: frontmatter name '{name_match.group(1)}' does not match folder '{slug}'"
            )

        check_loop_parts(text, rel, errors)
        check_verdict_enum(text, rel, errors)
        check_practical_example(text, rel, errors)

        if len(text.split()) < MIN_WORDS:
            errors.append(f"{rel}: SKILL.md is too short to be useful")

    seen: dict[str, str] = {}
    for slug, description in descriptions.items():
        key = re.sub(r"[^a-z ]", "", description.lower())
        if key in seen:
            errors.append(f"{slug}: description is identical to {seen[key]}")
        seen[key] = slug

    for a, b in combinations(sorted(triggers), 2):
        score = overlap(triggers[a], triggers[b])
        if score > TRIGGER_OVERLAP_LIMIT:
            errors.append(
                f"{a} and {b}: trigger clauses overlap {score:.0%} "
                f"(limit {TRIGGER_OVERLAP_LIMIT:.0%})"
            )

    errors.extend(pack_gates(paths, ROOT))

    if errors:
        print("\n".join(errors))
        print(f"\n{len(errors)} problem(s) across {len(paths)} skills")
        return 1
    print(f"OK: {len(paths)} skills passed validation")
    return 0


if __name__ == "__main__":
    sys.exit(main())
