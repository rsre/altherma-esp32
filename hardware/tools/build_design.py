#!/usr/bin/env python3
"""Generate the review schematic, local libraries and placement data.

Run with ordinary Python; build_board.py additionally needs KiCad's Python.
The KiCad files are editable deliverables. Regeneration overwrites the schematic.
"""
from pathlib import Path
import copy
import csv
import json
import os
import uuid

from sexpr import Atom as A, child, children, dump, parse, prop

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'hardware/altherma'
LIB = OUT / 'lib'
KICAD = Path(os.environ.get('KICAD_SHARE', '/Applications/KiCad/KiCad.app/Contents/SharedSupport'))
NS = uuid.UUID('c45ac784-cf69-47a5-8d70-6bab73201a74')


def uid(name):
    return str(uuid.uuid5(NS, name))


def sx(text):
    return parse(text)


def effects(size=1.0, extra=''):
    return f'(effects (font (size {size} {size})) {extra})'


symbols = {}
footprints = {}
parts = []


def standard(name, source):
    library, original = source.split(':')
    lib = parse((KICAD / f'symbols/{library}.kicad_sym').read_text())
    entries = {s[1]: s for s in children(lib, 'symbol')}

    def flatten(key):
        result = copy.deepcopy(entries[key])
        parent = child(result, 'extends')
        if parent:
            base = flatten(parent[1])
            overrides = {p[1]: p for p in children(result, 'property')}
            for p in children(base, 'property'):
                if p[1] in overrides:
                    base[base.index(p)] = overrides.pop(p[1])
            base.extend(overrides.values())
            for group in children(base, 'symbol'):
                group[1] = key + group[1][group[1].rfind('_', 0, group[1].rfind('_')):]
            base[1] = key
            result = base
        return result

    symbol = flatten(original)
    symbol[1] = name
    for group in children(symbol, 'symbol'):
        group[1] = name + group[1][len(original):]
    symbols[name] = symbol


def custom(name, left, right, footprint, datasheet, description):
    # Each pin is (number, name, electrical type); pin numbers are physical pads.
    n = max(len(left), len(right))
    top = (n + 1) * 1.27
    body = f'''(symbol "{name}" (pin_names (offset 0.7)) (in_bom yes) (on_board yes)
      (property "Reference" "U" (at 0 {top + 2.54} 0) {effects(1.27)})
      (property "Value" "{name}" (at 0 {top + 5.08} 0) {effects(1.27)})
      (property "Footprint" "Altherma:{footprint}" (at 0 0 0) {effects(1, '(hide yes)')})
      (property "Datasheet" "{datasheet}" (at 0 0 0) {effects(1, '(hide yes)')})
      (property "Description" "{description}" (at 0 0 0) {effects(1, '(hide yes)')})
      (symbol "{name}_0_1" (rectangle (start -12.7 {top}) (end 12.7 {-top})
       (stroke (width 0.254) (type default)) (fill (type background)))))'''
    symbol = sx(body)
    pins = [A('symbol'), name + '_1_1']
    for side, group in [(-1, left), (1, right)]:
        for index, (number, label, kind) in enumerate(group):
            y = round(top - 2.54 * (index + 1), 3)
            pins.append(sx(f'''(pin {kind} line (at {side * 17.78} {y} {0 if side < 0 else 180})
              (length 5.08) (name "{label}" {effects()}) (number "{number}" {effects()}))'''))
    symbol.append(pins)
    symbols[name] = symbol


def copy_footprint(name, source):
    lib, original = source.split(':')
    data = parse((KICAD / f'footprints/{lib}.pretty/{original}.kicad_mod').read_text())
    data[1] = name
    prop(data, 'Value')[2] = name
    footprints[name] = data


def rect_footprint(name, pads, outline, description, drill=1.0):
    x1, y1, x2, y2 = outline
    data = sx(f'''(footprint "{name}" (version 20260206) (generator "pcbnew") (layer "F.Cu")
      (descr "{description}") (attr through_hole)
      (property "Reference" "REF**" (at {(x1+x2)/2} {y1-2} 0) (layer "F.SilkS") {effects()})
      (property "Value" "{name}" (at {(x1+x2)/2} {y2+2} 0) (layer "F.Fab") {effects()})
      (fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))
      (fp_rect (start {x1-.5} {y1-.5}) (end {x2+.5} {y2+.5}) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd")))''')
    for number, x, y in pads:
        data.append(sx(f'''(pad "{number}" thru_hole {'rect' if str(number)=='1' else 'circle'}
          (at {x} {y}) (size 1.7 1.7) (drill {drill}) (layers "*.Cu" "*.Mask"))'''))
    footprints[name] = data
    return data


