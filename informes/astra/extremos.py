# /// script
# dependencies = ["numpy", "pillow", "geographiclib", "pillow-heif"]
# ///
"""Seeded spherical differential, control swaps and subsolar sensitivity."""
import itertools,math,sys,random,json,tempfile
from pathlib import Path
from datetime import datetime,timezone,timedelta
from geographiclib.geodesic import Geodesic
sys.path[:0]=[str(Path('skills/orbis-terrae/scripts').resolve()),str(Path('tools').resolve())]
import geo,tiles,gazetteer,sun,pose,verify_tools
sphere=Geodesic(geo._R,0)
rng=random.Random(741)
for km in [1,100,500,2000,5000,9000]:
    exact=[];reverse=[];null=[0,0]
    for _ in range(1000):
        target=(rng.uniform(-80,80),rng.uniform(-180,180))
        a=rng.uniform(-180,180)
        obs=[]
        for angle in [a,a+rng.uniform(30,150)]:
            p=sphere.Direct(*target,angle,km*1000*rng.uniform(.8,1.05))
            obs.append(((p['lat2'],p['lon2']),p['azi2']+180,angle+180))
        for i,arr in enumerate((exact,reverse)):
            out=geo.intersect_rays(*[(v[0],v[1+i]) for v in obs])
            if out is None: null[i]+=1
            else: arr.append(sphere.Inverse(*target,*out[0])['s12'])
    print('distance_km',km,'max_exact_error_m',max(exact,default=None),'median_reverse_error_m',sorted(reverse)[len(reverse)//2] if reverse else None,'no_crossing',null,flush=True)
for hour in (0,6,12,18):
    t=datetime(2026,6,20,hour,tzinfo=timezone.utc)
    p=sun.subsolar_point(t)
    print('zenith',t,p,[(s,sun.sun_position(*p,t+timedelta(seconds=s))) for s in (-30,-1,0,1,30)],flush=True)
for lat in [0,45,75]:
    box=[lat,179.99,lat+.01,-179.99]
    pts=tiles.grid_points(','.join(map(str,box)),17,320,None)
    print('box',box,'cost',gazetteer.cost(box,17,320,5),'cell_count',len(pts),'centres',list(pts.values())[:3],flush=True)
with tempfile.TemporaryDirectory() as d:
    verify_tools.synth_pose_spec(Path(d))
    raw=(Path(d)/'pose_spec.json').read_text()
    for pair in [None,*itertools.combinations(range(6),2)]:
        spec=json.loads(raw)
        pts=spec['points']
        if pair:
            a,b=pair
            pts[a]['px'],pts[b]['px']=pts[b]['px'],pts[a]['px']
        try:
            r=pose.solve(spec,0,1)
            print('swap',pair,'rms_px',r.get('rms_px'),'radius',r['radius_m'],'suspect',r['leave_one_out'].get('suspect'),'camera_delta_m',round(math.hypot(*r['_params'][:2]),3),flush=True)
        except (SystemExit,ValueError) as e:
            print('rejected',pair,e,flush=True)
