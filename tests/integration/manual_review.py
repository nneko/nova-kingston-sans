"""Run from the project root with arguments VALIDATION_DIRECTORY NEW_OUTPUT_DIRECTORY."""
from pathlib import Path
import csv, sys, unicodedata as ud, json
from html import escape
from fontTools.pens.svgPathPen import SVGPathPen
import uharfbuzz as hb

v,out=map(Path,sys.argv[1:])
out.mkdir()
styles=['Regular','SemiBold','Bold','Italic','Monospace']
def font(path):return hb.Font(hb.Face(path.read_bytes()))
def load(folder,s):return font(Path(folder)/('NovaKingstonSans-'+s+'.otf'))
now=[load('build/core/opentype',s) for s in styles]
from baseline import restore
previous=restore()
old=[load(previous,s) for s in styles]
ref=Path('resources/noto/NotoSans-Regular.ttf')
noto=font(ref) if ref.exists() else None
def codes(path):
 with path.open(encoding='utf8') as f:return {int(r['Unicode'][2:],16):r for r in csv.DictReader(f)}
manifest=codes(Path('tests/manifest.csv'))
uncovered=codes(v/'uncovered.csv')
sample=codes(v/'review-24.csv')
removed=[0x344,0x2031]
added=[0x36d,0x36a]
flag=list(dict.fromkeys([*uncovered,52,55,*removed,*added]))
ascii_codes=list(range(32,127))
assert set(ascii_codes)<=manifest.keys()
def path(f,c):
 g=f.get_nominal_glyph(c)
 if g is None:return None
 p=SVGPathPen(None,ntos=lambda n:str(round(n,2)))
 f.draw_glyph_with_pen(g,p)
 return p.getCommands(),f.get_glyph_h_advance(g),f.get_glyph_extents(g)
def symbol(f,c,x,y,size,guide=False):
 a=path(f,c)
 if a is None:return f'<text x="{x}" y="{y}" text-anchor="middle" fill="#68817d">—</text>'
 d,w,b=a
 left=min(0,b.x_bearing) if b else 0
 right=max(w,b.x_bearing+b.width) if b else w
 if ud.category(chr(c)).startswith('M') and b:left,right=b.x_bearing,b.x_bearing+b.width
 scale=size/f.face.upem
 origin=x-(left+right)*scale/2
 marks=''
 if guide:
  marks=f'<path d="M{x-size*.73} {y}h{size*1.46} M{x-size*.73} {y-size*.49}h{size*1.46}" stroke="#c1d8cc" stroke-width=".75" fill="none"/>'
  if w:marks+=f'<path d="M{origin} {y+4}v-8 M{origin+w*scale} {y+4}v-8" stroke="#d26538"/>'
 return marks+(f'<path transform="translate({origin} {y}) scale({scale} {-scale})" d="{d}"/>' if d else '')
def label(c):return ud.name(chr(c),'CONTROL').title()
def svg(title,subtitle,heads,rows,width=1230):
 height=154+len(rows)*98
 lines=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" font-family="system-ui,sans-serif" fill="#133640"><title>{title}</title><rect width="100%" height="100%" fill="#fcfbf6"/><text x="32" y="45" font-size="30" font-weight="700">{title}</text><text x="32" y="78" font-size="16" fill="#006d62">{subtitle}</text>']
 step=(width-365)/len(heads)
 for j,h in enumerate(heads):lines.append(f'<text x="{350+(j+.5)*step}" y="122" text-anchor="middle" font-size="15">{h}</text>')
 for i,(c,kind,fonts) in enumerate(rows):
  y=135+i*98
  lines.append(f'<rect x="22" y="{y}" width="{width-44}" height="97" fill="{("#edf4ec" if i%2==0 else "#f8f8f2")}"/><text x="36" y="{y+34}" font-size="14" fill="#007165">U+{c:04X}  ·  {kind}</text><text x="36" y="{y+62}" font-size="16">{label(c)}</text>')
  for j,f in enumerate(fonts):
   if f:lines.append(symbol(f,c,350+(j+.5)*step,y+69,60,True))
   else:lines.append(f'<text x="{350+(j+.5)*step}" y="{y+54}" text-anchor="middle" font-size="13">No match</text>')
 return ''.join(lines)+'</svg>'
def reason(c):
 if c in (52,55):return "Pinned sample"
 return 'Uncovered · left sample' if c in removed and c in uncovered else 'No reference' if c in uncovered else 'Left sample' if c in removed else 'Joined sample'
comparison=svg('Nova Kingston Sans   /   Review changes','Regular at a common em size. Combining marks are shown in isolation. Orange ticks mark advance boundaries.', ['Previous Nova','Current Nova','Noto Sans'] if noto else ['Previous Nova','Current Nova'],[(c,reason(c),[old[0],now[0]]+([noto if path(noto,c) else None] if noto else [])) for c in flag])
(out/'comparison.svg').write_text(comparison)
(out/'five-styles.svg').write_text(svg('Nova Kingston Sans   /   Five styles','The eleven distinct characters from the coverage and selection reports. Marks are centered for inspection.',styles,[(c,reason(c),now) for c in flag]))
(out/'keyboard.svg').write_text(svg('Nova Kingston Sans   /   US ANSI','All 95 printable ASCII characters. The space has advance ticks and no ink. Compare the baseline and x-height across each row.',styles,[(c,'US ANSI',now) for c in ascii_codes]))
groups={}
for c,r in manifest.items():
 b=r['Batch'];cat=ud.category(chr(c))
 if c in ascii_codes:k='US ANSI'
 elif b.startswith('Latin') or 'LATIN' in ud.name(chr(c),''):k='Other Latin'
 elif cat.startswith('N') or b in ('Numerals','Number-Forms'):k='Other numbers'
 elif cat.startswith('P') or 'Punctuation' in b:k='Other punctuation'
 elif c in flag or c in sample:k='Other flagged'
 else:continue
 groups[c]=k
