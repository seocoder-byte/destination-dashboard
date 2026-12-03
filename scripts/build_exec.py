"""Build data.js for the executive destination-pages dashboard from GA4 monthly rows."""
import json, datetime
from collections import defaultdict
R = json.load(open('ga/monthly_rows.json'))
CUR = [f'2026-{m:02d}' for m in range(6, 12)]
PREV = [f'2025-{m:02d}' for m in range(6, 12)]
LAUNCH = [f'2026-{m:02d}' for m in range(3, 12)]

pages, pidx, rows = [], {}, []
for r in R:
    key = r['page']
    if key not in pidx:
        pidx[key] = len(pages)
        pages.append({'page': key, 'market': r['market'], 'destination': r['destination'], 'page_type': r['page_type']})
    rows.append([r['month'], pidx[key], r['sessions'], r['total_users'], r['new_users'], r['engaged_sessions'], r['fc'], r['er']])

def tot(months, pred=lambda p: True):
    s = c = 0
    for m, i, ss, u, nu, e, fc, er in rows:
        if m in months and pred(pages[i]):
            s += ss; c += fc + er
    return s, c
pct = lambda a, b: (a - b) / b if b else None
fmt = lambda n: f'{n:,}'
fp = lambda x: f'{x*100:+.0f}%'
s26, c26 = tot(CUR); s25, c25 = tot(PREV)
isnew = lambda p: p['page_type'] == 'New destination page'
ns, nc = tot(CUR, isnew); es, ec = tot(CUR, lambda p: not isnew(p)); es25, ec25 = tot(PREV, lambda p: not isnew(p))
bym = lambda months, pred: {m: tot([m], pred)[0] for m in months}
newm = bym(CUR, isnew); peak = max(newm, key=newm.get)
mk = lambda months: (lambda agg: agg)(defaultdict(lambda: [0, 0]))
def by(field, months):
    g = defaultdict(lambda: [0, 0])
    for m, i, ss, u, nu, e, fc, er in rows:
        if m in months: g[pages[i][field]][0] += ss; g[pages[i][field]][1] += fc + er
    return g
m26, m25 = by('market', CUR), by('market', PREV)
movers = [(k, v[0], m25[k][0]) for k, v in m26.items() if k != 'Global (no market)' and m25[k][0] >= 500]
drops = sorted(movers, key=lambda x: x[1] - x[2])[:3]
d26, d25 = by('destination', CUR), by('destination', PREV)
mname = lambda ym: datetime.date(int(ym[:4]), int(ym[5:]), 1).strftime('%B')
findings = [
    f"Destination pages drew {fmt(s26)} sessions in Jun–Nov 2026, {fp(pct(s26, s25))} on the same months of 2025, but conversions rose only {fp(pct(c26, c25))} ({fmt(c26)} vs {fmt(c25)}), so the conversion rate fell from {c25/s25*100:.2f}% to {c26/s26*100:.2f}%.",
    f"India drove most of the growth: {fmt(m26['India'][0])} sessions against {fmt(m25['India'][0])} a year earlier, mainly from the new Germany, France and Singapore pages.",
    f"New destination pages brought {fmt(ns)} sessions ({ns/s26*100:.0f}% of the total) and {fmt(nc)} conversions at {nc/ns*100:.2f}%, ahead of established pages at {ec/es*100:.2f}%. Their traffic peaked in {mname(peak)} ({fmt(newm[peak])}) and fell to {fmt(newm[CUR[-1]])} in {mname(CUR[-1])}.",
    f"Established pages grew sessions {fp(pct(es, es25))} but converted less: {fmt(ec)} conversions against {fmt(ec25)} last year ({fp(pct(ec, ec25))}). UK destination pages alone fell from {fmt(d25['UK'][1])} to {fmt(d26['UK'][1])} conversions.",
    "Biggest falls in sessions: " + ", ".join(f"{k} ({fmt(b)} → {fmt(a)}, {pct(a, b)*100:.0f}%)" for k, a, b in drops) + ".",
]
data = {
    'updated': datetime.date.today().isoformat(),
    'current': {'label': 'Jun–Nov 2026', 'months': CUR},
    'previous': {'label': 'Jun–Nov 2025', 'months': PREV},
    'launchMonths': LAUNCH,
    'pages': pages,
    'cols': ['month', 'page', 'sessions', 'total_users', 'new_users', 'engaged_sessions', 'fc', 'er'],
    'rows': rows,
    'findings': findings,
}
open('site/data.js', 'w').write('// Generated from GA4 (Master property 483623608) by build_exec.py. Replace this file to update the dashboard.\nwindow.DASH_DATA = ' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n')
print('\n'.join(findings))
print(len(rows), 'rows', len(pages), 'pages')
