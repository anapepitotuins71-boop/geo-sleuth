"""Network control: parse official script feeds into a TEMPORARY copy, then replay prefixes."""
import sys,hashlib,shutil,tempfile,io,json,contextlib
from pathlib import Path
d=Path(__file__).resolve().parents[2]/'skills/orbis-terrae'
sys.path.insert(0,str(d/'scripts'))
import refresh
with tempfile.TemporaryDirectory() as tmp:
    refresh.HERE=Path(tmp)/'scripts'
    refresh.DATA=Path(tmp)/'data'
    refresh.CN=Path(tmp)/'cn'
    refresh.DATA.mkdir()
    refresh.CN.mkdir()
    for name,urls in refresh.SOURCES.items():
        dest=(refresh.CN if name.startswith('cn/') else refresh.DATA)/(name.split('/')[-1]+'.json')
        source=(d/'regions/cn/data' if name.startswith('cn/') else d/'data')/dest.name
        shutil.copyfile(source,dest)
        init=dest.read_bytes()
        meta=json.loads(init)['_meta']
        old=meta['count']
        try:full=refresh._fetch(urls[0],None)
        except (SystemExit,Exception) as exc:
            print(json.dumps(dict(name=name,error=str(exc))),flush=True)
            continue
        sha=hashlib.sha256(full.encode()).hexdigest()
        for frac in [1.0,0.1,0.25,0.50,0.75,0.95]:
            dest.write_bytes(init)
            reason=None
            log=io.StringIO()
            try:
                with contextlib.redirect_stderr(log),contextlib.redirect_stdout(log):
                    refresh.refresh(name,full[:int(len(full)*frac)])
            except (SystemExit,Exception) as exc:
                reason=str(exc)[:180]
            changed=init!=dest.read_bytes()
            count=json.loads(dest.read_bytes())['_meta']['count']
            print(json.dumps(dict(name=name,sha=sha,frac=frac,accepted=not reason,old=old,count=count,changed=changed,error=reason,note=log.getvalue()[:150])),flush=True)
        dest.write_bytes(init)
