"""Compare archived observations separately from release approval.

Raw observation fingerprints and the classified acceptance record must both match.
Each entry includes raw detector detail, not just rounded coordinates.
"""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path


def inventory(stream, faces, adjust=False):
    hashes = {name: hashlib.sha256() for name in faces}
    counts = Counter()
    classes = Counter()
    rows=csv.DictReader(stream)
    if rows.fieldnames!=_FIELDS:
        raise ValueError(('Unexpected observation header',rows.fieldnames))
    for row in rows:
        if None in row:
            raise ValueError(('Unexpected observation field',rows.line_num))
        face = row['Face']
        if face not in hashes:
            raise ValueError(('unknown face',face))
        entry = [row[k] for k in ('Glyph','Indicator','Detail','Contour','Edge','Classification')]
        if not all(entry):
            raise ValueError(('incomplete evidence',face,entry))
        if adjust and face==_FACE:
            entry=reconcile([face]+entry)[1:]
        hashes[face].update((json.dumps(entry,separators=(',',':'))+'\n').encode())
        counts[face] += 1
        classes[row['Classification']] += 1
    return {k:[counts[k],h.hexdigest()] for k,h in hashes.items()}, classes


# The raw archive is always retained. Only this independently measured
# rounding boundary has two permitted representations. Site, contour,
# classification, queue attribution and the actual CFF geometry are locked.
_FACE = 'NovaKingstonSansExtendedLetters-Monospace'
_FIELDS = ['Face','Glyph','Indicator','Detail','Contour','Edge','Classification']
_SITE = [_FACE,'letters739','dimple','(30, 0.781)','0','30','reverse tangent turn']
_ATTRIBUTION = 'line and curve / reverse tangent turn'
_APPROVED_OUTLINE = '7a2c97bcec70199c0a83b64f3c10dedf798bcea9de326ec83d4b451be39ef258'


def verify_site(root):
    import uharfbuzz as hb
    from fontTools.ttLib import TTFont
    from fontTools.pens.recordingPen import RecordingPen
    path = root / (_FACE+'.otf')
    with TTFont(path) as font:
        gid = font.getGlyphID('letters739')
    pen = RecordingPen()
    hb.Font(hb.Face(path.read_bytes())).draw_glyph_with_pen(gid,pen)
    digest = hashlib.sha256(json.dumps(pen.value,separators=(',',':')).encode()).hexdigest()
    if digest != _APPROVED_OUTLINE:
        raise ValueError(f'{_FACE} letters739 edge 30 | outline differs from the approved 2.1.0 contour')


def reconcile(row):
    if row == _SITE or row == _SITE+[_ATTRIBUTION]:
        return row[:3]+['(30, 0.782)']+row[4:]
    return row


def check(root, faces, evidence=None):
    manifest=Path('tests/fixtures/source-geometry.json')
    if hashlib.sha256(manifest.read_text().encode()).hexdigest()!='366df83e49bf403de6ce64291ae982c49ae6811eb15f43641e477cb462d8bff5':
        raise ValueError('Source inventory changed. Review script observations before release.')
    with (root/'review.csv').open(newline='') as f:
        current,classes=inventory(f,faces)
    expected=json.loads(Path('tests/fixtures/script-observations-2.1.0.json').read_text())
    changed=sorted(k for k in set(current)|set(expected) if current.get(k)!=expected.get(k))
    if evidence is not None:
        evidence['raw']=current
        evidence['reconciled']=[]
    if changed==[_FACE]:
        with (root/'review.csv').open(newline='') as f:
            corrected,_=inventory(f,faces,adjust=True)
        if corrected==expected:
            verify_site(root)
            changed=[]
            note=f'{_FACE} letters739 contour 0 edge 30 | measured 0.781°, approved 0.782°, exact outline verified'
            if evidence is not None:
                evidence['reconciled'].append(note)
            print(note)
    if changed:
        details=[f'{k} | observed {current.get(k)}, expected {expected.get(k)}' for k in changed]
        raise SystemExit('Changed geometry observations. Review JoinEvidence.csv, including disappeared sites.\n'+'\n'.join(details))
    print('Validated 2.1.0 observations across',len(current),'faces.')
    return classes


def queue_hash(file,adjust=False):
    digest=hashlib.sha256()
    count=0
    with file.open(newline='') as stream:
        for row in csv.reader(stream):
            if adjust:
                row=reconcile(row)
            digest.update((json.dumps(row,separators=(',',':'))+'\n').encode())
            count+=1
    return {'observations':count-1,'sha256':digest.hexdigest()}


def accepted(root,faces,evidence=None):
    report={} if evidence is None else evidence
    check(root,faces,report)
    expected=json.loads(Path('tests/fixtures/geometry-accepted-2.1.0.json').read_text())
    file=root/'unresolved.csv'
    actual=queue_hash(file)
    report['queue']=actual
    if report['reconciled']:
        if actual==expected or queue_hash(file,adjust=True)!=expected:
            raise ValueError('Raw and classified geometry evidence disagree at letters739 or another site')
    elif actual!=expected:
        raise ValueError(f'Geometry queue | observed {actual}, expected {expected}')
    return actual['observations']
