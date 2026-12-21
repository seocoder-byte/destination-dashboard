# Destination Pages by Market

Interactive dashboard of gostudyin.com destination pages (`/{market}/study-in-{destination}/`) by market, from Google Analytics 4 (Master property).

- `index.html` — the dashboard page (filters, charts, sortable table, CSV download)
- `data.js` — the data the page reads. Replace this file to update the numbers.
- `destination_pages.csv` — page-level totals for both periods as a CSV

Data: the six most recent complete months compared year over year, plus month-to-date for the launch tracker, and a destination rollout tracker built from Jira "Website Destination Launch" tickets.

- `scripts/build.py` rebuilds `data.js` and the CSV; `scripts/REFRESH.md` describes the GA4 and Jira pulls it needs.
- `data/rollout_jira.json` is the launch plan per market taken from Jira.

Refreshed on the 1st and 15th of each month. Published with GitHub Pages from `main` / root.
