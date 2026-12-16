import json,collections,statistics,sys
from pathlib import Path
d=Path(__file__).resolve().parent
def read(name):return [json.loads(l) for l in (d/(name+'.jsonl')).read_text().splitlines()]
for k in ('browser-antes','browser-v6'):
    rows=read(k)
    print(k,len(rows),sum(r['ok'] for r in rows),collections.Counter(r['case'] for r in rows if not r['ok']))
for k in ('matriz-base','matriz-v6'):
    rows=read(k)
    print(k,len(rows),len(set(r['case'] for r in rows)),collections.Counter(r['status'] for r in rows))
    for mode in sorted({r['mode'] for r in rows}):
        print(' ',mode,collections.Counter(r['status'] for r in rows if r['mode']==mode))
rows=read('survey-grid')
for n in [0,1,2]:
    x=[r for r in rows if r['families']==n]
    print('survey',n,'total',len(x),'accepted',sum(r['accepted'] for r in x),'with_table',sum(r['n']>0 for r in x),'large_error',sum(r['accepted'] and abs(r['row']-r['truth'])>.02*r['height'] for r in x))
rows=read('pose-stress-after')
for mode in sorted({r['mode'] for r in rows}):
    x=[r for r in rows if r['mode']==mode]
    y=[r for r in x if 'err' in r]
    print('pose',mode,'total',len(x),'solved',len(y),'median_error_m',round(statistics.median(r['err'] for r in y),2),'covered',sum(r['covered'] for r in y),'suspect',sum(bool(r['flag']) for r in y),'warning',sum(bool(r['warning']) for r in y),'rms>15',sum(r['rms']>15 for r in y))
x=read('check-stress')
for mode in ('clean','one_shift','swap','common_bias','mixed_datum'):
    for n in (2,3,4,6,8):
        y=[r for r in x if r['mode']==mode and r['n']==n]
        print('check',mode,n,len(y),'no robust',sum(r['truth'][1] is None for r in y),'false exclusion all/robust',sum((r['truth'][0] or 0)>9 for r in y),sum((r['truth'][1] or 0)>9 for r in y),'far excluded',sum((r['far'][1] or 0)>9 for r in y),'truth first',sum(r['winner']=='true' for r in y))
x=read('spacing-sweep')
print('spacing',len(x),sum(r['ok'] for r in x))
a,b=[read('refresh-partial-'+v) for v in ('antes','despues')]
print('source hash matches',sum(u['sha']==v['sha'] for u,v in zip(a,b)))
for rows in a,b:
    print('complete',[(r['name'],r['count'],r['accepted']) for r in rows if r.get('frac')==1])
    print('partial accepted',sum(r.get('accepted',False) and r['frac']<1 for r in rows))
assert len(x)==3744 and all(r['ok'] for r in x)
assert len(read('pose-stress-after'))==len(read('pose-stress'))==600
assert len(read('check-stress'))==1500
assert len(read('survey-grid'))==2160
assert len(a)==len(b)==36
assert all(r['accepted']==(r['frac']==1) and (r['accepted'] or not r['changed']) for r in b)
