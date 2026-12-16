"""Probe false horizons with controlled raster inputs. Run from repository root."""
from pathlib import Path
import subprocess
import tempfile
import json
import numpy as np
from PIL import Image
script = Path("skills/orbis-terrae/scripts/measure.py").resolve()
with tempfile.TemporaryDirectory() as t:
    for label,row in (("blank",None),("toolbar",55),("footer",520),("open",300),("wall",240),("night",300),("tilted",280)):
        y,x = np.indices((600,800))
        g = np.full(y.shape,24,dtype=np.uint8)
        if row:
            g[y < row+(x-400)*(.05 if label=="tilted" else 0)] = 26 if label=="night" else 220
        im = Path(t)/"test.png"
        Image.fromarray(g).save(im)
        subprocess.run(["uv","run",str(script),"survey","--image",str(im),"--height","2","--hfov","90","--flat","--out-dir",t],stdout=subprocess.DEVNULL,check=True)
        s = json.loads((Path(t)/"survey.json").read_text())
        rows = s["ground_distances"]
        print(label,s["horizon"],len(rows))
        if label=="open":
            assert rows and abs(s["horizon"]["row"]-300)<5
            for point in rows:
                truth = 800/(point["row"]-300)
                assert point["low"]["m"]<=truth<=point["high"]["m"]
        elif label in ("blank","toolbar","footer","night"):
            assert not rows
