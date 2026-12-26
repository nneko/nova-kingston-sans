"""Exercise final shipping files at text sizes and the original clearance sizes."""
import design_metrics as metrics
from pathlib import Path
from clearance import gaps, vector_gaps, distances
from design_rules import STYLES

ascii_set = ''.join(map(chr,range(33,127)))
pairs = {x+y for x in ascii_set for y in ascii_set}
assert len(pairs) == 8836
horn = {u+t for u in 'ƯỨỪỬỮỰ' for t in 'TŢŤȚṬṮ'}
failures = []
for style in STYLES:
    path = Path("build/opentype", "NovaKingstonSans-"+style+".otf")
    mono = style == "Monospace"
    if mono:
        offsets = {(word,metrics.MONO_ADVANCE) for word in pairs | horn}
    else:
        offsets = distances(path,style,pairs)
    for size in (2000,12,14,16,24,32,48,64,96,160,400):
        measure = vector_gaps if size==2000 else gaps
        bad = [(g,p) for g,p in measure(path,offsets,size)
               if not metrics.clearance_ok(g,size,mono)]
        print(style,size,len(offsets),len(bad),bad[:10],flush=True)
        if bad:
            failures.append((style,size,len(bad)))
assert not failures, failures
