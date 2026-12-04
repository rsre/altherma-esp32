#!/usr/bin/env python3
"""Convert extra/RS.svg to a filled front-silkscreen footprint.

Run with ordinary Python to generate the library footprint. Add --place using
KiCad's Python to update LOGO1 on the existing routed board without rebuilding it.
Only the SVG path commands used by this source are supported; unsupported input
is rejected rather than silently changing the artwork.
"""
import argparse
import math
from pathlib import Path
import re
import uuid
import xml.etree.ElementTree as ET

from sexpr import Atom as A, dump, parse

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'hardware/altherma'
SOURCE=ROOT/'extra/RS.svg'
NAME='RS_Logo_6mm_SilkScreen'
HEIGHT=6.0
POSITION=(170.0,55.0)
TOLERANCE=.004  # Maximum curve-to-chord deviation in millimetres.


def midpoint(a,b):
    return ((a[0]+b[0])/2,(a[1]+b[1])/2)


def distance_to_line(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=math.hypot(dx,dy)
    return abs(dx*(a[1]-p[1])-(a[0]-p[0])*dy)/length if length else math.dist(p,a)


def flatten_curve(a,b,c,d,tolerance):
    if max(distance_to_line(b,a,d),distance_to_line(c,a,d))<=tolerance:
        return [d]
    ab,bc,cd=midpoint(a,b),midpoint(b,c),midpoint(c,d)
    abc,bcd=midpoint(ab,bc),midpoint(bc,cd)
    middle=midpoint(abc,bcd)
    return flatten_curve(a,ab,abc,middle,tolerance)+flatten_curve(middle,bcd,cd,d,tolerance)


def path_polygons(data,tolerance):
    tokens=re.findall(r'[A-Za-z]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?',data)
    polygons=[]; polygon=[]; cursor=(0.0,0.0); start=None; command=None; control=None; i=0
    while i<len(tokens):
        if tokens[i].isalpha():
            command=tokens[i];i+=1
            if command.upper()=='Z':
                if not polygon: raise ValueError('Empty closed SVG contour')
                polygons.append(polygon);polygon=[];cursor=start;command=None;control=None
                continue
        if command is None or command.upper() not in ['M','L','H','V','C','S']:
            raise ValueError(f'Unsupported SVG command: {command}')
        kind=command.upper(); count={'M':2,'L':2,'H':1,'V':1,'C':6,'S':4}[kind]
        values=list(map(float,tokens[i:i+count])); i+=count
        relative=command.islower()
        def pos(x,y):
            return (x+cursor[0],y+cursor[1]) if relative else (x,y)
        if kind in ['M','L']:
            destination=pos(*values)
            if kind=='M':
                if polygon: raise ValueError('Source has an unclosed SVG contour')
                start=destination;command='l' if relative else 'L'
            polygon.append(destination)
        elif kind=='H':
            destination=(cursor[0]+values[0] if relative else values[0],cursor[1]);polygon.append(destination)
        elif kind=='V':
            destination=(cursor[0],cursor[1]+values[0] if relative else values[0]);polygon.append(destination)
        else:
            if kind=='C':
                b,c,d=pos(*values[:2]),pos(*values[2:4]),pos(*values[4:])
            else:
                b=(2*cursor[0]-control[0],2*cursor[1]-control[1]) if control else cursor
                c,d=pos(*values[:2]),pos(*values[2:])
            polygon.extend(flatten_curve(cursor,b,c,d,tolerance));destination=d
            control=c
        if kind not in ['C','S']: control=None
        cursor=destination
    if polygon: raise ValueError('Source has an unclosed SVG contour')
    return polygons


def make_footprint():
    svg=ET.parse(SOURCE).getroot()
    if any('transform' in node.attrib for node in svg.iter()):
        raise ValueError('SVG transforms require explicit support')
    _,_,_,view_height=map(float,svg.attrib['viewBox'].split())
    scale=HEIGHT/view_height
    polygons=[]
    for node in svg.iter('{http://www.w3.org/2000/svg}path'):
        polygons.extend(path_polygons(node.attrib['d'],TOLERANCE/scale))
    if not polygons: raise ValueError('No closed logo contours found')
    xs=[x for poly in polygons for x,y in poly]; ys=[y for poly in polygons for x,y in poly]
    cx,cy=(min(xs)+max(xs))/2,(min(ys)+max(ys))/2
    footprint=parse(f'''(footprint "{NAME}" (version 20260206) (generator "pcbnew")
      (layer "F.Cu") (descr "RS logo from extra/RS.svg; {HEIGHT:g}mm nominal height; filled front silkscreen")
      (tags "logo RS silkscreen")
      (property "Reference" "REF**" (at 0 {-HEIGHT*7/12:g} 0) (layer "F.SilkS") (hide yes)
        (effects (font (size 1 1) (thickness 0.15))))
      (property "Value" "{NAME}" (at 0 {HEIGHT*7/12:g} 0) (layer "F.Fab") (hide yes)
        (effects (font (size 1 1) (thickness 0.15))))
      (attr board_only exclude_from_pos_files exclude_from_bom))''')
    for polygon in polygons:
        vertices=[[A('xy'),A(f'{(x-cx)*scale:.6f}'),A(f'{(y-cy)*scale:.6f}')] for x,y in polygon]
        footprint.append([A('fp_poly'),[A('pts'),*vertices],
            parse(f'(stroke (width {HEIGHT/1200:g}) (type solid))'),parse('(fill yes)'),parse('(layer "F.SilkS")')])
    left,right=(min(xs)-cx)*scale,(max(xs)-cx)*scale
    top,bottom=(min(ys)-cy)*scale,(max(ys)-cy)*scale
    margin=HEIGHT/48
    footprint.append(parse(f'''(fp_rect (start {left-margin:.6f} {top-margin:.6f})
      (end {right+margin:.6f} {bottom+margin:.6f}) (stroke (width 0.05) (type solid))
      (fill none) (layer "F.CrtYd"))'''))
    from footprint_references import apply_to_library
    apply_to_library(footprint)
    return footprint


def write_footprint():
    target=OUT/f'lib/Altherma.pretty/{NAME}.kicad_mod'
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(dump(make_footprint())+'\n')
    return target


def add_logo(board):
    import pcbnew as pcb
    logo=pcb.FootprintLoad(str(OUT/'lib/Altherma.pretty'),NAME)
    if logo is None: raise RuntimeError('Generate the RS footprint before placing it')
    existing=next((fp for fp in board.GetFootprints() if fp.GetReference()=='LOGO1'),None)
    if existing:
        if not re.fullmatch(r'RS_Logo_\d+(?:\.\d+)?mm_SilkScreen',str(existing.GetFPID().GetLibItemName())):
            raise RuntimeError('LOGO1 already belongs to a different footprint')
        logo.SetPosition(existing.GetPosition());logo.SetOrientation(existing.GetOrientation())
        logo.SetUuid(existing.m_Uuid)
        board.Remove(existing)
    else:
        logo.SetPosition(pcb.VECTOR2I(pcb.FromMM(POSITION[0]),pcb.FromMM(POSITION[1])))
        logo.SetUuid(pcb.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,'altherma-esp32/RS/LOGO1'))))
    logo.SetReference('LOGO1');logo.SetValue(NAME);logo.SetFPID(pcb.LIB_ID('Altherma',NAME))
    logo.Reference().SetVisible(False);logo.Value().SetVisible(False)
    logo.SetAttributes(logo.GetAttributes()|pcb.FP_BOARD_ONLY|pcb.FP_EXCLUDE_FROM_BOM|pcb.FP_EXCLUDE_FROM_POS_FILES)
    if len(list(logo.Pads())): raise RuntimeError('Logo footprint must contain no electrical pads')
    board.Add(logo)
    return logo


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--place',action='store_true',help='Update LOGO1 on the existing PCB; requires pcbnew')
    args=parser.parse_args()
    print('Generated',write_footprint().relative_to(ROOT))
    if args.place:
        import pcbnew as pcb
        filename=OUT/'altherma.kicad_pcb'
        board=pcb.LoadBoard(str(filename));add_logo(board);pcb.SaveBoard(str(filename),board)
        print('Placed LOGO1 on the front silkscreen')


if __name__=='__main__':
    main()
