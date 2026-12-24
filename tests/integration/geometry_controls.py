"""Source-only controls for contour attribution and review boundaries."""
import csv
import io
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path

sys.path.insert(0, str(Path(__file__).absolute().parents[2]/'aux'))
sys.path.insert(0,"tests/integration")
from site_evidence import contours, findings, invalid, monotone_s, segments
from geometry_inventory import inventory
import dimples
import pinches


class Controls(unittest.TestCase):
    def test_cubic_loop(self):
        from curve_review import loop
        for z in (1,1j,-1,-1j):
            curve=tuple(z*p for p in (0, 200+200j, -100+200j, 100))
            self.assertTrue(loop(curve))
            self.assertTrue(loop(curve[::-1]))
        self.assertFalse(loop((0,100+200j,-100+200j,0)))
        self.assertFalse(loop((0,10+60j,40+100j,100+100j)))

    def test_single_inflection(self):
        from curve_review import simple_inflection
        for z in (1,1j,-1,-1j):
            curve=tuple(z*p for p in (0,40,60+100j,100+100j))
            self.assertTrue(simple_inflection(curve))
            self.assertTrue(simple_inflection(curve[::-1]))
            self.assertFalse(simple_inflection((0,40-1j,60+101j,100+100j)))
            self.assertFalse(simple_inflection((0,40,60,100)))

    def test_accepted_queue_rejects_mutations(self):
        from geometry_inventory import queue_hash
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as temp:
            p=Path(temp)/'observations.csv'
            head='Face,Glyph,Geometry'
            line='face,example,narrow curved vertex'
            p.write_text(head+'\n'+line+'\n')
            expected=queue_hash(p)
            for rows in ('',line+'\n'+line,line.replace('vertex','flank'),line.replace('face','other')):
                p.write_text(head+'\n'+rows+'\n')
                self.assertNotEqual(expected,queue_hash(p))

    def test_signal_controls(self):
        dimples.controls()
        dimples.cap_controls()
        pinches.controls()

    def test_monotone(self):
        a=(0, 30, 60+30j, 90+60j)
        b=(90+60j, 120+90j, 150+120j, 180+120j)
        self.assertTrue(monotone_s(a,b))
        self.assertFalse(monotone_s(a,(b[0], b[1]+.0001j, *b[2:])))
        self.assertFalse(monotone_s(a,(*b[:2],150+130j,b[-1])))
        self.assertFalse(monotone_s((0, 30+4j, 60+30j,90+60j),(90+60j,120+90j,140+120j,150+150j)))

    def test_retraces(self):
        for d in ('M1818.734 2.986 1818.71 2.985 1818.734 2.986Z',
                  'M0 0H200V100V0H400V200H0Z'):
            pen=RecordingPen()
            parse_path(d,pen)
            with self.assertRaisesRegex(ValueError,'retraced'):
                list(findings(pen.value))

    def test_shared_location(self):
        # Two contours meet at (100,0). Only the cubic generates a kink.
        pen=RecordingPen()
        parse_path('M0 0H100C150 8 200 70 220 120H0Z M100 0V-30H120Z',pen)
        hits=[r for r in findings(pen.value) if r[0]=='kink']
        self.assertEqual(len(hits),1)
        self.assertEqual(hits[0][6:9],(0,'0','shallow corner'))

    def test_repeated_point_in_one_contour(self):
        pen=RecordingPen()
        parse_path('M1164 750L1090 638C1208.667 591.333 1319.333 542.667 1422 492L1000 204C1050.667 350.667 1080.667 495.333 1090 638C1098 728.667 1102.667 812.667 1104 890Z',pen)
        hits=[r for r in findings(pen.value) if r[0]=='jump' and r[1]==(1090,638)]
        self.assertEqual([r[6:8] for r in hits],[(0,'3')])

    def test_duplicate_and_replacement(self):
        def sample(rows):
            return inventory(io.StringIO(
                'Face,Glyph,Indicator,Detail,Contour,Edge,Classification\n'+rows),['FaceA'])[0]
        row='FaceA,shape,dimple,"(1, 0.3)",1,1,reverse tangent turn\n'
        for altered in ('',row+row,row.replace('0.3','0.4'),row.replace(',1,1,',',2,1,')):
            self.assertNotEqual(sample(row),sample(altered))

    def test_han_310cc(self):
        for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
            sheet=ET.parse(Path('source',style,'Han18.svg')).getroot()
            glyph,=[g for g in sheet if g.get('id')=='han18200908']
            pen=RecordingPen()
            parse_path(glyph[0].get('d'),pen)
            self.assertTrue(pen.value)
            for part in contours(pen.value):
                self.assertFalse(invalid(list(segments(part))),style)


if __name__=='__main__':
    unittest.main()
