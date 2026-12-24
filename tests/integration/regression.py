from pathlib import Path
from fontTools.ttLib import TTFont
import json,hashlib
for s,meta in json.load(open('tests/integration/family.json')).items():
 stem='NovaKingstonSans-'+s
 a=Path('build/core/opentype')/(stem+'.otf')
 b=Path('build/core/woff')/(stem+'.woff')
 from fontTools.ttLib.sfnt import calcChecksum
 assert calcChecksum(a.read_bytes())==0xB1B0AFBA, a
 def tables(p):
  f=TTFont(p,lazy=True,checkChecksums=2)
  assert f['CFF '].cff[0].version=='2.0.0'
  assert f['head'].fontRevision==2.0
  assert {3,5} <= {r.nameID for r in f['name'].names}
  for r in f['name'].names:
   if r.nameID==5:assert r.toUnicode()=='Version 2.0.0'
   if r.nameID==3:assert r.toUnicode()=='2.0.0;NOVA;'+stem
  assert len(f.getBestCmap())==46491
  result={}
  for k in f.reader.keys():
   d=f.reader[k]
   if k=='head':d=d[:8]+d[12:]
   result[k]=hashlib.sha256(d).hexdigest()
  return result
 assert tables(a)==tables(b)
 print(stem,'OTF and decompressed WOFF tables match')
