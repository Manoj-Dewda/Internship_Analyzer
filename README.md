# Internship Analyzer

[![CI](https://github.com/Manoj-Dewda/Internship_Analyzer/actions/workflows/ci.yml/badge.svg)](https://github.com/Manoj-Dewda/Internship_Analyzer/actions/workflows/ci.yml)

Which internships pay, which roles are in demand, and where are they? Internship
Analyzer cleans 843 tech internship listings scraped from Internshala, runs an
exploratory analysis with pandas, NumPy and Matplotlib, and serves the results
through a Flask API to an interactive dashboard.

**Live site:** https://internship-insights.onrender.com

**Stack:** Python · pandas · NumPy · Matplotlib · Flask · HTML/CSS/JavaScript ·
Chart.js · Bootstrap · pytest · GitHub Actions

![Internship Insights dashboard](docs/screenshots/dashboard.png)

## Key findings

From [`reports/summary.md`](reports/summary.md), which `python eda.py` regenerates:

- **802 unique listings** from 593 companies, across 21 roles and 51 locations.
- **The typical stipend is ₹9,002 a month (median).** The mean is ₹11,139 because
  a few high offers (up to ₹70,000) pull it up, so the report ranks by median.
- **54% of internships are work-from-home.** On-site roles cluster in Bangalore
  (47), Mumbai (41), Delhi (35), Pune (34) and Gurgaon (29).
- **Data Scientist is the most listed role (222)**, but not the best paid. Among
  roles with at least 10 listings, NLP Engineer (₹12,500), DevOps Engineer
  (₹11,000) and Machine Learning Engineer (₹10,250) have the highest medians.
- **Remote pays less:** median ₹8,000 remote vs ₹10,000 on-site.

<table>
  <tr>
    <td><img src="reports/figures/pay_by_role.png" alt="Median stipend by role" /></td>
    <td><img src="reports/figures/top_locations.png" alt="Top hiring cities" /></td>
  </tr>
  <tr>
    <td><img src="reports/figures/stipend_distribution.png" alt="Stipend distribution" /></td>
    <td><img src="reports/figures/remote_vs_onsite.png" alt="Remote vs on-site stipends" /></td>
  </tr>
</table>

## Features

- **Automated cleaning** (`data_processor.py`): trims text, coerces stipends to
  numbers, treats missing or zero stipends as missing (not 0, which would drag the
  averages down), fills a missing average from the min-max range, removes the 41
  exact duplicate postings in the scrape, takes the first city of multi-city
  listings and merges spellings such as Bengaluru/Bangalore.
- **EDA report** (`eda.py`): five Matplotlib charts and a Markdown summary.
  Covers the stipend distribution, median pay by role with interquartile ranges,
  top hiring cities, remote vs on-site pay and listings by role track (Data & AI,
  Web, Mobile, Cloud & Infra, ...).
- **Dashboard:** four pages (Dashboard, Analytics, Key Insights, About) built
  with Chart.js. You can filter by role, city and minimum stipend, and compare
  two roles side by side.
- **One source of truth:** the API and the report both call the same
  `load_data()`, so the numbers in the dashboard and the report always agree.

## Architecture

```
data/internships.csv ──▶ data_processor.load_data()  (pandas cleaning)
                              │
             ┌────────────────┴────────────────┐
             ▼                                 ▼
   eda.py (NumPy + Matplotlib)        app.py (Flask API, data in memory)
   reports/figures/*.png                       │ JSON
   reports/summary.md                          ▼
                                  frontend/ (HTML + JS + Chart.js),
                                  served by the same Flask process
```

| Path | What it is |
|---|---|
| `data_processor.py` | Loads and cleans the CSV; adds `City`, `is_remote` and `Track` columns. |
| `eda.py` | Exploratory analysis: writes charts and `reports/summary.md`. |
| `app.py` | Flask API (`create_app()` factory) that also serves the dashboard. |
| `frontend/` | Static dashboard: `js/api-client.js` wraps the API, one script per page. |
| `data/internships.csv` | Raw scraped listings: company, location, job title, min/max/avg stipend. |
| `tests/` | pytest suite for the cleaning rules and every API endpoint. |

## Run locally

Python 3.11+:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python eda.py        # regenerate charts and reports/summary.md
python app.py        # dashboard + API on http://localhost:8000
```

## Tests and CI

```bash
pip install -r requirements-dev.txt
python -m pytest
```

GitHub Actions runs the tests and rebuilds the EDA report on every push and
pull request.

## API

All endpoints are `GET` and return JSON.

| Endpoint | Description |
|---|---|
| `/api/key-insights` | Totals, mean and median stipend, remote share, top role/company/city. |
| `/api/top-domains` | Top 10 roles by number of listings. |
| `/api/salary-insights` | Top 10 roles by mean stipend, with median and listing count. |
| `/api/salary-ranges` | Mean min/max/avg stipend for every role. |
| `/api/jobs-by-city` | Top 10 locations by number of listings. |
| `/api/company-hiring` | Top 10 companies by number of listings. |
| `/api/domains`, `/api/locations` | Values for the filter dropdowns. |
| `/api/filter-data` | Listings filtered by `domain`, `location` and `min_salary`; 400 for a non-numeric `min_salary`. |
| `/api/compare-domains` | Side-by-side stats for `domain1` and `domain2`; 400 if one is missing, 404 if unknown. |
| `/api/health` | `{status, listings}`. |

## Deployment

`render.yaml` deploys the app as a single Render web service (gunicorn, health
check on `/api/health`): New → Blueprint → select this repo. Because Flask
serves the frontend too, no separate static host or CORS setup is needed.

Render's free tier sleeps after 15 idle minutes, so
`.github/workflows/keep-warm.yml` pings `/api/health` every 10 minutes.

## Data

`data/internships.csv` holds 843 tech internship listings scraped from public
pages on [Internshala](https://internshala.com) in 2025 for a non-commercial
student project. Stipends are in rupees per month; when a listing gives a range,
`avg_salary` is its midpoint.

## Known limitations

- It is a one-time snapshot, so it shows the market at scrape time, not trends
  over time.
- The dashboard's "highest paying" card ranks by mean, so a role with very few
  listings can top it (UI/UX Designer: 9 listings). The EDA report ranks by
  median and ignores roles with fewer than 10 listings.
- Multi-city listings count only toward their first city.
- Roles are Internshala's own job titles, and some overlap (for example "Web
  Development" and "Full Stack Developer").

## Authors

Manoj Dewda (backend, data analysis) · Tamnna Parveen (data scraping and
cleaning) · Bhagwati (frontend)
