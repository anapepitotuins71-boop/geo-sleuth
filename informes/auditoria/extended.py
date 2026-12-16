"""Generate another set with a wider panorama search only on mountain roads."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
import make_blind_benchmark as m
from types import SimpleNamespace
import json

root = Path("/tmp/orbis-extra37")
key = Path("/tmp/orbis-key37.json")
if root.exists() or key.exists():
    sys.exit("Use a fresh destination")
original = m.near
def wider(lat,lon,work):
    p = original(lat,lon,work)
    if p or not any((lat,lon)==row[1:] for row in m.POOL["mountain"]):
        return p
    for radius in (1200,2500,5000):
        proc = m.run("gsv.py","near",f"{lat},{lon}","--radius",str(radius),cwd=work)
        if proc.returncode==0 and proc.stdout.strip().startswith("{"):
            return json.loads(proc.stdout)
m.near = wider
m.make(SimpleNamespace(seed=37,per_kind=6,out=root,key=key,max_snap=70))
