from fontTools.ttLib import TTFont
from pathlib import Path
from collections import Counter
import csv
import json,sys
groups=json.loads(Path("source/family.json").read_text())
assert {"","ExtendedIndic","ExtendedSouth","ExtendedSoutheast","ExtendedCaucasus","ExtendedEthiopic"} <= groups.keys()
scripts_all=[script for group in groups.values() for script in group]
assert len(set(scripts_all))==len(scripts_all)
reference=None
for s in ('Regular','SemiBold','Bold','Italic','Monospace'):
 fonts=sorted(Path('build/expanded').glob('*-'+s+'.otf'))
 expected={f'NovaKingstonSans{group}-{s}.otf' for group in groups}
 assert {font.name for font in fonts}==expected,(s,expected.symmetric_difference(font.name for font in fonts))
 cmaps=[set(TTFont(p).getBestCmap()) for p in fonts]
 if reference is None:reference=cmaps
 assert cmaps==reference
 existing=set.union(*cmaps)
 print(s,[len(c) for c in cmaps],len(existing))
scripts={}
for l in open('Scripts.txt'):
 t=l.split('#')[0].strip()
 if not t:continue
 a,b=map(str.strip,t.split(';'));s=a.split('..')
 for i in range(int(s[0],16),int(s[-1],16)+1):scripts[i]=b
rows=[]
assigned=set()
for l in open('UnicodeData.txt'):
 cp,n,c,*_=l.split(';');i=int(cp,16)
 if c in ('Co','Cs','Cc'):continue
 if n.endswith(', First>'):start=i;continue
 for j in range(start if n.endswith(', Last>') else i,i+1):
  assigned.add(j)
  if j not in existing:rows.append((f'U+{j:04X}',scripts.get(j,'Unknown'),c,n if j==i and not n.endswith('>') else n.split(',')[0].strip('<')))
print(len(rows),len(existing),Counter(r[1] for r in rows).most_common(12))
for script in ['Hebrew','Arabic','Tamil','Thai']:
 print(script,sum(r[1]==script for r in rows))
with open('build/expanded/Gaps.csv','w') as f:
 w=csv.writer(f);w.writerow(['Unicode','Script','Category','Name or range']);w.writerows(rows)

mapped=assigned & existing
assert len(mapped)+len(rows)==len(assigned)
print("Target",len(assigned),"mapped",len(mapped),"outside inventory",len(existing-assigned),"missing",len(rows))
totals=Counter(scripts.get(cp,"Unknown") for cp in assigned)
missing=Counter(row[1] for row in rows)
with open("build/expanded/Coverage.csv","w",newline="") as f:
 writer=csv.writer(f)
 writer.writerow(["Script","Target","Mapped","Missing"])
 for script,total in sorted(totals.items()):
  writer.writerow([script,total,total-missing[script],missing[script]])
if "--require-complete" in sys.argv and rows:
 raise SystemExit(f"{len(rows)} Unicode assignments missing across all companion outputs")
