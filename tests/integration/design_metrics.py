"""Independent Nova Kingston Sans 2.1.0 design values, in font units.

Keep the common P1 transform separate from legacy Mono and revised Mono.
Never infer an expected value from the output being checked.
"""
from dataclasses import dataclass
from math import isfinite

UPM = 2000
MONO_ADVANCE = 1240
P1 = 1.08
LEGACY_MONO = .775
COORDINATE_ERROR = .01
EXTREMA_ERROR = .01
STEM_ERROR = .1
MIN_GRID_GAP = 63.98


@dataclass(frozen=True)
class Metrics:
    cap: float
    x_height: float
    stem: float
    join_radius: float
    # Iota and upsilon anchor x, common base y, mark x and y.
    greek: tuple
    scale: float = P1
    inherited: float = P1

    @property
    def os2_heights(self):
        return round(self.x_height), round(self.cap)


def proportional(stem, radius, greek):
    return Metrics(1460*P1, 1020*P1, stem*P1, radius*P1, greek)


STYLES = {
    'Regular': proportional(170, 38, (234,615,1445,-678,1782)),
    'SemiBold': proportional(216, 48.3, (253,633,1475,-678,1782)),
    'Bold': proportional(242, 54.1, (264,644,1490,-678,1782)),
    'Italic': proportional(170, 38, (366,626,1445,-487,1782)),
    'Monospace': Metrics(1371.5448, 1020, 186.446, 38,
                         (555,620,1037,-719,1279), 1, LEGACY_MONO),
}


def near(style, letter, rule, actual, expected, tolerance):
    if not isfinite(actual) or abs(actual-expected) >= tolerance:
        raise AssertionError(
            f'{style} U+{ord(letter):04X} {letter} | {rule} | '
            f'measured {actual}, expected {expected}, error must be < {tolerance} units')


def check_height(style, char, units, low, high):
    metrics = STYLES[style]
    if str(units) != str(UPM):
        raise ValueError(f'{style} {char} | units per em {units}, expected {UPM}')
    near(style, char, 'baseline', low, 0, EXTREMA_ERROR)
    near(style, char, 'cap height' if char.isupper() else 'x-height',
         high, metrics.cap if char.isupper() else metrics.x_height, EXTREMA_ERROR)


def check_cell(pair, advance, x_offset, y_offset):
    if (advance, x_offset, y_offset) != (MONO_ADVANCE, 0, 0):
        raise AssertionError(f'Monospace {pair!r} | expected ({MONO_ADVANCE}, 0, 0), '
                             f'measured {(advance, x_offset, y_offset)}')


def clearance_ok(gap, size, mono):
    return isfinite(gap) and gap >= (MIN_GRID_GAP if mono and size == UPM else 0)


def fullwidth_offset(style, narrow, wide):
    # Advances round independently after scaling. Recover the design grid first.
    scale = STYLES[style].scale
    return (round(wide/scale) - round(narrow/scale))*scale/2
