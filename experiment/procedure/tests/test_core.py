from datetime import date

import pytest

from anneal import core

CFG = {"schedule": {"T0": 10, "T_min": 1, "alpha": 0.977, "n0": 5}}


# --- rng -------------------------------------------------------------------


def test_rng_replays_for_the_same_seed_purpose_and_number():
    a = core.rng("s", "draw", 3)
    b = core.rng("s", "draw", 3)
    assert [a.random() for _ in range(5)] == [b.random() for _ in range(5)]


@pytest.mark.parametrize("other", [("t", "draw", 3), ("s", "pick", 3), ("s", "draw", 4)])
def test_rng_streams_differ_by_seed_purpose_and_number(other):
    assert core.rng("s", "draw", 3).random() != core.rng(*other).random()


# --- eligible ----------------------------------------------------------------

RULE = {"min_stars": 1000, "updated_within_days": 365}
TAKEN = date(2026, 10, 8)


def product(id, tags=("A",), stars=5000, updated="2026-09-01", archived=False, source="https://x/y"):
    return {"id": id, "tags": list(tags), "stars": stars, "updated": updated,
            "archived": archived, "source": source}


def test_eligible_keeps_a_product_that_meets_every_rule():
    assert [p["id"] for p in core.eligible([product("a")], RULE, TAKEN, set())] == ["a"]


@pytest.mark.parametrize("p", [
    product("archived", archived=True),
    product("no-source", source=None),
    product("empty-source", source=""),
    product("few-stars", stars=999),
    product("no-stars", stars=None),
    product("stale", updated="2025-10-07"),
    product("never-updated", updated=""),
])
def test_eligible_drops(p):
    assert core.eligible([p], RULE, TAKEN, set()) == []


def test_eligible_window_includes_its_first_day():
    assert core.eligible([product("edge", updated="2025-10-08")], RULE, TAKEN, set())


def test_eligible_drops_reserved_products():
    assert core.eligible([product("a"), product("b")], RULE, TAKEN, {"a"}) == [product("b")]


# --- draw_products -------------------------------------------------------------

POOL = [product("a1", ["A"]), product("a2", ["A"]), product("b1", ["B"]),
        product("c1", ["C"]), product("bc", ["B", "C"]), product("d1", ["D"])]


def test_draw_takes_m_products_from_m_different_tags():
    drawn = core.draw_products(POOL, 3, core.rng("s", "draw", 1))
    assert len(drawn) == 3
    assert len({p["id"] for p in drawn}) == 3


def test_draw_replays():
    one = core.draw_products(POOL, 3, core.rng("s", "draw", 1))
    two = core.draw_products(POOL, 3, core.rng("s", "draw", 1))
    assert one == two


def test_draw_does_not_depend_on_pool_order():
    one = core.draw_products(POOL, 3, core.rng("s", "draw", 1))
    two = core.draw_products(list(reversed(POOL)), 3, core.rng("s", "draw", 1))
    assert one == two


def test_draw_varies_with_the_measurement_number():
    draws = {tuple(p["id"] for p in core.draw_products(POOL, 2, core.rng("s", "draw", n))) for n in range(20)}
    assert len(draws) > 1


def test_draw_skips_a_product_already_in_the_sample():
    # Two tags whose only product is the same one: the second tag gives nothing, so a third is used.
    pool = [product("bc", ["B", "C"]), product("d1", ["D"])]
    for n in range(10):
        drawn = core.draw_products(pool, 2, core.rng("s", "draw", n))
        assert sorted(p["id"] for p in drawn) == ["bc", "d1"]


def test_draw_refuses_when_the_pool_cannot_fill_the_sample():
    with pytest.raises(ValueError):
        core.draw_products([product("a1", ["A"]), product("a2", ["A"])], 2, core.rng("s", "draw", 1))


# --- pick ----------------------------------------------------------------------

def finding(id, severity):
    return {"id": id, "severity": severity}


FINDINGS = [finding("f1", "Minor"), finding("f2", "Blocker"), finding("f3", "Major"),
            finding("f4", "Reject"), finding("f5", "Minor")]


def test_pick_takes_n_distinct_findings():
    picked = core.pick(FINDINGS, 3, core.rng("s", "pick", 1))
    assert len(picked) == 3
    assert len(set(picked)) == 3
    assert set(picked) <= {f["id"] for f in FINDINGS}


def test_pick_takes_every_finding_when_there_are_fewer_than_n():
    assert sorted(core.pick(FINDINGS[:2], 5, core.rng("s", "pick", 1))) == ["f1", "f2"]


def test_pick_of_nothing_is_nothing():
    assert core.pick([], 5, core.rng("s", "pick", 1)) == []


def test_pick_replays_and_ignores_input_order():
    one = core.pick(FINDINGS, 2, core.rng("s", "pick", 7))
    two = core.pick(list(reversed(FINDINGS)), 2, core.rng("s", "pick", 7))
    assert one == two


def test_pick_is_weighted_by_severity():
    # One Blocker against one Minor: the Blocker is first ten times in eleven.
    pair = [finding("minor", "Minor"), finding("blocker", "Blocker")]
    firsts = [core.pick(pair, 1, core.rng("s", "pick", n))[0] for n in range(2000)]
    share = firsts.count("blocker") / len(firsts)
    assert 0.87 < share < 0.95