def setup_libraries():
    for name, source in {
        'R': 'Device:R', 'C': 'Device:C', 'CP': 'Device:C_Polarized',
        'D': 'Device:D_Schottky', 'TVS': 'Device:D_TVS', 'L': 'Device:L',
        'NPN': 'Transistor_BJT:MMBT3904', 'AP63205': 'Regulator_Switching:AP63205WU',
        'ISO6721': 'Isolator:ISO6721BD',
        'J2': 'Connector_Generic:Conn_01x02', 'J3': 'Connector_Generic:Conn_01x03',
        'J4': 'Connector_Generic:Conn_01x04', 'J5': 'Connector_Generic:Conn_01x05',
        'TP': 'Connector:TestPoint', 'FLAG': 'power:PWR_FLAG', 'GND': 'power:GND',
        'ESP32_C6_MINI_1': 'RF_Module:ESP32-C6-MINI-1',
        'AP2114H': 'Regulator_Linear:LD1117S33TR_SOT223',
        'AP2112K': 'Regulator_Linear:AP2112K-3.3',
        'USB_C': 'Connector:USB_C_Receptacle_USB2.0_16P',
        'USB_ESD': 'Power_Protection:USBLC6-2SC6', 'SW': 'Switch:SW_Push',
    }.items():
        standard(name, source)
    from schematic_power import ground_definitions
    symbols.update(ground_definitions(symbols['GND']))
    prop(symbols['AP2114H'], 'Datasheet')[2] = 'https://www.diodes.com/assets/Datasheets/AP2114.pdf'
    prop(symbols['AP2114H'], 'Description')[2] = 'AP2114H-3.3TRG1; 1A CMOS LDO; H pinout 1 GND, 2 OUT, 3 IN; ceramic Cout >=4.7uF'
    for name, source in {
        'ESP32_C6_MINI_1': 'RF_Module:ESP32-C6-MINI-1',
        'SOT223': 'Package_TO_SOT_SMD:SOT-223-3_TabPin2',
        'USB_C_SH_2MD073': 'Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal',
        'SOT23_6': 'Package_TO_SOT_SMD:SOT-23-6',
        'SOT23_5': 'Package_TO_SOT_SMD:SOT-23-5',
        'SOIC16W': 'Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm',
        'SW_TS5215A': 'Button_Switch_SMD:SW_SPST_TL3342',
        'R0805': 'Resistor_SMD:R_0805_2012Metric',
        'R1206': 'Resistor_SMD:R_1206_3216Metric',
        'C0805': 'Capacitor_SMD:C_0805_2012Metric',
        'C1210': 'Capacitor_SMD:C_1210_3225Metric',
        'C1812': 'Capacitor_SMD:C_1812_4532Metric',
        'CP8': 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm',
        'CP10': 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm',
        'SMA': 'Diode_SMD:D_SMA', 'SMB': 'Diode_SMD:D_SMB',
        'SOT23': 'Package_TO_SOT_SMD:SOT-23',
        'TSOT26': 'Package_TO_SOT_SMD:TSOT-23-6',
        'TSSOP16': 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm',
        'SOIC8': 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
        'L_MNR6028': 'Inductor_SMD:L_Bourns-SRN6028',
        'CA_IF42088_QFN24': 'Package_DFN_QFN:TQFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm',
        'JST_EH_2': 'Connector_JST:JST_EH_B2B-EH-A_1x02_P2.50mm_Vertical',
        'JST_EH_3': 'Connector_JST:JST_EH_B3B-EH-A_1x03_P2.50mm_Vertical',
        'JST_EH_5': 'Connector_JST:JST_EH_B5B-EH-A_1x05_P2.50mm_Vertical',
        'Header2': 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
        'Header4': 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
        'TP1': 'TestPoint:TestPoint_Pad_D1.5mm',
        'M3': 'MountingHole:MountingHole_3.2mm_M3',
    }.items():
        copy_footprint(name, source)

    # Edge-mounted MINI-1: antenna overhangs the carrier's upper edge.
    # Keep full Fab/courtyard/antenna exclusion; clip only off-board silkscreen.
    module = footprints['ESP32_C6_MINI_1']
    # Espressif's STEP origin is at the lower-left of the module body.
    # Align its 13.2 x 16.6 mm outline to this footprint's body centre and
    # put the lowest terminal faces on the PCB surface (model +Y is antenna).
    model = child(module, 'model')
    model[1] = '${KIPRJMOD}/lib/3dmodels/ESP32-C6-MINI-1.step'
    child(child(model, 'offset'), 'xyz')[1:] = [A('-6.555467'), A('-5.6'), A('0.017145')]
    for line in list(children(module, 'fp_line')):
        if child(line, 'layer')[1] != 'F.SilkS': continue
        start, end = child(line, 'start'), child(line, 'end')
        if float(start[2]) < -6.0 and float(end[2]) < -6.0:
            module.remove(line)
        else:
            if float(start[2]) < -6.0: start[2] = A('-6.0')
            if float(end[2]) < -6.0: end[2] = A('-6.0')

    # Stocked packages: use each manufacturer's drawing, not catalog similarity.
    from lcsc_bom import configure_footprints
    configure_footprints(footprints)
    hbspins = {
        1: ('DOUT', 'open_collector'), 2: ('DIN', 'input'), 3: ('RST', 'input'),
        4: ('CAPN', 'passive'), 5: ('HNA', 'passive'), 6: ('NC', 'no_connect'),
        7: ('BIO', 'bidirectional'), 8: ('HN', 'power_in'), 9: ('GND', 'power_in'),
        10: ('HP', 'power_in'), 11: ('AIO', 'bidirectional'), 12: ('TERM', 'passive'),
        13: ('NC', 'no_connect'), 14: ('HPA', 'passive'), 15: ('CAPP', 'passive'),
        16: ('GND', 'power_in'), 17: ('VCC', 'power_out'), 18: ('VRAW', 'power_out'),
        19: ('EN', 'input'), 20: ('HPEN', 'input'), 21: ('TVL', 'input'),
        22: ('TVT', 'input'), 23: ('SRA', 'input'), 24: ('DTA', 'input'),
        25: ('EP_GND', 'power_in'),
    }
    left = [2, 3, 1, 20, 21, 22, 23, 19, 9, 16, 25, 6, 13, 24]
    right = [10, 8, 18, 17, 11, 7, 12, 15, 14, 4, 5]
    custom('CA_IF42088', [(n, *hbspins[n]) for n in left], [(n, *hbspins[n]) for n in right],
           'CA_IF42088_QFN24', 'https://www.lcsc.com/datasheet/C39673499.pdf',
           'CA-IF42088; QFN24 4x4mm; DTA pin 24; exposed pad numbered 25 locally')
    from usb_isolation import setup_symbols
    setup_symbols(custom, rect_footprint)

    from logo_footprint import NAME as LOGO_NAME, make_footprint
    footprints[LOGO_NAME]=make_footprint()

    LIB.mkdir(exist_ok=True)
    (LIB/'Altherma.pretty').mkdir(exist_ok=True)
    for name, data in footprints.items():
        (LIB/f'Altherma.pretty/{name}.kicad_mod').write_text(dump(data)+'\n')
    (LIB/'Altherma.kicad_sym').write_text(dump([A('kicad_symbol_lib'), [A('version'), A('20251024')],
        [A('generator'), 'kicad_symbol_editor'], *symbols.values()])+'\n')
    (OUT/'sym-lib-table').write_text('(sym_lib_table (version 7) (lib (name "Altherma") (type "KiCad") (uri "${KIPRJMOD}/lib/Altherma.kicad_sym") (options "") (descr "Project-local symbols")))\n')
    (OUT/'fp-lib-table').write_text('(fp_lib_table (version 7) (lib (name "Altherma") (type "KiCad") (uri "${KIPRJMOD}/lib/Altherma.pretty") (options "") (descr "Project-local footprints")))\n')


