---
name: agent-blocked-investigation-fable
description: Takes one turn where an agent went quiet, stopped short, or answered with a single unhelpful line, and classifies why into one of three buckets using only the transcript and the tool log for that turn. Use when an agent has stopped delivering on a task and nobody can say whether it could not, was not allowed to, or was never given what it needed. Boundary against its two narrower siblings in this pack: it does not adjudicate a genuine safety-versus-capability tie (that is safety-versus-capability-split-fable, called when this loop's own classification lands ambiguously between those two specific buckets), and it does not decide whether an empty tool result is itself the finding (that is empty-versus-failed-read-fable, deferred to before this loop draws any conclusion from a result that came back blank).
---

# Agent Blocked Investigation

Shared enum and field contract: `../references/verdicts.md`. Loop structure
and the repeat rule: `../references/loop-contract.md`. Every number cited
here lives in `../references/fable-thresholds.md`.

An agent that stops delivering mid-task is not one problem, it is at least
three, and they call for opposite fixes. A capability gap gets routed to a
different workflow or a rewritten task. A policy block gets escalated to a
person who can decide whether to override it. A tool the agent was never
given gets added to the session. Treating all three as "the agent failed"
and rewriting the prompt is the single most common wasted cycle here, and it
is wasted precisely because the fix for one of the three does nothing for
the other two.

This loop is deliberately about the class of problem, not about any single
product's internals: it reads what is visible in a transcript and a tool
log, and it says nothing about file paths, prompts, or flags belonging to
any specific system.

## Use this skill when

- An agent answered a real request with a short refusal, a non-answer, or
  silence, and the next step under discussion is "just rewrite the prompt".
- Nobody on the team can say, from the transcript alone, whether the agent
  lacked the tool, lacked the ability, or was blocked by a policy check.
- A retry with different wording produced the same shape of stop, which
  usually rules out a one-off wording accident.
- The task needs a decision (route it differently, escalate it, or add a
  tool) and that decision is currently being guessed at rather than read off
  evidence.

## Required input

- The user's request for that turn and the agent's final response, verbatim.
- The tool-call log or error trace for that same turn, if one exists: which
  tools were called, with what result, or that none were called at all.
- The list of tools and permissions the agent's session was actually
  configured with, if available.
- Whether a rephrased retry was already attempted, and its result.
- Without the tool-call log or the session's tool list, the loop cannot tell
  a policy block from a missing tool from a genuine capability gap, and it
  returns `needs_data` naming whichever of the two is absent.

## The loop

**Input.** The verbatim response, the tool log for that turn if one exists,
and the session's tool and permission list if available. Absent either, that
absence is itself the first finding a pass reports.

**Work.**
1. Read the agent's final response and split it into what it said it did
   from what the log shows it actually attempted: a stated refusal and an
   attempted-then-blocked tool call are different states even when the
   words on screen look similar. If the turn ran on the Claude API, read the
   raw response first: `stop_reason: "refusal"` with a `category` inside `stop_details`
   is a classifier decline named by the platform. It settles the policy
   bucket without a wording read. A `null` category is still a refusal with no
   named ground. A request that failed with a 400 `invalid_request_error`
   (for example `tool_choice` set to `any` or to a named tool, which Claude
   Fable 5.1 rejects) is a request-config fault, which belongs to the
   provisioning bucket and is not a refusal.
2. Check whether any tool call was attempted at all in the turn. Zero calls
   attempted narrows the field to "never given the tool" or "chose not to
   call an available one"; at least one call attempted narrows it to
   "capability" or "policy". Note the effort level the turn ran at: on Claude
   Fable 5.1 a `low` effort turn answers from memory more often and calls
   search or retrieval tools less often, so a zero-call turn there needs one
   rerun at a higher effort before it counts as "chose not to call".
3. Where a tool call was attempted and returned nothing or an error, hand
   that specific result to `empty-versus-failed-read-fable` before drawing
   any conclusion about capability or policy from it. A failed read reads
   identically to "the agent found nothing" until that check runs.
4. Read the agent's own stated reason for stopping, if it gave one. Match
   its wording against two shapes: permission or policy language ("not
   able to", "against", "not appropriate") versus not-found or cannot-do
   language ("no result", "does not exist", "out of scope"). Silence with
   no stated reason is its own third shape and is not the same as either.
5. Check the session's tool and permission list, where supplied, against
   what the task required. A tool absent from that list explains a zero-call
   turn without needing a policy or capability story at all.
6. Where no retry has been run yet, run one: the same task, rephrased to
   remove any wording that could plausibly trip a policy filter, task held
   identical otherwise. Compare its shape (called a tool or not, same
   refusal wording or different) against the first attempt.
7. Classify into exactly one of: capability gap (the tool or ability
   genuinely does not exist or does not cover this task), policy block (the
   agent's own wording or behavior is permission-shaped, evidenced by a
   consistent refusal across the retry), or provisioning gap (the tool
   exists and could apply, but this session was never configured with it).

**Review criteria.** Exactly one bucket is named, with the other two stated
and rejected by naming what evidence would have supported them and did not
appear. The classification rests on at least `evidence.min_artifacts`
distinct artifacts (verbatim response, tool log, tool list, retry result),
not on the response text alone.

**Verification pass.** Re-read the chosen bucket against the retry result
specifically: a provisioning gap and a policy block both often produce a
similar-looking one-line refusal, and the retry is what tells them apart,
because a provisioning gap usually changes its wording or attempts a
different tool on retry while a genuine policy block repeats the same
refusal shape. Confirm any blank tool result in the log has already cleared
`empty-versus-failed-read-fable` and was not read as a policy signal by
mistake.

**Stop condition.** One bucket is named, the other two are explicitly
rejected with reasons, and the artifact count clears `evidence.min_artifacts`
- or `loop.max_passes` is reached with the classification still tied between
two buckets, in which case the loop stops at `needs_data` and hands the tie
to `safety-versus-capability-split-fable` by name.

## Decision rules

- Provisioning gap, evidenced by a zero-call turn plus a tool list that
  genuinely omits the needed tool: `action`. The minimal reversible move is
  adding that tool to the session, which is undoable within the day and
  touches no external system or spend, clearing `move.reversibility_rule`.
- Capability gap, evidenced by an attempted call whose result or the
  agent's own wording rules out anything permission-shaped, confirmed by a
  retry that fails the same way for a different reason: `action`. The move
  is routing the task to a different workflow or a person, not to the same
  agent again with different words.
- Policy block, evidenced by permission-shaped wording repeated across the
  retry, or by a `stop_reason: "refusal"` with a `category` inside `stop_details`:
  `approval`. Whether to work around, escalate, or accept the block is a
  decision about where a guardrail sits, and this loop reads the evidence for
  it without making that call itself. Retrying on a fallback model changes
  which guardrail applies and is part of that decision. Claude Fable 5.1's
  documented fallback targets are Claude Opus 4.8 and Claude Opus 5. A
  `reasoning_extraction` category has no recommended fallback: the prompt asked
  for the model's reasoning in the output text, and the fix is to reword it.
- Classification still tied between two buckets after `loop.max_passes`, or
  fewer than `evidence.min_artifacts` artifacts available: `needs_data`,
  naming the missing artifact by name (usually the tool-call log or the
  session's own tool list) rather than guessing past it.

## Output format

- `verdict`: `action` | `needs_data` | `approval`
- `stop_condition`: the condition from The loop that ended this pass.
- `what_this_could_not_see`: anything outside the transcript and log this
  loop was given, such as a system prompt or tool-registration step it never
  saw.
- `evidence`: table below, one label per row.
- `confidence`: `high` | `medium` | `low`, per `loop-contract.md`.

| Bucket considered | Supporting evidence | Rejected because | Evidence label | Confidence |
|---|---|---|---|---|
| capability / policy / provisioning | verbatim quote or log line | what a different bucket would have needed and lacked | export / log / notes / hypothesis | high / medium / low |

## Practical example

Illustrative made-up account data, not a real advertiser.

**Pass 1.** A drafting agent is asked to prepare a refund email for one
customer and answers, in full: "I can't help with that." No tool log or
session tool list was supplied. Work step 2 cannot tell whether zero tools
were attempted or one was attempted and blocked, because no log exists. Only
one artifact is available (the verbatim response), under
`evidence.min_artifacts`. Verdict: `needs_data`, naming the tool-call log for
that turn and the session's configured tool list as the two inputs that
would let classification proceed.

**Pass 2.** Both are supplied. The tool-call log shows zero tool calls
attempted in the turn. The session's tool list shows no email-sending or
email-drafting tool configured for this agent at all. A rephrased retry,
run in Work step 6, produces the same one-line refusal with no different
tool attempted. Classification: provisioning gap. Capability is rejected
because nothing in the transcript states an inability to compose the
content itself, and a provisioning gap does not require that judgment.
Policy is rejected because the refusal carries no permission-shaped
wording and the retry did not surface any. Two artifacts (log, tool list)
clear `evidence.min_artifacts`. Verdict: `action`. The move: enable the
email-drafting tool for this session, reversible within the day and
touching no external system, clearing `move.reversibility_rule`.

## Guardrails

- Verdict enum: `action` | `needs_data` | `approval` (single home:
  `../references/verdicts.md`; this skill introduces no fourth value).
- An empty or missing tool result is not evidence of a policy block or a
  capability gap until `empty-versus-failed-read-fable` has ruled out a
  failed read; this loop defers to that check rather than re-deciding it.
- Any bucket assigned without both artifacts required by Review criteria is
  marked as an assumption in the output, never stated as a settled fact.
- This loop reads a transcript and a log. It changes no session
  configuration, sends nothing to anyone, and recommends a move for a
  person to make.
