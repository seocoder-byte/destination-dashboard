# Refreshing the dashboard

The live dashboard (https://seocoder-byte.github.io/destination-dashboard/) reads `data.js`. A refresh pulls fresh data from GA4 and Jira, rebuilds `data.js` and `destination_pages.csv` with `scripts/build.py`, and pushes to `main`. GitHub Pages republishes within a few minutes.

Set **AS_OF** = yesterday (YYYY-MM-DD). The script derives the reporting periods from it:
current = 6 most recent complete months, previous = same months a year earlier, launch tracker = March 2026 → AS_OF.

## 1. GA4 pulls (property `483623608`, "Master")

Save each runReport answer, as returned, to the path shown (create `data/raw/`; it is git-ignored). If an answer is too large for the chat, it is saved to a file: copy that file. Every answer must have `rowCount` equal to the number of rows; `build.py` stops if not.

Common filter for the monthly pulls (`FILTER`):

```json
{"andGroup": {"expressions": [
  {"filter": {"fieldName": "hostName", "stringFilter": {"matchType": "EXACT", "value": "gostudyin.com"}}},
  {"filter": {"fieldName": "landingPage", "stringFilter": {"matchType": "FULL_REGEXP", "value": "^/([a-z-]+/)?study-in-[a-z-]+$"}}}
]}}
```

Monthly request body (dates vary):

```json
{"dateRanges": [{"startDate": "START", "endDate": "END"}],
 "dimensions": [{"name": "yearMonth"}, {"name": "landingPage"}],
 "metrics": [{"name": "sessions"}, {"name": "totalUsers"}, {"name": "newUsers"}, {"name": "engagedSessions"},
             {"name": "keyEvents:FC_form_submission"}, {"name": "keyEvents:ER_form_submission"}],
 "dimensionFilter": FILTER, "limit": 10000}
```

| File | START | END |
|---|---|---|
| `data/raw/monthly_prev.json` | first day of the first *previous-year* month | last day of the last previous-year month |
| `data/raw/monthly_cur.json` | `2026-03-01` | AS_OF |

(If one pull is too large, split it by date range into more `data/raw/monthly_*.json` files; the script merges all of them.)

Hub page views for the rollout tracker → `data/raw/hub_daily.json`:

```json
{"dateRanges": [{"startDate": "2026-11-15", "endDate": "AS_OF"}],
 "dimensions": [{"name": "date"}, {"name": "pagePath"}],
 "metrics": [{"name": "screenPageViews"}],
 "dimensionFilter": {"andGroup": {"expressions": [
   {"filter": {"fieldName": "hostName", "stringFilter": {"matchType": "EXACT", "value": "gostudyin.com"}}},
   {"filter": {"fieldName": "pagePath", "stringFilter": {"matchType": "FULL_REGEXP", "value": "^/[a-z-]+/study-in-[a-z-]+/?$"}}}
 ]}}, "limit": 50000}
```

## 2. Jira launch plan → `data/rollout_jira.json`

Atlassian site `studyinuk.atlassian.net`. JQL:

```
project = WH AND summary ~ "Website Destination Launch" ORDER BY created ASC
```

For each ticket: market = middle part of the summary ("P1 | Nepal | Website Destination Launch" → Nepal; "Cyprus EU" → Cyprus); `plan` = the destination/priority table in the description, **skipping** the region rows "Europe" and "Asia" and established destinations (UK, Australia, USA, Canada, Ireland, New Zealand, Dubai); `launched` = resolution date (YYYY-MM-DD) when the status is Done/Completed, else `null`; `status` = "Completed" or "Not started". Keep one entry per market (the WH ticket). Update the `source` line with today's date. Keep the file's existing shape.

## 3. Build, check, publish

```
python3 scripts/build.py --as-of AS_OF
```

Check the printed periods and findings make sense (no zero totals, no wildly changed totals for months that were already complete). Open `index.html` locally if a browser is available. Then commit `data.js`, `index.html` (the build updates its `data.js?v=` version so browsers fetch the new data), `destination_pages.csv` and `data/rollout_jira.json` and push to `main`.

## 4. Report

Send a short message: the data date, headline YoY numbers, any newly detected destinations, markets newly marked live in Jira, and the list of launched pages that still have no visits.
