"""uv run anneal <command>"""

import argparse
import json
import sys
from pathlib import Path

import yaml

from anneal import config, core, panel, pins, replay

SCHEMA = Path("model/draft/schema/intent.schema.json")
CATALOG = Path("model/draft/rules/rules.yaml")


def find_root(start: Path) -> Path:
    for d in (start, *start.parents):
        if (d / config.CONFIG_PATH).is_file():
            return d
    raise SystemExit(f"anneal: no {config.CONFIG_PATH} above {start}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="anneal")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("config", help="validate config.json and list the values not yet set")
    sub.add_parser("pins", help="print the pins a run started now would record")
    sub.add_parser("size", help="print the size term of the model in model/draft")
    sub.add_parser("panel", help="check the persona skills cover every anchor item")
    status = sub.add_parser("status", help="replay a run's events and say what it does next")
    status.add_argument("run", type=Path, help="the run's directory")
    args = parser.parse_args(argv)
    root = find_root(Path.cwd())

    try:
        cfg = config.load(root)
    except config.ConfigError as e:
        print(f"anneal: {e}", file=sys.stderr)
        return 1

    if args.command == "config":
        print(f"config.json is valid (protocol {cfg['protocol_version']})")
        if missing := config.unset(cfg):
            print("not yet set:\n  " + "\n  ".join(missing))
    elif args.command == "pins":
        print(json.dumps(pins.compute(root), indent=2, sort_keys=True))
    elif args.command == "size":
        schema = json.loads((root / SCHEMA).read_text())
        catalog = yaml.safe_load((root / CATALOG).read_text())
        print(core.size(schema, catalog))
    elif args.command == "panel":
        personas, readings = panel.load(root)
        if errs := panel.errors(personas, readings):
            print("anneal: the panel breaks build-protocol.md#panel:\n  " + "\n  ".join(errs), file=sys.stderr)
            return 1
        items = sum(len(r) for r in readings.values())
        print(f"panel ok: {len(personas)} personas cover {items} items in {len(readings)} readings")
    elif args.command == "status":
        return status_of(args.run, cfg)
    return 0


def read_events(run: Path) -> list[dict]:
    text = (run / "events.jsonl").read_text()
    lines = text.split("\n")
    if lines[-1]:
        print("anneal: ignoring an unterminated last line (resume will drop it)", file=sys.stderr)
    return [json.loads(line) for line in lines[:-1] if line]


def describe(action: replay.Action) -> str:
    d = action.detail
    match action.kind:
        case "measure":
            extra = f", {d['candidate']}" if "candidate" in d else (f", step {d['step']}" if "step" in d else "")
            return f"measure {d['measurement']} ({d['purpose']}{extra})"
        case "step":
            return f"step {d['step']} (j {d['j']}, T {d['T']:.3g})"
        case "plan":
            return f"plan step {d['step']}"
        case "attempt":
            return f"attempt step {d['step']}, attempt {d['attempt']}"
        case "fail-step":
            return f"fail step {d['step']} ({d['reason']}; resisted: {' '.join(d['resisted'])})"
        case "judge":
            return f"judge step {d['step']}"
        case "end":
            return f"end the run: {d['reason']} (T {d['T']:.3g})"
        case "choose-output":
            return f"choose the output: {d['output']} (final {d['final']}, best {d['best']})"
    return action.kind


def status_of(run: Path, cfg: dict) -> int:
    try:
        rs = replay.replay(read_events(run))
    except (replay.ReplayError, json.JSONDecodeError, FileNotFoundError) as e:
        print(f"anneal: {run}: {e}", file=sys.stderr)
        return 1
    if rs.current is not None:
        print(f"current state: {rs.current} (E {rs.E:g}), {len(rs.findings)} findings")
        print(f"best state: {rs.best} (E {rs.E_best:g}), {rs.since_best} measured steps since")
        print(f"measured steps: {rs.j}; failed in a row: {rs.fails}; re-measures in a row: {rs.remeasures}")
    if rs.ended:
        print(f"ended: {rs.ended}")
    try:
        print("next: " + describe(replay.next_action(rs, cfg)))
    except ValueError as e:
        print(f"next: unknown until config.json is set ({e})")
    if rs.for_owner:
        print("for the owner:")
        for r in rs.for_owner:
            who = r.get("persona") or r["source"]
            print(f"  event {r['seq']}, {who}: {r['request']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
