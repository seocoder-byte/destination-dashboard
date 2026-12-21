"""Rebuild data.js and destination_pages.csv for the destination pages dashboard.

Usage (from the repository root):
    python3 scripts/build.py --as-of YYYY-MM-DD

Inputs (see scripts/REFRESH.md for the exact GA4 and Jira pulls):
    data/raw/monthly_*.json   GA4 runReport answers: dimensions yearMonth, landingPage;
                              metrics sessions, totalUsers, newUsers, engagedSessions,
                              keyEvents:FC_form_submission, keyEvents:ER_form_submission
    data/raw/hub_daily.json   GA4 runReport answer: dimensions date, pagePath; metric screenPageViews
                              (market destination hub pages, from 15 days before the first launch)
    data/rollout_jira.json    Jira "Website Destination Launch" plan per market

Periods are worked out from --as-of (the last day of data):
    current  = the 6 most recent complete months
    previous = the same 6 months one year earlier
    launch   = March 2026 up to the as-of month (the as-of month is labelled partial if incomplete)
"""
import argparse, calendar, csv, datetime, glob, json
from collections import defaultdict

ap = argparse.ArgumentParser()
ap.add_argument('--as-of', required=True, help='last day covered by the data, YYYY-MM-DD')
args = ap.parse_args()
AS_OF = datetime.date.fromisoformat(args.as_of)

EST = {'uk', 'australia', 'usa', 'canada', 'ireland', 'new-zealand', 'dubai'}
KNOWN_NEW = {'germany', 'france', 'singapore', 'malaysia', 'south-korea', 'netherlands', 'spain', 'italy', 'china'}
# Market folders on gostudyin.com (Source Market properties in GA4). Unknown first folders are ignored as typos/tests.
MARKETS = {'albania', 'azerbaijan', 'bangladesh', 'cambodia', 'canada', 'china', 'colombia', 'cyprus', 'ghana', 'hong-kong',
           'india', 'indonesia', 'iran', 'italy', 'japan', 'kazakhstan', 'kenya', 'kosovo', 'laos', 'malaysia', 'mexico', 'morocco',
           'nepal', 'nigeria', 'pakistan', 'philippines', 'poland', 'qatar', 'saudi-arabia', 'spain', 'sri-lanka', 'taiwan',
           'tanzania', 'thailand', 'turkey', 'uae', 'uganda', 'uk', 'uzbekistan', 'vietnam'}
nice = lambda x: {'uk': 'UK', 'usa': 'USA', 'uae': 'UAE'}.get(x, x.replace('-', ' ').title())
slug = lambda x: x.lower().replace(' ', '-')

def ym(d): return f'{d.year}-{d.month:02d}'
def add_months(y, m, k):
    t = y * 12 + (m - 1) + k
    return t // 12, t % 12 + 1

# ---- periods ----
last_day = calendar.monthrange(AS_OF.year, AS_OF.month)[1]
cy, cm = (AS_OF.year, AS_OF.month) if AS_OF.day == last_day else add_months(AS_OF.year, AS_OF.month, -1)
CUR = [f'{y}-{m:02d}' for y, m in (add_months(cy, cm, k) for k in range(-5, 1))]
PREV = [f'{int(x[:4]) - 1}{x[4:]}' for x in CUR]
LAUNCH, y, m = [], 2026, 3
while (y, m) <= (AS_OF.year, AS_OF.month):
    LAUNCH.append(f'{y}-{m:02d}'); y, m = add_months(y, m, 1)
PARTIAL = {} if AS_OF.day == last_day else {ym(AS_OF): AS_OF.strftime('%b') + f' 1–{AS_OF.day}'}
lab = lambda months: datetime.date(int(months[0][:4]), int(months[0][5:]), 1).strftime('%b') + '–' + \
    datetime.date(int(months[-1][:4]), int(months[-1][5:]), 1).strftime('%b %Y')

# ---- GA4 monthly rows ----
raw = []
seen = set()
for f in sorted(glob.glob('data/raw/monthly_*.json')):
    d = json.load(open(f))
    assert d.get('rowCount', 0) == len(d.get('rows', [])), f'{f}: answer was cut off ({d.get("rowCount")} vs {len(d.get("rows", []))} rows)'
    for r in d.get('rows', []):
        month, lp = [v['value'] for v in r['dimensionValues']]
        key = (month, lp)
        if key in seen: continue  # overlapping pulls
        seen.add(key)
        mv = [int(float(v['value'])) for v in r['metricValues']]
        parts = lp.strip('/').split('/')
        if len(parts) == 1: market = 'Global (no market)'
        elif len(parts) == 2 and parts[0] in MARKETS: market = nice(parts[0])
        else: continue
        dest = parts[-1].replace('study-in-', '')
        if dest != dest.lower(): continue
        raw.append(dict(month=f'{month[:4]}-{month[4:]}', page='https://gostudyin.com' + lp + '/', market=market, dslug=dest,
                        destination=nice(dest), page_type='Established page' if dest in EST else 'New destination page',
                        sessions=mv[0], total_users=mv[1], new_users=mv[2], engaged_sessions=mv[3], fc=mv[4], er=mv[5]))
