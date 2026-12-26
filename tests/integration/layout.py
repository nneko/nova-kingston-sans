"""Shape through all GPOS lookups, including fixed mono placement."""
import design_metrics as dm
from design_rules import STYLES, shape, require_features
from fontTools.ttLib import TTFont
import string
import uharfbuzz as hb

words = ('The quick brown fox jumps over the lazy dog. Kingston AVATAR Warsaw Toffee '
         'Build multiple filter ultra half love always style text edge cold brick crowd '
         'grown brow morning NIN OT MOTOR Type little 47? ŔÉ Áŕ').split()
for style in STYLES:
    path = 'build/core/opentype/NovaKingstonSans-'+style+'.otf'
    f = TTFont(path)
    require_features(f)
    font = hb.Font(hb.Face(open(path,'rb').read()))
    cm = f.getBestCmap()
    mono = style == 'Monospace'
    for text in words + [a+b for a in string.ascii_letters for b in string.ascii_letters]:
        on = shape(font,text)
        off = shape(font,text,False)
        assert [g for g,w,x in on] == [f.getGlyphID(cm[ord(c)]) for c in text], (style,text)
        assert all(w>0 for g,w,x in on)
        if mono:
            assert all(w==dm.MONO_ADVANCE and x==0 for g,w,x in on+off),(style,text,on)
        else:
            assert all(abs(a-b)<b/2 for (_,a,_),(_,b,_) in zip(on,off)),(style,text)
    for text in ('brown','NIN','OT','morning') if mono else ('Ty','to','tt','ld','lt'):
        a,b=shape(font,text),shape(font,text,False)
        if mono:
            assert a==b,(style,text)
        else:
            assert sum(v for _,v,_ in a)<sum(v for _,v,_ in b),(style,text)
    print(style,'layout and fixed cell checks passed')
