"""Validate the gallery against the current desktop distribution and original artwork."""
import sys
import re
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, 'aux')
from banner import banner
from readme_samples import FONTS, LABEL, NAMES, ROOT, SITE, render, readme

assert (SITE.parent/'README.md').read_bytes() == readme()
assert (SITE/'banner.svg').read_text() == banner(FONTS/'NovaKingstonSans-Regular.otf', False)
assert (SITE/'samples/LICENSE.txt').read_bytes() == Path('docs/samples/LICENSE.txt').read_bytes()
groups = re.compile(r'<g aria-label="[^"]*" data-face="[^"]+"[^>]*>.*?</g>', re.S)
for name in NAMES:
    source = (ROOT/(name+'.svg.in')).read_text(encoding='utf-8')
    image = (SITE/'samples'/(name+'.svg')).read_bytes()
    assert image == render(name), (name, 'stale outlines or positioning')
    xml = image.decode('utf-8')
    assert groups.sub('@', xml) == LABEL.sub('@', source), (name, 'artwork or layout changed')
    root = ET.fromstring(image)
    assert not root.findall('.//{*}text')
    labels = [(n.text,n.get('data-face')) for n in ET.fromstring(source).findall('.//{*}text')]
    actual = [(n.get('aria-label'),n.get('data-face')) for n in root.findall('.//{*}g') if n.get('data-face')]
    assert actual == labels, name
    print(name,len(labels),'labels and unchanged artwork verified')
