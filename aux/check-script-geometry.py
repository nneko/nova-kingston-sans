from pathlib import Path
import sys,csv
sys.path.insert(0,'tests/integration')
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
import uharfbuzz as hb
from collections import Counter
import json
from xml.etree import ElementTree as ET
from site_evidence import findings
groups=json.loads(Path('source/family.json').read_text())
from nks_jobs import ordered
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
   reasons[row[5]]+=1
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
   try:
    for kind,detail,signal,site,angle,reason,ci,edge,category in findings(pen.value):
     emit([file.stem,name,signal,site,angle,reason,ci,edge,category])
     w.writerow([file.stem,name,kind,detail,ci,edge,category])
     counts[signal]+=1
   except ValueError as error:
    raise ValueError((file.stem,name,error.args)) from error
  assert not required,(file,sorted(required)[:5])
 assert sum(counts.values())==sum(reasons.values())
 # Recheck independently from the face, with one bounded stream per worker.
 from review_queue import review
 fields='Face Glyph Indicator Detail Contour Edge Classification'.split()
 with (folder/(file.stem+'.csv')).open(newline='') as raw, (folder/(file.stem+'.classified')).open('w',newline='') as dest:
  writer=csv.writer(dest)
  for record, geometry in review(csv.DictReader(raw,fieldnames=fields),file.parent):
   writer.writerow([record[k] for k in fields]+[geometry])
 return counts,reasons

if __name__=='__main__':
 root=Path('build/expanded')
 files=sorted(root.glob('Nova*.otf'))
 styles=('Regular','SemiBold','Bold','Italic','Monospace')
 assert {file.stem for file in files}=={f'NovaKingstonSans{s}-{st}' for s in groups for st in styles}
 counts=Counter()
 reasons=Counter()
 with TemporaryDirectory(dir=root) as directory:
  folder=Path(directory)
  tasks=[(f,folder) for f in sorted(files,key=lambda f:-f.stat().st_size)]
  for c,r in ordered(scan_file,tasks):
   counts.update(c)
   reasons.update(r)
  for name,suffix,header in [('review.csv','.csv',['Face','Glyph','Indicator','Detail']),
                              ('JoinEvidence.csv','-e.csv',['Face','Glyph','Signal','Site','Tangent angle in degrees','Review'])]:
   with (root/name).open('w',newline='') as out:
    csv.writer(out).writerow(header+["Contour","Edge","Classification"])
    for file in files:
     with (folder/(file.stem+suffix)).open(newline='') as source:
      copyfileobj(source,out)
  from validation_report import report
  report(folder)
 print(reasons,flush=True)
 print(counts,flush=True)
 subprocess.run([sys.executable,'-B','tests/integration/script_joins.py',str(root/'unresolved.csv')],check=True)
 if json.loads((root/'Validation.json').read_text())['defects']['unclassified']:
  raise SystemExit("Unreviewed script geometry indicators in build/expanded/unresolved.csv")
