# /// script
# dependencies = ["pillow", "pillow-heif", "numpy", "opencv-python-headless"]
# ///
"""End-to-end survey on the 2160 inputs previously measured by horizon_probe."""
from horizon_probe import scene,measure
import contextlib,io,tempfile,json,sys
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import intake
rows=[json.loads(line) for line in Path('informes/astra/horizon-antes.jsonl').read_text().splitlines()]
# Interleave positive and negative controls across resolutions.
rows.sort(key=lambda r:(r['angle'], r['noise'],r['quality'],r['width'],r['truth'],r['families']))
with tempfile.TemporaryDirectory() as d:
    p=Path(d)/'input.png'
    out=p.parent/'measure'
    for i,r in enumerate(rows):
        if len(sys.argv)>1 and i<int(sys.argv[1]):continue
        scene(r['width'],r['height'],r['truth'],r['angle'],r['noise'],r['quality'],r['families']).save(p)
        args=['measure','survey','--image',str(p),'--out-dir',str(out),'--source','phone']
        for target in ['survey.png','survey.json']:(out/target).unlink(missing_ok=True)
        with patch.object(sys,'argv',args),contextlib.redirect_stdout(io.StringIO()) as log:
            measure.main()
        m=json.loads((out/'survey.json').read_text())
        with Image.open(out/'survey.png') as im:
            assert im.size==(r['width'],r['height'])
            im.verify()
        md='\n'.join(intake._measure_lines(p.parent))
        hz=m['horizon']
        if not hz['reliable']:
            assert not m['ground_distances'] and 'no_horizon' in m['risks'] and hz['row'] is None
            assert 'ground at row' not in log.getvalue().lower() and 'Ground at row' not in md
            assert 'NOT computed' in log.getvalue() and 'NOT computed' in md
        print(json.dumps({**{k:r[k] for k in r if k not in ('vp','edge')},'i':i,'accepted':hz['reliable'],'n':len(m['ground_distances']),'row':hz['row'],'src':hz['source']}),flush=True)