records=[]
for c,k in sorted(groups.items()):
 assert all(f.get_nominal_glyph(c) is not None for f in now)
 changed=[s for s,a,b in zip(styles,old,now) if path(a,c)!=path(b,c)]
 if c in flag:print(hex(c),changed)
 records.append([f'U+{c:04X}',label(c),k,reason(c) if c in flag else sample.get(c,{}).get('Reason',''),', '.join(changed),*[symbol(f,c,80,78,66,True) for f in now]])
print({k:list(groups.values()).count(k) for k in set(groups.values())})
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Nova Kingston Sans · Manual review</title>
<style>body{background:#fcfbf6;color:#103640;font:16px/1.5 system-ui;margin:auto;max-width:1300px;padding:2vw}h1{font-size:clamp(25px,4vw,48px);margin:0}h2,small{color:#006e60}button,select,input{padding:9px;border:1px solid #9cb8af;border-radius:6px;background:white;font:inherit;color:inherit}button{cursor:pointer}nav{position:sticky;top:0;background:#fcfbf6;padding:10px 0;z-index:1}table{border-collapse:collapse;width:100%;min-width:980px}th,td{padding:6px;text-align:left}tr:nth-child(odd){background:#ecf3ed}td:first-child{width:215px}svg{display:block;fill:#123740;width:100%}section{overflow:auto}small{display:block}input{max-width:180px}</style>
<h1>Nova Kingston Sans</h1><h2>Manual review · RELEASE_VERSION</h2>
<p>Start with US ANSI. Read each row across all five styles. Check stroke balance, open counters, smooth joins, baseline and spacing. Compare I l 1 |, O 0, quotes, brackets and operators. The green guides show the baseline and nominal x-height. Orange ticks show advance boundaries. Space should be blank. Isolated combining marks are centered for visibility.</p>
<p>Record a decision only after reviewing every style. Export before leaving this page. Decisions stay in this tab until you export them. The change label compares outlines and advances with the previous Nova fixture.</p>
<nav><select id="group"></select> <input id="query" placeholder="Name or U+ code"> <button id="back">Previous</button> <button id="next">Next</button> <button id="save">Export decisions</button><small id="status"></small></nav>
<section><table><thead><tr><th>Character</th><th>Regular</th><th>SemiBold</th><th>Bold</th><th>Italic</th><th>Monospace</th><th>Review</th></tr></thead><tbody id="rows"></tbody></table></section>
<script>const data=DATA, decisions={}, el=id=>document.getElementById(id);let start=0;
for(const name of ['US ANSI','Review changes','All flagged','Other Latin','Other numbers','Other punctuation','All'])el('group').add(new Option(name,name));
function show(){let g=el('group').value,q=el('query').value.toLowerCase(),a=data.filter(r=>(r[2]==g||g=='All'||g=='Review changes'&&/sample|reference/.test(r[3])||g=='All flagged'&&r[3])&&r.slice(0,2).join(' ').toLowerCase().includes(q));start=Math.max(0,Math.min(start,Math.max(0,Math.floor((a.length-1)/20)*20)));el('rows').innerHTML='';for(let r of a.slice(start,start+20)){let tr=el('rows').insertRow();tr.insertCell().innerHTML='<small>'+r[0]+' · '+r[2]+'</small>'+r[1]+'<small>'+r[3]+'</small>'+(r[4]?'Changed in '+r[4]:'');for(let s of r.slice(5))tr.insertCell().innerHTML='<svg viewBox="0 0 160 108">'+s+'</svg>';let d=document.createElement('select');for(let k of ['Pending','Accept','Inspect'])d.add(new Option(k,k));d.value=decisions[r[0]]||'Pending';d.onchange=()=>{decisions[r[0]]=d.value;show()};tr.insertCell().append(d)}
el('status').textContent=(a.length?start+1:0)+'–'+Math.min(a.length,start+20)+' of '+a.length+' · '+a.filter(r=>decisions[r[0]]=='Accept').length+' accepted in view · '+data.length+' unique characters overall';}
for(let id of ['group','query'])el(id).oninput=()=>{start=0;show()};for(let id of ['back','next'])el(id).onclick=()=>{start+=id=='back'?-20:20;show();window.scrollTo(0,0)};
el('save').onclick=()=>{let link=document.createElement('a');link.href=URL.createObjectURL(new Blob([JSON.stringify(data.map(r=>({unicode:r[0],name:r[1],group:r[2],decision:decisions[r[0]]||'Pending'})),null,2)],{type:'application/json'}));link.download='review.json';link.click()};show()</script></html>"""
(out/'review.html').write_text(page.replace('RELEASE_VERSION',escape(json.loads(Path('source/Regular/dictionary.json').read_text())['version'])).replace('DATA',json.dumps(records,ensure_ascii=True)))

from sign_proofs import generate
generate(out,styles,now,old,noto,symbol)
(out/'nova-only.svg').write_text(svg('Nova Kingston Sans   /   Internal style review','No external match. Inspect terminals, stroke weight, counters and alignment across all five styles.',styles,[(c,'Internal comparison',now) for c in uncovered]))

from stroke_review import check_greek, validate
for name,face in zip(styles,now):
 check_greek(face,name)
validate(styles,now,v,out)

from stroke_review import derived
derived(styles,now,out)
(out/'s-variants.svg').write_text(svg('Nova Kingston Sans   /   Lowercase s','Check the Latin body, attached cedilla and fullwidth spacing. All forms use the same em scale.',styles,[(ord(c),'Body comparison',now) for c in 'sśŝşšșṡṣṥṧṩｓ']))