# auto-detect destinations: known ones, plus any new destination with pages in 2+ markets (drops tests/typos)
mk = defaultdict(set)
for r in raw: mk[r['dslug']].add(r['market'])
ok = {d for d, ms in mk.items() if d in EST | KNOWN_NEW or len(ms - {'Global (no market)'}) >= 2}
detected = sorted(d for d in ok if d not in EST | KNOWN_NEW)
R = [r for r in raw if r['dslug'] in ok]

pages, pidx, rows = [], {}, []
for r in R:
    if r['page'] not in pidx:
        pidx[r['page']] = len(pages)
        pages.append({k: r[k] for k in ('page', 'market', 'destination', 'page_type')})
    rows.append([r['month'], pidx[r['page']], r['sessions'], r['total_users'], r['new_users'], r['engaged_sessions'], r['fc'], r['er']])

# ---- findings ----
def tot(months, pred=lambda p: True):
    s = c = 0
    for mo, i, ss, u, nu, e, fc, er in rows:
        if mo in months and pred(pages[i]): s += ss; c += fc + er
    return s, c
def by(field, months):
    g = defaultdict(lambda: [0, 0])
    for mo, i, ss, u, nu, e, fc, er in rows:
        if mo in months: g[pages[i][field]][0] += ss; g[pages[i][field]][1] += fc + er
    return g
pct = lambda a, b: (a - b) / b if b else None
fmt = lambda n: f'{n:,}'
fp = lambda x: 'n/a' if x is None else f'{x * 100:+.0f}%'.replace('-', '−')
mname = lambda s: datetime.date(int(s[:4]), int(s[5:]), 1).strftime('%B')
isnew = lambda p: p['page_type'] == 'New destination page'
s26, c26 = tot(CUR); s25, c25 = tot(PREV)
ns, nc = tot(CUR, isnew); es, ec = tot(CUR, lambda p: not isnew(p)); es25, ec25 = tot(PREV, lambda p: not isnew(p))
newm = {m: tot([m], isnew)[0] for m in CUR}; peak = max(newm, key=newm.get)
m26, m25 = by('market', CUR), by('market', PREV)
movers = [(k, v[0], m25[k][0]) for k, v in m26.items() if k != 'Global (no market)' and m25[k][0] >= 500]
growth = sorted(movers, key=lambda x: x[2] - x[1])[:1]
drops = sorted(movers, key=lambda x: x[1] - x[2])[:3]
d26, d25 = by('destination', CUR), by('destination', PREV)
findings = [
    f"Destination pages drew {fmt(s26)} sessions in {lab(CUR)}, {fp(pct(s26, s25))} on the same months a year earlier; conversions changed {fp(pct(c26, c25))} ({fmt(c26)} vs {fmt(c25)}), so the conversion rate moved from {c25 / s25 * 100 if s25 else 0:.2f}% to {c26 / s26 * 100 if s26 else 0:.2f}%.",
]
if growth and growth[0][1] > growth[0][2]:
    findings.append(f"Largest growth: {growth[0][0]}, {fmt(growth[0][1])} sessions against {fmt(growth[0][2])} a year earlier.")
findings.append(f"New destination pages brought {fmt(ns)} sessions ({ns / s26 * 100 if s26 else 0:.0f}% of the total) and {fmt(nc)} conversions at {nc / ns * 100 if ns else 0:.2f}%, against {ec / es * 100 if es else 0:.2f}% for established pages. Their traffic peaked in {mname(peak)} ({fmt(newm[peak])}) and was {fmt(newm[CUR[-1]])} in {mname(CUR[-1])}.")
findings.append(f"Established pages: sessions {fp(pct(es, es25))}, conversions {fp(pct(ec, ec25))} ({fmt(ec)} vs {fmt(ec25)}). UK destination pages: {fmt(d25['UK'][1])} → {fmt(d26['UK'][1])} conversions.")
if drops:
    findings.append("Biggest falls in sessions: " + ", ".join(f"{k} ({fmt(b)} → {fmt(a)}, {fp(pct(a, b))})" for k, a, b in drops) + ".")
if detected:
    findings.append("Newly detected destinations: " + ", ".join(nice(d) for d in detected) + ".")

# ---- rollout tracker: Jira plan x GA4 hub page views since launch ----
J = json.load(open('data/rollout_jira.json'))
hub = json.load(open('data/raw/hub_daily.json'))
daily = defaultdict(dict)
for r in hub.get('rows', []):
    dt, p = [x['value'] for x in r['dimensionValues']]
    daily[p.rstrip('/')][f'{dt[:4]}-{dt[4:6]}-{dt[6:]}'] = daily[p.rstrip('/')].get(f'{dt[:4]}-{dt[4:6]}-{dt[6:]}', 0) + int(r['metricValues'][0]['value'])
