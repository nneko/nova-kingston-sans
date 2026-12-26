"""Render the specification exclusively from the packaged desktop and web faces."""
import base64
from spec_fonts import embed, repertoire, runs
import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from banner import banner
from construction import face, glyph
from guide_diagrams import levels, stem, terminal, geometry, rule
from guide_details import accents, terminals, cap_detail, diagonal
from script_plates import studies

styles = ('Regular','SemiBold','Bold','Italic','Monospace')
desktop = Path('build/opentype')
web = Path('build/woff')
regular = desktop / 'NovaKingstonSans-Regular.otf'
fonts = {s: face(desktop / f'NovaKingstonSans-{s}.otf') for s in styles}


def shape(style, text, kern):
    font = fonts[style]
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf, {'kern': kern, 'liga': False})
    positions = buf.glyph_positions
    if len(positions) != len(text):
        raise ValueError((style, text))
    return positions, sum(p.x_advance for p in positions)


def plate(style, text, kern=True, common=None):
    font = fonts[style]
    positions, advance = shape(style,text,kern)
    width = common or advance
    z = round(min(.09, 930 / width), 6)
    x = (1000-width*z)/2
    y = round(2400*z+12)
    height = y + round(900*z) + 12
    paths = []
    if common:
        paths.append(rule(x+advance*z,y-1720*z,x+advance*z,y+360*z,'measure'))
    for c,p in zip(text,positions):
        if c != ' ':
            paths.append(glyph(font,c,x+p.x_offset*z,y-p.y_offset*z,z))
        x += p.x_advance*z
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {height}" '
            f'role="img" aria-label="{style} {text}">'+''.join(paths)+'</svg>')


def comparison(style,text):
    off,on = [shape(style,text,k)[1] for k in (False,True)]
    width = max(off,on)
    images = [plate(style,text,k,width) for k in (False,True)]
    columns = ''.join(f'<figure class="kern-{state}"><figcaption>Kerning {state} <span>{value:,} units</span></figcaption>{image}</figure>'
                      for state,value,image in zip(('off','on'),(off,on),images))
    delta = 'Same advance · fixed grid' if style=='Monospace' else f'Change in line width · {on-off:+,} units'
    return '<div class="pairs">'+columns+'</div><div class="difference">'+delta+'</div>'


def metrics():
    rows = []
    for style in styles:
        with TTFont(desktop/f'NovaKingstonSans-{style}.otf') as f:
            os2 = f['OS/2']
            values = [style, os2.sxHeight, os2.sCapHeight, os2.sTypoAscender,
                      os2.sTypoDescender, os2.sTypoLineGap]
            values.extend(f['hmtx'][f.getBestCmap()[ord(c)]][0] for c in 'BKN')
            rows.append('<tr>'+''.join(f'<td>{v}</td>' for v in values)+'</tr>')
    return ('<div class="scroll"><table><thead><tr>'+
            ''.join(f'<th>{v}</th>' for v in 'Style x-height Cap Ascent Descent Gap B K N'.split())+
            '</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>')


def render():
    page = Path('docs/Specification.html.in').read_text(encoding='utf-8')
    spacing = []
    def replace(match):
        kind,style,text = match.groups()
        if kind == 'title':
            return banner(regular,True)
        if kind == 'metrics':
            return metrics()
        if kind == 'spacing':
            pair = comparison(style,text)
            spacing.append(pair)
            return pair
        if kind == 'levels':
            return levels(fonts[style],style)
        if kind == 'stem':
            return stem(fonts[style],style)
        if kind == 'terminal':
            return terminal(fonts[style])
        if kind == 'terminals':
            return terminals(fonts[style])
        if kind == 'tip':
            return cap_detail(fonts[style],text)
        if kind == 'accents':
            return accents(fonts[style])
        if kind == 'diagonal':
            return diagonal(fonts[style])
        if kind == 'script':
            return studies(desktop,text)
        if kind == 'geometry':
            return geometry(fonts[style])
        return plate(style,text)
    page = re.sub(r'<!--proof:(\w+):([A-Za-z]*):([^>]*)-->.*?<!--endproof-->',replace,page,flags=re.S)
    if '<!--proof:' in page or len(spacing)!=5:
        raise ValueError('Unresolved proof or missing spacing row')
    page = page.replace('<!--build-link-->','').replace('data-proof="linked"','data-proof="published"')
    page = re.sub('<aside id="build-link">.*?</aside>', '', page)
    points = repertoire(runs(page))
    linked = page
    assets = {}
    for style in styles:
        filename = f'NovaKingstonSans-{style}.woff'
        url = '../build/woff/'+filename
        if page.count(url)!=1:
            raise ValueError(filename)
        asset = 'fonts/' + filename
        assets[asset] = embed(web/filename, points)
        linked = linked.replace(url, asset)
        page = page.replace(url,'data:font/woff;base64,'+base64.b64encode(assets[asset]).decode('ascii'))
    target = Path('build/docs')
    target.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=target) as tmp:
        folder = Path(tmp)
        (folder/'Specification.html').write_text(page,encoding='utf-8')
        (folder/'repository/fonts').mkdir(parents=True)
        for name, data in assets.items():
            (folder/'repository'/name).write_bytes(data)
        (folder/'repository/Specification.html').write_text(linked, encoding='utf-8')
        rows = []
        for i,row in enumerate(spacing):
            for j,svg in enumerate(re.findall('<svg .*?</svg>',row,re.S)):
                colour = '#006b61' if j else '#ab4317'
                state = 'on' if j else 'off'
                rows.append(f'<text x="{j*1000+24}" y="{i*400+38}" fill="{colour}" font-size="28">{styles[i]} · Kerning {state}</text>')
                rows.append(svg.replace('<svg ',f'<svg x="{j*1000}" y="{i*400+48}" fill="{colour}" width="1000" height="340" ',1))
        rows.insert(0,'<style>.guide,.baseline{stroke:#79938e}.measure{stroke:#a84823;stroke-width:3}</style><rect width="2000" height="2000" fill="#fffefa"/>')
        (folder/'spacing.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 2000 2000">'+''.join(rows)+'</svg>',encoding='utf-8')
        (target/'repository/fonts').mkdir(parents=True, exist_ok=True)
        for name in (*assets, 'Specification.html'):
            os.replace(folder/'repository'/name,target/'repository'/name)
        for name in ('spacing.svg','Specification.html'):
            os.replace(folder/name,target/name)
    print('Staged build/docs/Specification.html and build/docs/repository/Specification.html')


if __name__ == '__main__':
    render()
