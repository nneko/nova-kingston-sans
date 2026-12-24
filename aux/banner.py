"""Draw a self-contained repository banner with outlines and compiled pair positioning."""
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen

def line(f, text):
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    table, = f['GPOS'].table.LookupList.Lookup[0].SubTable
    names = [cmap[ord(ch)] for ch in text]
    x = 0
    cells = []
    bounds = BoundsPen(gs)
    path = SVGPathPen(gs, ntos=lambda v: str(round(v, 3)))
    for i, name in enumerate(names):
        cells.append(x)
        for pen in (path, bounds):
            gs[name].draw(TransformPen(pen, (1,0,0,1,x,0)))
        x += gs[name].width
        if i+1 < len(names) and name in table.Coverage.glyphs:
            row = table.Class1Record[table.ClassDef1.classDefs.get(name,0)]
            value = row.Class2Record[table.ClassDef2.classDefs.get(names[i+1],0)].Value1
            if value:
                x += value.XAdvance
    return path.getCommands(), bounds.bounds, cells

title = 'Nova Kingston Sans'
from construction import face, specimen_row

def banner(regular, guided):
    font = face(regular)
    title_font = TTFont(regular.with_name("NovaKingstonSans-SemiBold.otf") if guided else regular)
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="560" viewBox="0 0 1000 400" role="img">',
           '<rect width="100%" height="100%" fill="#f0f5ef"/>', '<g transform="scale(.625)" fill="#123841">']
    def put(d,x,y,z,colour):
        svg.append(f'<path fill="{colour}" transform="translate({x:.3f} {y:.3f}) scale({z:.8f} {-z:.8f})" d="{d}"/>')

    d,(l,b,r,t),cells = line(title_font,title)
    z = 1480/(r-l)
    origin = 60-l*z
    baseline = 110+(t+b)*z/2
    cap = baseline-line(title_font,'H')[1][3]*z
    shoulder = baseline-line(title_font,'n')[1][3]*z
    desc = baseline-line(title_font,'g')[1][1]*z
    def guide(x1,y1,x2,y2,opacity=.65,dash='none'):
        svg.append(f'<path d="M{x1:.2f} {y1:.2f} L{x2:.2f} {y2:.2f}" fill="none" stroke="#cc5b32" stroke-width="1.6" stroke-opacity="{opacity}" stroke-dasharray="{dash}"/>')

    if guided:
        # Confine the construction marks to the middle word.
        left = origin + cells[title.index('K')]*z - 6
        right = origin + cells[title.rindex(' ')]*z + 6
        for y in (cap,shoulder,baseline):
            guide(left,y,right,y,.63,'6 6' if y==shoulder else 'none')
            for edge in (left,right):
                guide(edge,y-5,edge,y+5,.78)
        gindex=title.index('g')
        guide(origin+cells[gindex]*z-10,desc,origin+cells[gindex+1]*z+10,desc,.88)
    put(d,origin,baseline,z,'#123841')
    svg.append('</g><g fill="#123841">')
    return specimen_row(font, "".join(svg))+"</g></svg>"

if __name__ == "__main__":
    result = banner(Path("build/core/opentype/NovaKingstonSans-Regular.otf"), False)
    Path(sys.argv[1]).write_text(result.replace("<svg ", '<svg width="1400" height="560" ', 1)+"\n", encoding="utf-8")
