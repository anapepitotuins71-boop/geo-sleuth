"""Stress outside conditional noise model. No tuning on this set."""
import math,random,sys
from pathlib import Path
sys.path.insert(0,str(Path("skills/orbis-terrae/scripts").resolve()))
import geo,measure
r=random.Random(222)
for bias in (0,15,40):
    hits=0
    for _ in range(500):
        d=r.uniform(6,45)
        h=r.uniform(1.3,2.6)
        cam=measure.Cam(1500,1000,1000,h+r.gauss(0,.1),500+bias+r.gauss(0,3),False)
        low,high=measure.uncertainty(cam,750,500+1000*h/d+r.gauss(0,2),2,3,.1)
        hits+=low<=d<=high
    print("ground bias px",bias,"hits",hits,"/ 500")
for sigma in (1,.1,.01):
    hits=0
    for _ in range(500):
        p=r.uniform(-60,60),r.uniform(-170,170)
        b=r.uniform(0,360)
        rays=[]
        for a in (b,b+r.uniform(35,145)):
            q=geo.dest(p,a,r.uniform(200,1500))
            rays.append((q,geo.bearing(q,p)+r.gauss(0,sigma)))
        result=geo.intersect_with_error(*rays,sigma)
        hits+=bool(result and result["error_radius_m"] and geo.distance(result["point"],p)<=result["error_radius_m"])
    print("intersect sigma deg",sigma,"hits",hits,"/ 500")
