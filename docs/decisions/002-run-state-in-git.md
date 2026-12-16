# ADR-002: Keep the experiment's findings, moves and gates in git beside the model, not in beads

- **Status:** accepted
- **Date:** 2026-12-16
- **Tracking:** `is-7zz.17`
- **Amends:** [ADR-001](001-fresh-start-from-anchors.md) point 9, where the script owns beads as the store for findings and moves
- **Amended by:** [ADR-003](003-runs-outside-git-inputs-pinned.md), points 1, 3 and 5: a run works in its own directory and is committed once when it ends

## Context

ADR-001 has the script own three stores: git for the model, run records in `experiment/runs/`, and beads for findings, moves, gates and decisions. Energy depends on two of them. The model and `make test` come from a commit, and the open accepted findings come from the beads database as it stands when the script happens to query it. So the energy of a commit can't be recomputed from the commit alone, and replaying a round means reconstructing what beads held at the time.

Beads also doesn't follow branches. Each run has its own branch (`run/<id>`), but there's one beads database for the whole repository, so run isolation depends on every query filtering on a `run:<id>` label. And when a move is reverted, git rolls back the model while the findings about it stay where they were.

We've already lost beads once. The findings, moves and 21 deferred decisions from v1 rounds 1 and 2 were never pushed to `refs/dolt/data`, because Dolt sync is a separate step from `git push`, and they survive only as closure events.

v2 already treats each agent as a function: it reads a bundle and returns JSON, and never calls `bd` or `git`. Keeping findings in a database outside the commit breaks that at the script level, since the script's own steps then depend on state the commit doesn't control.

## Decision

Points 1, 3 and 5 are amended by [ADR-003](003-runs-outside-git-inputs-pinned.md) (2026-12-16). A run works in its own directory with no branch and is committed to `main` once it ends. A step is a function of the run's directory at an event, not of a commit, and a move that isn't kept is discarded rather than reverted. The rest stands: run state is files beside the model, written once, with status replayed from the events, and beads is never read by a run.

1. **Run state lives in git, on the run's branch, beside the model.** Findings, moves, gates and every decision about them are files under `experiment/runs/<id>/`, committed by the script in the same history as the model they describe.

2. **Records are immutable; status comes from an event log.**
   - A finding is written once, by the step that files it, as `round-NNN/findings/<finding-id>.json`, and never edited.
   - A move is written once, by triage or the explorer, as `round-NNN/moves/<move-id>.json`.
   - Every later decision is an event appended to the run's `events.jsonl`: triage decisions, gates opened and decided, moves started and judged, findings resolved, and reverts. Each event names the step that wrote it and the commit it applies to.
   - A finding's or move's status is derived by replaying the events, so history is never overwritten.

3. **Every step is a function of a commit.** A step's input is a commit plus the bundle the script builds from it, and its output is files. The script validates them against the step's schema, writes them and commits. Energy at a commit is computed from that commit alone: `make test` on the model plus a replay of `events.jsonl`. Any round can be audited by checking out its commit and recomputing.

4. **No human writes into a run.** As first decided, a move that needed a human got a gate file the human edited and committed. Amended 2026-12-16 (owner decision): the only thing left that needed a human was an invariant change, and that now starts a new run like any protocol change, so a run has no gates and the script makes every commit on its branch. Human decisions are versioned on `main`, with the protocol version they create.

5. **Reverts append, never rewrite.** A reverted move is undone with a new commit that reverses its change, followed by a `move-judged` event. The run's best model is kept as a copy (`experiment/runs/<id>/best/`, plain files rather than a git tag, so it travels with every push); it's the run's result, and the search never resets to it (owner decision, 2026-12-16). Branch history is never rewritten, so the record of what the search tried survives.

6. **Beads stays for building the apparatus.** The is-7zz epic and its tasks (scripts, skills, anchors, the dry run) are ordinary project work and stay in beads. The experiment never reads beads, and a run doesn't need `bd dolt push` to be complete.

7. **Status is a command, not a database.** `anneal status` prints a run's round, temperature, open findings and ready moves by replaying the run's files, so the queue v1 got from `bd ready` is computed the same way energy is.

## Options considered

- **Keep beads, labelled per run.** It keeps `bd` querying, dependencies and gates, but energy still can't be recomputed from a commit, run isolation rests on labels, and reverts leave findings out of step with the model.
- **Beads as the source of truth, exported to git each round.** The export would make a round auditable after the fact, but there are still two copies, and the one the script reads isn't the one that's versioned.
- **Files in git with mutable status fields.** Simpler to read, but a status change overwrites history, and parallel steps editing the same file conflict. An append-only log avoids both.
- **Gates as pull request reviews on the run branch.** A good interface for a human, but it ties the experiment to a forge and its API. A gate file works offline and from any editor, and a PR can still carry the commit that decides it.

## Consequences

- The script has to do what beads did: derive status, compute the ready queue, and validate event order. That's a small fold over one JSONL file per run, and it's the same code that computes energy, so the two can't disagree.
- Findings are no longer browsable with `bd`. `anneal status` and the files themselves replace it. If browsing turns out to matter, a one-way export into beads can be added for viewing, provided nothing ever reads it back.
- The v1 labels (`finding`, `triage:*`, `move:*`, `resolves:*`, `critic-of:*`) become fields in the records and events, and the schemas for them are part of the apparatus (`is-7zz.6`, `is-7zz.12`).
- `.beads/formulas/anneal-round.formula.toml` no longer has a use and is removed with the v1 harness (`is-7zz.8`).
- A run's directory grows with every round. Most records are small JSON, but every step's full transcript is kept in git too (owner decision, 2026-12-16), so a run's branch grows with every step. That's accepted so each step can be audited from the branch alone.
