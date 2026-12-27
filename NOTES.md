# What I Checked and What the Agent Got Wrong

## 1. What the Agent Got Wrong

During the review of the original repository, several bugs and outdated coding practices were identified.

- **Incorrect wear calculation in `km_wachter.py`:** The original code used floor division (`//`) instead of normal division (`/`). This caused the wear percentage to be rounded down incorrectly. For example, a vehicle that had travelled 14,900 km since its last service showed 0% wear instead of approximately 99.3%.

- **Missing service readings:** The original code treated a missing `last_service_km` value as zero. This incorrectly made vehicles appear to have travelled a large distance since their last service, resulting in false service warnings.

- **Fleet report crash:** In `fleet_report.py`, a vehicle without a service reading could cause the report to crash. The average wear calculation also needed to handle missing readings correctly.

- **Incorrect distance conversion:** In `fleet_utils.py`, the kilometres-to-miles conversion factor was incorrect. This produced inaccurate distance values in the fleet report.

- **Outdated coding practices:** Some helper functions used outdated formatting and lacked consistent type hints and documentation. The review also identified a reversed conversion factor in the helper utilities.

## 2. What I Checked Before Accepting the Changes

I did not rely only on the AI agent's explanation. I used the repository's tests and acceptance-check script to verify the changes.

I ran:

`python verify.py`

The first verification returned 9 out of 11 checks as PASS. The remaining requirements were the breakdown-risk analysis in `analyze.py` and the documentation in `NOTES.md`.

After reviewing the changes and completing the remaining requirements, I ran the acceptance check again.

The final verification showed:

`11 of 11 checks pass.`

I also checked the following:

- The wear percentage calculation now uses normal division. A vehicle with 14,900 km travelled since its last service correctly shows approximately 99.3% wear.
- Missing service readings are no longer automatically treated as zero.
- The fleet report handles vehicles with missing readings without crashing.
- The average wear calculation correctly handles unknown readings.
- The kilometres-to-miles conversion now gives approximately 62.1 miles for 100 kilometres.
- The original 15,000 km service interval and 80% warning threshold remain unchanged.
- The values in `settings.cfg` were preserved.

The test suite was also rerun, with all four tests passing.

## 3. What the Data Actually Said

The breakdown-risk analysis uses `fleet_history.csv`, which contains historical information about 120 vehicles.

The dataset contains:

- 120 vehicles in total.
- 26 vehicles that experienced a breakdown.
- 94 vehicles that did not experience a breakdown.
- A breakdown rate of approximately 21.7%.
- No missing values in the breakdown outcome column.

The outcome column is `broke_down`, where 1 represents a vehicle that later broke down and 0 represents a vehicle that did not.

### Factors Compared

I compared five numerical factors between vehicles that broke down and those that did not.

The analysis uses AUC (Area Under the Curve) to measure how well each factor distinguishes between the two groups. An AUC of 0.5 represents approximately random separation, while a value closer to 1 indicates stronger separation.

| Factor | Average for vehicles that broke down | Average for vehicles that did not | AUC |
|---|---:|---:|---:|
| km_since_service | 11,677.9 | 7,261.4 | 0.786 |
| avg_daily_km | 159.7 | 131.4 | 0.677 |
| load_factor | 0.60 | 0.51 | 0.652 |
| age_years | 5.88 | 5.89 | 0.513 |
| odometer_km | 53,447.8 | 53,301.8 | 0.493 |

The analysis uses a factor only when its AUC is at least 0.10 away from 0.5.

### What I Found About Total Mileage

One of the most interesting findings was that total mileage did not meaningfully distinguish vehicles that broke down from those that did not.

- Vehicles that broke down had an average odometer reading of approximately 53,448 km.
- Vehicles that did not break down had an average of approximately 53,302 km.
- The difference was only about 146 km.
- The AUC was 0.493, which is approximately equivalent to random separation.

The age factor also showed almost no relationship with breakdowns, with an AUC of 0.513.

This means that simply assuming an older vehicle or a vehicle with higher total mileage has a higher breakdown risk is not supported by this dataset.

### Factors That Showed Stronger Relationships

The three factors that showed more meaningful separation were:

1. **Distance since last service (`km_since_service`):** The strongest factor, with an AUC of 0.786 and correlation of 0.404.
2. **Average daily kilometres (`avg_daily_km`):** The second strongest factor, with an AUC of 0.677 and correlation of 0.252.
3. **Load factor (`load_factor`):** The third factor, with an AUC of 0.652 and correlation of 0.215.

The breakdown rate also increased across several distance-since-service groups:

