# /// script
# dependencies = ["numpy", "pillow"]
# ///
"""Camera discrimination experiment, independent pinhole projection and shared survey noise.
One trial holds the image and control positions fixed while the number of labels grows.
"""
from pathlib import Path
import math, json, sys, itertools
import numpy as np
sys.path.insert(0,str(Path('skills/orbis-terrae/scripts').resolve()))
import pose

def trial(i):
    rng=np.random.default_rng(i+1438)
    lat,lon=([40,68,-31][i%3],[-3,179.99985,-179.99985][i%3])
    kx,ky=pose._frame(lat)
    xyz=np.column_stack([rng.uniform(-95,95,8),rng.uniform(190,540,8),rng.uniform(-5,25,8)])
    height=[12.,100.][i%2]
    px=np.column_stack([500+830*xyz[:,0]/xyz[:,1],375-830*(xyz[:,2]-height)/xyz[:,1]])+rng.normal(0,1.5,(8,2))
    ctrl=xyz.copy()
    ctrl[:,:2]+=rng.normal(0,1.5,(8,2))
    def ll(e,n):return [lat+n/ky,(lon+e/kx+180)%360-180]
    for mode in ('clean','one_shift','swap','common_bias','mixed_datum'):
        points=ctrl.copy()
        if mode=='one_shift': points[0,0]+=50
        if mode=='swap': points[[0,1]]=points[[1,0]]
        if mode=='common_bias': points[:,0]+=30
        if mode=='mixed_datum': points[::2,2]+=20
        for npoints in (2,3,4,6,8):
            spec=dict(image_size=[1000,750],frame='stored',init=dict(at=[lat,lon],height=height,heading=0,pitch=0,hfov=math.degrees(2*math.atan(500/830))),fix=['roll','hfov'],
                      points=[dict(name=str(j),ll=ll(e,n),h=h,px=xy.tolist()) for j,((e,n,h),xy) in enumerate(zip(points,px))][:npoints])
            r=pose.check(spec,{'true':ll(0,0),'east':ll(30,0),'far':ll(120,0)},5)
            json.dumps(r,allow_nan=False)
            def scores(name):
                return [r[name][k] for k in ('delta_chi2','robust_delta_chi2','robust_by')]
            print(json.dumps(dict(k=i,mode=mode,n=npoints,lat=lat,h=height,truth=scores('true'),east=scores('east'),far=scores('far'),winner=next(iter(r)))),flush=True)
for i in range(60):
    trial(i)
