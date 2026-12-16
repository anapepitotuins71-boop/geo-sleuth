import json,sys,collections
rows=[json.loads(l) for l in open(sys.argv[1])]
print(len(rows),collections.Counter(r['status'] for r in rows))
for k in sorted(set(r['case'] for r in rows)):
    data=[r for r in rows if r['case']==k and r['status'] not in ['EXIT','WARN']]
    if data:
        print(k,' '.join(r['mode']+'='+r['status'] for r in data),data[0]['tail'][-90:].strip().replace('\n',' '))
