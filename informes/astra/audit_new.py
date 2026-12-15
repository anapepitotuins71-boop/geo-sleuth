# /// script
# dependencies = ["pillow", "numpy", "tzdata", "pillow-heif"]
# ///
"""Differential checks against independent connected components, shifts and time-zone transitions."""
from pathlib import Path
import tempfile,sys,json,random,itertools,math,io,contextlib
from datetime import datetime,timezone,timedelta
from zoneinfo import ZoneInfo
from unittest.mock import patch
from PIL import Image,TiffImagePlugin
sys.path.insert(0,str(Path('skills/orbis-terrae/scripts').resolve()))
import board,exif,osm,sun
rng=random.Random(8261)
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp)
    files=[]
    for i in range(12):
        f=d/f'crop{i}'
        f.write_bytes(f'origin{i//2}'.encode())
        files.append(str(f))
    for trial in range(1200):
        clues,ev,labels={},[],{}
        for j in range(10):
            i=rng.randrange(12)
            name=f'K{j}'
            labels[name]={f'bytes:{i//2}'}
            cl=dict(file=files[i],status='read',kind='text')
            for tag in ('origin','group'):
                if rng.random()<.35:
                    cl[tag]=str(rng.randrange(6))
                    labels[name].add(tag+':'+cl[tag])
            clues[name]=cl
            ev.append(dict(candidate='A',clue=name,lr=rng.uniform(1,10)))
        b=dict(candidates={'A':{'level':'point'}},clues=clues,evidence=ev,falsify={'A':['test']})
        expected=[]
        while labels:
            k,s=labels.popitem()
            part={k}
            new=True
            while new:
                new=False
                for j,u in list(labels.items()):
                    if s & u:
                        s |= u
                        part.add(j)
                        del labels[j]
                        new=True
            expected.append(max(e['lr'] for e in ev if e['clue'] in part))
        for order in (ev,list(reversed(ev))):
            b['evidence']=order
            row,=board._scores(b,'point','none')
            assert row['n_ev']==len(expected)
            assert math.isclose(math.exp(row['logit']),math.prod(expected),rel_tol=1e-10)
            assert bool(board._blockers(b,[row],[row]))==(len(expected)<2)
    print('1200 connected-components cases x two orders: count, product and release matched')
    # Write then reopen actual GPS metadata. Check dates near both European DST transitions.
    n=0
    for start in [datetime(2026,3,29,tzinfo=timezone.utc),datetime(2026,10,25,tzinfo=timezone.utc)]:
        for i in range(-24,48):
            instant=start+timedelta(minutes=i*10)
            local=instant.astimezone(ZoneInfo('Europe/Madrid'))
            off=local.strftime('%z')
            tags=Image.Exif()
            tags[0x8769]={36867:local.strftime('%Y:%m:%d %H:%M:%S'),36881:off[:3]+':'+off[3:]}
            q=TiffImagePlugin.IFDRational
            tags[0x8825]={1:'N',2:(q(40),q(25),q(0)),3:'W',4:(q(3),q(42),q(0))}
            path=d/'gps.jpg'
            Image.new('RGB',(90,60),'red').save(path,exif=tags)
            data=exif.read(path)
            assert datetime.fromisoformat(data['capture']['utc'])==instant,data
            result=exif.consistency(data)
            assert 'gps_offset' in result['checked'] and not result['issues'],result
            n+=1
    print(n,'EXIF JPEGs across DST transitions: UTC and offsets matched')
    words=['Sol', 'Café Marina', 'Porto', 'Gasteiz', 'A Coruña', 'Lloret de Mar', 'García']
    for i in range(3000):
        text=rng.choice(words)+''.join(chr(rng.randrange(32,128)) for j in range(24))
        pattern=osm._ocr_pattern(text)
        assert not any(c in pattern for c in (';', '"', chr(92),chr(10)))
    print('3000 OCR strings with punctuation: no literal query delimiters')
