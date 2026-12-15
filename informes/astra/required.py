"""Look for incomplete executable examples by inspecting argparse's usage on full lines."""
from pathlib import Path
import re
d=Path('informes/astra')
files={p.stem:p.read_text() for p in (d/'help').glob('*.txt')}
n=0
for p in [Path('skills/orbis-terrae/SKILL.md'), *Path('skills/orbis-terrae/references').rglob('*.md'), *Path('platforms').rglob('*.md'), *Path('casos/entrada').glob('PROMPT-*.md')]:
    lines=re.sub(r'\\\n\s*',' ',p.read_text()).splitlines()
    for i,line in enumerate(lines,1):
        m=re.match(r"""^\s*(?:uv run |python3? ).*?\b(\w+)\.py["']?\s+(\S+)(.*)""",line)
        if not m:continue
        name,sub,rest=m.groups()
        key=name+'-'+sub if name+'-'+sub in files else name
        if key not in files:continue
        usage=files[key].split('\n\n')[0]
        required=re.findall(r'--[a-z][a-z-]+',re.sub(r'\[[^\]]+\]|\([^)]*\)','',usage))
        n+=1
        missing=[f for f in required if f not in line]
        if missing:print(p,i,missing,line[:150])
print('Checked',n,'command examples')