recent = LAUNCH[-2:]
rs, rc = defaultdict(int), defaultdict(int)
for mo, i, ss, u, nu, e, fc, er in rows:
    if mo in recent:
        k = pages[i]['page'].replace('https://gostudyin.com', '').rstrip('/'); rs[k] += ss; rc[k] += fc + er
earliest = min((m['launched'] for m in J['markets'] if m.get('launched')), default=AS_OF.isoformat())
rollout = []
for mkt in J['markets']:
    for dest, pri in mkt['plan'].items():
        path = f"/{slug(mkt['market'])}/study-in-{slug(dest)}"
        dd = daily.get(path, {})
        since = mkt.get('launched') or earliest
        views = sum(v for d, v in dd.items() if since <= d <= AS_OF.isoformat())
        first = min((d for d, v in dd.items() if v > 0), default=None)
        status = ('Live' if views else 'No visits yet') if mkt.get('launched') else ('Visits, not marked live' if views else 'Planned')
        rollout.append({'market': mkt['market'], 'destination': dest, 'priority': pri, 'ticket': mkt['ticket'], 'launched': mkt.get('launched'),
                        'status': status, 'views': views, 'first_view': first, 'sessions': rs.get(path, 0), 'conversions': rc.get(path, 0),
                        'url': 'https://gostudyin.com' + path + '/'})
live = [m for m in J['markets'] if m.get('launched')]
n_plan = sum(1 for r in rollout if r['launched']); n_live = sum(1 for r in rollout if r['status'] == 'Live')
n_none = sum(1 for r in rollout if r['status'] == 'No visits yet')
# Rollout data is kept in data.js but not shown on the page or in the summary.
_rollout_note = (f"Destination rollout: {len(live)} of {len(J['markets'])} markets are marked live in Jira. Of their {n_plan} planned destination pages, {n_live} have recorded visits and {n_none} have none yet, so those should be checked.")

data = {
    'updated': datetime.date.today().isoformat(), 'asOf': AS_OF.isoformat(),
    'current': {'label': lab(CUR), 'months': CUR}, 'previous': {'label': lab(PREV), 'months': PREV},
    'launchMonths': LAUNCH, 'partial': PARTIAL, 'rollout': rollout, 'rolloutSource': J['source'],
    'pages': pages, 'cols': ['month', 'page', 'sessions', 'total_users', 'new_users', 'engaged_sessions', 'fc', 'er'],
    'rows': rows, 'findings': findings,
}
open('data.js', 'w').write('// Generated by scripts/build.py from GA4 (Master property 483623608) and Jira. Do not edit by hand.\nwindow.DASH_DATA = '
                           + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')

# ---- page-level CSV ----
g = defaultdict(lambda: defaultdict(int))
for mo, i, ss, u, nu, e, fc, er in rows:
    y = 'cur' if mo in CUR else 'prev' if mo in PREV else None
    if not y: continue
    for k, v in (('sessions', ss), ('users', u), ('new_users', nu), ('engaged', e), ('fc', fc), ('er', er)): g[i][f'{k}_{y}'] += v
with open('destination_pages.csv', 'w', newline='') as fh:
    w = csv.writer(fh)
    w.writerow(['market', 'destination', 'page_type', 'page', f'sessions_{lab(CUR)}', f'sessions_{lab(PREV)}', 'total_users', 'new_users',
                'engaged_sessions', 'fc_submissions', 'er_submissions', 'conversions', 'conversions_prev_year'])
    for i, v in sorted(g.items(), key=lambda kv: -kv[1]['sessions_cur']):
        p = pages[i]
        w.writerow([p['market'], p['destination'], p['page_type'], p['page'], v['sessions_cur'], v['sessions_prev'], v['users_cur'], v['new_users_cur'],
                    v['engaged_cur'], v['fc_cur'], v['er_cur'], v['fc_cur'] + v['er_cur'], v['fc_prev'] + v['er_prev']])

# Point index.html at this data version so browsers don't show a cached data.js.
import re as _re
_ix = open('index.html').read()
open('index.html', 'w').write(_re.sub(r'data\.js(\?v=[^"]*)?"', f'data.js?v={AS_OF.isoformat()}"', _ix, count=1))

print('Periods:', lab(CUR), 'vs', lab(PREV), '| launch months', LAUNCH[0], '→', LAUNCH[-1], PARTIAL or '')
print('Rows', len(rows), 'pages', len(pages), '| detected new destinations:', detected or 'none')
print('Rollout:', len(live), 'markets live;', n_live, 'pages with visits;', n_none, 'with none')
print('\n'.join('- ' + f for f in findings))