def test_pick_never_makes_a_finding_certain():
    pair = [finding("minor", "Minor"), finding("reject", "Reject")]
    firsts = {core.pick(pair, 1, core.rng("s", "pick", n))[0] for n in range(2000)}
    assert firsts == {"minor", "reject"}


def test_pick_rejects_an_unknown_severity():
    with pytest.raises(ValueError):
        core.pick([finding("f", "Critical")], 1, core.rng("s", "pick", 1))


# --- energy ----------------------------------------------------------------------

def test_weights_are_the_protocols():
    assert core.WEIGHTS == {"Reject": 30, "Blocker": 10, "Major": 3, "Minor": 1}
    assert core.SIZE_WEIGHT == 0.5


def test_severity_counts():
    assert core.severity_counts(FINDINGS) == {"Reject": 1, "Blocker": 1, "Major": 1, "Minor": 2}


def test_energy_weights_findings_and_size():
    assert core.energy({"Reject": 1, "Blocker": 2, "Major": 3, "Minor": 4}, 6) == 30 + 20 + 9 + 4 + 3


def test_energy_of_no_findings_is_the_size_term():
    assert core.energy({}, 0) == 0
    assert core.energy({}, 3) == 1.5


# --- size ----------------------------------------------------------------------

S0_SCHEMA = {"$schema": "https://json-schema.org/draft/2020-12/schema", "type": "object",
             "additionalProperties": False}


def test_size_of_s0_is_zero():
    assert core.size(S0_SCHEMA, {"rules": []}) == 0


def test_size_counts_defs_properties_at_any_depth_and_rules():
    schema = {
        "type": "object",
        "properties": {
            "product": {"$ref": "#/$defs/Product"},
            "owners": {"type": "array", "items": {"type": "object", "properties": {"name": {}, "role": {}}}},
        },
        "$defs": {
            "Product": {"type": "object", "properties": {"name": {}}},
            "Owner": {"oneOf": [{"properties": {"team": {}}}]},
        },
    }
    rules = {"rules": [{"id": "R-1"}, {"id": "R-2"}]}
    # 2 defs + (2 top + 2 in items + 1 in Product + 1 in oneOf) properties + 2 rules
    assert core.size(schema, rules) == 2 + 6 + 2


def test_size_counts_a_property_named_properties_once():
    schema = {"properties": {"properties": {"type": "object", "properties": {"x": {}}}}}
    assert core.size(schema, {"rules": []}) == 2


def test_size_ignores_data_keywords():
    schema = {"const": {"properties": {"a": 1}}, "examples": [{"properties": {"b": 1}}],
              "default": {"$defs": {"c": 1}}, "enum": [{"properties": {"d": 1}}]}
    assert core.size(schema, {"rules": []}) == 0


def test_size_counts_rule_ids_once():
    assert core.size({}, {"rules": [{"id": "R-1"}, {"id": "R-1"}, {"id": "R-2"}]}) == 2


def test_size_of_an_empty_catalog_file():
    assert core.size({}, None) == 0


# --- schedule --------------------------------------------------------------------

def test_temperature_starts_at_T0():
    assert core.temperature(0, CFG) == 10


def test_temperature_matches_the_protocols_worked_numbers():
    assert round(core.temperature(50, CFG), 1) == 3.1
    assert core.temperature(98, CFG) > 1
    assert core.temperature(99, CFG) <= 1


@pytest.mark.parametrize("j, n", [(0, 5), (4, 5), (5, 4), (15, 4), (16, 3), (29, 3), (30, 2), (51, 2), (52, 1), (98, 1)])
def test_picks_falls_with_T_as_the_protocol_says(j, n):
    assert core.picks(core.temperature(j, CFG), CFG) == n


def test_picks_rounds_half_up():
    cfg = {"schedule": {"T0": 10, "T_min": 1, "alpha": 0.977, "n0": 5}}
    assert core.picks(5, cfg) == 3      # 2.5
    assert core.picks(3, cfg) == 2      # 1.5


def test_picks_is_at_least_one():
    assert core.picks(0.01, CFG) == 1


def test_schedule_refuses_unset_values():
    with pytest.raises(ValueError, match="T0"):
        core.temperature(0, {"schedule": {"T0": None, "T_min": 1, "alpha": 0.977, "n0": 5}})


# --- keep ----------------------------------------------------------------------

@pytest.mark.parametrize("dE, T, kept", [(-5, 1, True), (0, 1, True), (7, 9.1, True), (9.1, 9.1, True),
                                         (7, 1.2, False), (9.2, 9.1, False)])
def test_keep_is_a_threshold(dE, T, kept):
    assert core.keep(dE, T) is kept


# --- choose_output -----------------------------------------------------------------

def test_output_is_the_final_state_when_it_is_also_the_best():
    assert core.choose_output("h1", "h1", [], []) == "final"


def test_output_is_the_lower_mean():
    assert core.choose_output("h1", "h2", [10, 12, 14], [9, 9, 9]) == "best"
    assert core.choose_output("h1", "h2", [8, 9, 10], [9, 9, 9]) == "final"


def test_output_tie_goes_to_the_final_state():
    assert core.choose_output("h1", "h2", [9, 9, 9], [8, 9, 10]) == "final"


def test_output_needs_measurements_of_both():
    with pytest.raises(ValueError):
        core.choose_output("h1", "h2", [9], [])
