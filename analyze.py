# analyze.py
# SUMMARY: Distance since the last service matters most, followed by how hard the car is driven each
# day (daily km, load factor). Total mileage and age do NOT separate broken-down cars from the rest.
#
# Make KM-Waechter smarter. The 80% rule only warns you once a car is nearly worn. Here we rank cars
# by how likely they are to break down SOON, using fleet_history.csv (one row per car, 120 cars, and
# a "broke_down" column where 1 = it later broke down), so the risky ones are fixed first.
#
# How the score works (no machine learning, just simple counting):
#   1. For every numeric column, compute its AUC: pick one car that broke down and one that did not;
#      the AUC is how often the broken-down car has the higher value. 0.5 = a coin flip (useless),
#      1.0 = perfect.
#   2. Keep only columns whose AUC is clearly away from 0.5 (at least MIN_EDGE).
#   3. Weight each kept column by how far its AUC is from 0.5.
#   4. Per car: turn each kept column into a 0-1 rank within the fleet, take the weighted average,
#      and multiply by 100. The score is a ranking aid for the team, not a probability.

import pandas as pd

from km_wachter import SERVICE_INTERVAL_KM, WARN_AT_PERCENT, wear_percent

HISTORY_FILE = "fleet_history.csv"
TARGET = "broke_down"
ID_COLUMN = "car_id"
MIN_EDGE = 0.10          # a column must be at least this far from AUC 0.5 to be used
EARLY_WARNING_SCORE = 60  # not yet flagged by the 80% rule, but at least this risky


def auc(values: pd.Series, broke_down: pd.Series) -> float:
    """Return the chance that a broken-down car has a higher value than a healthy one."""
    ranks = values.rank()
    n_bad = int(broke_down.sum())
    n_ok = len(broke_down) - n_bad
    return (ranks[broke_down == 1].sum() - n_bad * (n_bad + 1) / 2) / (n_bad * n_ok)


def compare_groups(df: pd.DataFrame) -> pd.DataFrame:
    """Compare broken-down and healthy cars column by column."""
    columns = [c for c in df.columns if c not in (ID_COLUMN, TARGET)]
    table = pd.DataFrame(
        {
            "avg_broke_down": df[df[TARGET] == 1][columns].mean(),
            "avg_ok": df[df[TARGET] == 0][columns].mean(),
            "auc": [auc(df[c], df[TARGET]) for c in columns],
        }
    )
    table["edge"] = (table["auc"] - 0.5).abs()
    table["used"] = table["edge"] >= MIN_EDGE
    return table.sort_values("edge", ascending=False)


def add_risk_scores(df: pd.DataFrame, comparison: pd.DataFrame) -> pd.DataFrame:
    """Add a 0-100 risk_score column built from the columns that separate the groups."""
    used = comparison[comparison["used"]]
    weights = used["edge"] / used["edge"].sum()
    scored = df.copy()
    ranks = pd.DataFrame(
        {
            # A column where LOWER values mean more risk would be flipped; AUC < 0.5 means that.
            column: scored[column].rank(pct=True) if used.loc[column, "auc"] > 0.5
            else 1 - scored[column].rank(pct=True)
            for column in used.index
        }
    )
    scored["risk_score"] = (ranks * weights).sum(axis=1) * 100
    scored["wear_pct"] = [wear_percent(km, SERVICE_INTERVAL_KM) for km in scored["km_since_service"]]
    scored["rule_80"] = scored["wear_pct"] >= WARN_AT_PERCENT
    return scored.sort_values("risk_score", ascending=False)


def print_report(scored: pd.DataFrame, comparison: pd.DataFrame) -> None:
    """Print what the data says, then every car ranked by risk."""
    pd.set_option("display.width", 120)
    print("1. Do the cars that broke down look different? (AUC 0.5 = no difference)")
    print(comparison.round({"avg_broke_down": 2, "avg_ok": 2, "auc": 3, "edge": 3}).to_string())
    print()

    used = comparison[comparison["used"]]
    weights = (used["edge"] / used["edge"].sum() * 100).round(0).astype(int)
    print("2. Factors used in the risk score (weight in %): "
          + ", ".join(f"{name} {w}" for name, w in weights.items()))
    ignored = ", ".join(comparison.index[~comparison["used"]])
    print(f"   Ignored because they do not separate the groups: {ignored}")
    print()

    flagged = scored[scored["rule_80"]]
    missed = scored[~scored["rule_80"] & (scored[TARGET] == 1)]
    print("3. The 80% rule on this history: "
          f"flags {len(flagged)} cars, {int(flagged[TARGET].sum())} of them broke down; "
          f"it missed {len(missed)} cars that broke down later.")
    unflagged = scored[~scored["rule_80"]]
    in_early = unflagged[unflagged["risk_score"] >= EARLY_WARNING_SCORE]
    rest = unflagged[unflagged["risk_score"] < EARLY_WARNING_SCORE]
    print(f"   Early warnings (risk score >= {EARLY_WARNING_SCORE}, not yet flagged by the rule): "
          f"{len(in_early)} cars, {int(in_early[TARGET].sum())} of them broke down "
          f"({in_early[TARGET].mean():.0%}), against {int(rest[TARGET].sum())} of {len(rest)} "
          f"({rest[TARGET].mean():.0%}) for the other unflagged cars.")
    print("   Note: scores are checked on the same 120 cars they were built from, so treat the "
          "numbers as a guide, not a guarantee.")
    print()

    bad_rows = scored[scored["km_since_service"] > scored["odometer_km"]]
    if not bad_rows.empty:
        print("   Data check: km_since_service is larger than the odometer for "
              + ", ".join(bad_rows[ID_COLUMN]) + " (impossible; kept as is).")
        print()

    print("4. Every car, highest risk first")
    print(f"{'rank':>4}  {'car':<9} {'risk':>5}  {'since svc km':>12}  {'km/day':>6}  {'load':>5}  "
          f"{'80% rule':<9} {'status':<14} {'broke down?'}")
    for rank, (_, car) in enumerate(scored.iterrows(), start=1):
        rule = "flagged" if car["rule_80"] else "-"
        status = "EARLY WARNING" if (not car["rule_80"] and car["risk_score"] >= EARLY_WARNING_SCORE) else ""
        outcome = "yes" if car[TARGET] == 1 else "no"
        print(f"{rank:>4}  {car[ID_COLUMN]:<9} {car['risk_score']:>5.1f}  "
              f"{car['km_since_service']:>12,}  {car['avg_daily_km']:>6}  {car['load_factor']:>5.2f}  "
              f"{rule:<9} {status:<14} {outcome}")


def main() -> None:
    """Load the history, work out the risk scores and print the ranking."""
    df = pd.read_csv(HISTORY_FILE)
    comparison = compare_groups(df)
    scored = add_risk_scores(df, comparison)
    print_report(scored, comparison)


if __name__ == "__main__":
    main()
