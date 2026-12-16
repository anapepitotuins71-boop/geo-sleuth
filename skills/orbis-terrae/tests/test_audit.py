# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow", "numpy", "astral==3.2", "geographiclib==2.1"]
# ///
import contextlib
from datetime import datetime, timezone
import io
import json
import math
from pathlib import Path
import random
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np
from geographiclib.geodesic import Geodesic
from astral import Observer
from astral.sun import azimuth, elevation
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
import board, geo, gsv, measure, pose, sun, terrain, tiles


class Geometry(unittest.TestCase):
    def test_exact(self):
        r = random.Random(64)
        errors = []
        sphere = Geodesic(6371008.8, 0)
        for _ in range(100):
            p = r.uniform(-88,88), r.uniform(-180,180)
            a, d = r.uniform(0,360), r.uniform(100,50000)
            q = geo.dest(p,a,d)
            exact = sphere.Direct(*p,a,d)
            self.assertLess(math.dist(q,(exact["lat2"],exact["lon2"])),1e-8)
            self.assertAlmostEqual(geo.distance(p,q),d,5)
            self.assertAlmostEqual(geo.bearing(p,q),a,6)
            inv = Geodesic.WGS84.Inverse(*p,*q)
            ell = Geodesic.WGS84.Direct(*p,a,d)
            errors.append((abs(inv["s12"]/d-1),sun._ang_diff(inv["azi1"],a),
                           geo.distance(q,(ell["lat2"],ell["lon2"]))/d))
        print("WGS84 maxima (relative, degrees, relative)",np.max(errors,axis=0))
        self.assertTrue(np.all(np.max(errors,axis=0)<[.006,.25,.006]))

    def test_solar(self):
        errors = []
        for m in range(1,13):
            for lat in (-89,-65,-30,0,30,65,89):
                for h in (1,7,13,19):
                    t = datetime(2025,m,15,h,15,tzinfo=timezone.utc)
                    o = Observer(lat,17)
                    a,e = sun.sun_position(lat,17,t,False)
                    errors.append((sun._ang_diff(a,azimuth(o,t)),abs(e-elevation(o,t,False))))
                    opposite = t.replace(month=(m+5)%12+1)
                    self.assertLess(abs(e-sun.sun_position(-lat,17,opposite,False)[1]),9)
        print("Astral maxima",np.max(errors,axis=0))
        self.assertLess(np.max(errors),.02)
        self.assertEqual(sun._to_utc("2025-01-01T01:00+01:00",None).hour,0)
        self.assertEqual(sun._ang_diff(359,1),2)
        for h in (-.575,5,85):
            self.assertNotEqual(sun._refraction(h),sun._refraction(h+1e-9))

    def test_projection(self):
        r = random.Random(8)
        for _ in range(35):
            yaw,pitch,roll = r.uniform(-100,100),r.uniform(-12,12),r.uniform(-15,15)
            b = r.uniform(-20,20)
            f = 735
            row = 350+f*math.tan(math.radians(pitch))/math.cos(math.radians(roll))
            cam = measure.Cam(1100,700,f,2,row,False,roll=math.radians(roll))
            def project(y):
                a = math.radians(y+b)
                uv,z = pose.project([0,0,2,y,pitch,roll,f],np.array([[30*math.sin(a),30*math.cos(a),0]]),1100,700)
                self.assertGreater(z[0],0)
                return uv[0]
            u,v = project(yaw)
            np.testing.assert_allclose(project(yaw+71),[u,v],atol=1e-8)
            g = measure.ground_point(cam,u,v)
            self.assertAlmostEqual(g["bearing_deg"],b)
            self.assertAlmostEqual(g["dist"],30)
            flipped = measure.replace(cam,roll=-cam.roll)
            self.assertAlmostEqual(measure.ground_point(flipped,1100-u,v)["bearing_deg"],-b)
            scaled = measure.replace(cam,W=2200,H=1400,f=2*f,v0=2*row)
            np.testing.assert_allclose(measure.pixel_rays(cam,u,v),measure.pixel_rays(scaled,2*u,2*v))
        self.assertTrue(np.isnan(pose.project([0,0,0,0,0,0,1],np.array([[0,.001,0]]),10,10)[0]).all())

    def test_map(self):
        r = random.Random(42)
        mosaic = tiles.Mosaic.__new__(tiles.Mosaic)
        mosaic.z,mosaic.ox,mosaic.oy = 15,21,32
        for _ in range(60):
            p = r.uniform(23,45),r.uniform(100,123)
            for dst in ("gcj","bd","bdmc"):
                q = geo.convert(*geo.convert(*p,"wgs",dst),dst,"wgs")
                self.assertLess(geo.distance(p,q),1)
            px = mosaic.to_px(*p)
            np.testing.assert_allclose(px,np.array(geo.ll2px(15,*p))-[5376,8192],atol=1e-7,rtol=0)
            self.assertLess(geo.distance(p,mosaic.to_ll(*px)),.01)
        for p in [(3.86,110),(53.55,110),(40,73.66),(40,135.05)]:
            self.assertTrue(geo._out_of_china(*p))
        grid = tiles.grid_points("40,2,40.01,2.01",18,320,None)
        step = 156543.03392*math.cos(math.radians(40.005))/2**18*288
        self.assertEqual(len(grid),math.ceil(1105.74/step)*math.ceil(1113.2*math.cos(math.radians(40.005))/step))
        self.assertEqual(grid["r02c03"],[round(40.01-2.5*step/110574,6),round(2+3.5*step/(111320*math.cos(math.radians(40.005))),6)])
        self.assertEqual(tiles.grid_points("40,2,40.00001,2.00001",18,320,100),{"r00c00":[40.000005,2.000005]})

    def test_board(self):
        p = 41,-3
        bb = board._bbox_around(*p,500)
        self.assertEqual(bb,[round(41-500/110574,6),round(-3-500/(111320*math.cos(math.radians(41))),6),
                             round(41+500/110574,6),round(-3+500/(111320*math.cos(math.radians(41))),6)])
        c = dict(bbox=bb)
        for lat in bb[::2]:
            for lon in bb[1::2]:
                self.assertTrue(board._inside(c,lat,lon,0))
        self.assertTrue(board._inside(c,bb[2]+.0001,-3,20))
        self.assertFalse(board._inside(c,bb[2]+.0002,-3,20))
        self.assertAlmostEqual(board._cov_span_m(p,(42,1)),math.hypot(110540,445280*math.cos(math.radians(41.5))))

    def test_curvature(self):
        flat = SimpleNamespace(sample=lambda lat,lon: np.zeros_like(lat))
        a,d = terrain.cast(flat,(43,-2),5,np.array([15,80]),50000,n=12)
        self.assertAlmostEqual(d[0],40)
        self.assertAlmostEqual(d[-1],50000)
        expected = .87*d*d/(2*6371008.8)
        np.testing.assert_allclose(a[0],np.degrees(np.arctan2(-5-expected,d)))
        np.testing.assert_allclose([geo._drop_m(x) for x in d],expected)
        lat,lon = terrain._dest_np(43,-2,np.array([15,80]),d)
        for j,b in enumerate((15,80)):
            np.testing.assert_allclose(np.column_stack((lat[j],lon[j])),[geo.dest((43,-2),b,x) for x in d],atol=1e-10,rtol=0)
        cam = measure.Cam(1000,700,780,200,350,True)
        self.assertAlmostEqual(cam.dip,math.acos(1/(1+200*.87/6371008.8)),7)
        self.assertAlmostEqual(measure.theta_of_range(12000,200,True),math.atan2(200+12000**2*.87/12742017.6,12000),5)


