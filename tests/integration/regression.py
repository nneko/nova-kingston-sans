from pathlib import Path
from fontTools.ttLib import TTFont
import json,hashlib
from release_metadata import check_identity,source_identity
identity=source_identity()
for s,meta in json.load(open('tests/integration/family.json')).items():
 stem='NovaKingstonSans-'+s
 a=Path('build/core/opentype')/(stem+'.otf')
 b=Path('build/core/woff')/(stem+'.woff')
 from fontTools.ttLib.sfnt import calcChecksum
 assert calcChecksum(a.read_bytes())==0xB1B0AFBA, a
 def tables(p):
  f=TTFont(p,lazy=True,checkChecksums=2)
  check_identity(f,stem,identity)
  assert len(f.getBestCmap())==46491
  result={}
  for k in f.reader.keys():
   d=f.reader[k]
   if k=='head':d=d[:8]+d[12:]
   result[k]=hashlib.sha256(d).hexdigest()
  return result
 assert tables(a)==tables(b)
 print(stem,'OTF and decompressed WOFF tables match')
