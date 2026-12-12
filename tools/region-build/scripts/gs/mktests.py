import sys,json
sys.path.insert(0,'/home/user/orbis-terrae/skills/orbis-terrae/scripts')
import regions
def build(cc,cases):
    pack=regions.resolve(cc)
    out=[]
    for kind,val in cases:
        r=regions.prefix_lookup(pack,kind,val)
        exp=[]
        for m in r['matches']:
            e={k:m[k] for k in('admin1','admin2') if k in m}
            exp.append(e)
        out.append({"kind":kind,"value":val,"expect":exp,"_status":r['status']})
        print(kind,repr(val),r['status'],[ (e.get('admin2') or e.get('admin1')) for e in exp])
    return out
def write(cc,out):
    for o in out: o.pop('_status',None)
    p=f"/home/user/orbis-terrae/skills/orbis-terrae/regions/{cc}/tests.json"
    s="[\n"+",\n".join(" "+json.dumps(o,ensure_ascii=False) for o in out)+"\n]\n"
    open(p,"w",encoding="utf-8").write(s)
