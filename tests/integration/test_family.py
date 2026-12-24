import csv,unittest
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables.otBase import USE_HARFBUZZ_REPACKER

class FamilyTest(unittest.TestCase):
 def test_all_fonts(self):
  with open('tests/manifest.csv') as f:codes=set(int(r['Unicode'][2:],16) for r in csv.DictReader(f))
  self.assertEqual(len(codes),46491)
  for style in ('Regular','SemiBold','Bold','Italic','Monospace'):
   with self.subTest(style=style):
    src=Path('build/core/opentype')/('NovaKingstonSans-'+style+'.otf')
    with TTFont(src,lazy=True,checkChecksums=2) as t:
     # Read the original bytes before decoding. getTableData recompiles
     # loaded tables, so it cannot always verify the on-disk checksums.
     for tag in t.reader.keys():
      t.reader[tag]
     cm=t.getBestCmap()
     self.assertEqual(set(cm),codes);self.assertEqual(len(set(cm.values())),len(cm))
     self.assertEqual(t['name'].getDebugName(6),src.stem)
     self.assertEqual(t['name'].getDebugName(16),'Nova Kingston Sans')
     self.assertEqual(t['OS/2'].usWeightClass,{'SemiBold':600,'Bold':700}.get(style,400))
     self.assertEqual(t['post'].isFixedPitch,int(style=='Monospace'))
     self.assertEqual(t['post'].italicAngle,-10 if style=='Italic' else 0)
     self.assertEqual(t['maxp'].numGlyphs,46492)
     self.assertEqual(t['hmtx'][cm[0x200b]][0],0)
     self.assertEqual(t['hmtx'][cm[0x2007]][0],t['hmtx'][cm[48]][0])
     self.assertEqual(t['hmtx'][cm[0x2008]][0],t['hmtx'][cm[46]][0])
     if style=='Monospace':self.assertEqual(set(t['hmtx'][n][0] for n in cm.values()),{0,1600})
     self.assertIn('ccmp',[r.FeatureTag for r in t['GSUB'].table.FeatureList.FeatureRecord])
     # Exercise GSUB serialization with fontTools' native writer. The
     # pinned fontTools HarfBuzz backend calls deprecated repack_with_tag.
     t.cfg[USE_HARFBUZZ_REPACKER]=False
     self.assertTrue(t.getTableData('GSUB'))
if __name__=='__main__':unittest.main()
