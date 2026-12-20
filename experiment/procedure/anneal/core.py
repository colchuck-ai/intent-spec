"""The pure core of anneal: draws, the pick, energy, the schedule, the keep rule
and the output choice (build-protocol.md#who-does-what).

Every function here is a function of its arguments: no files, no clock, no
network. Randomness comes only from rng(), seeded by the run's seed, a purpose
and a number, so every draw replays.
"""

import math
import random
from datetime import date, timedelta

# Fixed by the protocol, not config.json (build-protocol.md#energy).
WEIGHTS = {"Reject": 30, "Blocker": 10, "Major": 3, "Minor": 1}
SIZE_WEIGHT = 0.5

# Keywords whose values are data, not subschemas; size() doesn't look inside them.
DATA_KEYWORDS = {"const", "enum", "examples", "default"}


def rng(seed: str, purpose: str, number: int) -> random.Random:
    """An independent stream for one purpose (draw, pick, a reserved set) and one
    measurement or step number."""
    return random.Random(f"{seed}:{purpose}:{number}")


# --- products (build-protocol.md#products) ----------------------------------


def eligible(products: list[dict], rule: dict, taken: date, reserved: set[str]) -> list[dict]:
    """Products a run may draw: not archived, with a source, with at least
    rule["min_stars"] stars, updated within rule["updated_within_days"] of the
    snapshot date, and not reserved for the experiment."""
    since = (taken - timedelta(days=rule["updated_within_days"])).isoformat()
    return [
        p for p in products
        if not p.get("archived")
        and p.get("source")
        and (p.get("stars") or 0) >= rule["min_stars"]
        and (p.get("updated") or "") >= since
        and p["id"] not in reserved
    ]


def draw_products(pool: list[dict], m: int, r: random.Random) -> list[dict]:
    """m products spread across tags: shuffle the tags that have products, then
    take one product at random from each tag in turn, skipping products already
    in the sample, until there are m."""
    tags = sorted({t for p in pool for t in p["tags"]})
    r.shuffle(tags)
    by_id = sorted(pool, key=lambda p: p["id"])
    sample: list[dict] = []
    taken: set[str] = set()
    for tag in tags:
        if len(sample) == m:
            break
        candidates = [p for p in by_id if tag in p["tags"] and p["id"] not in taken]
        if not candidates:
            continue
        choice = r.choice(candidates)
        sample.append(choice)
        taken.add(choice["id"])
    if len(sample) < m:
        raise ValueError(f"the pool can't fill a sample of {m} from different tags (got {len(sample)})")
    return sample


# --- neighbour (build-protocol.md#neighbour) ---------------------------------


def weight(severity: str) -> int:
    try:
        return WEIGHTS[severity]
    except KeyError:
        raise ValueError(f"unknown severity {severity!r}") from None


def pick(findings: list[dict], n: int, r: random.Random) -> list[str]:
    """Up to n finding IDs without replacement, each draw proportional to its
    severity weight. Order of the input doesn't matter; order of the output is
    the order drawn."""
    left = sorted(findings, key=lambda f: f["id"])
    weights = [weight(f["severity"]) for f in left]
    picked = []
    while left and len(picked) < n:
        x = r.random() * sum(weights)
        i = 0
        while i < len(left) - 1 and x >= weights[i]:
            x -= weights[i]
            i += 1
        picked.append(left.pop(i)["id"])
        weights.pop(i)
    return picked


# --- energy (build-protocol.md#energy) ---------------------------------------


def severity_counts(findings: list[dict]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for f in findings:
        weight(f["severity"])
        counts[f["severity"]] = counts.get(f["severity"], 0) + 1
    return counts


def energy(counts: dict[str, int], size: int) -> float:
    return sum(weight(s) * c for s, c in counts.items()) + SIZE_WEIGHT * size


def _schema_size(node) -> int:
    if isinstance(node, list):
        return sum(_schema_size(x) for x in node)
    if not isinstance(node, dict):
        return 0
    total = 0
    for key, value in node.items():
        if key in DATA_KEYWORDS:
            continue
        if key in ("properties", "$defs") and isinstance(value, dict):
            total += len(value) + sum(_schema_size(sub) for sub in value.values())
        else:
            total += _schema_size(value)
    return total


def size(schema: dict, catalog: dict | None) -> int:
    """Schema definitions ($defs entries) + properties (entries of any
    `properties`), both at any depth, + catalog rules by distinct ID."""
    rules = (catalog or {}).get("rules") or []
    return _schema_size(schema) + len({r["id"] for r in rules})


# --- schedule (build-protocol.md#schedule) -----------------------------------


def _schedule(cfg: dict) -> dict:
    s = cfg["schedule"]
    unset = [k for k in ("T0", "T_min", "alpha", "n0") if s.get(k) is None]
    if unset:
        raise ValueError("config.json: schedule values not set: " + ", ".join(unset))
    return s


def temperature(j: int, cfg: dict) -> float:
    s = _schedule(cfg)
    return s["T0"] * s["alpha"] ** j


def picks(T: float, cfg: dict) -> int:
    """max(1, round half up of n0 · T / T0)."""
    s = _schedule(cfg)
    return max(1, math.floor(s["n0"] * T / s["T0"] + 0.5))


# --- acceptance and output (build-protocol.md#acceptance, #output) ---------------


def keep(dE: float, T: float) -> bool:
    return dE <= T


def choose_output(final: str, best: str, final_E: list[float], best_E: list[float]) -> str:
    """'final' or 'best': the final state when it is the best state; otherwise
    the lower mean of their output measurements, a tie going to the final state."""
    if final == best:
        return "final"
    if not final_E or not best_E:
        raise ValueError("both candidates need output measurements")
    return "best" if sum(best_E) / len(best_E) < sum(final_E) / len(final_E) else "final"
