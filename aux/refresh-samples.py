"""Refresh embedded sample fonts without changing the specification prose or CSS."""
import base64
import io
from pathlib import Path
import re
import sys
from fontTools import subset
from fontTools.ttLib import TTFont

source = Path(sys.argv[1] if len(sys.argv)>1 else 'docs/Specification.html')
dest = Path(sys.argv[2] if len(sys.argv)>2 else 'build/Specification.html')
page = source.read_text(encoding='utf-8')
pattern = r'data:font/woff;base64,[A-Za-z0-9+/=]+'
if len(re.findall(pattern, page)) != 5:
    raise ValueError('Expected five WOFF samples')
faces = iter(['Regular','Bold','SemiBold','Italic','Monospace'])


def sample(match):
    face = next(faces)
    options = subset.Options()
    options.name_IDs = ['*']
    options.layout_features = ['*']
    options.recalc_timestamp = False
    font = TTFont(f'build/core/opentype/NovaKingstonSans-{face}.otf', recalcTimestamp=False)
    part = subset.Subsetter(options=options)
    part.populate(unicodes=list(range(32,592))+list(range(8192,8304))+[0x2212,0x2192,0x394])
    part.subset(font)
    font.flavor = 'woff'
    buf = io.BytesIO()
    font.save(buf)
    return 'data:font/woff;base64,'+base64.b64encode(buf.getvalue()).decode('ascii')


result = re.sub(pattern, sample, page)
with dest.open('x',encoding='utf-8') as output:
    output.write(result)
