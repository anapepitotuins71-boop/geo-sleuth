# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Paired simulated camera control failures. Spherical near-field convention of pose.py."""
import math,sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path('skills/orbis-terrae/scripts').resolve()))
import pose
rng=np.random.default_rng(411)
for k in range(120):
    lat,lon=48,179.999
    kx,ky=pose._frame(lat)
    xyz=np.column_stack([rng.uniform(-75,75,8),rng.uniform(190,560,8),rng.uniform(-8,25,8)])
    px=np.column_stack([500+830*xyz[:,0]/xyz[:,1],375-830*(xyz[:,2]-10)/xyz[:,1]])+rng.normal(0,1.2,(8,2))
    ctrl=xyz.copy()
    ctrl[:,:2]+=rng.normal(0,1,(8,2))
    for mode in ('clean','one_shift','swap','common_bias','mixed_datum'):
        points=ctrl.copy()
        if mode=='one_shift': points[0,0]+=50
        if mode=='swap': points[[1,2]]=points[[2,1]]
        if mode=='common_bias': points[:,0]+=30
        if mode=='mixed_datum': points[::2,2]+=20
        spec=dict(image_size=[1000,750],frame='stored',init=dict(at=[lat,lon],height=10,heading=0,pitch=0,hfov=math.degrees(2*math.atan(500/830))),fix=['roll','hfov'],
                  points=[dict(name=str(i),ll=[lat+n/ky,(lon+e/kx+180)%360-180],h=h,px=xy.tolist()) for i,((e,n,h),xy) in enumerate(zip(points,px))])
        try:
            r=pose.solve(spec,0,1,pt_sigma=1)
            err=math.hypot(*r['_params'][:2])
            print(json.dumps(dict(k=k,mode=mode,err=err,rms=r['rms_px'],radius=r['radius_m'],covered=err<=r['radius_m'],flag=r['leave_one_out']['suspect'],warning=r.get('warning'))),flush=True)
        except (ValueError,SystemExit) as exc:
            print(json.dumps(dict(k=k,mode=mode,rejected=str(exc))),flush=True)
