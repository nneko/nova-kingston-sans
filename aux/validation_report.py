"""Report separate inventories. Only explicit review decisions can classify sites."""
import csv
import json
from collections import Counter
from pathlib import Path
from fontTools.ttLib import TTFont
from xml.etree import ElementTree as ET

root = Path('build/expanded')
styles = ('Regular','SemiBold','Bold','Italic','Monospace')

def assigned(path):
    result=set()
    for row in Path(path).read_text().splitlines():
        code,name,category,*_=row.split(';')
        if category in ('Co','Cs','Cc'):
            continue
        cp=int(code,16)
        if name.endswith(', First>'):
            start=cp
        elif name.endswith(', Last>'):
            result.update(range(start,cp+1))
        else:
            result.add(cp)
    return result

def report(classified=None):
    groups=json.loads(Path('source/family.json').read_text())
    target=assigned('UnicodeData.txt')
    glyphs={}
    geometry={}
    names={}
    sheets={}
    totals=Counter()
    union=None
    for style in styles:
        mapped=set()
        slots=unencoded=0
        for suffix in groups:
            face='NovaKingstonSans'+suffix+'-'+style
            with TTFont(root/(face+'.otf'),lazy=True) as font:
                cmap=font.getBestCmap()
                mapped.update(cmap)
                count=font['maxp'].numGlyphs
                slots+=count
                unencoded+=count-len(set(cmap.values()))
            names[face]=style
        if union is None:
            union=mapped
        if mapped!=union:
            raise ValueError('Different style coverage')
        with TTFont('build/core/opentype/NovaKingstonSans-'+style+'.otf',lazy=True) as font:
            core=font['maxp'].numGlyphs
        extra=0
        for suffix,scripts in groups.items():
            face='NovaKingstonSans'+suffix+'-'+style
            for script in scripts:
                sheet=ET.parse(Path('source',style,script.capitalize()+'.svg')).getroot()
                totals[face,script]=len(sheet)
                extra+=len(sheet)
                for group in sheet:
                    key=face,group.attrib['id']
                    if key in sheets:
                        raise ValueError(key)
                    sheets[key]=script
        glyphs[style]=dict(core=core,added=extra,output_slots_including_shared_copies=slots,
                           slots_without_direct_mapping_including_notdef=unencoded)
        geometry[style]=dict(added_programs_scanned=extra,flags=0)
    affected=set()
    sites=Counter()
    programs=Counter()
    counts=Counter()
    with (root/'review.csv').open() as f:
        for row in csv.DictReader(f):
            face=row['Face']
            key=face,row['Glyph']
            script=sheets[key]
            sites[face,script,row['Indicator']]+=1
            if key not in affected:
                programs[face,script]+=1
                affected.add(key)
            geometry[names[face]]['flags']+=1
            counts[row['Indicator']]+=1
    with (root/'JoinEvidence.csv').open() as f:
        if sum(1 for _ in csv.DictReader(f))!=sum(counts.values()):
            raise ValueError('Missing evidence')
    for style in styles:
        geometry[style]['flagged_programs']=sum(names[f]==style for f,g in affected)
    with (root/'GeometryByScript.csv').open('w',newline='') as out:
        writer=csv.writer(out)
        kinds=sorted(counts)
        writer.writerow(['Face','Script','Scanned','Flagged','Sites',*kinds])
        for (face,script),total in sorted(totals.items()):
            row=[sites[face,script,k] for k in kinds]
            writer.writerow([face,script,total,programs[face,script],sum(row),*row])
    if sum(sites.values())!=sum(counts.values()) or sum(programs.values())!=len(affected):
        raise ValueError('Geometry totals disagree')
    from statistics import median
    weights=json.loads(Path('tests/fixtures/script-weight.json').read_text())
    with (root/'StrokeReview.csv').open('w',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(['Style','Script','Source glyphs','Median positive reference width','Reference minimum','Reference maximum'])
        for key,values in sorted(weights.items()):
            ink=[v for v in values.values() if v>0]
            writer.writerow([*key.split('/'),len(values),median(ink),min(ink),max(ink)])
    from classify_terminals import classify
    pending=classify(root, classified)
    with (root/'verified.csv').open() as f:
        evidence=Counter(row['Evidence'] for row in csv.DictReader(f))
        verified=sum(evidence.values())
        tips=sum(n for k,n in evidence.items() if k.startswith('Tangent semicircular'))
    with (root/'unresolved.csv').open() as f:
        pending_types=Counter()
        properties=Counter()
        for row in csv.DictReader(f):
            pending_types[row['Classification']]+=1
            properties[row['Geometry']]+=1
    single=sum(n for k,n in evidence.items() if k.startswith('Single interior'))
    if sum(pending_types.values())!=pending:
        raise ValueError('Missing pending classifications')
    if verified+pending!=sum(counts.values()):
        raise ValueError('Review queue totals disagree')
    from geometry_inventory import accepted
    evidence_report={}
    accepted_count=accepted(root,names,evidence_report)
    if accepted_count!=pending:
        raise ValueError('Incomplete review inventory')
    result={'unicode'  :{'version':'18.0','target':len(target),'mapped':len(target&union),
                       'missing':len(target-union),'outside_inventory':len(union-target)},
            'glyphs':glyphs,'geometry':{'observation_evidence':evidence_report,'added_sources':geometry,'indicators':dict(counts)},
            'defects':{'confirmed':None,'review_complete':True,'accepted_by_policy':accepted_count,'verified_terminals':tips,
                       'verified_monotone_s':verified-tips-single,'verified_single_inflections':single,'unclassified':pending-accepted_count,
                       'accepted_by_signal':dict(pending_types),'accepted_by_geometry':dict(properties)}}
    (root/'Validation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':
    report()