| Distance since service | Breakdowns | Total vehicles | Breakdown rate |
|---|---:|---:|---:|
| 0–5,000 km | 1 | 34 | 3% |
| 5,000–10,000 km | 4 | 34 | 12% |
| 10,000–12,000 km | 4 | 20 | 20% |
| 12,000–15,000 km | 16 | 26 | 62% |
| Over 15,000 km | 1 | 6 | 17% |

The final group contains only six vehicles, so its result should be interpreted cautiously.

Average daily kilometres and load factor were also highly correlated (0.88), meaning that these two factors partly represent overlapping information.

## 4. How the Risk Score Is Calculated

The risk analysis is implemented in `analyze.py` through the `add_risk_scores()` function.

The purpose is to rank vehicles according to their relative breakdown risk using the factors that showed meaningful separation in the historical data.

The calculation follows three main steps:

1. Select the three useful factors: distance since service, average daily kilometres and load factor.
2. Calculate each vehicle's percentile rank for each factor, between 0 and 1.
3. Combine the ranks using weights based on how well each factor separates the breakdown and non-breakdown groups.

The approximate weights are:

- Distance since service: 47%.
- Average daily kilometres: 29%.
- Load factor: 25%.

The resulting score is multiplied by 100 to produce a risk score between 0 and 100.

The simplified formula is:

`Risk Score = 100 × (0.47 × Service Distance Rank + 0.29 × Daily KM Rank + 0.25 × Load Factor Rank)`

The displayed weights are rounded, so they may not add up to exactly 100%.

The score is a ranking aid, not a probability of breakdown. It was calculated using the same 120 vehicles used to investigate the relationships, so it has not yet been independently validated on another dataset.

The analysis also checks the existing 80% wear warning rule by reusing the functions and constants from `km_wachter.py` rather than duplicating the service logic.

## 5. Does the Risk Score Identify Vehicles Before the 80% Warning?

The existing service warning threshold is 80% of the 15,000 km service interval.

This means a vehicle reaches the warning threshold at 12,000 km since its last service.

The existing rule flagged 32 vehicles, of which 17 later experienced breakdowns. It missed nine breakdown cases.

The additional risk analysis identified 14 vehicles below the existing warning threshold with a risk score of 60 or higher.

Among these 14 vehicles:

- Three later experienced breakdowns.
- Their vehicle IDs were VOS-1471, VOS-1525 and VOS-1309.
- Their distances since service were 11,396 km, 11,134 km and 5,561 km respectively.

These vehicles had not reached the existing 12,000 km warning threshold.

The comparison was:

| Group | Breakdowns | Total vehicles | Breakdown rate |
|---|---:|---:|---:|
| Early-warning vehicles | 3 | 14 | 21% |
| Other unflagged vehicles | 6 | 74 | 8% |

The early-warning group had approximately 2.6 times the breakdown rate of the other unflagged vehicles.

However, this result is based on only three breakdowns, so it should not be treated as strong predictive evidence.

The score also missed six of the nine breakdowns missed by the original service rule.

The findings suggest that the additional risk score can highlight some vehicles that may deserve attention before they reach the existing service threshold, but it is not a replacement for the current service warning system.

## 6. Data Quality and Limitations

The analysis also identified four unusual records:

- VOS-1032
- VOS-1130
- VOS-1479
- VOS-1633

In these records, the distance travelled since the last service was greater than the vehicle's total odometer reading.

These records were retained in the analysis rather than silently removed.

There are also two important limitations:

- The risk score was developed and evaluated using the same 120-vehicle dataset. It needs independent validation before being used for real-world predictions.
- Average daily kilometres and load factor are highly correlated, so their individual contributions may overlap.

These limitations are important when interpreting the results.

## 7. Final Verification

After completing the code changes and risk analysis, I ran the following commands:

`python -m pytest`

Result: 4 tests passed.

`python verify.py`

Result: 11 of 11 checks passed.

The verification covered:

- Correct wear percentage calculation.
- Correct service flagging.
- Handling of missing service readings.
- Fleet report stability.
- Correct average wear calculation.
- Correct kilometres-to-miles conversion.
- The additional missing-reading test.
- Preservation of the original service interval and warning threshold.
- Completion of the breakdown-risk analysis.
- Completion of the documentation.

The original 15,000 km service interval, 80% warning threshold and `settings.cfg` were preserved.

## 8. What I Learned

This project helped me understand the importance of reviewing inherited code, identifying calculation errors, handling missing data and writing meaningful tests.

I also learned how to use Python and pandas to investigate historical data, compare groups, interpret AUC scores and create a basic risk-ranking approach.

One of my biggest takeaways was that total mileage does not necessarily indicate breakdown risk. In this dataset, distance since the last service showed a much stronger relationship.

I also learned that AI coding agents can speed up development, but their output should never be accepted without independent review and verification.

Completing the task involved more than making the code run. It required understanding the changes, checking the results, preserving existing business rules and documenting the limitations of the analysis.
