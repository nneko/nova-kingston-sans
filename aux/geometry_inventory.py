"""Compare archived observations separately from release approval.

Raw observation fingerprints and the classified acceptance record must both match.
Each entry includes raw detector detail, not just rounded coordinates.
"""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path


def inventory(stream, faces):
    hashes = {name: hashlib.sha256() for name in faces}
    counts = Counter()
    classes = Counter()
    for row in csv.DictReader(stream):
        face = row['Face']
        if face not in hashes:
            raise ValueError(('unknown face',face))
        entry = [row[k] for k in ('Glyph','Indicator','Detail','Contour','Edge','Classification')]
        if not all(entry):
            raise ValueError(('incomplete evidence',face,entry))
        hashes[face].update((json.dumps(entry,separators=(',',':'))+'\n').encode())
        counts[face] += 1
        classes[row['Classification']] += 1
    return {k:[counts[k],h.hexdigest()] for k,h in hashes.items()}, classes


def check(root, faces):
    with (root/'review.csv').open(newline='') as f:
        current,classes=inventory(f,faces)
    expected=json.loads(Path('tests/fixtures/script-observations-2.0.1.json').read_text())
    changed=sorted(k for k in set(current)|set(expected) if current.get(k)!=expected.get(k))
    if changed:
        raise SystemExit('Changed geometry observations in '+', '.join(changed)+
                         '. Review JoinEvidence.csv, including disappeared observations.')
    print('Raw observations match the 2.0.1 inventory across',len(current),'faces.')
    return classes

def queue_hash(file):
    # Hash decoded rows to avoid platform-specific newline differences.
    digest=hashlib.sha256()
    count=0
    with file.open(newline='') as stream:
        reader=csv.reader(stream)
        for row in reader:
            digest.update((json.dumps(row,separators=(',',':'))+'\n').encode())
            count+=1
    return {'observations':count-1,'sha256':digest.hexdigest()}

def accepted(root,faces):
    check(root,faces)
    expected=json.loads(Path('tests/fixtures/geometry-accepted-2.0.1.json').read_text())
    actual=queue_hash(root/'unresolved.csv')
    if actual!=expected:
        raise ValueError('Geometry review differs from the accepted 2.0.1 inventory')
    return actual['observations']
