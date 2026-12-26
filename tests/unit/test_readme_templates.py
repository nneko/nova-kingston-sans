"""Verify the approved artwork, layout and sample coverage without compiling fonts."""
import hashlib
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, 'aux')
from readme_samples import FILES, LABEL, NAMES, ROOT, STYLES

refs = set(re.findall(r'\]\(docs/((?:samples/)?[^)]+\.svg)\)', Path('README.md').read_text()))
assert refs == set(FILES), refs ^ set(FILES)
expected = json.loads(Path('tests/gallery-layout.json').read_text())
assert set(expected) == set(NAMES)
assert {p.name for p in ROOT.glob('*.svg.in')} == {n+'.svg.in' for n in NAMES}
used = set()
for name in NAMES:
    text = (ROOT/(name+'.svg.in')).read_text(encoding='utf-8')
    assert hashlib.sha256(text.encode()).hexdigest() == expected[name], name
    root = ET.fromstring(text)
    assert 'Noncommercial' in root.find('{*}metadata').text
    labels = root.findall('.//{*}text')
    assert len(labels) == len(LABEL.findall(text)) > 0
    assert not root.findall('.//{*}use')
    used.update(node.attrib['data-face'] for node in labels)
    if name in ('editor','terminal'):
        assert all(node.get('data-face')=='Monospace' for node in labels if float(node.get('y'))>=150)
    if name in ('growing-light','growing-dark','poster'):
        images = root.findall('.//{*}image')
        assert len(images)==1 and images[0].get('{http://www.w3.org/1999/xlink}href').startswith('data:image/png;base64,')
        assert len([e for e in labels if e.get('data-mode') in ('fit','track')]) == 2
assert used == set(STYLES)
print('README artwork and layout fingerprints verified')

artwork_terms = Path('docs/samples/LICENSE.txt').read_bytes()
assert artwork_terms.strip() and artwork_terms in Path('LICENSE').read_bytes(), 'Gallery terms differ'
assert set(re.findall(r'^    ([a-z-]+[.]svg) +', artwork_terms.decode(), re.M)) == {
    Path(name).name for name in refs if name.startswith('samples/')
}, 'Gallery licence inventory differs from README samples'
