#!/usr/bin/env python3
"""Build simplified STEP package models for U2, L1, K1 and J10 from their datasheets.

Requires the OCP module (cadquery-ocp). Run from any directory with a Python
interpreter that provides it. The four generated local STEP files are overwritten.
These are package envelopes with terminals, not manufacturer assembly models.
"""
from pathlib import Path

from OCP.BRep import BRep_Builder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakePolygon
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakePrism
from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt, gp_Vec
from OCP.IFSelect import IFSelect_RetDone
from OCP.Quantity import Quantity_Color, Quantity_TOC_sRGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TopoDS import TopoDS_Compound
from OCP.XCAFDoc import XCAFDoc_ColorGen, XCAFDoc_DocumentTool

OUT = Path(__file__).resolve().parents[1] / 'altherma/lib/3dmodels'
MOLD = (0.12, 0.12, 0.13)
FERRITE = (0.23, 0.24, 0.25)
TIN = (0.72, 0.73, 0.75)


def box(x, y, z, dx, dy, dz):
    return BRepPrimAPI_MakeBox(gp_Pnt(x, y, z), dx, dy, dz).Shape()


def chamfered_body(width, depth, height, bottom, corner):
    x, y, c = width / 2, depth / 2, corner
    polygon = BRepBuilderAPI_MakePolygon()
    for px, py in [(-x+c, -y), (x-c, -y), (x, -y+c), (x, y-c),
                   (x-c, y), (-x+c, y), (-x, y-c), (-x, -y+c)]:
        polygon.Add(gp_Pnt(px, py, bottom))
    polygon.Close()
    face = BRepBuilderAPI_MakeFace(polygon.Wire()).Face()
    return BRepPrimAPI_MakePrism(face, gp_Vec(0, 0, height)).Shape()


def remove_terminals(body, terminals):
    compound = TopoDS_Compound()
    builder = BRep_Builder()
    builder.MakeCompound(compound)
    for _, shape, _ in terminals:
        builder.Add(compound, shape)
    return BRepAlgoAPI_Cut(body, compound).Shape()


def qfn24():
    # docs/lcsc/CA-IF42088.pdf, p22: 4 x 4 mm, 0.5 pitch, 0.70–0.80
    # height, 0.20–0.30 lead width, 0.25–0.45 lead length, 2.60–2.80 EP.
    # Use nominal widths/lengths and the maximum specified package height.
    terminals = []
    for index in range(6):
        along = -1.25 + 0.5 * index
        for pin, shape in [
            (1+index, box(-2, -along-.125, 0, .35, .25, .203)),
            (7+index, box(along-.125, -2, 0, .25, .35, .203)),
            (13+index, box(1.65, along-.125, 0, .35, .25, .203)),
            (19+index, box(-along-.125, 1.65, 0, .25, .35, .203)),
        ]:
            terminals.append((f'Pin_{pin}', shape, TIN))
    terminals.append(('Exposed_pad_25', box(-1.35, -1.35, 0, 2.7, 2.7, .203), TIN))
    body = remove_terminals(box(-2, -2, .05, 4, 4, .75), terminals)
    marker = BRepPrimAPI_MakeCylinder(
        gp_Ax2(gp_Pnt(-1.35, 1.35, .785), gp_Dir(0, 0, 1)), .14, .03).Shape()
    body = BRepAlgoAPI_Cut(body, marker).Shape()
    return [('QFN24_body', body, MOLD), *terminals]


def mnr6028():
    # docs/lcsc/MNR6028.pdf, p1: A/B=6.0±0.3, C=2.8 max,
    # D=4.9±0.3, E=1.55±0.3, F=2.9±0.2 mm. Rotate the bottom-view
    # terminal layout 90 degrees to match the PCB's left/right pads.
    terminals = []
    for pin, x in [(1, -3), (2, 1.45)]:
        terminals.append((f'Terminal_{pin}', box(x, -2.45, 0, 1.55, 4.9, .15), TIN))
    # Corner relief, terminal thickness and body detail are illustrative;
    # the 6 x 6 x 2.8 mm envelope and terminal spans follow the drawing.
    body = chamfered_body(6, 6, 2.65, .15, .45)
    return [('MNR6028_ferrite_body', body, FERRITE), *terminals]


def g5rl():
    # docs/lcsc/G5RL.pdf p5: 29 x 12.7 x 15.7 mm maximum envelope.
    # Coordinates match the local TOP-view footprint, with 3D +Y reversed.
    solids=[('G5RL_insulating_case',box(-26.7,-10.1,0,29,12.7,15.7),MOLD)]
    for number,x,y in [('1',0,0),('8',0,-7.5),('3',-20,0),('6',-20,-7.5),('4',-25,0),('5',-25,-7.5)]:
        width,depth=(.5,.5) if number in ['1','8'] else (.43,1)
        solids.append((f'Pin_{number}',box(x-width/2,y-depth/2,-3.5,width,depth,3.5),TIN))
    return solids


def kf128():
    # docs/lcsc/KF128-7.62.pdf: pitch 7.62, 15.24 x 10.5, height 14.1.
    # Openings/screw appearance are illustrative; envelope/pins follow drawing.
    body=box(-3.81,-5.2,0,15.24,10.5,14.1)
    solids=[]
    for number,x in [('1',0),('2',7.62)]:
        body=BRepAlgoAPI_Cut(body,box(x-1.6,-5.3,3,3.2,3.5,4)).Shape()
        solids.append((f'Pin_{number}',box(x-.45,-.4,-4.3,.9,.8,4.3),TIN))
        recess=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,0,11.5),gp_Dir(0,0,1)),2,3).Shape()
        body=BRepAlgoAPI_Cut(body,recess).Shape()
        screw=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,0,12.6),gp_Dir(0,0,1)),1.6,1.5).Shape()
        screw=BRepAlgoAPI_Cut(screw,box(x-2,-.25,13.7,4,.5,.5)).Shape()
        solids.append((f'Screw_{number}',screw,TIN))
    return [('KF128_insulating_body',body,(.08,.38,.16)),*solids]


def write_step(path, solids):
    document = TDocStd_Document(TCollection_ExtendedString(path.stem))
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(document.Main())
    colors = XCAFDoc_DocumentTool.ColorTool_s(document.Main())
    for name, shape, rgb in solids:
        label = shapes.AddShape(shape, False)
        TDataStd_Name.Set_s(label, TCollection_ExtendedString(name))
        colors.SetColor(label, Quantity_Color(*rgb, Quantity_TOC_sRGB), XCAFDoc_ColorGen)
    writer = STEPCAFControl_Writer()
    writer.SetColorMode(True)
    writer.SetNameMode(True)
    if not writer.Transfer(document, STEPControl_AsIs):
        raise RuntimeError(f'Failed to transfer model: {path}')
    if writer.Write(str(path)) != IFSelect_RetDone:
        raise RuntimeError(f'Failed to write model: {path}')
    print(f'Wrote {path}')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    write_step(OUT / 'CA-IF42088.step', qfn24())
    write_step(OUT / 'MNR6028.step', mnr6028())
    write_step(OUT / 'G5RL-1A-E-HR.step', g5rl())
    write_step(OUT / 'KF128-7.62-2P.step', kf128())
