"""uv run anneal <command>"""

import argparse
import json
import sys
from pathlib import Path

from anneal import config, pins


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
    return 0


if __name__ == "__main__":
    sys.exit(main())
