"""Current LMR51420YDDCR symbol and manufacturer package geometry.

TI DDC0006A lands: LMR51420.pdf, PDF page 31.
YOUCHI HCTC-4030 lands: HCTC-4030.pdf, PDF page 3 (printed page 1).
These helpers define libraries only; they never regenerate a board or schematic.
"""
import copy
from sexpr import Atom as A, child, children, parse, prop


def regulator_symbol(template):
    """Use the familiar buck graphic with TI's physical pin numbers."""
    result = copy.deepcopy(template)
    original = result[1]
    result[1] = 'LMR51420'
    for group in children(result, 'symbol'):
        group[1] = 'LMR51420' + group[1][len(original):]
        for pin in children(group, 'pin'):
            name = child(pin, 'name')
            number = {'FB':'4', 'EN':'5', 'IN':'3', 'VIN':'3', 'GND':'1', 'SW':'2', 'BST':'6', 'CB':'6'}[name[1]]
            child(pin, 'number')[1] = number
            name[1] = {'IN':'VIN', 'BST':'CB'}.get(name[1], name[1])
    for name,value in {
        'Value':'LMR51420YDDCR', 'Footprint':'Altherma:TI_DDC_6',
        'Datasheet':'https://www.ti.com/lit/ds/symlink/lmr51420.pdf',
        'Description':'4.5-36 V, 2 A adjustable synchronous buck, 1.1 MHz PFM, TI DDC-6',
        'ki_fp_filters':'TI_DDC_6',
    }.items():
        prop(result, name)[2] = value
    return result


def regulator_footprint(template):
    result = copy.deepcopy(template)
    result[1] = 'TI_DDC_6'
    prop(result, 'Value')[2] = 'TI_DDC_6'
    child(result, 'descr')[1] = 'TI DDC0006A; 1.1 x 0.6 mm lands, 2.7 mm row spacing, 0.95 mm pitch'
    for pad in children(result, 'pad'):
        at = child(pad, 'at')
        at[1] = A('-1.35' if float(at[1]) < 0 else '1.35')
        child(pad, 'size')[1:] = [A('1.1'), A('.6')]
        child(pad, 'roundrect_rratio')[1] = A(str(.05/.6))
    return result


def inductor_footprint():
    text = '''(footprint "L_HCTC4030" (version 20260206) (generator "pcbnew")
      (layer "F.Cu") (descr "YOUCHI HCTC-4030; 4 +/-0.3 x 4 +/-0.3 x 3 mm max; 1.8 x 4.6 mm lands, 1.4 mm gap, 5 mm overall")
      (tags "YOUCHI molded power inductor") (attr smd)
      (property "Reference" "REF**" (at 0 -3.7 0) (layer "F.SilkS") (effects (font (size 1 1) (thickness .15))))
      (property "Value" "L_HCTC4030" (at 0 3.2 0) (layer "F.Fab") (effects (font (size 1 1) (thickness .15))))
      (fp_rect (start -2 -2) (end 2 2) (stroke (width .1) (type solid)) (fill none) (layer "F.Fab"))
      (fp_rect (start -2.75 -2.55) (end 2.75 2.55) (stroke (width .05) (type solid)) (fill none) (layer "F.CrtYd"))
      (fp_line (start -.45 -2.2) (end .45 -2.2) (stroke (width .12) (type solid)) (layer "F.SilkS"))
      (fp_line (start -.45 2.2) (end .45 2.2) (stroke (width .12) (type solid)) (layer "F.SilkS"))
      (pad "1" smd roundrect (at -1.6 0) (size 1.8 4.6) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .1))
      (pad "2" smd roundrect (at 1.6 0) (size 1.8 4.6) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .1))
      (model "${KIPRJMOD}/lib/3dmodels/HCTC4030.step" (offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))))'''
    return parse(text)
