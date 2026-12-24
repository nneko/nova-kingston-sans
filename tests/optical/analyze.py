from outline import measure
from pathlib import Path
from fontTools.ttLib import TTFont
import os,csv,subprocess,sys,concurrent.futures as cf
codes=set(int(r['Unicode'][2:],16) for r in csv.DictReader(open('tests/manifest.csv')))
def run(j):
 name,file=j.split('=',1);f=TTFont(file,lazy=True);cm=f.getBestCmap()
 ids=Path('aux')/(name+'.gid')
 with ids.open('x') as g:
  for cp in sorted(codes&cm.keys()):print(cp,f.getGlyphID(cm[cp]),file=g)
 out=Path('validation/widths')/(name+'.csv')
 measure('aux/optical-width',file,out,ids)
 print(name,len(codes&cm.keys()),sum(1 for _ in out.open())-1,flush=True)
with cf.ThreadPoolExecutor(1 if os.getenv('NKS_CHILD') else int(os.getenv('JOBS') or 4)) as pool:list(pool.map(run,sys.argv[1:]))
