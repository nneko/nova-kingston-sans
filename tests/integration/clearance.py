"""Check real shaped distances, including pairs embedded in Monospace words."""
from design_rules import STYLES, EDITABLE, shape
from functools import lru_cache
import pathops
from PIL import ImageFont
from pathlib import Path
from fontTools.ttLib import TTFont
import string
import uharfbuzz as hb


def distances(path, style, cases):
    font=hb.Font(hb.Face(Path(path).read_bytes()))
    result=set()
    for word in cases:
        positions=shape(font,word)
        assert len(positions)==len(word),(style,word)
        for i,(left,right) in enumerate(zip(positions,positions[1:])):
            result.add((word[i:i+2],left[1]-left[2]+right[2]))
    if style=='Monospace':
        for l in 'IlTJOwAn ':
            for r in 'IlTJOwAn ':
                for a in string.ascii_letters:
                    text=' '.join(l+a+b+r for b in string.ascii_letters)
                    run=shape(font,text)
                    assert len(text)==len(run) and all(w==font.get_glyph_h_advance(gid) for gid,w,_ in run)
                    for j,b in enumerate(string.ascii_letters):
                        result.add((a+b,run[5*j+1][1]-run[5*j+1][2]+run[5*j+2][2]))
    return result


def gaps(path, cases, size):
    face=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC)
    @lru_cache(None)
    def profile(c):
        mask,(x,y)=face.getmask2(c,mode='L',anchor='ls')
        w,h=mask.size
        data=bytes(mask).translate(bytes(int(i>=128) for i in range(256)))
        result={}
        for k in range(h):
            row=data[k*w:(k+1)*w]
            if 1 in row:result[y+k]=(x+row.index(1),x+row.rindex(1)+1)
        return result
    @lru_cache(None)
    def required(pair):
        a,b=map(profile,pair)
        return max((a[y][1]-b[y][0] for y in a.keys()&b.keys()),default=0)
    for pair,advance in cases:
        yield round(advance*size/2000)-required(pair),pair


def vector_gaps(path,cases,size):
    font=hb.Font(hb.Face(Path(path).read_bytes()))
    @lru_cache(None)
    def ink(c):
        p=pathops.Path()
        font.draw_glyph_with_pen(font.get_nominal_glyph(ord(c)),p.getPen())
        return p
    # At every positive scale a nonzero intersection stays nonzero.
    for pair,advance in cases:
        a,b=map(ink,pair)
        if not len(a) or not len(b):
            yield advance*size/2000,pair
            continue
        space=advance+b.bounds[0]-a.bounds[2]
        if space>0:
            yield space*size/2000,pair
            continue
        right=b.transform(1,0,0,1,advance,0)
        common=pathops.op(a,right,pathops.PathOp.INTERSECTION)
        # Signed contact measure in scaled units. For disjoint interlocking
        # bounds, verify a positive clearance by moving the right outline.
        if len(common):
            yield -sum(abs(c.area) for c in common.contours)**.5*size/2000,pair
        else:
            probe=b.transform(1,0,0,1,advance-.01,0)
            yield (0 if len(pathops.op(a,probe,pathops.PathOp.INTERSECTION)) else .01)*size/2000,pair

def check_vectors(path,cases,style):
    bad=[(gap,pair) for gap,pair in vector_gaps(path,cases,2000) if gap<0]
    print(style,len(cases),'vector pairs checked',len(bad),bad[:8],flush=True)
    assert not bad,(style,bad[:10])


if __name__=='__main__':
    for style in STYLES:
        path=Path('build/core/opentype')/('NovaKingstonSans-'+style+'.otf')
        # Include the legacy first lookup pairs as well as new letter pairs.
        f=TTFont(path)
        chars={v:chr(k) for k,v in f.getBestCmap().items()}
        cases={a+b for a in string.ascii_letters for b in string.ascii_letters}
        for lookup in f['GPOS'].table.LookupList.Lookup:
            if lookup.LookupType!=2:continue
            for t in lookup.SubTable:
                for j,l in enumerate(t.Coverage.glyphs):
                    if t.Format==1:
                        cases.update(chars[l]+chars[p.SecondGlyph] for p in t.PairSet[j].PairValueRecord)
                    else:
                        row=t.Class1Record[t.ClassDef1.classDefs.get(l,0)]
                        for r,b in t.ClassDef2.classDefs.items():
                            if row.Class2Record[b].Value1.XAdvance:cases.add(chars[l]+chars[r])
        offsets=distances(path,style,cases)
        check_vectors(path,offsets,style)
        for size in (16,24,32,48,64,96,160,400):
            gap,pair=min(gaps(path,offsets,size))
            print(style,size,len(offsets),gap,pair,flush=True)
            assert gap>=0,(style,size,pair,gap)
