# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pillow", "pillow-heif"]
# ///
"""Seeded conditional coverage experiment. Run with uv run tools/audit_mc.py [seed]."""
import contextlib
import io
import math
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"skills/orbis-terrae/scripts"))
import geo, measure, pose

seed = int(sys.argv[1]) if len(sys.argv)>1 else 112
rng = np.random.default_rng(seed)
N = 500
print("seed", seed)
counts = dict(ground=0, height=0, plane=0, intersect=0)
result = {}
with patch.object(measure, "save", lambda im,a,n,r: result.update(r)), patch.object(measure,"card",return_value=None), contextlib.redirect_stdout(io.StringIO()):
    for i in range(N):
        d = rng.uniform(6,45)
        h = rng.uniform(1.3,2.6)
        H = rng.uniform(1,5)
        v = 500 + rng.normal(0,3)
        foot = 500+1000*h/d+rng.normal(0,2)
        top = 500+1000*(h-H)/d+rng.normal(0,2)
        cam = measure.Cam(1500,1000,1000,h+rng.normal(0,.1),v,False)
        lo,hi = measure.uncertainty(cam,750,foot,2,3,.1)
        counts["ground"] += lo<=d<=hi
        a = SimpleNamespace(shadow_m=None, ground_plane=False, size="1500x1000", image=None,
                            focal_px=1000, distance=d, px_height=foot-top, row_sigma=2,
                            top=(750,top),bottom=(750,foot), horizon_sigma=3, vertical=True, axial=True)
        for k in ("height","plane"):
            a.ground_plane = k=="plane"
            with patch.object(measure,"build_cam",return_value=(cam,None,[],{"sigmas":{"height_m":.1}})):
                measure.cmd_height(a)
            counts[k] += result["low"]["m"]<=H<=result["high"]["m"]
        pt = rng.uniform(-60,60),rng.uniform(-170,170)
        b = rng.uniform(0,360)
        rays = []
        for az in (b,b+rng.uniform(35,145)):
            origin = geo.dest(pt,az,rng.uniform(200,1500))
            rays.append((origin,geo.bearing(origin,pt)+rng.normal()))
        q = geo.intersect_with_error(*rays,1)
        counts["intersect"] += bool(q and q["error_radius_m"] and geo.distance(q["point"],pt)<=q["error_radius_m"])
print(counts, "of", N, flush=True)
hits = 0
for i in range(N):
    pts = rng.uniform([-100,200,0],[100,700,80],(9,3))
    x,y = rng.uniform(-15,15,2)
    uv = np.column_stack((750+1000*(pts[:,0]-x)/(pts[:,1]-y),500-1000*(pts[:,2]-30)/(pts[:,1]-y)))
    uv += rng.normal(0,2,uv.shape)
    pts[:,:2] += rng.normal(0,2,(9,2))
    spec = dict(image_size=[1500,1000],init=dict(at=[0,0],height=30,hfov=math.degrees(2*math.atan(.75))),
                points=[dict(ll=[n/110540,e/111320],h=h,px=p) for (e,n,h),p in zip(pts,uv)])
    r = pose.solve(spec,50,1,pt_sigma=2)
    hits += math.dist([x,y],r["_params"][:2])<=r["radius_m"]
print("pose",hits,"of",N)
