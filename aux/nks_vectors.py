"""Checksum-bound SVG recordings shared by independent source audits."""
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
from xml.etree import ElementTree as ET
import zlib
from fontTools import __version__
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path

VERSION = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
OPS = ('moveTo','lineTo','curveTo','qCurveTo','closePath','endPath')


def encode(source):
    svg = ET.fromstring(source)
    records = bytearray()
    meta = []
    for group in svg:
        pen = RecordingPen()
        parse_path(group[0].attrib['d'], pen)
        meta.append((group.attrib['id'], group.get('transform'), len(pen.value)))
        for op, points in pen.value:
            records.extend((OPS.index(op), len(points)))
            for point in points:
                records.extend(struct.pack('<dd', *point))
    header = json.dumps([svg.get('viewBox'),meta], separators=(',',':')).encode()
    return struct.pack('<I',len(header)) + header + records


def decode(data):
    pos = 4 + struct.unpack_from('<I',data)[0]
    view, meta = json.loads(data[4:pos])
    for name, transform, count in meta:
        commands = []
        for _ in range(count):
            op, size = data[pos], data[pos+1]
            pos += 2
            pts = tuple(struct.unpack_from('<dd',data,pos+i*16) for i in range(size))
            commands.append((OPS[op],pts))
            pos += 16*size
        yield name, transform, view, commands
    if pos != len(data):
        raise ValueError('Unexpected vector data')


def vectors(sheet):
    sheet = Path(sheet)
    source = sheet.read_bytes()
    if os.getenv('NKS_CACHE') == '0':
        yield from decode(encode(source))
        return
    key = hashlib.sha256(repr((VERSION,__version__,sys.version_info[:3])).encode()+source).digest()
    file = Path('build/cache/geometry')/sheet.parent.name/(sheet.name+'.bin')
    try:
        blob = file.read_bytes()
        if blob[:32] == key and blob[32:64] == hashlib.sha256(key+blob[64:]).digest():
            yield from decode(zlib.decompress(blob[64:]))
            return
    except FileNotFoundError:
        pass
    data = encode(source)
    payload = zlib.compress(data,1)
    file.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=file.parent,delete=False) as tmp:
        tmp.write(key+hashlib.sha256(key+payload).digest()+payload)
    os.replace(tmp.name,file)
    yield from decode(data)
