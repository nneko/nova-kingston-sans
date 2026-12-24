"""Require an exact match for both the raw scan and the accepted queue."""
import sys,json
from pathlib import Path
sys.path.insert(0,'aux')
from geometry_inventory import accepted

def main():
    root=Path('build/expanded')
    if len(sys.argv)>1 and Path(sys.argv[1]).resolve()!=(root/'unresolved.csv').resolve():
        raise ValueError('Unexpected review file')
    styles=('Regular','SemiBold','Bold','Italic','Monospace')
    faces={f'NovaKingstonSans{suffix}-{style}' for suffix in json.loads(
        Path('source/family.json').read_text()) for style in styles}
    if len(faces)!=80 or any(not (root/(face+'.otf')).is_file() for face in faces):
        raise ValueError('Incomplete family')
    print(accepted(root,faces),'accepted observations, no changes')

if __name__=='__main__':
    main()
