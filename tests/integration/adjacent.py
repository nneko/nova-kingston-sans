"""Check vector intersection area in all adjusted pairs and adjacent mono contexts."""
import json
from functools import lru_cache

from fontTools.ttLib import TTFont
for s in json.load(open('tests/fixtures/outlines.json')):
 path='build/core/opentype/NovaKingstonSans-'+s+'.otf'
 f=TTFont(path);cm=f.getBestCmap();chars={v:chr(k) for k,v in cm.items()}
 from clearance import distances,gaps,vector_gaps
 from design_rules import EDITABLE
 import string,sys,unicodedata
 from pathlib import Path
 changed=set("ĘęÇçƠơƞƟƢƣŖŗĢĶķĻļŅņ")|set(json.load(open('tests/fixtures/shoulders.json'))[s])|EDITABLE
 latin={chr(cp) for cp in cm if unicodedata.normalize('NFD',chr(cp))[0] in string.ascii_letters}
 cases={a+b for a in changed for b in latin|changed}
 cases.update(w[::-1] for w in list(cases))
 old=Path(sys.argv[1])/Path(path).name
 prior=distances(old,s,cases)
 current=distances(path,s,cases)
 def minima(p,positions,size):
  result={}
  for gap,pair in (vector_gaps if size==2000 else gaps)(p,positions,size):
   result[pair]=min(result.get(pair,gap),gap)
  return result
 for size in (2000,16,24,32,48,64,96,160,400):
  before=minima(old,prior,size)
  after=minima(path,current,size)
  new=[(d,k) for k,d in after.items() if d<min(0,before[k])]
  print(s,size,len(after),'new or worsened overlaps',len(new),new[:5],flush=True)
  assert not new
