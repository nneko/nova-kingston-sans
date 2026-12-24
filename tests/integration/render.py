import uharfbuzz as hb
import platform,sys,hashlib,json
from pathlib import Path
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from PIL import ImageFont, features
from fontTools.ttLib import TTFont
host=platform.system()
arch={'arm64':'aarch64','AMD64':'x86_64'}.get(platform.machine(),platform.machine())
root=Path(__file__).resolve().parent
blank={0,13,32,0x3000,0x34f,0x2002,0x2003,0x2007,0x2008,0x2009,0x200a,0x200b,0x115f,0x1160,0x3164,0xffa0,160}
report=dict(harfbuzz=hb.version_string(),host=host,arch=arch,freetype=features.version('freetype2'),fonts={})
for style,sha in json.loads((root/'family.json').read_text()).items():
 name='NovaKingstonSans-'+style+'.otf'
 p=root/name
 if not p.exists():p=root.parents[1]/'build/core/opentype'/name
 from fontTools.ttLib.sfnt import calcChecksum
 assert calcChecksum(p.read_bytes())==0xB1B0AFBA, p
 with TTFont(p) as t:cm=t.getBestCmap()
 assert len(cm)==46491 and blank<=cm.keys()
 failures=[]
 font=hb.Font(hb.Face(p.read_bytes()))
 def has_ink(gid):
  pen=RecordingPen()
  font.draw_glyph_with_pen(gid,pen)
  if not pen.value:return False
  bounds=BoundsPen(None)
  area=AreaPen(None)
  pen.replay(bounds)
  pen.replay(area)
  if not bounds.bounds:return False
  l,b,r,t=bounds.bounds
  return l<r and b<t and abs(area.value)>0
 # Unhinted outlines scale continuously. Check the full inventory once at UPM.
 for cp in cm:
  if cp and has_ink(font.get_nominal_glyph(cp))==(cp in blank):
   failures.append(hex(cp))
 for size in [16,32,64]:
  f=ImageFont.truetype(str(p),size,layout_engine=ImageFont.Layout.BASIC)
  assert f.getlength('\u2008')==f.getlength('.') and f.getlength('\u2007')==f.getlength('0')
  for cp in cm:
   if cp==0:continue
   ink=f.getmask(chr(cp),mode='L').getbbox() is not None
   if ink==(cp in blank):failures.append([size,hex(cp)])
  font.scale=(size*64,size*64)
  for text in ['H E Q R f d e é','0123456789','ΩЯ','薏鈭','가','あ','—…','Kingston']:
   assert all(ord(x) in cm for x in text),text
   buf=hb.Buffer()
   buf.add_str(text)
   buf.guess_segment_properties()
   hb.shape(font,buf)
   assert buf.glyph_infos and all(g.codepoint for g in buf.glyph_infos),text
   assert sum(p.x_advance for p in buf.glyph_positions)>0,text
   assert any(has_ink(g.codepoint) for g in buf.glyph_infos),text
   assert f.getmask(text,mode='L').getbbox() and f.getlength(text)>0
 print(style,len(failures),failures[:6],flush=True)
 report['fonts'][style]=dict(sha256=hashlib.sha256(p.read_bytes()).hexdigest(),failures=failures)
print(json.dumps(report))
if any(r['failures'] for r in report['fonts'].values()):sys.exit(1)
