# /// script
# dependencies = ["pillow", "pillow-heif", "numpy", "opencv-python-headless"]
# ///
"""Measure line and VP agreement on known synthetic scenes. No case photos."""
import itertools,sys,io,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path("skills/orbis-terrae/scripts").resolve()))
import measure
def scene(w,h,row,tilt,noise,quality,families):
    y,x=np.indices((h,w))
    a=np.where(y<row+(x-w/2)*math.tan(math.radians(tilt)),217,83)
    if noise:
        a=np.clip(a+np.random.default_rng(42).normal(0,noise,a.shape),0,255)
    im=Image.fromarray(a.astype('uint8'))
    d=ImageDraw.Draw(im)
    for side in (-1,1)[:families]:
        vx=w/2+side*.8*w
        vy=row+side*.8*w*math.tan(math.radians(tilt))
        for t in (.1,.3,.5,.7,.9):
            x0=w*t
            d.line((x0,h,.45*x0+.55*vx,.45*h+.55*vy),fill=38,width=3)
    if quality:
        stream=io.BytesIO()
        im.save(stream,format="JPEG",quality=quality)
        im=Image.open(stream)
    return im

def run(w,h,frac,angle,noise,q,n):
    row=frac*h
    im=scene(w,h,row,angle,noise,q,n)
    edge=measure._auto_horizon(im)
    vp=measure._auto_vanishing(im)
    print(json.dumps(dict(width=w,height=h,truth=row,angle=angle,noise=noise,quality=q,families=n,edge=edge,vp=vp)),flush=True)
if __name__=="__main__":
    for n in (2,1,0):
        for (w,h),frac,angle,noise,q in itertools.product([(1000,800),(640,480),(480,720),(1600,900)],[.5,.3,.65,.15,.85],[0,-3,6,11],[0,4,12],[0,90,50]):
            run(w,h,frac,angle,noise,q,n)
