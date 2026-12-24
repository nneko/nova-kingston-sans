from pathlib import Path
import sys,csv
sys.path.insert(0,'tests/integration')
from joins import scan as joins
from pinches import scan as pinch
from dimples import scan as dimple
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb
from collections import Counter
import json
from xml.etree import ElementTree as ET
from geometry_evidence import tangent_angles, describe
groups=json.loads(Path('source/family.json').read_text())
from concurrent.futures import ProcessPoolExecutor
from tempfile import TemporaryDirectory
from shutil import copyfileobj
import subprocess

def scan_file(args):
 file,folder=args
 counts=Counter()
 reasons=Counter()
 with (folder/(file.stem+'.csv')).open('w',newline='') as o, (folder/(file.stem+'-e.csv')).open('w',newline='') as e:
  w=csv.writer(o)
  ew=csv.writer(e)
  def emit(row):
   reasons[row[-1]]+=1
   ew.writerow(row)
  base,style=file.stem.rsplit('-',1)
  suffix=base[len('NovaKingstonSans'):]
  required=set()
  for script in groups[suffix]:
   sheet=Path('source',style,script.capitalize()+'.svg')
   for group in ET.parse(sheet).getroot():
    key=group.attrib['id']
    assert key not in required,(sheet,key)
    required.add(key)
  t=TTFont(file)
  font=hb.Font(hb.Face(file.read_bytes()))
  for gid,name in enumerate(t.getGlyphOrder()):
   if name not in required:continue
   required.remove(name)
   pen=RecordingPen();font.draw_glyph_with_pen(gid,pen)
   assert sum(op=='moveTo' for op,_ in pen.value)==sum(op=='closePath' for op,_ in pen.value)
   sites=tangent_angles(pen.value)
   for k,p in joins(pen.value):
    emit([file.stem,name,k,p,*describe(k,p,sites)])
    w.writerow([file.stem,name,k,p]);counts[k]+=1
   for p in pinch(pen.value):
    emit([file.stem,name,'pinch',p,'','Inspect narrow opening against adjacent flanks'])
    w.writerow([file.stem,name,'pinch',p]);counts['pinch']+=1
   for i,k in dimple(pen.value):
    emit([file.stem,name,k if isinstance(k,str) else 'turn',i,'' if isinstance(k,str) else k,'Inspect local reverse turn or internal extremum'])
    w.writerow([file.stem,name,'dimple',str((i,k))]);counts[str(k) if isinstance(k,str) else 'turn']+=1
  assert not required,(file,sorted(required)[:5])
 assert sum(counts.values())==sum(reasons.values())
 return counts,reasons

if __name__=='__main__':
 root=Path('build/expanded')
 files=sorted(root.glob('Nova*.otf'))
 styles=('Regular','SemiBold','Bold','Italic','Monospace')
 assert {file.stem for file in files}=={f'NovaKingstonSans{s}-{st}' for s in groups for st in styles}
 counts=Counter()
 reasons=Counter()
 with TemporaryDirectory(dir=root) as directory, ProcessPoolExecutor(5) as pool:
  folder=Path(directory)
  tasks=[(f,folder) for f in sorted(files,key=lambda f:-f.stat().st_size)]
  for c,r in pool.map(scan_file,tasks):
   counts.update(c)
   reasons.update(r)
  for name,suffix,header in [('review.csv','.csv',['Face','Glyph','Indicator','Detail']),
                              ('JoinEvidence.csv','-e.csv',['Face','Glyph','Signal','Site','Tangent angle in degrees','Review'])]:
   with (root/name).open('w',newline='') as out:
    csv.writer(out).writerow(header)
    for file in files:
     with (folder/(file.stem+suffix)).open(newline='') as source:
      copyfileobj(source,out)
 print(reasons,flush=True)
 print(counts,flush=True)
 subprocess.run([sys.executable,"-B","aux/validation_report.py"],check=True)
 subprocess.run([sys.executable,'-B','tests/integration/script_joins.py',str(root/'unresolved.csv')],check=True)
 if json.loads((root/'Validation.json').read_text())['defects']['unclassified']:
  raise SystemExit("Unreviewed script geometry indicators in build/expanded/unresolved.csv")
