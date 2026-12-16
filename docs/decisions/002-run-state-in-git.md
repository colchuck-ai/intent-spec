# ADR-002: Keep the experiment's findings, moves and gates in git beside the model, not in beads

- **Status:** accepted
- **Date:** 2026-12-16
- **Tracking:** `is-7zz.17`
- **Amends:** [ADR-001](001-fresh-start-from-anchors.md) point 9, where the script owns beads as the store for findings and moves

## Context

ADR-001 has the script own three stores: git for the model, run records in `experiment/runs/`, and beads for findings, moves, gates and decisions. Energy depends on two of them. The model and `make test` come from a commit, and the open accepted findings come from the beads database as it stands when the script happens to query it. So the energy of a commit can't be recomputed from the commit alone, and replaying a round means reconstructing what beads held at the time.

Beads also doesn't follow branches. Each run has its own branch (`run/<id>`), but there's one beads database for the whole repository, so run isolation depends on every query filtering on a `run:<id>` label. And when a move is reverted or a run resets to `best/<id>`, git rolls back the model while the findings about it stay where they were.

We've already lost beads once. The findings, moves and 21 deferred decisions from v1 rounds 1 and 2 were never pushed to `refs/dolt/data`, because Dolt sync is a separate step from `git push`, and they survive only as closure events.

v2 already treats each agent as a function: it reads a bundle and returns JSON, and never calls `bd` or `git`. Keeping findings in a database outside the commit breaks that at the script level, since the script's own steps then depend on state the commit doesn't control.

## Decision

1. **Run state lives in git, on the run's branch, beside the model.** Findings, moves, gates and every decision about them are files under `experiment/runs/<id>/`, committed by the script in the same history as the model they describe.

2. **Records are immutable; status comes from an event log.**
   - A finding is written once, by the step that files it, as `round-NNN/findings/<finding-id>.json`, and never edited.
   - A move is written once, by triage or the explorer, as `round-NNN/moves/<move-id>.json`.
   - Every later decision is an event appended to the run's `events.jsonl`: triage decisions, gates opened and decided, moves started and judged, findings resolved, reverts and resets. Each event names the step that wrote it and the commit it applies to.
   - A finding's or move's status is derived by replaying the events, so history is never overwritten.

3. **Every step is a function of a commit.** A step's input is a commit plus the bundle the script builds from it, and its output is files. The script validates them against the step's schema, writes them and commits. Energy at a commit is computed from that commit alone: `make test` on the model plus a replay of `events.jsonl`. Any round can be audited by checking out its commit and recomputing.

4. **Gates are files a human edits.** When a move needs a human, the script writes `gates/<gate-id>.json` with the question and `decision: null`. The human sets the decision (`approve`, `approve-with-changes` or `reject`) and a rationale, and commits. At its next step the script sees the decision and appends a `gate-decided` event. This is the only place a human writes into a run, so a human decision is versioned with the work it unblocks.

5. **Reverts and resets append, never rewrite.** A reverted move is undone with a new commit that reverses its change, followed by a `move-judged` event. A reset to `best/<id>` restores the model from the tag in a new commit and appends a `reset` event, which supersedes the findings filed against the discarded model. Branch history is never rewritten, so the record of what the search tried survives.

6. **Beads stays for building the apparatus.** The is-7zz epic and its tasks (scripts, skills, anchors, the dry run) are ordinary project work and stay in beads. The experiment never reads beads, and a run doesn't need `bd dolt push` to be complete.

7. **Status is a command, not a database.** `anneal.py status` prints a run's round, temperature, open findings, ready moves and open gates by replaying the run's files, so the queue v1 got from `bd ready` is computed the same way energy is.

## Options considered

- **Keep beads, labelled per run.** It keeps `bd` querying, dependencies and gates, but energy still can't be recomputed from a commit, run isolation rests on labels, and reverts leave findings out of step with the model.
- **Beads as the source of truth, exported to git each round.** The export would make a round auditable after the fact, but there are still two copies, and the one the script reads isn't the one that's versioned.
- **Files in git with mutable status fields.** Simpler to read, but a status change overwrites history, and parallel steps editing the same file conflict. An append-only log avoids both.
- **Gates as pull request reviews on the run branch.** A good interface for a human, but it ties the experiment to a forge and its API. A gate file works offline and from any editor, and a PR can still carry the commit that decides it.

## Consequences

- The script has to do what beads did: derive status, compute the ready queue, and validate event order. That's a small fold over one JSONL file per run, and it's the same code that computes energy, so the two can't disagree.
- Findings are no longer browsable with `bd`. `anneal.py status` and the files themselves replace it. If browsing turns out to matter, a one-way export into beads can be added for viewing, provided nothing ever reads it back.
- The v1 labels (`finding`, `triage:*`, `move:*`, `resolves:*`, `critic-of:*`) become fields in the records and events, and the schemas for them are part of the apparatus (`is-7zz.6`, `is-7zz.12`).
- `.beads/formulas/anneal-round.formula.toml` no longer has a use and is removed with the v1 harness (`is-7zz.8`).
- A run's directory grows with every round. Records are small JSON, so this doesn't matter at around 20 rounds a run.
