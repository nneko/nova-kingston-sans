"""Cache the cmap and hmtx inputs, leaving each comparison to its own test."""
from xml.etree import ElementTree as ET
from pathlib import Path
import hashlib
import json
import os
import sys
import tempfile
import zlib

VERSION = hashlib.sha256(Path(__file__).read_bytes()).digest()


def mappings(path):
    path = Path(path)
    raw = path.read_bytes()
    use_cache = os.getenv('NKS_CACHE') != '0'
    key = hashlib.sha256(VERSION + repr(sys.version_info[:3]).encode() + raw).digest()
    dest = Path('build/cache/mappings')/path.parent.name/(path.name+'.bin')
    if use_cache and dest.exists():
        blob = dest.read_bytes()
        if blob[:32] == key and blob[32:64] == hashlib.sha256(key+blob[64:]).digest():
            return json.loads(zlib.decompress(blob[64:]))
    root = ET.fromstring(raw)
    codes = [[m.get('name'),int(m.get('code'),0)] for m in root.iter('map') if m.get('code')]
    widths = {m.get('name'):int(m.get('width')) for m in root.iter('mtx') if m.get('width') is not None}
    if use_cache:
        payload = zlib.compress(json.dumps([codes,widths],separators=(',',':')).encode(),1)
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as tmp:
            tmp.write(key+hashlib.sha256(key+payload).digest()+payload)
        os.replace(tmp.name,dest)
    return [codes,widths]
