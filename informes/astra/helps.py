# /// script
# dependencies = ["pillow","numpy","pillow-heif","tzdata","opencv-python-headless","pyyaml"]
# ///
"""Capture help from actual parsers, without loading model weights."""
import sys, subprocess, re,json,os
from pathlib import Path
src=Path('skills/orbis-terrae/scripts')
dest=Path('informes/astra/help')
dest.mkdir(exist_ok=True)
os.environ['OPENBLAS_NUM_THREADS']='1'
def capture(p,sub=None):
    cmd=[sys.executable,str(p)]+([sub] if sub else [])+['--help']
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=40)
    body=r.stdout+r.stderr
    (dest/(p.stem+('-'+sub if sub else '')+'.txt')).write_text(body)
    print(json.dumps(dict(command=cmd[1:],rc=r.returncode,chars=len(body),tail=body[-100:] if r.returncode else '')),flush=True)
    return body
for p in sorted(src.glob('[a-z]*.py')):
    main=capture(p)
    for subs in re.findall(r'^  \{([a-z0-9,-]+,[a-z0-9,-]+)\}', main, re.M):
        for sub in subs.split(','):
            capture(p,sub)