class Regression(unittest.TestCase):
    def test_precise_intersection(self):
        for target in ((45,2),(-62,179.999),(78,-23)):
            a,b = geo.dest(target,15,1200),geo.dest(target,98,950)
            result = geo.intersect_with_error((a,geo.bearing(a,target)),(b,geo.bearing(b,target)),.01)
            self.assertLess(geo.distance(result["point"],target),.02)
            self.assertLess(result["error_radius_m"],.7)
        self.assertIsNone(geo.intersect_rays(((0,0),270),((1,1),180)))
        self.assertIsNone(geo.intersect_rays(((0,0),0),((0,1),0)))

    def test_reverse_services(self):
        import revimg
        with tempfile.TemporaryDirectory() as t,patch.object(sys,"argv",["revimg","--query","test","--out-dir",t]),contextlib.redirect_stdout(io.StringIO()):
            for replies in ([],[dict(query="test",engine="bing",error="503")]):
                with patch.object(revimg,"run",return_value=replies), self.assertRaises(SystemExit) as exc:
                    revimg.main()
                self.assertNotEqual(exc.exception.code,0)

    def test_sanity_off_axis(self):
        record = {"_params":[0,0,10,0,0,0,1000],"_frame":dict(image_size=[1200,800],lat0=0,lon0=0)}
        lines = pose.sanity(record,[dict(ll=[100/110540,50/111320],px=[1100,500])])
        self.assertIn("off by 0 px", lines[-1])

    def test_pose_dateline(self):
        record = {"_params":[0,0,0,90,0,0,1000],"_frame":dict(image_size=[1200,800],lat0=0,lon0=179.999)}
        lines = pose.sanity(record,[dict(ll=[0,-179.999])])
        self.assertIn("223 m",lines[-1])

    def test_unobservable_pose(self):
        spec = dict(image_size=[1200,800],init=dict(at=[0,0]),points=[dict(ll=[.002,.001],px=[700,300])]*5)
        with self.assertRaisesRegex(SystemExit,"[Dd]egenerate"):
            pose.solve(spec,50,1)

    def test_ui_strip(self):
        for row in (55,520):
            img = np.full((600,800),24,dtype=np.uint8)
            img[:row] = 220
            candidate = measure._auto_horizon(Image.fromarray(img))
            self.assertFalse(candidate.get("found"),candidate)

    def test_no_pass_without_candidates(self):
        with tempfile.TemporaryDirectory() as t,contextlib.redirect_stdout(io.StringIO()) as output:
            b = Path(t)/"b.json"
            b.write_text(json.dumps(dict(candidates={},clues={},evidence=[],falsify={})))
            board.cmd_check(SimpleNamespace(prior_by="none"),b)
            self.assertNotIn("Result: pass",output.getvalue())

    def test_baidu_lookup(self):
        import baidu_pano
        with patch.object(baidu_pano,"_get",return_value=b"<html>blocked"):
            with self.assertRaises(RuntimeError):
                baidu_pano.near_bdmc(1,2)

    def test_baidu_image(self):
        import baidu_pano
        with tempfile.TemporaryDirectory() as t,patch.object(baidu_pano,"_get",side_effect=TimeoutError()):
            with patch.object(sys,"argv",["baidu","--cache",t,"render","x","--heading","0","--out",t+"/bad.jpg"]):
                with self.assertRaises(RuntimeError):
                    baidu_pano.main()
            with self.assertRaises(RuntimeError):
                baidu_pano.sheet([dict(id="x",heading=0)],Path(t)/"bad.jpg")

    def test_poi_service(self):
        import poi
        with patch.object(poi,"_curl",return_value="{}"),patch.object(sys,"argv",["poi","name","--sources","osm"]):
            with self.assertRaises(RuntimeError):
                poi.main()

    def test_bad_radius(self):
        with tempfile.TemporaryDirectory() as t,contextlib.redirect_stdout(io.StringIO()):
            path = Path(t)/"board.json"
            out = Path(t)/"result.json"
            path.write_text(json.dumps(dict(candidates={},clues={},evidence=[],falsify={})))
            out.write_text(json.dumps(dict(lat=42,lon=0,radius_m=-1,confidence="alta")))
            board.cmd_report(SimpleNamespace(prior_by="uniform",merge=str(out)),path)
            self.assertIn("invalid coordinates or radius",json.loads(out.read_text())["board"]["blockers"])


    def test_numeric_boundaries(self):
        self.assertAlmostEqual(geo._enu((41.01,3.02),(41,3))[1],1105.4,6)
        self.assertAlmostEqual(geo._enu((41,3.01),(41,3))[0],1113.2*math.cos(math.radians(41)),6)
        self.assertEqual(pose._frame(60),(111320*math.cos(math.radians(60)),110540))
        base = datetime(2025,5,5,11,tzinfo=timezone.utc)
        self.assertLess(sun.sun_position(35,0,base)[0],sun.sun_position(35,0,base.replace(microsecond=800000))[0])
        from astral.sun import refraction_at_zenith
        for h in (6,20,1,4):
            self.assertAlmostEqual(sun._refraction(h),refraction_at_zenith(90-h),10)
        h = -.575
        self.assertAlmostEqual(sun._refraction(h),-20.772/math.tan(math.radians(h))/3600,10)
        self.assertAlmostEqual(measure.ground_point(measure.Cam(800,600,400,2,300,False),500,400)["lateral"],2)
        def sample(lat,lon):
            self.assertAlmostEqual(lon[0,0],-2)
            return np.zeros_like(lat)
        ang,d = terrain.cast(SimpleNamespace(sample=sample),(43,-2),0,np.array([0]),50000,n=2)
        self.assertAlmostEqual(ang[0,-1],-math.degrees(math.atan(50000*.87/12742017.6)),11)
        grid = tiles.grid_points("-0.5,0,0.5,1",18,320,111320)
        self.assertEqual(len(grid),1)
        self.assertEqual(len(tiles.grid_points("0,0,1,0.1",18,320,110574)),1)
        for lat in (12,40,65):
            dx = 10000/(111320*math.cos(math.radians(lat)))
            self.assertEqual(board._bbox_around(lat,10,10000)[3],round(10+dx,6))
            box = dict(bbox=[0,0,80,10])
            self.assertTrue(board._inside(box,lat,10+dx,10000))
            self.assertFalse(board._inside(box,lat,10+dx+1e-8,10000))
            cells = tiles.grid_points(f"{lat-0.01},0,{lat+0.01},2",18,320,10000)
            self.assertEqual(cells["r00c03"][1],round(3.5*dx,6))

    def test_plane_interval(self):
        with tempfile.TemporaryDirectory() as t,contextlib.redirect_stdout(io.StringIO()):
            args = ["measure","height","--ground-plane","--size","800x600","--height","2","--horizon-row","300",
                    "--top","400,300","--bottom","400,500","--out",t+"/h.png"]
            with patch.object(sys,"argv",args+["--json",t+"/h.json"]):
                measure.main()
            r = json.loads(Path(t+"/h.json").read_text())
            self.assertGreaterEqual(r["high"]["m"],2.20)

    def test_supported_risk(self):
        with tempfile.TemporaryDirectory() as t,contextlib.redirect_stdout(io.StringIO()):
            path = Path(t)/"board.json"
            out = Path(t)/"result.json"
            clues = {}
            ev = []
            for name in ("sign","geometry"):
                f = Path(t)/name
                f.write_text(name)
                clues[name] = dict(text=name,status="computed",file=str(f),used=True)
                ev.append(dict(candidate="A",clue=name,lr=10,why=name,file=str(f)))
            b = dict(candidates={"A":dict(level="point",bbox=[41,-1,43,1])},clues=clues,evidence=ev,falsify={"A":["compare facade"]})
            for risk in [None,"replica","homonym","gps","mirror","synthetic","screenshot","zoom","night","hemisphere","no_horizon","clock","crop","backlight"]:
                path.write_text(json.dumps(b))
                if risk:
                    with patch.object(sys,"argv",["board","--board",str(path),"check","--risk",risk]):
                        board.main()
                out.write_text(json.dumps(dict(lat=42,lon=0,radius_m=30,confidence="media")))
                board.cmd_report(SimpleNamespace(prior_by="uniform",merge=str(out)),path)
                data = json.loads(out.read_text())
                self.assertEqual(data["lat"],None if risk else 42)
                if risk:
                    self.assertIn(risk,data["board"]["blockers"])


    def test_date_line(self):
        self.assertLess(abs(geo.dest((0,179.999),90,500)[1]),180)
        self.assertLess(abs(geo._enu((0,-179.999),(0,179.999))[0]),225)
        self.assertLess(board._cov_span_m((0,-179.999),(0,179.999)),225)

    def test_roll(self):
        record = {"_params":[0,0,0,0,20,30,1000],"_frame":dict(image_size=[1200,800],lat0=0,lon0=0)}
        self.assertIn("row 820 ",pose.sanity(record,[],820)[0])
        self.assertIn("20.0°",pose.sanity(record,[],820)[1].split("should be")[1].split("(")[0])

    def test_failed_render(self):
        with tempfile.TemporaryDirectory() as t, patch.object(gsv,"_curl",side_effect=OSError("disk full")), patch.object(sys,"argv",["gsv","render","bad","--heading","0","--cache",t,"--out",t+"/bad.jpg"]):
            with self.assertRaises(RuntimeError):
                gsv.main()

    def test_empty_tiles(self):
        with tempfile.TemporaryDirectory() as t, patch.object(tiles,"_get",return_value=False):
            with self.assertRaises(RuntimeError):
                tiles.sheet({"a":[41,2]},16,100,1,Path(t)/"a.jpg","google",None,Path(t))

    def test_single_direction(self):
        with tempfile.TemporaryDirectory() as t:
            Image.new("RGB",(800,600)).save(t+"/im.png")
            vp = dict(found=True,plausible=True,vps=[dict(agreement=.75)],row=250,roll_deg=0,two_points=False)
            with patch.object(measure,"_auto_vanishing",return_value=vp),patch.object(sys,"argv",["measure","survey","--image",t+"/im.png","--out-dir",t]),contextlib.redirect_stdout(io.StringIO()):
                measure.main()
            self.assertEqual(json.loads(Path(t+"/survey.json").read_text())["ground_distances"],[])

    def test_intervals(self):
        q = geo.intersect_with_error(((0,0),0),((.01,-.01),90),1)
        self.assertGreater(q["error_radius_m"],43)
        cam = measure.Cam(1000,800,1000,2,400,False)
        lo,hi = measure.uncertainty(cam,500,700,0,0,.1)
        self.assertGreater(hi-lo,1.2)

    def test_risks(self):
        with tempfile.TemporaryDirectory() as t:
            b = Path(t)/"b.json"
            out = Path(t)/"out.json"
            for risk in "mirror replica homonym synthetic screenshot crop zoom night backlight hemisphere no_horizon clock gps".split():
                b.write_text(json.dumps(dict(candidates={},clues={},evidence=[],falsify={},risks=[risk])))
                out.write_text(json.dumps(dict(lat=42,lon=0,radius_m=30,confidence="alta")))
                with contextlib.redirect_stdout(io.StringIO()):
                    board.cmd_report(SimpleNamespace(prior_by="uniform",merge=str(out)),b)
                data = json.loads(out.read_text())
                self.assertIsNone(data["lat"])
                self.assertIn(risk,data["board"]["blockers"])


if __name__ == "__main__":
    unittest.main()
