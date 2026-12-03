# Destination Pages by Market

Interactive dashboard of gostudyin.com destination pages (`/{market}/study-in-{destination}/`) by market, from Google Analytics 4 (Master property).

- `index.html` — the dashboard page (filters, charts, sortable table, CSV download)
- `data.js` — the data the page reads. Replace this file to update the numbers.
- `destination_pages.csv` — page-level totals for both periods as a CSV

Period: Jun–Nov 2026 compared year over year with Jun–Nov 2025 (plus Mar–May 2026 for the new-page launch tracker). Snapshot pulled 3 Dec 2026.

`scripts/build_exec.py` rebuilds `data.js` (including the executive summary) from a GA4 export of landing page × month.

Published with GitHub Pages: Settings → Pages → Deploy from a branch → `main` / root.
