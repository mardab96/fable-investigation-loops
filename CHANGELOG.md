# Changelog

All notable changes to this pack. Dates are the day the change was made.

## [1.1.0] - 2026-10-12

Audit against the Claude Fable 5.1 documentation.

### Changed
- README: AWS listed as a platform; thinking described as always on; sources and date added; four documented behaviours listed (classifier refusals with a `category` inside `stop_details`, 400 on forced `tool_choice`, fewer tool calls at `low` effort, one tool call per turn).
- `agent-blocked-investigation-fable`: reads the raw API refusal first; a 400 `invalid_request_error` is a request-config fault, not a refusal.
- `safety-versus-capability-split-fable`: a named refusal category counts as a named ground; a `null` category counts as a generic decline.
- Model name `claude-fable-5-1` unchanged.
- README install block no longer copies `AGENTS.md` or `selftest.py` into `~/.claude/skills`.
- Attribution-window helper now distinguishes elapsed time from fresh, final data before reporting a count as settled.
- Renamed: `references/thresholds.md` is now `references/fable-thresholds.md`, because other packs ship a file with the old name and a shared install overwrote one with another. Skills, both helpers, README, AGENTS and the validator cite the new name; the values are unchanged. Upgrading: before deleting a `thresholds.md` already in `~/.claude/skills/references/`, check which pack it came from (compare with each cloned pack, for example with `shasum`). Nothing here deletes it for you.

### Fixed
- 2026-12-24: `compare_conversion_sources.py` stops when one key is on two rows. Before, it kept only the last row and could report a gap that was not there. It also stops on a blank value or a missing column, says when the two files share no key, and leaves out a `Total` row.
- 2026-12-24: `attribution_window_check.py` explains a window below 1 day instead of crashing.

## [1.0.0] - 2026-09-11

First release. 12 investigation loops, one shared verdict enum, one shared
loop contract, one shared threshold file, two deterministic helper scripts.

### Added
- Three loops for an agent that stops delivering mid-task:
  `agent-blocked-investigation-fable`, `safety-versus-capability-split-fable`,
  `empty-versus-failed-read-fable`.
- Three loops for two measurement sources that disagree:
  `measurement-contradiction-fable`,
  `duplicate-conversion-investigation-fable`,
  `attribution-window-contradiction-fable`.
- Four loops for a sudden performance change:
  `performance-drop-investigation-fable`, `spend-without-result-fable`,
  `lead-quality-collapse-fable`, `change-log-correlation-fable`.
- Two loops for turning a confirmed cause into a verdict and a move:
  `minimal-reversible-move-fable`, `verdict-and-stop-condition-fable`.
- `references/verdicts.md`, the single home for the three-value verdict
  enum (`action` / `needs_data` / `approval`) and the two mandatory fields
  every output carries alongside it (`stop_condition`,
  `what_this_could_not_see`).
- `references/loop-contract.md`, the single home for the five-part loop
  definition (input, work, review criteria, verification pass, stop
  condition), the repeat rule, and the evidence and confidence label sets.
- `references/thresholds.md`, with the pack's seven shared thresholds,
  all tagged `[heuristic]`: `loop.max_passes`, `signal.material_gap`,
  `signal.volume_floor`, `drop.window_rule`, `spend.no_result_floor`,
  `move.reversibility_rule`, `evidence.min_artifacts`.
- `scripts/compare_conversion_sources.py`, a deterministic row-by-row
  comparison of two conversion sources against `signal.material_gap`.
- `scripts/attribution_window_check.py`, a deterministic check of whether a
  comparison window is still open relative to an attribution window.
- `scripts/validate-skills.py`, which fails the pack when a `SKILL.md` is
  missing a required section, has its sections out of order, does not name
  the five loop parts inside `## The loop`, cites a relative path or
  threshold key that does not resolve, does not mention all three verdicts,
  or introduces a fourth verdict word.
- `scripts/selftest.py`, which recomputes both helper scripts' results by an
  independent route and asserts they agree, and checks the pack's worked
  examples against what the scripts actually print.
- `examples/`, with two worked cases: a three-source measurement
  contradiction that returns `needs_data` after its first cycle and `action`
  after a second cycle with the missing input supplied, and a sudden
  performance drop that resolves into a closed-versus-open attribution
  window artifact rather than a real decline.

### Decisions worth recording
- **The verdict enum has exactly one home.** Every earlier internal draft
  of this pack had at least one skill restating `action` / `needs_data` /
  `approval` with a fourth candidate word nearby ("escalate", "hold",
  "defer"). The enum was fixed at three values specifically because a
  fourth option is almost always one of the three stated less precisely,
  and `verdicts.md` exists so that temptation has one place to resist
  rather than twelve.
- **A loop is required to name five parts, not just to behave like one.**
  Naming Input, Work, Review criteria, Verification pass, and Stop
  condition explicitly, in every `SKILL.md`, is what lets
  `scripts/validate-skills.py` check for a loop mechanically rather than by
  reading tone.
- **`empty-versus-failed-read-fable` is cited by every other loop, not
  folded into each one separately.** A blank result reading as an absence
  is the single most common way an investigation in this pack could go
  quietly wrong, and fixing it once in a shared check was chosen over
  repeating a similar paragraph in eleven other skills.
