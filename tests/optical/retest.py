"""Run the optical comparison without changing component sources or previous reports."""
import subprocess,sys,tempfile,shutil,csv,json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from outline import prepare, compile_engine, measure

root=Path.cwd();base=root/'build'
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('destination',nargs='?')
parser.add_argument('--csv',action='store_true')
args=parser.parse_args()
if args.destination:
 p=Path(args.destination).resolve()
 p.mkdir()
else:
 p=Path(tempfile.mkdtemp(prefix='optical-',dir=root/'build'))
(p/'aux').mkdir();(p/'tests').mkdir();(p/'validation/balance').mkdir(parents=True);(p/'validation/independent').mkdir()
from assets import checked_inputs, inputs, verify
assets={} if args.csv else checked_inputs()
(p/'validation/widths').mkdir()
shutil.copyfile('tests/manifest.csv',p/'tests/manifest.csv')
for s in ['compare.py','independent.py','analyze.py']:shutil.copyfile('tests/optical/'+s,p/'aux'/s)
(p/'builds').symlink_to(base/'core/opentype',target_is_directory=True)
prepare(p/'aux')
def run(script, *args, output=None):
 subprocess.run([sys.executable, '-B', 'aux/'+script+'.py', *args], cwd=p, check=True, stdout=output)
styles=['Regular','SemiBold','Bold','Italic','Monospace']
run('analyze', *(s+'=builds/NovaKingstonSans-'+s+'.otf' for s in styles),
    *(key+'='+str(path) for key,path in assets.items()))
widths=p/'validation/widths'
if args.csv:
 for name in inputs:
  shutil.copyfile(Path('tests/fixtures/widths')/(name+'.csv'),widths/(name+'.csv'))
verify(widths)
refs={'SemiBold':'ChironSemiBold NotoCJKBold UbuntuBold Noto','Bold':'ChironBold NotoCJKBold UbuntuBold Noto','Italic':'Chiron Noto NotoCJK UbuntuItalic','Monospace':'Chiron Noto NotoCJK UbuntuMono','Chiron':'Noto NotoCJK Ubuntu','NotoCJK':'Chiron Ubuntu','Ubuntu':'Chiron Noto NotoCJK'}
# Each process owns its source-prefixed CSV and JSON files. Merge stdout
# in the same order as a serial run before changing the cohort directory.
sys.path.insert(0, str(root/'aux'))
from nks_jobs import ordered

def comparisons(script, jobs, destination):
 def compare(args):
  return subprocess.check_output([sys.executable,'-B','aux/'+script+'.py',*args],cwd=p)
 with destination.open('xb') as output:
  for block in ordered(compare,jobs,threads=True):
   output.write(block)

comparisons('compare',[(s,*refs.get(s,'Chiron Noto NotoCJK Ubuntu').split(),'NotoMath','NotoSymbols')
                       for s in styles+['Chiron','NotoCJK','Ubuntu']],p/'validation/statistics.txt')
comparisons('independent',[(s,'Noto','NotoCJK','Ubuntu','NotoMath','NotoSymbols')
                           for s in ('Regular','Chiron')],p/'validation/independent/summary.txt')
# Keep the Latin-only reference cohorts as an additional comparison.
(p/'validation/balance').rename(p/'validation/multilingual')
(p/'validation/balance').mkdir()
latin={'Regular':'Chiron Ubuntu Noto','SemiBold':'ChironSemiBold UbuntuBold NotoBold','Bold':'ChironBold UbuntuBold NotoBold','Italic':'Chiron UbuntuItalic NotoItalic','Monospace':'Chiron Ubuntu Noto'}
comparisons('compare',[(s,*group.split()) for s,group in latin.items()],p/'validation/latin.txt')
(p/'validation/balance').rename(p/'validation/latin')
(p/'validation/multilingual').rename(p/'validation/balance')
v=p/'validation'
styles=['Regular','SemiBold','Bold','Italic','Monospace']
ds=[]
for n in styles:
 with open(v/'balance'/(n+'-deviations.csv')) as f:ds.append({r['Unicode']:r for r in csv.DictReader(f)})
uncovered=[k for k in ds[0] if all(not t[k]['References'] for t in ds)]
with (v/'uncovered.csv').open('x') as f:
 w=csv.writer(f);w.writerow(['Unicode','Glyph'])
 for k in uncovered:w.writerow([k,chr(int(k[2:],16))])
