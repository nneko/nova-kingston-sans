import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'integration'))
from outline_compare import normalized


def contour(points):
    return ([('moveTo', ((10, 10),))] + [('lineTo', (p,)) for p in points]
            + [('closePath', ())])


class Compare(unittest.TestCase):
    def test_split_vertical_after_curve(self):
        # U+24AB Bold and SemiBold have an intermediate vertical point.
        for x, high, mid, low in [(847.7451684,432.5352156,303.7971852,79.7640696),
                                  (834.2938008,452.320578,303.7087008,79.7640912)]:
            head = [('moveTo', ((0,0),)), ('curveTo', ((2,3),(4,5),(x,high)))]
            tail = [('lineTo', ((x,low),)), ('closePath', ())]
            self.assertEqual(normalized(head+[('lineTo', ((x,mid),))]+tail), head+tail)

    def test_split_return(self):
        points=[(40,10),(40,40),(10,40)]
        for tail in ([(10,25)],[(10,25),(10,10)]):
            self.assertEqual(normalized(contour(points+tail)),contour(points))
        bent=contour(points+[(10.00001,25)])
        self.assertEqual(normalized(bent),bent)

    def test_diagonal_and_near_miss(self):
        split=contour([(15,20),(20,30),(30,50),(55,10)])
        from outline_compare import comparable
        plain=contour([(30,50),(55,10)])
        self.assertEqual(comparable(split,plain),(plain,plain))
        for point in [(15,20.00001),(35,60)]:
            damaged=contour([point,(30,50),(55,10)])
            self.assertEqual(comparable(damaged,plain)[0],damaged)
        doubled=split+split
        self.assertEqual(normalized(doubled),normalized(split)*2)

    def test_horizontal(self):
        self.assertEqual(normalized(contour([(20,10),(30,10),(40,10)])),
                         contour([(40,10)]))

    def test_kink_reversal_or_curve(self):
        for point in [(20,10.00001),(50,10),(5,10)]:
            path = contour([point,(40,10)])
            self.assertEqual(normalized(path), path)
        path = contour([(20,10),(40,10)])
        path[1] = ('curveTo', ((11,10),(19,10),(20,10)))
        self.assertEqual(normalized(path), path)


if __name__ == '__main__':
    unittest.main()
