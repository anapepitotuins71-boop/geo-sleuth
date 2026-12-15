"""Measure closure through the command parser and through project/rays."""
from pathlib import Path
import tempfile
import json
import random
import math
import subprocess
import sys
import numpy as np
scripts = Path('skills/orbis-terrae/scripts').resolve()
sys.path.insert(0,str(scripts))
import geo, measure, pose

rng=random.Random(67)
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    (root/"map.json").write_text(json.dumps(dict(zoom=14,origin_tile=[8000,6000])))
    cmd=[sys.executable,str(scripts/"tiles.py"),"px2ll","map.jpg","--crop","100,150","--scale","0.5","--out","points.json"]
    truth=[]
    for i in range(60):
        x,y=rng.uniform(0,320),rng.uniform(0,230)
        cmd+=["--px",f"{x},{y}"]
        truth.append(geo.px2ll(14,8000*256+100+x*2,6000*256+150+y*2))
    subprocess.run(cmd,cwd=root,check=True,stdout=subprocess.DEVNULL)
    got=json.loads((root/"points.json").read_text())
    assert len(got)==60
    err=max(geo.distance(p,got[f"p{i}"]) for i,p in enumerate(truth,1))
    print("tiles px2ll 60 max m",err)
    assert err<1
for d in ("gcj","bd","bdmc"):
    e=[]
    for i in range(60):
        p=rng.uniform(23,45),rng.uniform(100,123)
        e.append(geo.distance(p,geo.convert(*geo.convert(*p,"wgs",d),d,"wgs")))
    print(d,len(e),max(e))
    assert max(e)<1
errs=[]
for _ in range(100):
    pitch,roll,yaw=rng.uniform(-15,15),rng.uniform(-20,20),rng.uniform(-180,180)
    a=math.radians(yaw+rng.uniform(-20,20))
    d=rng.uniform(10,250)
    pt=[d*math.sin(a),d*math.cos(a),0]
    uv,z=pose.project([0,0,2,yaw,pitch,roll,900],np.array([pt]),1400,900)
    rr=math.radians(roll)
    cam=measure.Cam(1400,900,900,2,450+900*math.tan(math.radians(pitch))/math.cos(rr),False,roll=rr)
    g=measure.ground_point(cam,*uv[0])
    b=math.radians(yaw+g["bearing_deg"])
    errs.append(math.dist(pt[:2],[g["dist"]*math.sin(b),g["dist"]*math.cos(b)]))
print("pose 100 max m",max(errs))
assert max(errs)<1
