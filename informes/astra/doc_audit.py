"""Static checks, with command and option vocabulary taken from captured --help."""
import re,sys,json
from pathlib import Path
src=Path('skills/orbis-terrae')
helpdir=Path('informes/astra/help')
docs=[src/'SKILL.md',*sorted((src/'references').rglob('*.md')),*sorted(Path('platforms').rglob('*.md')),*sorted(Path('casos/entrada').glob('PROMPT-*.md'))]
helps={p.stem:p.read_text() for p in helpdir.glob('*.txt')}
tops={p.stem for p in (src/'scripts').glob('[a-z]*.py')}
count=flags=links=0
for p in docs:
    data=p.read_text()
    for i,line in enumerate(re.sub(r'\\\n\s*',' ',data).splitlines(),1):
        for link in re.findall(r'\]\(([^)# ]+)',line):
            if '://' in link or link.startswith(('mailto:', '<')):continue
            links+=1
            if not (p.parent/link).exists():
                print('LINK',p,i,link)
        if p.name.startswith('PROMPT-'):
            for q in re.findall(r'`([^ `]+/(?:[^ `]+\.(?:json|py|md|jpg|jpeg|png)))`',line):
                if q.startswith(('/home/pepito/obsidian','casos/')) or '://' in q or '<' in q:continue
                if not any((d/q).exists() for d in [Path('.'),p.parent,src]): print('PATH',p,i,q)
        for m in re.finditer(r'\b([\w-]+)\.py\b([^`\n]*?)(?=\b[\w-]+\.py\b|`|$)',line):
            name,tail=m.groups()
            count+=1
            if name not in tops:
                if not (Path('tools')/(name+'.py')).exists() and not (src/'scripts'/(name+'.py')).exists(): print('SCRIPT',p,i,name)
                continue
            sub=re.match(r'\s+([a-z][a-z-]+)\b',tail)
            kids=[k for k in helps if k.startswith(name+'-')]
            key=name
            if sub and kids:
                key=name+'-'+sub.group(1)
                if key not in helps:
                    if '--' in tail or len(tail.strip().split())==1: print('SUB',p,i,key,tail.strip()[:55])
                    key=name
            allhelp=helps[name]+(''.join(helps[k] for k in kids) if key==name else helps[key])
            for flag in re.findall(r'(?<!\w)--[a-z][a-z0-9-]*',tail.split(' #')[0]):
                flags+=1
                if not re.search(re.escape(flag)+r'(?![\w-])',allhelp):
                    print('FLAG',p,i,key,flag)
print('inspected',len(docs),'documents',len(helps),'helps',count,'mentions',flags,'flags',links,'relative links')
