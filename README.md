# PlaceMux — Task 20: College-value Dashboard

Data Analyst · Week 5 · Phase 2 · Portals Integration & Dry Run

A Streamlit dashboard built to satisfy the Task 20 study guide end to end,
including the scoring rubric out of 100.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Opens at `http://localhost:8501`.

## What's inside

| File | Purpose |
|---|---|
| `app.py` | The dashboard itself (5 tabs, see below) |
| `data_generator.py` | Simulates the "All portal data" upstream feed: ~1,700+ realistic events across 14 colleges, with deliberately seeded nulls, duplicates, a volume spike, and one "cold" college — so the data-quality checks have real problems to catch, not a clean toy dataset |
| `requirements.txt` | `streamlit`, `pandas`, `numpy`, `plotly` |

## How the app maps to the scoring rubric (100 marks)

| Rubric parameter | Marks | Where it lives in the app |
|---|---|---|
| Core deliverable — dashboard built, working & demoable | 50 | **Dashboard** tab — live KPIs, funnel chart, daily volume, per-college value table, stale-college flag, CSV export |
| Real-data quality & correctness (real scale, not toy/happy-path) | 20 | **Data quality** tab — null / duplicate / freshness / volume-spike checks run against the raw feed, with evidence rows shown, not just claimed |
| Live verification & evidence (demoed live, real numbers) | 15 | **Live demo & self-check** tab — a 2-minute demo script, a self-check checklist, and a rubric view for the evaluator; **Metric dictionary** tab ties every number to its source and the decision it drives |
| Dependency, failure & edge-case handling | 15 | Sidebar **"All portal data received"** toggle shows the dashboard failing safe (not silently, not fabricated) when the upstream dependency is late; **Multi-tenancy proof** tab runs a live, automated cross-college data-leak test |

## Demo flow (matches the "Live demo & self-check" tab)

1. Dashboard tab — read the live numbers straight off the screen.
2. Funnel chart — explain a drop-off and the action it triggers.
3. Data quality tab — show the checks are green, or explain a red one.
4. Multi-tenancy proof tab — pick two colleges, show the leak test pass.
5. Toggle the upstream dependency off — show the blocked state.
6. Download the retention-proof CSV — the hand-off artifact for the next team.

## Notes on the simulated data

In production, `data_generator.py` would be replaced by a real query
against the product/analytics database (per the study guide's recommended
stack: SQL on the product DB → dashboarding tool). It's seeded (`SEED = 42`)
for reproducibility, but the sidebar's **"Pull fresh portal events"** button
advances the simulated clock and appends new events, so freshness and
"data really flowing" can be demoed live rather than statically.
