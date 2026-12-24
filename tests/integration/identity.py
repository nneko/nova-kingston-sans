import hashlib,json,sys
from pathlib import Path
from fontTools.ttLib import TTFont
for s,target in json.load(open('tests/fixtures/charstrings.json')).items():
 f=TTFont('build/core/opentype/NovaKingstonSans-'+s+'.otf')
 c=f['CFF '].cff
 assert c.fontNames==['NovaKingstonSans-'+s] and c[0].FamilyName=='Nova Kingston Sans' and c[0].FullName=='Nova Kingston Sans '+s
 assert f['name'].getDebugName(16)==c[0].FamilyName and f['name'].getDebugName(6)==c.fontNames[0]
 from design_rules import protected, check_stems, check_derivatives, check_arc_revision, check_capital_n
 assert protected(f)==json.loads(Path('tests/fixtures/optical-scope.json').read_text())[s],s
 check_stems(f,s)
 check_derivatives(f,s)
 check_arc_revision(f,s)
 check_capital_n(f,s)
 if len(sys.argv)>1:
  old=TTFont(str(Path(sys.argv[1]))+'-'+s+'.otf')
  for k in old.reader.keys():
   if k not in ['name','CFF ','head']:assert f.reader[k]==old.reader[k],k
 print(s,len(f.getGlyphOrder()),'programs checked')
