import json,csv,re
from collections import defaultdict
EST={'uk','australia','usa','canada','ireland','new-zealand','dubai'}
# valid market slugs = those seen in the curated page list
slugs=set()
for r in csv.DictReader(open('destination_pages_v2.csv')):
    p=r['page'].replace('https://gostudyin.com','').strip('/').split('/')
    if len(p)==2: slugs.add(p[0])
nice=lambda x:{'uk':'UK','usa':'USA','uae':'UAE'}.get(x,x.replace('-',' ').title())
rows=[]
for f in ['ga/y2025.txt','ga/y2026.txt','ga/dec2026.txt']:
    d=json.load(open(f))
    assert d['rowCount']==len(d['rows']),(f,d['rowCount'],len(d['rows']))
    for r in d['rows']:
        ym,lp=[v['value'] for v in r['dimensionValues']]
        m=[int(float(v['value'])) for v in r['metricValues']]
        parts=lp.strip('/').split('/')
        if len(parts)==1: market='Global (no market)'
        elif parts[0] in slugs: market=nice(parts[0])
        else: continue
        dest=parts[-1].replace('study-in-','')
        rows.append(dict(month=f'{ym[:4]}-{ym[4:]}',page='https://gostudyin.com'+lp+'/',market=market,destination=nice(dest),
            page_type='Established page' if dest in EST else 'New destination page',
            sessions=m[0],total_users=m[1],new_users=m[2],engaged_sessions=m[3],fc=m[4],er=m[5],conversions=m[4]+m[5]))
# Auto-detect destinations: keep known ones, plus any new destination that has pages in 2+ markets
# (filters out test/typo URLs such as /study-in-template).
KNOWN=EST|{'germany','france','singapore','malaysia','south-korea','netherlands','spain','italy','china'}
from collections import defaultdict as _dd
mk=_dd(set)
for r in rows: mk[r['page'].rstrip('/').split('study-in-')[-1]].add(r['market'])
ok={d for d,ms in mk.items() if d in KNOWN or len(ms - {'Global (no market)'})>=2}
dropped=sorted(set(mk)-ok); print('ignored destinations:',dropped)
rows=[r for r in rows if r['page'].rstrip('/').split('study-in-')[-1] in ok]
print(len(rows))
json.dump(rows,open('ga/monthly_rows.json','w'))
# quick totals
t=defaultdict(lambda:[0,0])
for r in rows:
    t[r['month']][0]+=r['sessions']; t[r['month']][1]+=r['conversions']
for k in sorted(t): print(k,t[k])
