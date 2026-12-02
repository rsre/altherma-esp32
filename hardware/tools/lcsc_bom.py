#!/usr/bin/env python3
"""Apply reviewed LCSC selections without regenerating edited schematic wiring.

Inventory is an explicitly dated snapshot in lcsc-parts.json, not a live promise.
This tool never searches for or silently chooses replacement components.
"""
from pathlib import Path
import copy
import csv
import json
import re
from sexpr import Atom as A, parse, dump, child, children, prop

OUT=Path(__file__).resolve().parents[1]/'altherma'
MANIFEST=OUT/'lcsc-parts.json'
TYPE_CHANGES={'U2':'CA_IF42088','U3':'AP63203'}


def catalog():
    return json.loads(MANIFEST.read_text())


def selection(ref):
    return next((p for p in catalog()['parts'] if ref in p['references']),None)


def annotate(node,part):
    at=child(node,'at')
    x,y=at[1:3] if at else ('0','0')
    for name,key in [('Manufacturer','manufacturer'),('MPN','mpn'),('LCSC','lcsc'),('LCSC URL','url')]:
        field=prop(node,name)
        if field: field[2]=part[key]
        else: node.append(parse(f'(property {json.dumps(name)} {json.dumps(part[key])} '
            f'(at {x} {y} 0) (hide yes) (effects (font (size 1 1))))'))
    prop(node,'Datasheet')[2]=part['datasheet']


def configure_footprints(fps):
    # Chipanalog datasheet v1.00 p22: 4x4, 0.5 pitch, 0.8x0.3 lands, 2.6 EP.
    ca=fps['CA_IF42088_QFN24']
    child(ca,'descr')[1]='CA-IF42088 QFN24; manufacturer land pattern; EP locally pad 25'
    child(ca,'model')[1]='${KIPRJMOD}/lib/3dmodels/CA-IF42088.step'
    for pad in children(ca,'pad'):
        n=int(pad[1]) if str(pad[1]).isdigit() else 0
        if not 1<=n<=24: continue
        at=child(pad,'at')
        x,y=float(at[1]),float(at[2])
        if abs(x)>1.5: at[1]=A(str(-1.955 if x<0 else 1.955))
        else: at[2]=A(str(-1.955 if y<0 else 1.955))
        child(pad,'size')[1:]=[A('.8'),A('.3')] if abs(x)>1.5 else [A('.3'),A('.8')]
    # MNR6028 manufacturer land pattern: 2.8 gap, 1.7 x 5.7 lands.
    fp=fps['L_MNR6028']; child(fp,'descr')[1]='MetalLions MNR6028; manufacturer 2.8mm gap, 1.7x5.7mm lands'
    child(fp,'model')[1]='${KIPRJMOD}/lib/3dmodels/MNR6028.step'
    for pad in children(fp,'pad'):
        child(pad,'at')[1]=A('-2.25' if pad[1]=='1' else '2.25')
        child(pad,'size')[1:]=[A('1.7'),A('5.7')]
    # TS5215A manufacturer drawing: top contacts common, bottom contacts common.
    fp=fps['SW_TS5215A'];child(fp,'descr')[1]='SHOU HAN TS5215A 160gf; two-pole numbering, 7.4x4.6 overall land pattern'
    for pad in children(fp,'pad'):
        at=child(pad,'at');at[1]=A('-3.05' if float(at[1])<0 else '3.05')
        at[2]=A('-1.85' if float(at[2])<0 else '1.85')
        child(pad,'size')[1:]=[A('1.3'),A('.9')]


def replace_node(text,node,new):
    """Replace one top-level node by UUID, preserving surrounding manual layout."""
    ident=child(node,'uuid')[1]
    hit=text.index('"'+ident+'"')
    # Instance symbols have a lib_id; their cached definitions do not.
    kind=str(node[0])
    matches=list(re.finditer(r'(?:^|\n)[ \t]*\('+re.escape(kind)+r'(?=[\s)])',text[:hit]))
    start=text.index('(',matches[-1].start())
    depth=0; quoted=False;escaped=False;end=None
    for i in range(start,len(text)):
        c=text[i]
        if quoted:
            if escaped:escaped=False
            elif c=='\\':escaped=True
            elif c=='"':quoted=False
        elif c=='"':quoted=True
        elif c=='(':depth+=1
        elif c==')':
            depth-=1
            if depth==0:end=i+1;break
    assert end is not None
    return text[:start]+dump(new)+text[end:]


