"""Document-only WOFFs. Never write to the distribution directories."""
from html.parser import HTMLParser
from io import BytesIO
from fontTools import subset
from fontTools.ttLib import TTFont

# Preserve the existing outline regression probes even on path-only plates.
PROBES = 'BNKingstonÉSsğś#$47ƞƟƠơƢƣŖŗĢĶķĻļŅņÇçĘę'


class Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ('style', 'script'):
            self.skip += 1
        for key, value in attrs:
            if value and key in ('aria-label', 'alt', 'title', 'placeholder'):
                self.parts.append(value)

    def handle_endtag(self, tag):
        if tag in ('style', 'script'):
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip and data.strip():
            self.parts.append(data)


def runs(page):
    parser = Text()
    parser.feed(page)
    parser.close()
    return parser.parts


def repertoire(parts):
    return set(range(32, 127)).union(map(ord, PROBES + ''.join(parts)))


def embed(path, points):
    options = subset.Options()
    options.layout_features = ['*']
    options.name_IDs = ['*']
    options.name_languages = ['*']
    options.glyph_names = True
    options.notdef_outline = True
    options.harfbuzz_repacker = False
    with TTFont(path, recalcTimestamp=False) as font:
        worker = subset.Subsetter(options=options)
        worker.populate(unicodes=points)
        worker.subset(font)
        font.flavor = 'woff'
        result = BytesIO()
        font.save(result)
        return result.getvalue()
