# The Legacy Fix — a ProoV Guided Project, powered by IBM Bob

This repo is the starting point of [The Legacy Fix](https://goproov.com/explore/experience-legacy-fix), a ProoV
challenge. You are fixing **KM-Wächter**, the service that decides when each of Vossberg
Mobility's 6,000 cars needs a service and prints the nightly fleet-health report. It has
hidden bugs, several tests fail, and the code is written in an old style. Your job is to
fix and modernize it — with IBM Bob (or another AI coding agent; another agent works just
as well) doing the heavy lifting while you direct and audit it.

> **Fictional company disclaimer.** Vossberg Mobility and KM-Wächter are invented for
> teaching and are labelled as such in-app. They are not a real company. Industry figures
> referenced in the accompanying brief come from public sources.

## How to run

You do not need Python installed to do this task — your AI agent can run all of this for
you. If you do want to run it yourself, you need `python3`:

```
pip install pytest pandas
pytest          # the test suite (currently red)
python verify.py  # your acceptance check: is the job actually done?
```

The test suite is **red on purpose** — that is the starting point of the task, not a bug in
this template.

## What's in this repo

- **`TASK.md`** — your mission brief. Read this first; it has every step of the task,
  what NOT to change, and how to hand the work back in.
- **`verify.py`** — your own acceptance check. It does not grade you — it tells you,
  mechanically, whether the job is actually done, so "finished" is something you checked
  rather than something your AI agent told you. Run `python verify.py` before you hand in.
- **`km_wachter.py` / `fleet_report.py`** — the two core modules with the hidden bugs.
- **`config_loader.py` / `fleet_utils.py` / `log_util.py`** — 2013-era helper modules: dated
  style, dead code, and at least one more quiet problem no test catches.
- **`settings.cfg`** — the maintenance rules, read at runtime. The values must not change.
- **`test_km_wachter.py` / `test_fleet_report.py`** — the test suite (currently red).
- **`analyze.py`** — the "make it smarter" capstone: a data-driven breakdown-risk analysis.
- **`fleet_history.csv`** — 120 labelled cars for the analysis step.
- **`NOTES.md`** — write this yourself: what your AI agent got wrong that you caught.

## Rule Lab dashboard

Rule Lab is a one-page, interactive dashboard that helps a fleet team decide *when* to service a car.
It replays the 120-car history in `fleet_history.csv` against different service thresholds and
shows what each choice would have caught, missed and cost. It reads the real `km_wachter.py`
(the 15,000 km interval and the 80% rule) and the real risk scores from `analyze.py`. It does
not change them.

**How to run it** (needs only `python` and `pandas`, nothing else to install):

```
python rule_lab.py            # builds rule_lab.html and opens it in your browser
python rule_lab.py --no-open  # only builds it; then double-click rule_lab.html
pytest                        # includes the Rule Lab tests
```

**Features**
- A **what-if threshold slider** (10% to 110% of the service interval). The real 80% rule is always
  shown as a fixed marker and can be selected with one click.
- For the chosen threshold: cars flagged, breakdowns **caught**, breakdowns **missed** and
  **extra services** (flagged cars that never broke down).
- Your own **cost of a breakdown** and **cost of a preventive service**, plus an adjustable
  assumption for how many caught breakdowns a service would really avert. The page shows service
  cost, breakdown cost and total cost, and compares them with the real 80% rule and with doing nothing.
- Interactive charts: caught/missed by threshold, cost by threshold (hover for numbers, click to
  select a threshold), and a three-scenario cost comparison.
- A **sortable, searchable, filterable vehicle table** (vehicle, wear %, risk score, service status,
  early warning, history) and a separate panel for **early-warning vehicles**: cars the chosen
  threshold does not flag yet, but whose risk score is 60 or more.
- A table of what the history says about each factor. Total mileage and age do not separate the
  cars that broke down from the rest (AUC about 0.5), so they are not used in the risk score.

**How the costs are calculated**

```
service cost   = cars flagged x cost of one service
breakdown cost = (missed + caught x (1 - share averted)) x cost of one breakdown
total cost     = service cost + breakdown cost
```

**Limitations**
- "Caught" means flagged and it broke down in the history. It does **not** mean the breakdown was
  prevented; the data cannot show that. The "share averted" slider is an assumption you choose.
- The history is one snapshot of 120 cars (26 breakdowns) without dates, and the risk score is checked
  on the same cars it was built from. Treat results as a way to compare thresholds, not as a forecast.
- The euro amounts pre-filled in the page are examples, not real costs. Enter your own.
- Four history rows report more km since service than their odometer shows (impossible); they are kept as they are.
- The page is a static file built from the data at the time you run `rule_lab.py`.


---

This challenge is part of the ProoV project "The Legacy Fix" — https://goproov.com/explore/experience-legacy-fix
