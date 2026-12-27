# test_rule_lab.py
# Tests for the Rule Lab generator (rule_lab.py). The existing tests are not touched.
import json

import rule_lab
from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT, needs_service

CARS, _ = rule_lab.load_cars()


def test_uses_all_120_cars_and_26_breakdowns():
    assert len(CARS) == 120
    assert sum(c["broke_down"] for c in CARS) == 26


def test_real_rules_are_passed_through_unchanged():
    payload = rule_lab.build_payload()
    assert payload["interval_km"] == SERVICE_INTERVAL_KM == 15000
    assert payload["rule_percent"] == WARN_AT_PERCENT == 80


def test_threshold_80_matches_the_real_needs_service_rule():
    for car in CARS:
        real = needs_service({"id": car["id"], "odometer": car["km_since_service"], "last_service_km": 0})
        assert (car["wear_pct"] >= WARN_AT_PERCENT) == real == car["due_80"]


def test_counts_at_the_real_80_percent_rule():
    counts = rule_lab.scenario_counts(CARS, 80)
    assert (counts["flagged"], counts["caught"], counts["missed"], counts["extra"]) == (32, 17, 9, 15)


def test_caught_plus_missed_is_always_all_breakdowns_and_flagging_never_grows_with_threshold():
    previous = None
    for t in rule_lab.THRESHOLDS:
        counts = rule_lab.scenario_counts(CARS, t)
        assert counts["caught"] + counts["missed"] == 26
        assert counts["caught"] + counts["extra"] == counts["flagged"]
        if previous is not None:
            assert counts["flagged"] <= previous
        previous = counts["flagged"]


def test_costs_follow_the_documented_formula():
    counts = rule_lab.scenario_counts(CARS, 80)
    # service: 32 * 250 = 8000 ; breakdowns: (9 + 17 * 0.5) * 1500 = 26250
    result = rule_lab.scenario_costs(counts, breakdown_cost=1500, service_cost=250, averted_share=0.5)
    assert result == {"service": 8000, "breakdown": 26250, "total": 34250}


def test_no_averted_share_means_catching_a_breakdown_saves_nothing_on_breakdown_cost():
    counts = rule_lab.scenario_counts(CARS, 80)
    result = rule_lab.scenario_costs(counts, breakdown_cost=1000, service_cost=0, averted_share=0)
    assert result["breakdown"] == 26 * 1000


def test_early_warnings_match_analyze_definition_at_80_percent():
    early = [c for c in CARS if c["wear_pct"] < WARN_AT_PERCENT and c["risk_score"] >= 60]
    assert len(early) == 14
    assert sum(c["broke_down"] for c in early) == 3


def test_page_is_built_with_the_data_inside_and_is_safe_json():
    html = rule_lab.render(rule_lab.build_payload())
    assert rule_lab.DATA_PLACEHOLDER not in html
    assert "VOS-1822" in html
    start = html.index("const DATA = ") + len("const DATA = ")
    json.loads(html[start:html.index(";\n", start)].replace("<\\/", "</"))
