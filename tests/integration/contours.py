import design_metrics as dm
from height_rules import guides
import csv,sys,subprocess,tempfile,json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from outline import prepare, compile_engine, measure
from fontTools.ttLib import TTFont
styles=['Regular','SemiBold','Bold','Italic','Monospace']
old=Path(sys.argv[1]);new=Path('build/core/opentype')
attachments=json.loads(Path("tests/fixtures/attachment-heights.json").read_text())
bad=[];weights={}
approved=json.loads(Path('tests/fixtures/contour-guides.json').read_text())
with tempfile.TemporaryDirectory(dir='tests') as tmp:
 exe=Path(tmp)/'audit'
 compile_engine(exe)
 for s in styles:
  data=[]
  for i,src in enumerate([old,new]):
   p=src/('NovaKingstonSans-'+s+'.otf');t=TTFont(p);cm=t.getBestCmap()
   dest=Path(tmp)/(s+str(i)+'.csv')
   measure(exe,p,dest)
   with dest.open() as f:rows=[tuple(map(float,r)) for r in csv.reader(f)]
   data.append({cp:rows[t.getGlyphID(n)] for cp,n in cm.items()})
  a,b=data
  assert set(a)==set(b) and len(b)==46491
  assert sum(r[1]==0 for r in b.values())==17
  for c,r in b.items():
   # Fullwidth forms now share the Latin master height and contour structure.
   if 0xFF21<=c<=0xFF3A or 0xFF41<=c<=0xFF5A:
    a[c]=b[c-0xFEE0]
   target=guides(c,a[c][4:6],a[ord('j')][4])
   # Pin the revised extension extrema independently of contour topology.
   if chr(c) in attachments[s]:target=attachments[s][chr(c)]
   if c==0x142:target=(0,1102.27821) if s=='Monospace' else b[ord('l')][4:6]  # The stroke stays entirely inside the height of l.
   # Slashed e retains its main counter. Barred y has one fused body.
   topology={0x180:(2,1,0),0x247:(2,1,0),0x24f:(1,0,0)}.get(c,a[c][1:4])
   if c==0xF98D and s in ('SemiBold','Bold'):
    topology=(10,8 if s=='SemiBold' else 9,0)
   if f'{c:04X}' in approved[s]:
    loops,holes,lo,hi=approved[s][f'{c:04X}']
    topology=(loops,holes,0)
    target=(lo,hi)
   elif 0xFF21<=c<=0xFF3A or 0xFF41<=c<=0xFF5A:
    # The current Latin counterpart is already in output units.
    target=b[c-0xFEE0][4:6]
   elif c!=0x142:
    target=tuple(v*(dm.STYLES[s].inherited) for v in target)
   if r[1:4]!=topology or r[3] or max(abs(r[j]-target[j-4]) for j in [4,5])>.01 or r[1] and r[6]<=0:bad.append((s,hex(c),a[c],r))
  weights[s]={c:r[6] for c,r in b.items()}
  print(s,len(b),'cumulative exceptions',len(bad),flush=True)
 for c,v in weights['Regular'].items():
  m=weights['SemiBold'][c];h=weights['Bold'][c]
  if m<.995*v or h<.995*m:bad.append(('weight',hex(c),v,m,h))
 print('total failures',len(bad),bad[:12])
 assert not bad
