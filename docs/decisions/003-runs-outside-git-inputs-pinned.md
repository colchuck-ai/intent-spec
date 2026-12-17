# ADR-003: Runs work outside git and read only inputs pinned before any run

- **Status:** accepted
- **Date:** 2026-12-16
- **Tracking:** `is-7zz.19`
- **Amended by:** [ADR-006](006-no-round-zero.md) (points 5 and 6: there's no round 0, so a run's sequence has one probe per round, and round 1 pins the inputs); [ADR-007](007-findings-last-one-round.md) (point 1 and the consequence about `work/`: there's no best copy, and the run's result is its final model, copied to `final/`)
- **Amends:** [ADR-002](002-run-state-in-git.md) points 1, 3 and 5, where a run lives on its own branch and the script commits after every step

## Context

ADR-002 put each run on its own branch, `run/<id>`, and had the script commit after every step: a move's diff, its revert when it wasn't kept, every round's records, and a push at the end of every round. Those commits were never for people. No one writes into a run (ADR-002 point 4, as amended), so the commits only snapshot the model after each move and make the run durable.

That makes git part of the search's inner loop. A run's branch ends up with hundreds of commits, most of them reverts and records. Resume reads commit trailers to find where it stopped, and the shell needs a lock, a worktree per run and a push every round. A move that isn't kept costs two commits that cancel out.

The inputs have a similar problem. Begin fetched each probe's sources partway through a run, so a run could fail on a fetch in round 12. If a product changed between two runs' draws, those runs saw different code. The held-out sources were also going to be copied into this repository, which redistributes other projects' material.

## Decision

1. **A run works in its own directory and commits nothing until it ends.** `experiment/runs/<id>/` holds the working model (`work/`, starting as a copy of S0 from `main`), the records and events from ADR-002, the best copy, and a patch for every kept move. When the run has ended and been evaluated, the script commits the directory to `main` in one commit and pushes it. There are no run branches, so `main` gets one commit per run.

2. **The model at any event is S0 plus the kept patches up to that event.** Every event records the model's hash as it stands after the event. Energy at any event can be recomputed from the run's directory alone. This replaces ADR-002's "a function of a commit".

3. **A move that isn't kept is discarded, not reverted.** The script applies the fixer's diff to a candidate copy of the working model. Only a kept move's candidate becomes the working model. Nothing needs reverting, because nothing was committed.

4. **Resume reads the events.** Each step writes its output first and appends its event last, so the last event marks the last step that finished. Resume rebuilds the working model from S0 and the kept patches, checks its hash against the last event, throws away anything written after that event, and carries on. A move that was interrupted before it was judged reruns from the fixer and counts toward the move cap once.

5. **Every input is pinned before any run.** `anneal prepare` runs on `main` before the dry run, and again before run 1 only if the dry run changes K or max rounds:
   - The probe pool is already pinned: a snapshot of awesome-selfhosted-data at a recorded commit.
   - It draws the held-out set first, then each run's whole probe sequence with that run's seed (one per round up to max rounds; [ADR-006](006-no-round-zero.md) dropped round 0's three), and a few spares.
   - For each drawn product it resolves the source repository to a commit and fetches the whole repository at that commit into a local cache, `experiment/cache/`, which isn't committed. A product over the size cap, or one whose repository can't be fetched, is replaced by the next spare, so a run never has to skip a probe.
   - It writes `experiment/data/inputs.json`, which is committed. It holds the pool's commit, the held-out products, each run's probe sequence, and each product's repository URL, commit and content hash.

   A run reads sources only from the cache and checks each one against `inputs.json`. It has no network except the model API. A product's sources are its repository. Docs sites and other web pages aren't fetched, because a web page can't be pinned to a commit.

6. **Changing an input is a protocol change.** Round 1 pins `inputs.json` by hash ([ADR-006](006-no-round-zero.md); round 0 did before it was dropped) along with the config and skills. A new pool snapshot, a re-fetch at a newer commit or a different held-out set bumps the protocol version and takes effect in a new run.

## Options considered

- **Commit after every step on a run branch (ADR-002 as written).** Durable and easy to audit with plain git tools, but most of the history is reverts and records, and git sits inside the inner loop.
- **Commit once per round.** That gives a durable checkpoint each round with far fewer commits. But it keeps the branches, trailers and pushes, and reverts would still exist only to undo commits.
- **Commit the fetched repositories.** A run could be reproduced even after an upstream repository disappears, but about 70 whole repositories would go into this repository's history, along with other projects' code. Pinning by commit reproduces just as well for as long as upstream keeps the commit.
- **Fetch at Begin, as before.** Simplest to write, but a run can fail partway on a fetch, and two runs can see different code for the same product.

## Consequences

- Until a run ends, its progress exists only on the disk of the machine running it. Resume covers a crash. A lost disk loses the run, which can be run again from the same seed and inputs at the cost of the agent time.
- The cache is the only copy of a product's code if upstream deletes the repository or rewrites its history. `anneal prepare` can check the cache against `inputs.json`. If losing a repository turns out to matter, an archive of the cache can be kept outside git.
- The run's single commit holds its whole record, transcripts included (ADR-002's consequence). It doesn't include the working copy `work/`, since the best copy is the run's result and S0 plus the kept patches rebuilds any other model.
- The held-out products and their hashes move from `experiment/data/heldout.json` into `inputs.json`. Their sources live in the cache, not under `experiment/data/heldout/`. The eval tasks and answer keys stay committed in `experiment/data/heldout/evals/`, since the owner writes them.
- The dry run needs no throwaway branch. Its directory is deleted afterwards.
- The shell (`is-7zz.12`) loses commit trailers, worktrees per run and the push every round. It gains atomic writes, a lock on the run's directory, rebuilding the working model on resume, and the final commit.
