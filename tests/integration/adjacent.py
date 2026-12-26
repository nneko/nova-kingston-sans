"""Check vector intersection area in all adjusted pairs and adjacent mono contexts."""
import design_metrics as dm
import json
from pathlib import Path

from fontTools.ttLib import TTFont
from design_rules import shape
import uharfbuzz as hb

def horn_cases(path):
    """Exercise every side class, both word boundaries and all derivatives."""
    font=hb.Font(hb.Face(Path(path).read_bytes()))
    contexts=('', 'I','l','T','J','O','M','A','a',' ')
    pairs=set()
    for u in 'ƯỨỪỬỮỰ':
        for t in 'TŢŤȚṬṮ':
            for left in contexts:
                for right in contexts:
                    text=left+u+t+right
                    run=shape(font,text)
                    assert len(run)==len(text) and all(w==dm.MONO_ADVANCE for _,w,_ in run),(text,run)
                    start=len(left)
                    a,b=run[start:start+2]
                    gap=a[1]-a[2]+b[2]
                    if gap!=dm.MONO_ADVANCE: failures.append(('placement',text,gap))
                    pairs.add((u+t,gap))
    return pairs

failures=[]
for s in json.load(open('tests/fixtures/outlines.json')):
 path='build/core/opentype/NovaKingstonSans-'+s+'.otf'
 f=TTFont(path);cm=f.getBestCmap();chars={v:chr(k) for k,v in cm.items()}
 from clearance import distances,gaps,vector_gaps
 from design_rules import EDITABLE
 import string,sys,unicodedata
 changed=set("ĘęÇçƠơƞƟƢƣŖŗĢĶķĻļŅņ")|set(json.load(open('tests/fixtures/shoulders.json'))[s])|EDITABLE
 latin={chr(cp) for cp in cm if unicodedata.normalize('NFD',chr(cp))[0] in string.ascii_letters}
 cases={a+b for a in changed for b in latin|changed}
 if s=='Bold':
  enclosed=[chr(cp) for cp in [0x1f10c,*range(0x1f150,0x1f16a)]]
  cases.update(a+b for a in enclosed for b in enclosed)
 cases.update(w[::-1] for w in list(cases))
 old=Path(sys.argv[1])/Path(path).name
 if s=='Monospace':
  extra=horn_cases(path)
  cases.update(pair for pair,_ in extra)
 prior=distances(old,s,cases)
 current=distances(path,s,cases)
 if s=='Monospace':
  current.update(extra)
 def minima(p,positions,size):
  result={}
  for gap,pair in (vector_gaps if size==2000 else gaps)(p,positions,size):
   result[pair]=min(result.get(pair,gap),gap)
  return result
 for size in (2000,16,24,32,48,64,96,160,400):
  before=minima(old,prior,size)
  after=minima(path,current,size)
  new=sorted((d,k) for k,d in after.items() if d<min(0,before[k]))
  if s=='Monospace':
   for pair in {pair for pair,_ in extra}:
    if after[pair]<0 or (size==2000 and after[pair]==0):
     failures.append((s,size,pair,after[pair]))
  print(s,size,len(after),'new or worsened overlaps',len(new),new[:10],flush=True)
  failures.extend((s,size,pair,gap) for gap,pair in new)

if failures:
 for issue in sorted(set(failures),key=repr):
  print('Clearance failure',issue)
 raise AssertionError(f'{len(set(failures))} distinct placement or overlap failures')
