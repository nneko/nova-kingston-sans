"""Build script additions from editable SVG outlines and TTX layout."""
from pathlib import Path
from xml.etree import ElementTree as ET
import sys
from fontTools.ttLib import TTFont, getTableClass
from fontTools.merge import Merger
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.svgLib.path import parse_path
from fontTools import subset
from fontTools.fontBuilder import FontBuilder

import json
GROUPS=json.loads(Path('source/family.json').read_text())
def build(style,group,scripts):
    base=TTFont(f'build/core/opentype/NovaKingstonSans-{style}.otf',recalcTimestamp=False,recalcBBoxes=False,cfg={'fontTools.ttLib.tables.otBase:USE_HARFBUZZ_REPACKER':False})
    root=Path('source',style)
    if group:
        options=subset.Options()
        options.name_IDs=['*']
        sub=subset.Subsetter(options=options)
        sub.populate(unicodes=list(range(32,127))+[160,0x200c,0x200d,0x25cc])
        sub.subset(base)
    order=list(base.getGlyphOrder())
    cmap=dict(base.getBestCmap())
    top=base['CFF '].cff[0]
    cs=top.CharStrings
    fonts=[base]
    for script in scripts:
        f=TTFont()
        f.importXML(root/(script.capitalize()+'.ttx'))
        if style=='Monospace' and 'GPOS' in f:
            for rec in f['GPOS'].table.FeatureList.FeatureRecord:
                if rec.FeatureTag in ('kern','dist'):
                    rec.Feature.LookupListIndex=[]
                    rec.Feature.LookupCount=0
        fonts.append(f)
        for cp,name in f.getBestCmap().items():
            cmap.setdefault(cp,name)
        svg=ET.parse(root/(script.capitalize()+'.svg'))
        for g in svg.getroot():
            key=g.attrib['id']
            assert key not in cs.charStrings
            width,lsb=f['hmtx'][key]
            pen=T2CharStringPen(width,None,roundTolerance=0)
            parse_path(g[0].attrib['d'],pen)
            char=pen.getCharString(private=top.Private,globalSubrs=top.GlobalSubrs)
            if cs.charStringsAreIndexed:
                cs.charStrings[key]=len(cs.charStringsIndex)
                cs.charStringsIndex.append(char)
            else:
                cs.charStrings[key]=char
            order.append(key)
            base['hmtx'][key]=(width,lsb)
    assert len(order)<=65535
    top.charset=order
    base.setGlyphOrder(order)
    base['maxp'].numGlyphs=len(order)
    fb=FontBuilder(font=base)
    fb.setupCharacterMap(cmap)
    merger=Merger()
    merger.fonts=fonts
    merger.glyphOrder=order
    merger.duplicateGlyphsPerFont=[{} for _ in fonts]
    for font in fonts:
        merger._preMerge(font)
    for tag in ['GDEF','GSUB','GPOS']:
        tables=[font.get(tag,NotImplemented) for font in fonts]
        if all(table is NotImplemented for table in tables):
            continue
        result=getTableClass(tag)(tag).merge(merger,tables)
        if result is not NotImplemented and result is not False:
            base[tag]=result
    merger._postMerge(base)
    base['OS/2'].recalcUnicodeRanges(base)
    ps='NovaKingstonSans'+group+'-'+style
    family='Nova Kingston Sans'+(' '+group.replace('Extended','Extended ') if group else '')
    names={1:family if style in ('Regular','Bold','Italic') else family+' '+style,2:style if style in ('Bold','Italic') else 'Regular',3:top.version+';NOVA;'+ps,4:family+' '+style,6:ps,16:family,17:style}
    for record in base['name'].names:
        if record.nameID in names:
            record.string=names[record.nameID].encode(record.getEncoding())
    top.FamilyName=family
    top.FullName=names[4]
    base['CFF '].cff.fontNames=[ps]
    target=Path('build/expanded')
    target.mkdir(parents=True,exist_ok=True)
    base.save(target/(ps+'.otf'))
    print(ps,len(cmap),len(order),flush=True)
if __name__=='__main__':
    for style in sys.argv[1:] or ['Regular','SemiBold','Bold','Italic','Monospace']:
        for group,scripts in GROUPS.items():
            build(style,group,scripts)

