"""Package-specific PCB reference text, with offsets in footprint coordinates.

Height/width are millimetres. Angles are relative to the package orientation.
Keep text out of pads, exposed pads and holes; test-point names remain adjacent
because their copper pad occupies the footprint interior.
"""
from typing import NamedTuple
from sexpr import Atom as A, child, prop


class ReferenceStyle(NamedTuple):
    height: float
    width: float
    stroke: float
    x: float = 0
    y: float = 0
    angle: float = 0


REFERENCE_STYLES = {
    'R1206': ReferenceStyle(.8, .6, .1),
    'R0805': ReferenceStyle(.5, .4, .08, angle=90),
    'R0603': ReferenceStyle(.5, .32, .08, angle=90),
    'C0603': ReferenceStyle(.5, .32, .08, angle=90),
    'C0805': ReferenceStyle(.5, .4, .08, angle=90),
    'C1210': ReferenceStyle(.8, .6, .1),
    'C1812': ReferenceStyle(.8, .6, .1),
    'SMA': ReferenceStyle(.8, .6, .1),
    'SMB': ReferenceStyle(.8, .6, .1),
    'SOIC8': ReferenceStyle(.8, .6, .1),
    'SW_TS5215A': ReferenceStyle(.8, .6, .1),
    'L_HCTC4030': ReferenceStyle(.8, .6, .1),
    'CP10': ReferenceStyle(.8, .6, .1, y=2.5),
    'ESP32_C6_MINI_1': ReferenceStyle(.8, .6, .1, x=-4.1),
    # Use the pad-free corner inside the QFN courtyard, outside its exposed pad.
    'CA_IF42088_QFN24': ReferenceStyle(.5, .32, .08, x=1.76, y=1.73),
    'TSOT26': ReferenceStyle(.6, .45, .08, angle=90),
    'TI_DDC_6': ReferenceStyle(.6, .45, .08, angle=90),
    # Header2's pin-one silk divider occupies the space between its two pins.
    'Header2': ReferenceStyle(.5, .4, .08, x=.65, y=-1.3),
    'Header2x2': ReferenceStyle(.5, .4, .08, x=2.54, y=1.27),
    'JST_EH_2': ReferenceStyle(.8, .6, .1, x=1.25, y=1.6),
    'JST_EH_5': ReferenceStyle(.8, .6, .1, x=5, y=1.6),
    'TP1': ReferenceStyle(.5, .4, .08, y=-1.55),
    'M3': ReferenceStyle(.8, .6, .1, y=2.4),
    'RS_Logo_6mm_SilkScreen': ReferenceStyle(.8, .6, .1),
}


def apply_to_library(footprint):
    """Change only the reference field; preserve its layer and visibility."""
    style = REFERENCE_STYLES.get(str(footprint[1]).split(':')[-1])
    if style is None:
        return
    reference = prop(footprint, 'Reference')
    child(reference, 'at')[1:] = [A(str(n)) for n in (style.x, style.y, style.angle)]
    font = child(child(reference, 'effects'), 'font')
    # KiCad serializes font size as height/width; pcbnew uses width/height.
    child(font, 'size')[1:] = [A(str(style.height)), A(str(style.width))]
    child(font, 'thickness')[1] = A(str(style.stroke))


def apply_to_board(footprint):
    """Apply the same style to a pcbnew footprint without moving its pads."""
    import pcbnew as pcb
    style = REFERENCE_STYLES.get(str(footprint.GetFPID().GetLibItemName()))
    if style is None:
        return
    reference = footprint.Reference()
    reference.SetTextSize(pcb.VECTOR2I(pcb.FromMM(style.width), pcb.FromMM(style.height)))
    reference.SetTextThickness(pcb.FromMM(style.stroke))
    reference.SetFPRelativePosition(pcb.VECTOR2I(pcb.FromMM(style.x), pcb.FromMM(style.y)))
    reference.SetTextAngle(pcb.EDA_ANGLE((footprint.GetOrientationDegrees() + style.angle) % 180, pcb.DEGREES_T))
