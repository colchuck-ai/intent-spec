import copy
import json
from pathlib import Path

import pytest

from anneal import config

ROOT = Path(__file__).resolve().parents[3]


def committed():
    return json.loads((ROOT / config.CONFIG_PATH).read_text())


def test_committed_config_is_valid():
    assert config.load(ROOT)["protocol_version"] == "4.0.0"


def test_starting_values_match_the_protocol():
    c = committed()
    assert c["schedule"]["alpha"] == 0.977 and "n0" not in c["schedule"]
    assert c["neighbour"] == {"A": 3, "X": 3, "R": 2}
    assert c["stopping"]["M"] == 10 and c["output"]["k"] == 3 and c["runs"]["K"] == 3


def test_dry_run_values_are_unset():
    missing = config.unset(committed())
    assert {"/measure/m", "/schedule/T0", "/schedule/T_min"} <= set(missing)


@pytest.mark.parametrize(
    "mutate",
    [
        lambda c: c.pop("models"),
        lambda c: c["schedule"].__setitem__("alpha", 1.0),
        lambda c: c["measure"].__setitem__("m", 6),
        lambda c: c["neighbour"].__setitem__("A", 0),
        lambda c: c.__setitem__("extra", 1),
        lambda c: c["schedule"].__setitem__("n0", 5),
        lambda c: c["models"].pop("architect"),
        lambda c: c["models"].__setitem__("author", ""),
        lambda c: c["runs"].__setitem__("seeds", [1, 1]),
    ],
)
def test_invalid_config_is_refused(mutate):
    c = copy.deepcopy(committed())
    mutate(c)
    with pytest.raises(config.ConfigError):
        config.validate(c)


def test_missing_config_is_refused(tmp_path):
    with pytest.raises(config.ConfigError, match="no config"):
        config.load(tmp_path)
