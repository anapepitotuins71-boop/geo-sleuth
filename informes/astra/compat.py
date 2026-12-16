"""Compile all entrypoints and tests on minimum runtime without importing optional dependencies."""
import sys
from pathlib import Path
print(sys.version)
d=Path('skills/orbis-terrae')
paths=sorted([*d.glob('scripts/*.py'),*d.glob('tests/*.py')])
fail=0
for p in paths:
    try:compile(p.read_bytes(),str(p),'exec')
    except SyntaxError as e:
        print(p.name,e.lineno,e.msg,e.text);fail+=1
print(len(paths),fail,'errors')
sys.exit(bool(fail))
