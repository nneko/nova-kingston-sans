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
    def test_grid_and_height_boundaries(self):
        import design_metrics as m
        m.check_height('Monospace','x',2000,-.009,1020.009)
        m.check_height('Regular','H',2000,0,1576.8)
        for value in (1020.02,1019.98,float('nan')):
            with self.assertRaisesRegex(AssertionError,'U\\+0078'):
                m.check_height('Monospace','x',2000,0,value)
        with self.assertRaises(ValueError):
            m.check_height('Monospace','x',2048,0,1020)
        m.check_cell('li',1240,0,0)
        for values in [(1239,0,0),(1241,0,0),(1240,1,0),(1240,0,-1)]:
            with self.assertRaises(AssertionError):
                m.check_cell('li',*values)
        self.assertTrue(m.clearance_ok(63.98,2000,True))
        self.assertFalse(m.clearance_ok(63.979,2000,True))
        self.assertFalse(m.clearance_ok(-.001,14,True))
        self.assertFalse(m.clearance_ok(float('nan'),12,False))

    def test_stem_and_circular_bowl(self):
        from design_rules import weight_band, mono_masters
        from roundness import check_circle
        weight_band(186.446,186.446)
        for width in (160,210):
            with self.assertRaises(AssertionError):
                weight_band(width,186.446)
        bowl=list(mono_masters()['o'])
        check_circle(bowl,620,318.81943)
        op,pts=bowl[1]
        x,y=pts[0]
        bowl[1]=(op,((x+1,y),)+pts[1:])
        with self.assertRaises(AssertionError):
            check_circle(bowl,620,318.81943)

    def test_evidence_precision(self):
        from geometry_inventory import reconcile, _SITE, _ATTRIBUTION
        site=list(_SITE)
        approved=site.copy()
        approved[3]='(30, 0.782)'
        self.assertEqual(reconcile(site),approved)
        self.assertEqual(reconcile(site+[_ATTRIBUTION]),approved+[_ATTRIBUTION])
        for index,value in enumerate(['other','letters740','pinch','(30, 0.783)','1','29','shallow corner']):
            changed=site.copy()
            changed[index]=value
            self.assertEqual(reconcile(changed),changed)
            self.assertNotEqual(reconcile(changed),approved)
        self.assertNotEqual(reconcile(site+['other']),approved+[_ATTRIBUTION])
        with self.assertRaises(ValueError):
            inventory(io.StringIO('Face,Glyph,Indicator,Detail,Contour,Edge,Classification\n'
                                  'face,g,kink,d,0,1,x,extra\n'),['face'])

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
