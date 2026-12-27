# rule_lab.py
# Rule Lab: builds rule_lab.html, a one-page dashboard that lets you test different service
# thresholds against the 120-car history. It only READS the existing code and data:
#   - km_wachter.py  -> the real 15,000 km interval, the real 80% rule (needs_service)
#   - analyze.py     -> the real risk scores built from fleet_history.csv
# It never changes the 80% rule: other thresholds are what-if numbers inside the page only.
#
# Run:  python rule_lab.py            (builds the page and opens it in your browser)
#       python rule_lab.py --no-open  (only builds the page)

import argparse
import json
import webbrowser
from pathlib import Path

import pandas as pd

import analyze
from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT, needs_service

HERE = Path(__file__).parent
TEMPLATE_FILE = HERE / "rule_lab_template.html"
OUTPUT_FILE = HERE / "rule_lab.html"
DATA_PLACEHOLDER = "/*__RULE_LAB_DATA__*/null"

THRESHOLDS = range(10, 111)      # what-if thresholds shown in the page, in percent of the interval
EXAMPLE_BREAKDOWN_COST = 1500    # example values only: the user types their own into the page
EXAMPLE_SERVICE_COST = 250
EXAMPLE_AVERTED_SHARE = 0.5


def load_cars() -> tuple[list[dict], pd.DataFrame]:
    """Score every car in fleet_history.csv with analyze.py and apply the real 80% rule."""
    df = pd.read_csv(analyze.HISTORY_FILE)
    comparison = analyze.compare_groups(df)
    scored = analyze.add_risk_scores(df, comparison)
    cars = []
    for _, row in scored.iterrows():
        # needs_service wants an odometer and a last-service reading; km since service is the
        # same thing as odometer minus a last service of 0.
        due = needs_service({"id": row[analyze.ID_COLUMN],
                             "odometer": int(row["km_since_service"]),
                             "last_service_km": 0})
        cars.append({
            "id": row[analyze.ID_COLUMN],
            "km_since_service": int(row["km_since_service"]),
            "wear_pct": round(float(row["wear_pct"]), 2),
            "risk_score": round(float(row["risk_score"]), 2),
            "due_80": due,
            "broke_down": bool(row[analyze.TARGET] == 1),
            "daily_km": int(row["avg_daily_km"]),
            "load_factor": float(row["load_factor"]),
            "odometer_km": int(row["odometer_km"]),
            "age_years": int(row["age_years"]),
        })
    return cars, comparison


def scenario_counts(cars: list[dict], threshold: float) -> dict:
    """Count what a service threshold (in percent of the interval) would have flagged."""
    flagged = [c for c in cars if c["wear_pct"] >= threshold]
    caught = sum(1 for c in flagged if c["broke_down"])
    total_breakdowns = sum(1 for c in cars if c["broke_down"])
    return {
        "threshold": threshold,
        "flagged": len(flagged),
        "caught": caught,
        "missed": total_breakdowns - caught,
        "extra": len(flagged) - caught,      # flagged cars that did not break down
    }


def scenario_costs(counts: dict, breakdown_cost: float, service_cost: float,
                   averted_share: float) -> dict:
    """Estimate costs for one scenario. averted_share is the assumed share of CAUGHT breakdowns
    that a service would really have prevented (0 to 1). It is an assumption, not a measurement."""
    service = counts["flagged"] * service_cost
    breakdowns = (counts["missed"] + counts["caught"] * (1 - averted_share)) * breakdown_cost
    return {"service": service, "breakdown": breakdowns, "total": service + breakdowns}


def build_payload() -> dict:
    """Collect everything the page needs."""
    cars, comparison = load_cars()
    used = comparison[comparison["used"]]
    weights = used["edge"] / used["edge"].sum() * 100
    factors = [{
        "name": name,
        "avg_broke_down": round(float(r["avg_broke_down"]), 2),
        "avg_ok": round(float(r["avg_ok"]), 2),
        "auc": round(float(r["auc"]), 3),
        "used": bool(r["used"]),
        "weight_pct": round(float(weights[name]), 1) if r["used"] else None,
    } for name, r in comparison.iterrows()]
    impossible = [c["id"] for c in cars if c["km_since_service"] > c["odometer_km"]]
    return {
        "interval_km": SERVICE_INTERVAL_KM,
        "rule_percent": WARN_AT_PERCENT,
        "early_score": analyze.EARLY_WARNING_SCORE,
        "defaults": {"breakdown_cost": EXAMPLE_BREAKDOWN_COST, "service_cost": EXAMPLE_SERVICE_COST,
                     "averted_share": EXAMPLE_AVERTED_SHARE},
        "cars": cars,
        "scenarios": [scenario_counts(cars, t) for t in THRESHOLDS],
        "factors": factors,
        "impossible_rows": impossible,
    }


def render(payload: dict) -> str:
    """Put the data into the page template."""
    template = TEMPLATE_FILE.read_text(encoding="utf-8")
    data = json.dumps(payload).replace("</", "<\\/")     # keep the JSON safe inside <script>
    return template.replace(DATA_PLACEHOLDER, data)


def main() -> None:
    """Build rule_lab.html and (unless told not to) open it in the browser."""
    parser = argparse.ArgumentParser(description="Build the Rule Lab dashboard.")
    parser.add_argument("--no-open", action="store_true", help="only build the page")
    args = parser.parse_args()
    OUTPUT_FILE.write_text(render(build_payload()), encoding="utf-8")
    print(f"Built {OUTPUT_FILE.name}")
    if not args.no_open:
        webbrowser.open(OUTPUT_FILE.resolve().as_uri())
        print("Opened it in your browser.")


if __name__ == "__main__":
    main()
