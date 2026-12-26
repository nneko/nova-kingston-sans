"""Three construction studies per script inventory entry, shaped in the matching face."""
from functools import lru_cache
from html import escape
import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from construction import face
from guide_diagrams import num

# Use a single font for each cluster, including all its combining marks.
STUDIES = {
 'Adlam': ('𞤀 𞤀𞤣 𞤢𞥄','Set the body|Match entry and exit|Reserve mark space'),
 'Arabic': ('ب بب بِ','Keep dots clear|Join on a tangent|Separate lower marks'),
 'Armenian': ('ա բ գ','Set body width|Raise the stem|Drop the hook'),
 'Balinese': ('ᬓ ᬓ᭄ᬓ ᬓᬶ','Open the body|Fit the subjoined form|Clear the upper sign'),
 'Bamum': ('ꚠ ꚡ 𖠀','Set the main body|Compare small details|Keep historic proportions'),
 'Bengali': ('ক কি ৰৱ','Hang from the headline|Allow left space|Distinguish Assamese forms'),
 'Bopomofo': ('ㄅ ㄅˊ ㄅ˙','Compact body|Place the tone outside|Clear the initial stroke'),
 'Braille': ('⠁ ⠉ ⣿','Locate dot one|Match column pitch|Check all eight sites'),
 'Canadian Aboriginal': ('ᐃ ᐅ ᐠ','Centre the syllable|Rotate and rebalance|Reduce the final'),
 'Cherokee': ('Ꭰ ꭰ Ꭱ','Set the capital|Preserve the case pair|Check projections'),
 'Common': ('? ⁰² ₀₂','Open the hook|Balance superiors|Balance inferiors'),
 'Coptic': ('Ϣ ϣ Ϥ','Set the branches|Retain lower-case rhythm|Leave upper space'),
 'Cuneiform': ('𒀀 𒀁 𒀂','Shape each wedge|Retain direction|Separate groups'),
 'Cyrillic': ('Ж Й Ї','Balance the centre|Clear the breve|Separate both dots'),
 'Devanagari': ('क कि र्क','Set the headline|Reserve pre-base space|Fit reph above'),
 'Egyptian Hieroglyphs': ('𓀀 𓀁 𓏺','Keep orientation|Retain the gesture|Keep tallies separate'),
 'Ethiopic': ('ሀ ሁ ሂ','Establish the series|Add the side stroke|Keep the body height'),
 'Georgian': ('ა ბ Ა','Establish the loop|Extend the ascender|Set Mtavruli height'),
 'Greek': ('σ ς ϋ','Open the body|Turn the final tail|Separate the dialytika'),
 'Gujarati': ('ક કિ કુ','Keep an open top|Allow vowel reach|Clear the lower form'),
 'Gurmukhi': ('ਕ ਕੰ ਕੱ','Align the headline|Place tippi|Distinguish addak'),
 'Han': ('木 林 森','Set the outer field|Balance components|Lighten dense strokes'),
 'Hangul': ('가 각 앙','Place initial and vowel|Fit the final inside|Keep both rings open'),
 'Hebrew': ('ד ר ך','Project the roof|Round the shoulder|Extend the final'),
 'Hiragana': ('つ っ づ','Sweep the curve|Reduce small kana|Keep two voicing marks'),
 'Inherited': ('a á ấ','Start at the base|Attach without advance|Stack beyond the first'),
 'Javanese': ('ꦏ ꦏ꧀ꦏ ꦏꦶ','Set the main loop|Place the pasangan|Separate the vowel'),
 'Kannada': ('ಕ ಕ್ಕ ಕು','Keep loops open|Fit the lower consonant|Check side clearance'),
 'Katakana': ('シ ツ ー','Compare stroke axes|Turn the short strokes|Centre the long mark'),
 'Khmer': ('ក ក្ក កេ','Set the body|Stack the coeng|Fit the wrapping vowel'),
 'Lao': ('ກ ກິ ກິ່','Preserve the loop|Reserve vowel height|Raise the tone'),
 'Latin': ('Ą Ŗ ấ','Continue the foot|Detach the comma|Clear the circumflex'),
 'Malayalam': ('ക ക്ക ൻ','Open the loop|Retain the conjunct|Finish the chillu'),
 'Mongolian': ('ᠮ ᠮᠣ ᠮᠣᠩ','Place the spine|Connect downwards|Retain contextual forms'),
 'Myanmar': ('က ကျ ကု','Set the round body|Fit the medial|Clear the vowel'),
 'Ogham': ('ᚁ ᚂ ᚆ','Place one stroke|Preserve count|Change the side'),
 'Oriya': ('କ କି କା','Round the crown|Clear the top|Allow side reach'),
 'Proto Cuneiform': ('\U000125b6 \U000125b7 \U000125b8','Set the impression|Preserve the grouping|Match orientation'),
 'Runic': ('ᚠ ᚢ ᚨ','Align the stave|Keep the junction clean|Space the branches'),
 'Seal': ('\U0003d000 \U0003d001 \U0003d002','Set stroke depth|Ease the bends|Keep channels open'),
 'Sinhala': ('ක කි කා','Allow the curl|Fit the vowel|Space the cluster'),
 'Syriac': ('ܒ ܒܒ ܒܰ','Set the baseline|Continue the join|Clear the points'),
 'Tai Tham': ('ᨠ ᨠ᩠ᨠ ᨠᩥ','Place the body|Fit the lower stack|Allow the vowel tier'),
 'Tamil': ('க க் கி','Turn the terminal|Separate the pulli|Keep the opening'),
 'Tangut': ('𗀀 𗀁 𗀂','Balance the field|Space components|Distinguish hooks'),
 'Telugu': ('క క్క కా','Shape the head|Reduce the conjunct|Allow vowel reach'),
 'Thai': ('ก กิ กิ่','Open the head|Add the upper vowel|Clear the second tier'),
 'Tibetan': ('ཀ ཀྐ ཀི','Align the head|Set the subjoined form|Separate the vowel'),
 'Vai': ('ꔀ ꔁ ꔂ','Fix orientation|Space repeated parts|Keep details separate'),
 'Yi': ('ꀀ ꀁ ꀂ','Centre in the square|Compare branch direction|Preserve stroke count'),
}