def update_project():
    data=catalog(); selections={r:p for p in data['parts'] for r in p['references']}
    library=parse((OUT/'lib/Altherma.kicad_sym').read_text())
    symbols={s[1]:s for s in children(library,'symbol')}
    # Follow the active hierarchy; older unreferenced sheets can remain in the
    # repository after a manual flattening and must not be reannotated.
    paths=[]
    def visit(path):
        path=path.resolve()
        if path in paths:return
        paths.append(path)
        for sheet in children(parse(path.read_text()),'sheet'):
            visit(path.parent/prop(sheet,'Sheetfile')[2])
    visit(OUT/'altherma.kicad_sch')
    for path in paths:
        text=path.read_text(); sch=parse(text)
        used=set()
        for node in children(sch,'symbol'):
            ref=prop(node,'Reference')[2];part=selections.get(ref)
            if part:
                changed=copy.deepcopy(node)
                if ref in TYPE_CHANGES: child(changed,'lib_id')[1]='Altherma:'+TYPE_CHANGES[ref]
                if 'value' in part:prop(changed,'Value')[2]=part['value']
                if 'footprint' in part:prop(changed,'Footprint')[2]='Altherma:'+part['footprint']
                annotate(changed,part)
                text=replace_node(text,node,changed)
                used.add(child(changed,'lib_id')[1])
            else: used.add(child(node,'lib_id')[1])
        # Refresh only the cached symbol block; wires and positions stay intact.
        cache=child(sch,'lib_symbols')
        replacement=[A('lib_symbols')]
        for name in sorted(used):
            original=next((s for s in children(cache,'symbol') if s[1]==name),None)
            local=symbols.get(name.split(':')[-1])
            assert local is not None or original is not None,name
            sym=copy.deepcopy(local if local is not None else original);sym[1]=name
            replacement.append(sym)
        # Locate the lib_symbols expression by parsing balanced parentheses.
        i=text.index('(lib_symbols');depth=0;quoted=False;escaped=False;end=i
        for k in range(i,len(text)):
            c=text[k]
            if quoted:
                if escaped:escaped=False
                elif c=='\\':escaped=True
                elif c=='"':quoted=False
            elif c=='"':quoted=True
            elif c=='(':depth+=1
            elif c==')':
                depth-=1
                if depth==0:end=k+1;break
        text=text[:i]+dump(replacement)+text[end:]
        text=text.replace('2026-11-27','2026-11-28')
        text=re.sub(r'0\.[12345] DRAFT','0.6 DRAFT',text)
        path.write_text(text)
    parts=json.loads((OUT/'design.json').read_text())
    for part in parts:
        chosen=selections.get(part['ref'])
        if not chosen:continue
        for key in ['value','footprint','datasheet','manufacturer','mpn','lcsc','url']:
            if key in chosen:part[key]=chosen[key]
        if part['ref'] in TYPE_CHANGES:part['symbol']=TYPE_CHANGES[part['ref']]
    assert set(selections)=={p['ref'] for p in parts if not p['ref'].startswith('TP')}
    (OUT/'design.json').write_text(json.dumps(parts,indent=2)+'\n')
    with (OUT/'review/bom.csv').open('w') as f:
        fields=['Reference','Value','Footprint','Manufacturer','MPN','LCSC','Supplier URL','Datasheet']
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader()
        for p in parts:
            if p['ref'] not in selections:continue
            w.writerow(dict(zip(fields,[p['ref'],p['value'],'Altherma:'+p['footprint'],p['manufacturer'],p['mpn'],p['lcsc'],p['url'],p['datasheet']])))
    with (OUT/'review/lcsc-bom.csv').open('w') as f:
        fields=['Comment','Designator','Footprint','LCSC Part #','Manufacturer','MPN','Quantity','Stock at check','Minimum order','Checked at','Product URL']
        w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader()
        byref={p['ref']:p for p in parts}
        for p in data['parts']:
            sample=byref[p['references'][0]]
            w.writerow(dict(zip(fields,[sample['value'],','.join(p['references']),'Altherma:'+sample['footprint'],p['lcsc'],p['manufacturer'],p['mpn'],len(p['references']),p['stock'],p['minimum_order'],p.get('checked_at',data['checked_at']),p['url']])))
    print(f"Applied {len(data['parts'])} LCSC purchasing lines to {len(selections)} schematic components.")


if __name__=='__main__':update_project()
