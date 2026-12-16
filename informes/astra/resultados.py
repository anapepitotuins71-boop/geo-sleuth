"""Reconcile command-line logs and the independent harness rerun, without pooling runs."""
from pathlib import Path
import collections,json,re
d=Path(__file__).resolve().parent
for when in ['antes','despues']:
    test=(d/f'tests-{when}.log').read_text()
    direct=dict(zip(re.findall('^tests/(test_.+?\\.py)$',test,re.M),map(int,re.findall('^Ran (\\d+) tests?',test,re.M))))
    print(when,'direct',len(direct),sum(direct.values()),'OK',len(re.findall('^OK',test,re.M)))
    assert 'FAILED' not in test and len(re.findall('^OK',test,re.M))==len(direct)
    result=json.loads((d/when/'verificacion.json').read_text())
    suite={r["file"]:r['tests'] for r in result['unit_tests']}
    print('harness suite',len(suite),sum(n or 0 for n in suite.values()),'same as direct',direct==suite)
    print('failed tests',[r['file'] for r in result['unit_tests'] if not r['ok']])
    print('tools',dict(collections.Counter(r['status'] for r in result['results'])))
    for r in result['results']:
        if r['status']!='OK' or 'passed on' in r.get('note',''):
            print(' ',r['id'],r['status'],r.get('note','')[:140])
    print('lint', (d/f'lint-{when}.log').read_text()[-210:])
    print('packs', (d/f'packs-{when}.log').read_text()[-140:])
    if when=='antes':original=direct
    else:
        print('test deltas',[(k,v-original.get(k,0)) for k,v in direct.items() if v!=original.get(k,0)])
        print('lost',set(original)-set(direct))
def rows(k):
    return [json.loads(x) for x in (d/(k+'.jsonl')).read_text().splitlines()]
x={ (r['case'],r['mode']):r for r in rows('matriz-final')}
print('paired injections',collections.Counter((r['status'],x[r['case'],r['mode']]['status']) for r in rows('matriz-base')))
for k in ('transport-red','transport-final'):
    a=rows(k)
    print(k,len(a),sum(r['accepted']==r['expected'] for r in a))
for k in ('browser-antes','browser-final'):
    a=rows(k)
    print(k,len(a),sum(r['ok'] for r in a))
print('repro cases',sum(l.startswith('OK') for l in (d/'repro-validated.log').read_text().splitlines()))
print('help',len(rows('helps')),sum(r['rc']==0 for r in rows('helps')))
