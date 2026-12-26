"""Check actual cubic extrema against the Latin design guides in every weight."""
import design_metrics as dm
from pathlib import Path
from string import ascii_letters
import unicodedata, json
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen, replayRecording


def bounds(commands):
    pen = BoundsPen(None)
    replayRecording(commands, pen)
    return pen.bounds


def measure(glyph):
    pen = RecordingPen()
    glyph.draw(pen)
    contours = []
    for op, pts in pen.value:
        if op == 'moveTo':
            contours.append([])
        contours[-1].append((op, pts))
    heights = []
    for contour in contours:
        _, bottom, _, top = bounds(contour)
        if bottom >= 700 or top <= 210:
            continue
        for op, pts in contour:
            if op == 'curveTo':
                box = bounds([('moveTo', (previous,)), (op, pts), ('endPath', ())])
                heights.extend(box[1::2])
            if pts:
                previous = pts[-1]
                heights.append(previous[1])
    return heights


def verify(font, style):
    glyphs = font.getGlyphSet()
    assert (font['OS/2'].sxHeight, font['OS/2'].sCapHeight) == ((1020,1372) if style=='Monospace' else (1102,1577))
    revised = set(json.loads(Path('tests/optical-masters.json').read_text())[style])
    factor = dm.STYLES[style].inherited
    # U+01C5 consists of D, its counter, z and a detached caron.
    pen = RecordingPen()
    glyphs[font.getBestCmap()[0x01C5]].draw(pen)
    parts = []
    for op, pts in pen.value:
        if op == 'moveTo':
            parts.append([])
        parts[-1].append((op, pts))
    cap, counter, lower, mark = [bounds(part) for part in parts]
    for box, target in ((cap, 1460), (lower, 1020)):
        assert abs(box[1]) < .01 and abs(box[3]-target*factor) < .01, (style, 'ǅ', box)
    assert mark[1] > lower[3] and mark[3] > cap[3], (style, 'caron', mark)
    count = 0
    for cp, name in font.getBestCmap().items():
        char = chr(cp)
        source = chr(cp-65248) if 0xff21 <= cp <= 0xff5a else char
        decomposed = unicodedata.normalize('NFD', source)
        base = decomposed[0]
        if base not in ascii_letters or not all(unicodedata.combining(m) for m in decomposed[1:]):
            continue
        is_mono_edit = style=='Monospace' and f'{cp:04X}' in revised
        y = [value/(1 if is_mono_edit else factor) for value in measure(glyphs[name])]
        bottom, top = min(y), max(y)
        if is_mono_edit:
            from design_rules import check_mono
            check_mono(font,char)
            count+=1
            continue
        if base in 'bdhk':
            top = max(v for v in y if v < 1120)
        if base in 'pq':
            bottom = min(v for v in y if v > -120)
        # Connected horns and below-base marks may determine the outer extremum.
        if base not in 'flt' and '\u031b' not in decomposed:
            assert abs(top-((dm.STYLES['Monospace'].cap if is_mono_edit else 1460) if base.isupper() else 1020)) < .01, (style,char,'top',top)
        if base not in 'gjy' and not set(decomposed).intersection('\u0327\u0328'):
            assert abs(bottom) < .01, (style,char,'bottom',bottom)
        count += 1
    print(style, count, 'Latin base and derivative heights checked')


if __name__ == '__main__':
    for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
        with TTFont(Path('build/core/opentype')/f'NovaKingstonSans-{style}.otf') as font:
            verify(font, style)
