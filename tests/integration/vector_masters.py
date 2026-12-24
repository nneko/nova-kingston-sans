"""Validate native geometry and union integrity on new numeral masters."""
from pathlib import Path
import xml.etree.ElementTree as ET
from fontTools.pens.recordingPen import RecordingPen
import curve_quality
import unified_outlines
from fontTools.svgLib.path import parse_path
import pathops

curve_quality.controls()
unified_outlines.controls()
for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
    for name in ('Runic','Archaicnumbers','Ogham','Wedge'):
        sheet=ET.parse(Path('source',style,name+'.svg')).getroot()
        for node in sheet.iter():
            assert node.tag.split('}')[-1] in {'svg','g','path','text'},node.tag
            assert not any(k.endswith('href') or 'url(' in v for k,v in node.attrib.items())
        for g in sheet:
            key=style,name,g.get('id')
            assert len(g)==2 and g[0].tag.endswith('}path') and g[1].tag.endswith('}text'),key
            d=g[0].get('d')
            pen=RecordingPen()
            parse_path(d,pen)
            assert pen.value and not list(curve_quality.scan(pen.value)),key
            p=pathops.Path()
            parse_path(d,p.getPen())
            result=unified_outlines.check(p)
            assert result=='clear',(key,result)
        print(style,name,len(sheet))