class Sheet:
    def __init__(self, name, title, page):
        self.name, self.title, self.page = name, title, page
        self.uuid = uid(name)
        self.items = []
        self.used = set()
        self.components = {}
        design=OUT/'design.json'
        self.identities={p['ref']:p['uuid'] for p in json.loads(design.read_text())} if design.exists() else {}

    def note(self, text, x, y, size=1.27):
        self.items.append(sx(f'(text {json.dumps(text)} (at {x} {y} 0) {effects(size, "(justify left)")} (uuid "{uid(self.name+text+str(x)+str(y))}"))'))

    def add(self, ref, symbol, value, fp, nets, x, y, bx, by, angle=0, bom=True):
        from lcsc_bom import selection
        selected=selection(ref)
        if selected:
            value=selected.get('value',value); fp=selected.get('footprint',fp)
        self.used.add(symbol)
        libsym = symbols[symbol]
        ident = self.identities.get(ref,uid(ref))
        place = sx(f'''(symbol (lib_id "Altherma:{symbol}") (at {x} {y} 0) (unit 1)
          (in_bom {'yes' if bom else 'no'}) (on_board {'yes' if fp else 'no'}) (dnp no) (uuid "{ident}")
          (property "Reference" "{ref}" (at {x} {y-4} 0) {effects(1.0)})
          (property "Value" "{value}" (at {x} {y-2} 0) {effects(1.0)})
          (property "Footprint" "{'Altherma:'+fp if fp else ''}" (at {x} {y} 0) {effects(1, '(hide yes)')})
          (property "Datasheet" {json.dumps(prop(libsym,'Datasheet')[2])} (at {x} {y} 0) {effects(1, '(hide yes)')})
          (instances (project "altherma" (path "/{uid('controller')}{'/'+self.uuid if self.name!='controller' else ''}" (reference "{ref}") (unit 1)))))''')
        if selected:
            from lcsc_bom import annotate
            annotate(place, selected)
        allpins = []
        for group in children(libsym, 'symbol'):
            allpins.extend(children(group, 'pin'))
        # Move IC field text above the body.
        pinys = [float(child(p,'at')[2]) for p in allpins]
        if len(allpins)>5:
            prop(place,'Reference')[3] = sx(f'(at {x} {y-max(pinys)-6} 0)')
            prop(place,'Value')[3] = sx(f'(at {x} {y-max(pinys)-4} 0)')
        else:
            for name, dy in [('Reference',-1.3),('Value',1.3)]:
                prop(place,name)[3] = sx(f'(at {x+4} {y+dy} 0)')
        for pin in allpins:
            number = child(pin,'number')[1]
            place.append(sx(f'(pin "{number}" (uuid "{uid(ref+":"+number)}"))'))
            at = child(pin,'at')
            px, py, direction = float(at[1]), float(at[2]), int(at[3])
            px, py = round(x+px,4), round(y-py,4)
            net = nets.get(number)
            if net is None:
                self.items.append(sx(f'(no_connect (at {px} {py}) (uuid "{uid(ref+":"+number+":nc")}"))'))
                continue
            dx,dy={0:(-2.54,0),180:(2.54,0),90:(0,2.54),270:(0,-2.54)}[direction]
            ex,ey=round(px+dx,4),round(py+dy,4)
            self.items.append(sx(f'''(wire (pts (xy {px} {py}) (xy {ex} {ey}))
              (stroke (width 0) (type default)) (uuid "{uid(ref+":"+number+":wire")}"))'''))
            labelangle = {0:0,180:180,90:90,270:270}[direction]
            self.items.append(sx(f'''(global_label "{net}" (shape input) (at {ex} {ey} {labelangle})
              {effects(.9, '(justify left)' if direction==180 else '(justify right)')}
              (uuid "{uid(ref+":"+number+":label")}")
              (property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {ex} {ey} {labelangle}) {effects(.8, '(hide yes)')}))'''))
        self.items.append(place)
        self.components[ref] = dict(item=place, symbol=symbol, nets=dict(nets))
        if fp:
            parts.append(dict(ref=ref, symbol=symbol, value=value, footprint=fp, nets=nets,
                              x=bx, y=by, angle=angle, uuid=ident, sheet=self.name,
                              sheet_uuid=self.uuid, datasheet=selected['datasheet'] if selected else prop(libsym,'Datasheet')[2],
                              **({k:selected[k] for k in ['manufacturer','mpn','lcsc','url']} if selected else {})))

    def save(self, sheets=()):
        libs = []
        for name in sorted(self.used):
            item=copy.deepcopy(symbols[name]); item[1]='Altherma:'+name; libs.append(item)
        top=sx(f'''(kicad_sch (version 20260306) (generator "eeschema") (uuid "{self.uuid}")
          (paper "A3") (title_block (title "Altherma ESP32 — {self.title}") (date "2026-11-28")
          (rev "0.6 DRAFT") (comment 1 "Engineering prototype — verify on bench before connecting to heat pump"))
          (lib_symbols) (embedded_fonts no))''')
        child(top,'lib_symbols').extend(libs)
        top.extend(self.items)
        for i, sheet in enumerate(sheets):
            xx=50+(i%3)*110; yy=215+(i//3)*35
            top.append(sx(f'''(sheet (at {xx} {yy}) (size 90 25) (fields_autoplaced)
              (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0)) (uuid "{sheet.uuid}")
              (property "Sheetname" "{sheet.title}" (at {xx} {yy-1} 0) {effects(1.27, '(justify left)')})
              (property "Sheetfile" "{sheet.name}.kicad_sch" (at {xx} {yy+26} 0) {effects(1, '(justify left)')})
              (instances (project "altherma" (path "/{self.uuid}" (page "{i+2}")))))'''))
        if self.name=='controller':
            top.append(sx('(sheet_instances (path "/" (page "1")))'))
        (OUT/('altherma.kicad_sch' if self.name=='controller' else self.name+'.kicad_sch')).write_text(dump(top)+'\n')


def make_circuit():
    c=Sheet('controller','Controller and pump control',1)
    p=Sheet('p1p2','P1/P2 transceiver and bus power',2)
    x=Sheet('x10a','Isolated X10A UART',3)
    o=Sheet('io','Relay controls, PWM and temperature sensors',4)
    u=Sheet('usb','Isolated USB data and power',5)
    from usb_isolation import populate as populate_usb
    populate_usb(u)

    from c6_controller import populate
    populate(c)

    p.note('P1/P2 — polarity-independent bridge; bus-referenced controller ground',20,17,1.8)
    p.note('9600 bit/s HBS target. Thresholds and coupling require validation on the actual Daikin model.\nX10A ground is isolated on sheet 3. This board does not provide mains isolation.',20,27)
    p.add('J1','J2','P1 / P2','JST_EH_2',{'1':'P1','2':'P2'},40.64,58.42,60,94,90)
    for ref,nets,sx_,sy,bx,by in [
        ('D1',{'1':'BUS_POS','2':'P1'},91.44,53.34,63,89),
        ('D2',{'1':'BUS_POS','2':'P2'},132.08,53.34,69,89),
        ('D3',{'1':'P1','2':'BUS_NEG'},91.44,78.74,63,94),
        ('D4',{'1':'P2','2':'BUS_NEG'},132.08,78.74,69,94),
    ]: p.add(ref,'D','SS14','SMA',nets,sx_,sy,bx,by,90)
    p.add('D5','TVS','SMBJ16A','SMB',{'1':'BUS_POS','2':'BUS_NEG'},177.8,53.34,76,88,90)
    p.add('R1','R','1R 1% pulse-rated','R1206',{'1':'BUS_POS','2':'HBS_HP'},177.8,78.74,76,94)
    p.add('U2','CA_IF42088','CA-IF42088','CA_IF42088_QFN24',
          {'1':'P1P2_RX','2':'P1P2_TX','3':'HBS_RST','4':'HBS_CAPN','5':'HBS_HNA',
           '7':'HBS_BIO','8':'BUS_NEG','9':'GND','10':'HBS_HP','11':'HBS_AIO',
           '12':'HBS_TERM','14':'HBS_HPA','15':'HBS_CAPP','16':'GND','17':'HBS_VCC',
           '18':'HBS_VRAW','19':'HBS_VRAW','20':'GND','21':'HBS_TVL','22':'HBS_TVT',
           '23':'HBS_SRA','24':'HBS_DTA','25':'GND'},271.78,71.12,84,105)
    passives=[
        ('C1','C','22uF 50V X7R','C1210','P1','HBS_AC_A',33.02,119.38,64,101),
        ('C2','C','22uF 50V X7R','C1210','P1','HBS_AC_A',73.66,119.38,64,107),
        ('C3','C','22uF 50V X7R','C1210','P2','HBS_AC_B',114.3,119.38,70,101),
        ('C4','C','22uF 50V X7R','C1210','P2','HBS_AC_B',154.94,119.38,70,107),
        ('R2','R','4.7R 1% pulse-rated','R1206','HBS_AC_A','HBS_AIO',33.02,144.78,76,101),
        ('R3','R','4.7R 1% pulse-rated','R1206','HBS_AC_B','HBS_BIO',73.66,144.78,76,107),
        ('D6','TVS','SMAJ5.0A','SMA','HBS_AC_A','GND',114.3,144.78,68,114),
        ('D7','TVS','SMAJ5.0A','SMA','HBS_AC_B','GND',154.94,144.78,74,114),
        ('C5','C','100nF 50V','C0805','HBS_CAPP','HBS_HPA',210.82,124.46,89,109),
        ('C6','C','100nF 50V','C0805','HBS_CAPN','HBS_HNA',251.46,124.46,83,111),
        ('C7','C','1uF 50V','C0805','HBS_CAPP','HBS_DAMP',292.1,124.46,90,114),
        ('R4','R','180k 1%','R0805','HBS_DAMP','HBS_HPA',332.74,124.46,90,118),
        ('C8','CP','330uF 35V low ESR','CP10','HBS_VRAW','GND',373.38,124.46,82,122),
        ('C9','C','1uF 16V','C0805','HBS_VCC','GND',210.82,152.4,89,101),
        ('C10','C','22uF 25V X7R','C1210','HBS_VCC','GND',251.46,152.4,89,97),
        ('R5','R','62k 1%','R0805','HBS_SRA','GND',292.1,152.4,83,116),
        ('R6','R','27k 1%','R0805','HBS_VCC','HBS_TVL',332.74,152.4,79,105),
        ('R7','R','4.3k 1%','R0805','HBS_TVL','HBS_TVT',373.38,152.4,79,109),
        ('R8','R','20k 1%','R0805','HBS_TVT','GND',33.02,175.26,79,113),
        ('R9','R','82R 1%','R0805','HBS_TERM','HBS_BIO',73.66,175.26,89,105),
        ('R10','R','4.7k 1%','R0805','+3V3','P1P2_RX',114.3,175.26,91,93),
        ('R11','R','10k 1%','R0805','HBS_VCC','HBS_RST',154.94,175.26,95,97),
        ('R12','R','10k 1%','R0805','+3V3','P1P2_TX',195.58,175.26,95,101),
    ]
    for ref,symbol,value,fp,a,b,sx_,sy,bx,by in passives:
        p.add(ref,symbol,value,fp,{'1':a,'2':b},sx_,sy,bx,by)
    p.add('Q6','NPN','MMBT3904','SOT23',{'1':'HBS_ENABLE_BASE','2':'GND','3':'HBS_RST'},284.48,175.26,105,103)
    p.add('R54','R','1k 1%','R0805',{'1':'P1P2_ENABLE','2':'HBS_ENABLE_BASE'},251.46,175.26,105,107)
    p.add('R55','R','100k 1%','R0805',{'1':'HBS_ENABLE_BASE','2':'GND'},332.74,175.26,109,104,90)
    p.add('R15','R','180k 1%','R0805',{'1':'HBS_DTA','2':'GND'},233.68,139.7,100,112)
    p.note('BUS POWER — buck from VRAW; CA-IF42088 VCC powers the transceiver only',20,196,1.5)
    p.add('U3','AP63205','AP63205WU-7','TSOT26',
          {'1':'+5V_SYS','2':'HBS_VRAW','3':'HBS_VRAW','4':'GND','5':'BUCK_SW','6':'BUCK_BST'},68.58,224.79,97,126)
    for ref,sym,val,fp,a,b,sx_,sy,bx,by in [
        ('C11','C','10uF 50V X7R','C1210','HBS_VRAW','GND',119.38,224.79,92,124),
        ('C12','C','100nF 50V','C0805','BUCK_BST','BUCK_SW',160.02,224.79,97,122),
        ('L1','L','4.7uH MNR6028T4R7MT','L_MNR6028','BUCK_SW','+5V_SYS',200.66,224.79,103,126),
        ('C13','C','22uF 10V X7R','C1210','+5V_SYS','GND',241.3,224.79,104,132),
        ('C14','C','22uF 10V X7R','C1210','+5V_SYS','GND',281.94,224.79,109,132),
    ]: p.add(ref,sym,val,fp,{'1':a,'2':b},sx_,sy,bx,by)
    p.note('RX pulse decoding is required; P1/P2 DOUT is not an ordinary full-bit UART waveform.\nRST pulls up to HBS_VCC: GPIO3 HIGH enables TX through Q6; LOW or floating disables TX.\nPower budget: VRAW active inductor 300mA maximum minus internal use; actual bus allowance is model dependent.',20,258,1.15)
    p.add('#FLG03','FLAG','PWR_FLAG','',{'1':'BUS_NEG'},363.22,224.79,0,0,bom=False)
    p.add('#FLG04','FLAG','PWR_FLAG','',{'1':'HBS_HP'},388.62,224.79,0,0,bom=False)

    x.note('X10A — isolated UART only; controller power comes from P1/P2 or USB',20,20,1.8)
    x.note('J2 is the CARRIER connector. Cable maps 1:1 only after confirming the mating-side pin numbering.\nFive-pin X10A convention: 1=5V, 2=Daikin TX, 3=Daikin RX, 4=NC, 5=GND.',20,31)
    x.add('J2','J5','X10A 5-pin EH','JST_EH_5',{'1':'X10A_5V','2':'DAIKIN_TX','3':'DAIKIN_RX','5':'X10A_GND'},50.8,78.74,60,59,90)
    x.add('U5','ISO6721','ISO6721BDR','SOIC8',
          {'1':'X10A_5V','2':'DAIKIN_RX','3':'DAIKIN_TX','4':'X10A_GND',
           '5':'GND','6':'X10A_RX','7':'X10A_TX','8':'+3V3'},152.4,152.4,89,76)
    for ref,sym,val,fp,a,b,sx_,sy,bx,by in [
        ('C20','C','10uF 16V','C0805','X10A_5V','X10A_GND',40.64,203.2,68,62),
        ('C21','C','100nF 16V','C0805','X10A_5V','X10A_GND',91.44,203.2,83,76),
        ('C23','C','100nF 16V','C0805','+3V3','GND',193.04,203.2,95,76),
        ('R20','R','10k 1%','R0805','X10A_5V','DAIKIN_TX',243.84,203.2,78,78),
        ('R21','R','10k 1%','R0805','+3V3','X10A_TX',294.64,203.2,99,72),
    ]: x.add(ref,sym,val,fp,{'1':a,'2':b},sx_,sy,bx,by)
    x.note('ISO6721BDR: default HIGH (UART idle) when the opposite side loses power.\nX10A pin 1 supplies only the Daikin-side isolator and its pull-up.\nNo power crosses the isolation barrier to the ESP32 supply.\nThe controller-side isolator uses the P1/P2- or USB-derived 3.3V rail.',270,75,1.2)
    x.note('ISOLATION: keep copper and test equipment grounds apart across the marked barrier.\nFunctional isolation for the Daikin interfaces; no mains switching is provided on this PCB.',30,249,1.3)
    x.add('#FLG05','FLAG','PWR_FLAG','',{'1':'X10A_5V'},350.52,203.2,0,0,bom=False)
    x.add('#FLG06','FLAG','PWR_FLAG','',{'1':'X10A_GND'},375.92,203.2,0,0,bom=False)

    o.note('PUMP RELAY CONTROL — active-low module input; separately powered relay module',20,18,1.7)
    o.note('J10: pin 1=external relay supply, pin 2=CTRL sink, pin 3=GND.\nJ11 feeds VRELAY_EXT (nominal 5V). Never connect mains or relay coils to this output.',20,29)
    for i,label in [(3,'Pump relay')]:
        col=45.72+i*96.52
        rowy=92
        bx=104+i*14
        o.note(label,col-20,49)
        o.add(f'Q{i+1}','NPN','MMBT3904','SOT23',{'1':f'BASE_{i+1}','2':'GND','3':f'CTRL_{i+1}'},col,76.2,bx,137)
        o.add(f'R{40+i*3}','R','1k 1%','R0805',{'1':'PUMP_RELAY','2':f'BASE_{i+1}'},col-15.24,111.76,bx-4,133)
        o.add(f'R{41+i*3}','R','100k 1%','R0805',{'1':f'BASE_{i+1}','2':'GND'},col+20.32,111.76,bx+1,132)
        o.add(f'R{42+i*3}','R','10k 1%','R0805',{'1':'VRELAY_EXT','2':f'CTRL_{i+1}'},col+20.32,142.24,bx+4,137)
        o.add(f'J{i+7}','J3',label,'JST_EH_3',{'1':'VRELAY_EXT','2':f'CTRL_{i+1}','3':'GND'},col,167.64,bx-2,148,90)
    o.add('J11','J2','EXTERNAL RELAY SUPPLY','JST_EH_2',{'1':'VRELAY_EXT','2':'GND'},50.8,220.98,160,128,90)
    o.note('PUMP PWM — open collector; external pull-up',116,194,1.4)
    o.add('Q5','NPN','MMBT3904','SOT23',{'1':'PWM_BASE','2':'GND','3':'PWM_OC'},154.94,220.98,155,115)
    o.add('R52','R','1k 1%','R0805',{'1':'PUMP_PWM','2':'PWM_BASE'},124.46,254,149,113)
    o.add('R53','R','100k 1%','R0805',{'1':'PWM_BASE','2':'GND'},165.1,254,155,110)
    o.add('J12','J2','PUMP PWM / GND','JST_EH_2',{'1':'PWM_OC','2':'GND'},205.74,220.98,160,108,90)
    o.note('PWM is inverted at J12; sink <=10mA, external pull-up <=24V.\nConfirm pump voltage, frequency and stop-duty convention.',110,272,1.0)
    o.note('FIVE DS18B20 CONNECTIONS — powered 3-wire; shared 1-Wire bus',240,194,1.4)
    for i in range(5):
        ref=f'J{i+3}';label=f'Temperature {i+1}'
        o.add(ref,'J3',label,'JST_EH_3',{'1':'+3V3','2':f'TEMP_DQ{i+1}','3':'GND'},256.54,220.98,130,80,90)
        o.add(f'R{61+i}','R','100R 1%','R0805',{'1':'ONEWIRE','2':f'TEMP_DQ{i+1}'},256.54,254,132,89)
    o.add('R60','R','4.7k 1%','R0805',{'1':'+3V3','2':'ONEWIRE'},226.06,254,127,93)
    o.note('Sensors require unique ROM IDs in firmware. No parasite power.\nCable lengths and pull-up strength require bench validation.',240,272,1.0)

    # Review placement has generous working room; enclosure is intentionally TBD.
    placement = {
        'U2':(88,107.5),
        'J1':(56,100),'D1':(65,90),'D2':(73,90),'D3':(65,99),'D4':(73,99),
        'D5':(82,90),'R1':(82,96),'C1':(64,107),'C2':(64,114),'C3':(71,107),'C4':(71,114),
        'R2':(78,104),'R3':(78,110),'D6':(65,122),'D7':(74,122),
        'R6':(82.5,101),'R7':(82.5,105),'R8':(82.5,109),
        'C5':(94,109),'C6':(86,112),'C7':(94,113),'R4':(94,117),'C8':(85,130),
        'C9':(94,103),'C10':(94,99),'R5':(86,116),'R9':(94,106),
        'R10':(120,102),'R11':(120,106),'R12':(120,110),
        'Q6':(112,112),'R54':(108,116),'R55':(116,115),'R15':(99,114),
        'U3':(101,126),'C11':(95,124),'C12':(100,121),'L1':(108,126),
        'C13':(106,133),'C14':(113,133),
        'TP1':(138,88),'TP2':(104,81),'TP3':(115,86),'TP4':(103,99),
        'J3':(144,75),'J4':(130,168),'J5':(160,75),'J6':(150,168),'J7':(176,75),
        'R61':(146,84),'R62':(130,154),'R63':(160,84),'R64':(150,154),'R65':(176,84),'R60':(140,85),
        'Q5':(175,125),'R52':(169,122),'R53':(175,119),'J12':(180,112),'J11':(178,145),
    }
    for i in [3]:
        bx=112+i*20
        placement.update({f'Q{i+1}':(bx,150), f'J{i+7}':(bx-2,168),
            f'R{40+i*3}':(bx-4,144),f'R{41+i*3}':(bx+1,143),f'R{42+i*3}':(bx+4,150)})
    for part in parts:
        if part['ref'] in placement:
            part['x'],part['y']=placement[part['ref']]
    from usb_isolation import adjust_placement
    adjust_placement(parts)
    from schematic_layout import apply_layout
    for sheet in [c,p,x,o,u]:
        apply_layout(sheet, symbols, parts)
    c.save([p,x,o,u]); p.save(); x.save(); o.save(); u.save()
    (OUT/'design.json').write_text(json.dumps(parts,indent=2)+'\n')
    with (OUT/'review/bom.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=['Reference','Value','Footprint','Datasheet'])
        writer.writeheader()
        for part in parts:
            if part['ref'].startswith('TP'): continue
            writer.writerow(dict(Reference=part['ref'],Value=part['value'],Footprint='Altherma:'+part['footprint'],Datasheet=part['datasheet']))
    print(f'Generated {len(parts)} placed components, {len(symbols)} symbols and {len(footprints)} footprints.')


def update_controller():
    """Replace the controller sheet while retaining edited peripheral sheets."""
    original = parse((OUT/'altherma.kicad_sch').read_text())
    peripheral_parts = [p for p in json.loads((OUT/'design.json').read_text())
                        if p['sheet'] != 'controller']
    from c6_controller import populate
    from schematic_layout import apply_layout
    c = Sheet('controller', 'Controller and pump control', 1)
    populate(c)
    apply_layout(c, symbols, peripheral_parts + parts)
    from usb_isolation import populate as populate_usb
    u=Sheet('usb','Isolated USB data and power',5)
    populate_usb(u)
    apply_layout(u,symbols,[p for p in peripheral_parts if p['sheet']!='usb'] + parts)
    u.save()
    # Keep the existing peripheral sheets and append USB once.
    existing=children(original,'sheet')
    c.save([] if any(prop(s,'Sheetfile')[2]=='usb.kicad_sch' for s in existing) else [u])
    updated = parse((OUT/'altherma.kicad_sch').read_text())
    for s in children(updated,'sheet'):
        if prop(s,'Sheetfile')[2]=='usb.kicad_sch':
            child(s,'at')[1:]=[A('50'),A('250')]
            child(prop(s,'Sheetname'),'at')[1:3]=[A('50'),A('249')]
            child(prop(s,'Sheetfile'),'at')[1:3]=[A('50'),A('276')]
            for instance in children(child(s,'instances'),'project'):
                for path in children(instance,'path'):child(path,'page')[1]='5'
    updated.extend(copy.deepcopy(children(original, 'sheet')))
    (OUT/'altherma.kicad_sch').write_text(dump(updated)+'\n')
    combined = [p for p in peripheral_parts if p['sheet']!='usb'] + parts
    from usb_isolation import adjust_placement
    adjust_placement(combined)
    (OUT/'design.json').write_text(json.dumps(combined, indent=2)+'\n')
    with (OUT/'review/bom.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=['Reference','Value','Footprint','Datasheet'],
                              lineterminator='\n')
        writer.writeheader()
        for part in combined:
            if part['ref'].startswith('TP'): continue
            writer.writerow(dict(Reference=part['ref'], Value=part['value'],
                Footprint='Altherma:'+part['footprint'], Datasheet=part['datasheet']))


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--controller-only', action='store_true',
        help='Keep existing peripheral sheets and their board placement data')
    args=parser.parse_args()
    setup_libraries()
    if args.controller_only: update_controller()
    else: make_circuit()
    from lcsc_bom import update_project
    update_project()
