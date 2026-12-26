"""Monitor stroke mass independently for each new script, style and glyph."""
import design_metrics as dm
from pathlib import Path
from statistics import median
import csv
import json
from xml.etree import ElementTree as ET
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.svgLib.path import parse_path

def weight(d):
    a,p=AreaPen(None),PerimeterPen(None)
    parse_path(d,a)
    parse_path(d,p)
    return abs(2*a.value/p.value) if p.value else 0

import sys
sys.path.insert(0, str(Path('aux').resolve()))
from nks_jobs import ordered
from nks_vectors import vectors
from fontTools.pens.recordingPen import replayRecording


def measure_commands(sheet, name, commands):
    if sheet.stem == 'Notation' and name in TONE_MARKS:
        start = commands[0][1][0]
        closing = next(i for i, (op, _) in enumerate(commands) if op == 'closePath')
        op, points = commands[closing - 1]
        # The upper terminal returns to the horizontal stroke without
        # a straight closing edge or a reversal into the opening.
        if (op != 'curveTo' or points[-1] != start
                or abs(points[-2][1] - start[1]) > .001
                or points[0][1] >= start[1]
                or (start[0] - points[-2][0]) * (commands[1][1][-1][0] - start[0]) <= 0):
            raise AssertionError(f'{sheet} U+{TONE_MARKS[name]:04X} ({name}) has an invalid upper terminal. '
                                 'Check that the SVG and weight fixture come from the same source update.')
    a, p = AreaPen(None), PerimeterPen(None)
    replayRecording(commands, a)
    replayRecording(commands, p)
    return round(abs(2*a.value/p.value) if p.value else 0, 3)


TONE_MARKS = {f'notation{cp}': cp for cp in range(0xA700, 0xA708)}


def sheet_weights(task):
    sheet, key = task
    glyphs = {}
    for name, _, _, commands in vectors(sheet):
        assert name not in glyphs, (sheet, name)
        glyphs[name] = measure_commands(sheet, name, commands)
    assert glyphs, sheet
    if sheet.stem == 'Notation':
        assert TONE_MARKS.keys() <= glyphs.keys(), (sheet, 'missing tone mark')
    return key, glyphs


def measure():
    groups = json.loads(Path('source/family.json').read_text())
    tasks = [(Path('source',style,script.capitalize()+'.svg'), style+'/'+script)
             for style in ('Regular','SemiBold','Bold','Italic','Monospace')
             for scripts in groups.values() for script in scripts]
    return dict(ordered(sheet_weights, sorted(tasks, key=lambda t: -t[0].stat().st_size)))

if __name__=='__main__':
    values=measure()
    expected=json.loads(Path('tests/fixtures/script-weight.json').read_text())
    assert values.keys()==expected.keys()
    medians={}
    for key,glyphs in values.items():
        assert glyphs.keys()==expected[key].keys(),key
        for name,w in glyphs.items():
            ref=expected[key][name]*(dm.LEGACY_MONO if key.startswith('Monospace/') else dm.P1)
            tolerance = max(.25, .01 * ref)
            if abs(w-ref) > tolerance:
                style, script = key.split('/')
                sheet = Path('source', style, script.capitalize()+'.svg')
                raise AssertionError(f'{sheet} {name} measured {w}, expected {ref} ± {tolerance:.4f}')
        medians[key]=median(w for w in glyphs.values() if w>20)
    for key in medians:
        style,script=key.split('/')
        if style=='Regular':
            r,s,b=[medians[x+'/'+script] for x in ('Regular','SemiBold','Bold')]
            assert r<s<b,(script,r,s,b)
    print(len(values),'script sheets checked',sum(map(len,values.values())),'glyph weights')
