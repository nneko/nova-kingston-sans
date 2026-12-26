"""Verify exact desktop publication, style metrics and fixed-grid shaping."""
import design_metrics as metrics
from pathlib import Path
import sys
import filecmp
import uharfbuzz as hb
from fontTools.ttLib import TTFont
sys.path.insert(0,"aux")
from notices import stems


def verify(src, dst, stem):
    mono = stem.endswith("-Monospace")
    assert filecmp.cmp(src,dst,shallow=False), stem
    with TTFont(dst,checkChecksums=2) as font:
        assert font["head"].unitsPerEm == metrics.UPM
        assert (font["OS/2"].sxHeight,font["OS/2"].sCapHeight) == metrics.STYLES[stem.rsplit('-',1)[-1]].os2_heights
        if mono:
            assert font["post"].isFixedPitch and "kern" not in font
            assert all(w in (0,metrics.MONO_ADVANCE) for w,_ in font["hmtx"].metrics.values())
            if "GPOS" in font:
                for feature in font["GPOS"].table.FeatureList.FeatureRecord:
                    if feature.FeatureTag in ("kern","dist"):
                        assert not feature.Feature.LookupListIndex


def fixed_grid(path):
    font = hb.Font(hb.Face(path.read_bytes()))
    letters = ''.join(map(chr, range(33,127)))
    runs = [a+b for a in letters for b in letters]
    runs += [l+u+t+r for u in 'ƯỨỪỬỮỰ' for t in 'TŢŤȚṬṮ'
             for l in ('', *'IlTJOMAa ') for r in ('', *'IlTJOMAa ')]
    runs += ['public let column: Int', 'filling minimum', '0123456789', '([{}])']
    for text in runs:
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(font, buf)
        assert len(buf.glyph_infos) == len(text) and all(i.codepoint for i in buf.glyph_infos), text
        for p in buf.glyph_positions:
            metrics.check_cell(text, p.x_advance, p.x_offset, p.y_offset)


for stem in stems():
    src = Path("build/expanded",stem+".otf")
    dst = Path("build/opentype",src.name)
    verify(src,dst,stem)
    if stem == "NovaKingstonSans-Monospace":
        fixed_grid(dst)
    print(stem, "verified")
