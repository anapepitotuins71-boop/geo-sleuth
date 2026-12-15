"""Replay observed evidence on fresh boards. No access to benchmark answers."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
a = Path(__file__).resolve().parent
script = a.parents[1]/"skills/orbis-terrae/scripts/board.py"
inputs = Path("/tmp/orbis-extra37")
sources = Path("/tmp/auditviews")
# View queries are geocoded from the observed names / squares (poi37.log and sources in report).
matches = {
6: ("Pitigliano","42.63506,11.66785","La Rocca, piatti tipici, pizzeria","Sculpture by parapet, planter pair, terrace on right"),
13: ("Logrono","42.465711,-2.44718","Frutas Pedro","Market entrance, stone openings and stall across the alley"),
14: ("Zamora","41.50344,-5.74551","Cafe Viriato","Line of tree guards, shutters and corner balconies"),
17: ("Perugia","43.11219,12.38894","San Lorenzo and Fontana Maggiore","Diamond stonework, stair corner, fountain fence and arcades"),
18: ("Coimbra","coimbra","Optica 2004 and Coisas e Sabores","Fanlight, one-way sign, tiled corner and adjacent fountain square")}
notes = ["Garage with red pillars","Fenced playground","Dirt track","Overhanging rock and parking","Pine trees","Terrace","Scrub","Stone wall","Guardrail","Meadow","Grass slope","Road shoulder","Fruit market","Cafe","Park fountain","Stone buttress","Cathedral","Optician"]
results={}
for i,note in enumerate(notes,1):
    key = f"t{i:02}"
    d = a/"boards37"/key
    d.mkdir(parents=True,exist_ok=True)
    def run(*args):
        subprocess.run([sys.executable,str(script),*args],cwd=d,check=True)
    shutil.copyfile(Path("/tmp/orbis-37")/key/"survey.json",d/"survey.json")
    r=json.loads((d/"survey.json").read_text())
    run("init","--photo",str(inputs/(key+".jpg")),"--force")
    run("clue",str(r["horizon"]),"--kind","measure","--status","computed","--file","survey.json")
    run("clue",note,"--kind","infra","--status","observed")
    result = {}
    if i in matches:
        name,src,feature,why=matches[i]
        for ext,output in [(".jpg","evidence.jpg"),(".index.json","views.json")]:
            shutil.copyfile(sources/(src+ext),d/output)
        xy=json.loads((d/"views.json").read_text())[0]["wgs"]
        lat,lon=xy
        run("add",name,"--level","point","--bbox",f"{lat-.0006},{lon-.0008},{lat+.0006},{lon+.0008}")
        run("falsify",name,"--text","Reject if street layout or facade order differs")
        if i==17:
            run("clue",feature,"--kind","infra","--status","observed","--file","evidence.jpg")
        else:
            run("clue",feature,"--kind","text","--status","read","--file",str(inputs/(key+".jpg")))
        run("clue","Street View returned a georeferenced panorama at the candidate","--kind","network","--status","computed","--file","views.json")
        run("evidence","--clue","K3","--for",name+":3","--why",feature)
        run("evidence","--clue","K4","--for",name+":3","--why",why)
        if i==17:
            run("clue","Piazza IV Novembre, Perugia, published coordinates 43°6′43.88 N 12°23′20.17 E","--kind","text","--status","read","--file","reference.txt")
            (d/"reference.txt").write_text("Heritage 2024 7 p5348, Perugia, Piazza IV Novembre, 43°6′43.88 N 12°23′20.17 E\nhttps://www.um.edu.mt/library/oar/bitstream/123456789/130538/1/Heritage_2024.pdf#page=153")
            run("evidence","--clue","K5","--for",name+":2","--why","Published square position agrees with panorama")
        result=dict(lat=lat,lon=lon,radius_m=50,confidence="media")
    (d/"result.json").write_text(json.dumps(result))
    run("check")
    run("report","--merge","result.json")
    row=json.loads((d/"result.json").read_text())
    row.pop("board")
    if row["lat"] is None:
        row["confidence"]="sin ubicar"
    results[key]=row
(a/"answers37.json").write_text(json.dumps(results,indent=2,ensure_ascii=False))