@lru_cache(maxsize=4)
def load(path):
    return face(path)


def study(files, script, sample):
    font = next((load(p) for p in files if all(load(p).get_nominal_glyph(ord(c)) for c in sample)), None)
    if font is None:
        raise ValueError((script, sample, 'missing construction sample'))
    buf=hb.Buffer()
    buf.add_str(sample)
    buf.guess_segment_properties()
    if script=='Mongolian':
        buf.direction='ttb'
    hb.shape(font,buf)
    x=y=0
    paths=[]
    box=BoundsPen(None)
    for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
        if not info.codepoint:
            raise ValueError((script,sample,'missing shaped glyph'))
        matrix=(1,0,0,1,x+pos.x_offset,y+pos.y_offset)
        pen=SVGPathPen(None,ntos=lambda v:num(v))
        for dest in (pen,box):
            font.draw_glyph_with_pen(info.codepoint,TransformPen(dest,matrix))
        if pen.getCommands():
            paths.append('<path d="'+pen.getCommands()+'"/>')
        x+=pos.x_advance
        y+=pos.y_advance
    return box.bounds,''.join(paths)


@lru_cache(maxsize=1)
def inventory(folder):
    from fontTools.ttLib import TTFont
    result = {}
    for path in sorted(folder.glob('NovaKingstonSans*-Regular.otf')):
        with TTFont(path, lazy=True) as font:
            result[path] = set(font.getBestCmap())
    return result


def studies(folder,script):
    examples,labels=STUDIES[script]
    values=[]
    assert len(examples.split())==len(labels.split("|"))==3
    for sample,caption in zip(examples.split(),labels.split('|')):
        files=[p for p,cm in inventory(folder).items() if set(map(ord,sample)) <= cm]
        box,path=study(files,script,sample)
        a,b,c,d=box
        values.append((sample,caption,box,path))
    z=min(274/max(box[2]-box[0] for _,_,box,_ in values),
          172/(max(box[3] for _,_,box,_ in values)-min(box[1] for _,_,box,_ in values)))
    y=12+max(box[3] for _,_,box,_ in values)*z
    svg=''
    for i,(sample,caption,(a,b,c,d),path) in enumerate(values):
        cx=166+i*334
        ids=' '.join(f'U+{ord(c):04X}' for c in sample)
        svg+=(f'<g transform="translate({cx-(a+c)*z/2:g} {y:g}) scale({z:g} {-z:g})"><title>{ids}</title>{path}</g>'
              f'<text x="{cx}" y="214" text-anchor="middle">{escape(caption)}</text>'
              f'<text class="dimensions" x="{cx}" y="244" text-anchor="middle">{num(c-a)} × {num(d-b)}</text>')
    return (f'<div class="scroll"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 264" '
            f'class="construction script" role="img" aria-label="{script} construction · {escape(labels.replace("|",", "))}">{svg}</svg></div>')