selected={'U+0034':'Numeral 4','U+0037':'Numeral 7'}
with open('tests/fixtures/selection.csv') as f:
 for r in csv.DictReader(f):
  if r['Reason']=='No reference' and r['Unicode'] in uncovered:selected[r['Unicode']]=r['Reason']
  if r['Reason'] in ('Bold micro-contour','SemiBold micro-contour'):selected[r['Unicode']]=r['Reason']
def risk(k):return max(float(t[k]['Risk'] or 0) for t in ds)
for g,n in [('Latin',2),('Latin-Extended',2),('Greek',1),('Cyrillic',1),('Han',3),('Hangul',2),('Kana',1),('Punctuation',1),('Numerals',0),('Diacritics',1),('Block-Elements',1)]:
 keys=[k for k,r in ds[0].items() if r['Group']==g and k not in selected]
 for k in sorted(keys,key=risk,reverse=True)[:n]:selected[k]=g+' outlier'
for k in sorted(ds[0],key=lambda k:float(ds[0][k]['Risk'] or 0),reverse=True):
 if len(selected)>=24:break
 if k not in selected:selected[k]='High deviation'
assert len(selected)==24
with (v/'review-24.csv').open('x') as f:
 w=csv.writer(f);w.writerow(['Unicode','Glyph','Reason',*styles])
 for k,r in selected.items():w.writerow([k,chr(int(k[2:],16)),r,*[t[k]['Risk'] for t in ds]])
expected=json.loads(Path('tests/fixtures/optical.json').read_text())
# Geometry and stroke checks run independently. Reference scores quantify
# distance from other families. Preserve exact benchmarks outside edited
# cohorts and cap increases in the median and upper tail inside them.
limits = {
 'ALL': (.0005, .0005, .0005, .005),
 'Latin': (.005, .03, .06, .09),
 'Latin-Extended': (.005, .015, .015, .05),
 'Numerals': (.005, .005, .01, .01),
 'Punctuation': (.005, .005, .01, .01),
}
# The previous release remains the comparator for all unchanged cohorts.
revised=json.loads(Path('tests/fixtures/optical-2.1.0.json').read_text())
def check_extended(rows):
 pins=json.loads(Path('tests/fixtures/mono-extended-2.1.0.json').read_text())
 measured={k:float(r['Risk']) for k,r in rows.items() if r['Group']=='Latin-Extended' and r['Risk']}
 assert measured.keys()==pins.keys() and len(pins)==654
 for code,base in pins.items():
  # Apply the strictest cohort margin to each letter independently.
  assert 0<=measured[code]<=base+limits['Latin-Extended'][0],(code,measured[code],base)
def benchmark(style, actual, reference):
 assert actual.keys()==reference.keys(),style
 for cohort,values in actual.items():
  previous=reference[cohort]
  prior=revised.get(style+'/'+cohort,previous)
  assert values[0]==previous[0]==prior[0]
  if prior!=previous:
   print(style,cohort,'risk delta from 2.0.1',[round(x-y,5) for x,y in zip(values[1:],previous[1:])])
  if cohort not in limits:
   assert values==prior,(style,cohort,values,prior)
   continue
  assert len(values)==len(prior)==5 and values[0]==prior[0],(style,cohort)
  assert 0<=values[1]<=values[2]<=values[3]<=values[4],(style,cohort,values)
  for percentile,current,base,margin in zip((50,90,95,99),values[1:],prior[1:],limits[cohort]):
   # Never give a passing percentile additional headroom. Only an
   # approved design shift beyond the old ceiling needs a new origin.
   old_ceiling=previous[(50,90,95,99).index(percentile)+1]+margin
   ceiling=min(old_ceiling,base+margin) if base<=old_ceiling else base+min(margin,.0005)
   if current>ceiling:
    raise ValueError((style,cohort,percentile,current,ceiling))
  print(style,cohort,'risk delta', [round(x-y,5) for x,y in zip(values[1:],prior[1:])])

check_extended(ds[styles.index('Monospace')])
for style in styles:
 actual=json.loads((v/'balance'/(style+'-summary.json')).read_text())
 benchmark(style,actual,expected[style])
print(v)

subprocess.run([sys.executable, "-B", "tests/integration/manual_review.py", str(v), str(p/"manual")], check=True)
print("Manual review", p/"manual/review.html")
