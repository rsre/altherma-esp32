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
        'TCA9534': 'Interface_Expansion:TCA9534', 'ISO6721': 'Isolator:ISO6721BD',
        'J2': 'Connector_Generic:Conn_01x02', 'J3': 'Connector_Generic:Conn_01x03',
        'J4': 'Connector_Generic:Conn_01x04', 'J5': 'Connector_Generic:Conn_01x05',
        'TP': 'Connector:TestPoint', 'FLAG': 'power:PWR_FLAG',
    }.items():
        standard(name, source)
    for name, source in {
        'R0805': 'Resistor_SMD:R_0805_2012Metric',
        'R1206': 'Resistor_SMD:R_1206_3216Metric',
        'C0805': 'Capacitor_SMD:C_0805_2012Metric',
        'C1210': 'Capacitor_SMD:C_1210_3225Metric',
        'CP8': 'Capacitor_THT:CP_Radial_D8.0mm_P3.50mm',
        'CP10': 'Capacitor_THT:CP_Radial_D10.0mm_P5.00mm',
        'SMA': 'Diode_SMD:D_SMA', 'SMB': 'Diode_SMD:D_SMB',
        'SOT23': 'Package_TO_SOT_SMD:SOT-23',
        'TSOT26': 'Package_TO_SOT_SMD:TSOT-23-6',
        'TSSOP16': 'Package_SO:TSSOP-16_4.4x5mm_P0.65mm',
        'SOIC8': 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
        'L_SRN6028': 'Inductor_SMD:L_Bourns-SRN6028',
        'MAX22088_T2444_4C': 'Package_DFN_QFN:TQFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm',
        'JST_EH_2': 'Connector_JST:JST_EH_B2B-EH-A_1x02_P2.50mm_Vertical',
        'JST_EH_3': 'Connector_JST:JST_EH_B3B-EH-A_1x03_P2.50mm_Vertical',
        'JST_EH_5': 'Connector_JST:JST_EH_B5B-EH-A_1x05_P2.50mm_Vertical',
        'Header2': 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
        'Header4': 'Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical',
        'TP1': 'TestPoint:TestPoint_Pad_D1.5mm',
        'M3': 'MountingHole:MountingHole_3.2mm_M3',
    }.items():
        copy_footprint(name, source)

    maxpins = {
        1: ('DOUT', 'open_collector'), 2: ('DIN', 'input'), 3: ('RST', 'input'),
        4: ('CAPN', 'passive'), 5: ('HNA', 'passive'), 6: ('NC', 'no_connect'),
        7: ('BIO', 'bidirectional'), 8: ('HN', 'power_in'), 9: ('GND', 'power_in'),
        10: ('HP', 'power_in'), 11: ('AIO', 'bidirectional'), 12: ('TERM', 'passive'),
        13: ('NC', 'no_connect'), 14: ('HPA', 'passive'), 15: ('CAPP', 'passive'),
        16: ('GND', 'power_in'), 17: ('VCC', 'power_out'), 18: ('VRAW', 'power_out'),
        19: ('EN', 'input'), 20: ('HPEN', 'input'), 21: ('TVL', 'input'),
        22: ('TVT', 'input'), 23: ('SRA', 'input'), 24: ('NC', 'no_connect'),
        25: ('EP_GND', 'power_in'),
    }
    left = [2, 3, 1, 20, 21, 22, 23, 19, 9, 16, 25, 6, 13, 24]
    right = [10, 8, 18, 17, 11, 7, 12, 15, 14, 4, 5]
    custom('MAX22088', [(n, *maxpins[n]) for n in left], [(n, *maxpins[n]) for n in right],
           'MAX22088_T2444_4C', 'https://www.analog.com/media/en/technical-documentation/data-sheets/max22088.pdf',
           'MAX22088GTG+; exposed pad numbered 25; T2444+4C')

    # Component-side view, USB at the top: 5V is at top RIGHT.
    # Numbers are a project convention, clockwise from 5V, not chip pin numbers.
    pinmap = ['5V', 'GND', '3V3', 'GPIO4', 'GPIO3', 'GPIO2', 'GPIO1', 'GPIO0',
              'GPIO21', 'GPIO20', 'GPIO10', 'GPIO9', 'GPIO8', 'GPIO7', 'GPIO6', 'GPIO5']
    modulepads = [(i+1, 7.62 if i < 8 else -7.62, round((i if i < 8 else 15-i)*2.54, 2)) for i in range(16)]
    fp = rect_footprint('ESP32_C3_SuperMini', modulepads, (-9, -1.5, 9, 21.02),
                       'SuperMini socket carrier; component-side view; USB top; 5V top right; verify actual module')
    for x in [-7.62, 7.62]:
        fp.append(sx(f'''(fp_line (start {x} -1.5) (end {-3.8 if x<0 else 3.8} -1.5)
          (stroke (width 0.12) (type solid)) (layer "F.SilkS"))'''))
    fp.append(sx(f'''(fp_text user "USB" (at 0 -3) (layer "F.SilkS") {effects()})'''))
    fp.append(sx(f'''(fp_text user "ANTENNA / NO COPPER" (at 0 19.5) (layer "Dwgs.User") {effects(.7)})'''))
    # Antenna exclusion includes space around the ceramic antenna at the lower end.
    fp.append(sx('''(zone (net 0) (net_name "") (layers "F.Cu" "B.Cu") (hatch edge 0.5)
      (connect_pads (clearance 0)) (min_thickness 0.25)
      (keepout (tracks not_allowed) (vias not_allowed) (pads not_allowed) (copperpour not_allowed) (footprints not_allowed))
      (polygon (pts (xy -5 17) (xy 5 17) (xy 5 25) (xy -5 25))))'''))
    custom('ESP32_C3_SuperMini', [(i+1, name, 'power_in' if i in [0,1] else 'power_out' if i==2 else 'bidirectional') for i,name in enumerate(pinmap[:8])],
           [(i+9, name, 'bidirectional') for i,name in enumerate(pinmap[8:])],
           'ESP32_C3_SuperMini', 'https://www.nologo.tech/product/esp32/esp32c3/esp32c3supermini/esp32C3SuperMini.html',
           'Socketed SuperMini; project pad numbers; component-side USB top and 5V top right')

    rect_footprint('TRACO_TMR_0511', [(n, (n-1)*2.54, 0) for n in [1,2,3,5,6,7,8]],
                   (-2, -3.5, 19.8, 5.6), 'TRACO TMR 0511 regulated 5V 2W; top view; 2023 outline', drill=.8)
    custom('TMR_0511', [(1,'-VIN','power_in'),(2,'+VIN','power_in'),(3,'REMOTE','input')],
           [(6,'+VOUT','power_out'),(7,'-VOUT','power_out'),(5,'NC','no_connect'),(8,'NC','no_connect')],
           'TRACO_TMR_0511', 'https://www.tracopower.com/products/tmr2.pdf', 'TMR 0511; 5V 400mA regulated isolated converter')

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

    def note(self, text, x, y, size=1.27):
        self.items.append(sx(f'(text {json.dumps(text)} (at {x} {y} 0) {effects(size, "(justify left)")} (uuid "{uid(self.name+text+str(x)+str(y))}"))'))

    def add(self, ref, symbol, value, fp, nets, x, y, bx, by, angle=0, bom=True):
        self.used.add(symbol)
        libsym = symbols[symbol]
        ident = uid(ref)
        place = sx(f'''(symbol (lib_id "Altherma:{symbol}") (at {x} {y} 0) (unit 1)
          (in_bom {'yes' if bom else 'no'}) (on_board {'yes' if fp else 'no'}) (dnp no) (uuid "{ident}")
          (property "Reference" "{ref}" (at {x} {y-4} 0) {effects(1.0)})
          (property "Value" "{value}" (at {x} {y-2} 0) {effects(1.0)})
          (property "Footprint" "{'Altherma:'+fp if fp else ''}" (at {x} {y} 0) {effects(1, '(hide yes)')})
          (property "Datasheet" {json.dumps(prop(libsym,'Datasheet')[2])} (at {x} {y} 0) {effects(1, '(hide yes)')})
          (instances (project "altherma" (path "/{uid('controller')}{'/'+self.uuid if self.name!='controller' else ''}" (reference "{ref}") (unit 1)))))''')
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
                              sheet_uuid=self.uuid, datasheet=prop(libsym,'Datasheet')[2]))

    def save(self, sheets=()):
        libs = []
        for name in sorted(self.used):
            item=copy.deepcopy(symbols[name]); item[1]='Altherma:'+name; libs.append(item)
        top=sx(f'''(kicad_sch (version 20260306) (generator "eeschema") (uuid "{self.uuid}")
          (paper "A3") (title_block (title "Altherma ESP32 — {self.title}") (date "2026-11-27")
          (rev "0.1 DRAFT") (comment 1 "Engineering prototype — verify on bench before connecting to heat pump"))
          (lib_symbols) (embedded_fonts no))''')
        child(top,'lib_symbols').extend(libs)
        top.extend(self.items)
        for i, sheet in enumerate(sheets):
            xx=50+i*110
            top.append(sx(f'''(sheet (at {xx} 215) (size 90 25) (fields_autoplaced)
              (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0)) (uuid "{sheet.uuid}")
              (property "Sheetname" "{sheet.title}" (at {xx} 214 0) {effects(1.27, '(justify left)')})
              (property "Sheetfile" "{sheet.name}.kicad_sch" (at {xx} 241 0) {effects(1, '(justify left)')})
              (instances (project "altherma" (path "/{self.uuid}" (page "{i+2}")))))'''))
        if self.name=='controller':
            top.append(sx('(sheet_instances (path "/" (page "1")))'))
        (OUT/('altherma.kicad_sch' if self.name=='controller' else self.name+'.kicad_sch')).write_text(dump(top)+'\n')


def make_circuit():
    c=Sheet('controller','Controller and GPIO expansion',1)
    p=Sheet('p1p2','P1/P2 transceiver and bus power',2)
    x=Sheet('x10a','Isolated X10A UART and power',3)
    o=Sheet('io','Relay controls, PWM and temperature sensors',4)

    c.note('CONTROLLER — socketed ESP32-C3 SuperMini',25,20,2)
    c.note('GPIO2 / GPIO8 / GPIO9 reserved for boot. GPIO21 kept free (ROM UART TX).\nUSB flashing: OPEN JP3 before attaching a powered USB cable.',25,32)
    c.add('U1','ESP32_C3_SuperMini','ESP32-C3 SuperMini','ESP32_C3_SuperMini',
          {'1':'MODULE_5V','2':'GND','3':'+3V3','4':'X10A_TX','5':'P1P2_ENABLE',
           '7':'P1P2_RX','8':'P1P2_TX','10':'ONEWIRE','11':'PUMP_PWM',
           '14':'I2C_SCL','15':'I2C_SDA','16':'X10A_RX'},80.01,83.82,108,97)
    c.add('JP3','J2','OPEN FOR USB FLASHING','Header2',{'1':'+5V_SYS','2':'MODULE_5V'},40.64,152.4,119,78,90)
    c.add('C30','CP','470uF 10V low ESR','CP8',{'1':'+5V_SYS','2':'GND'},91.44,152.4,116,88)
    c.add('C31','C','100nF 16V','C0805',{'1':'+3V3','2':'GND'},132.08,152.4,99,88)
    c.add('C32','C','10uF 10V','C0805',{'1':'+3V3','2':'GND'},172.72,152.4,103,88)
    c.note('RELAY EXPANDER — address 0x20',215,20,2)
    c.add('U6','TCA9534','TCA9534PWR','TSSOP16',
          {'1':'GND','2':'GND','3':'GND','4':'RELAY_1','5':'RELAY_2','6':'RELAY_3','7':'RELAY_4',
           '8':'GND','9':'IO_SPARE4','10':'IO_SPARE5','11':'IO_SPARE6','12':'IO_SPARE7',
           '14':'I2C_SCL','15':'I2C_SDA','16':'+3V3'},281.94,78.74,123,112)
    c.add('R30','R','4.7k 1%','R0805',{'1':'+3V3','2':'I2C_SDA'},223.52,152.4,118,106)
    c.add('R31','R','4.7k 1%','R0805',{'1':'+3V3','2':'I2C_SCL'},264.16,152.4,118,110)
    c.add('C33','C','100nF 16V','C0805',{'1':'+3V3','2':'GND'},304.8,152.4,123,105)
    c.add('J13','J4','SPARE EXPANDER I/O','Header4',{'1':'IO_SPARE4','2':'IO_SPARE5','3':'IO_SPARE6','4':'IO_SPARE7'},358.14,78.74,143,98)
    c.note('Firmware: write output register 0x01 = 0x00 BEFORE setting configuration 0x03 = 0xF0.\nP0..P3 high energizes an external active-low relay module through its NPN sink.\nExpander outputs retain their state if the MCU alone resets; firmware must handle this.',213,185)
    for i,(net,bx,by) in enumerate([('GND',109,86),('+3V3',96,92),('+5V_SYS',116,82),('P1P2_RX',88,100)]):
        c.add(f'TP{i+1}','TP',net,'TP1',{'1':net},35.56+i*45.72,190.5,bx,by,bom=False)
    for i,net in enumerate(['MODULE_5V','+5V_SYS']):
        c.add(f'#FLG0{i+1}','FLAG','PWR_FLAG','',{'1':net},350.52+i*25.4,152.4,0,0,bom=False)

    p.note('P1/P2 — polarity-independent bridge; bus-referenced controller ground',20,17,1.8)
    p.note('9600 bit/s HBS target. Thresholds and coupling require validation on the actual Daikin model.\nX10A ground is isolated on sheet 3. This board does not provide mains isolation.',20,27)
    p.add('J1','J2','P1 / P2','JST_EH_2',{'1':'P1','2':'P2'},40.64,58.42,60,94,90)
    for ref,nets,sx_,sy,bx,by in [
        ('D1',{'1':'BUS_POS','2':'P1'},91.44,53.34,63,89),
        ('D2',{'1':'BUS_POS','2':'P2'},132.08,53.34,69,89),
        ('D3',{'1':'P1','2':'BUS_NEG'},91.44,78.74,63,94),
        ('D4',{'1':'P2','2':'BUS_NEG'},132.08,78.74,69,94),
    ]: p.add(ref,'D','SS14','SMA',nets,sx_,sy,bx,by,90)
    p.add('D5','TVS','SMBJ24A','SMB',{'1':'BUS_POS','2':'BUS_NEG'},177.8,53.34,76,88,90)
    p.add('R1','R','1R 1% pulse-rated','R1206',{'1':'BUS_POS','2':'HBS_HP'},177.8,78.74,76,94)
    p.add('U2','MAX22088','MAX22088GTG+','MAX22088_T2444_4C',
          {'1':'P1P2_RX','2':'P1P2_TX','3':'HBS_RST','4':'HBS_CAPN','5':'HBS_HNA',
           '7':'HBS_BIO','8':'BUS_NEG','9':'GND','10':'HBS_HP','11':'HBS_AIO',
           '12':'HBS_TERM','14':'HBS_HPA','15':'HBS_CAPP','16':'GND','17':'HBS_VCC',
           '18':'HBS_VRAW','19':'HBS_VRAW','20':'GND','21':'HBS_TVL','22':'HBS_TVT',
           '23':'HBS_SRA','25':'GND'},271.78,71.12,84,105)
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
        ('C10','C','10uF 16V','C0805','HBS_VCC','GND',251.46,152.4,89,97),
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
    p.note('BUS POWER — buck from VRAW; MAX22088 VCC powers the transceiver only',20,196,1.5)
    p.add('U3','AP63205','AP63205WU-7','TSOT26',
          {'1':'HBS_5V','2':'HBS_VRAW','3':'HBS_VRAW','4':'GND','5':'BUCK_SW','6':'BUCK_BST'},68.58,224.79,97,126)
    for ref,sym,val,fp,a,b,sx_,sy,bx,by in [
        ('C11','C','10uF 50V X7R','C1210','HBS_VRAW','GND',119.38,224.79,92,124),
        ('C12','C','100nF 50V','C0805','BUCK_BST','BUCK_SW',160.02,224.79,97,122),
        ('L1','L','4.7uH SRN6028-4R7M','L_SRN6028','BUCK_SW','HBS_5V',200.66,224.79,103,126),
        ('C13','C','22uF 10V X7R','C1210','HBS_5V','GND',241.3,224.79,104,132),
        ('C14','C','22uF 10V X7R','C1210','HBS_5V','GND',281.94,224.79,109,132),
        ('D8','D','SS14','SMA','+5V_SYS','HBS_5V',322.58,224.79,115,130),
    ]: p.add(ref,sym,val,fp,{'1':a,'2':b},sx_,sy,bx,by)
    p.note('RX pulse decoding is required; P1/P2 DOUT is not an ordinary full-bit UART waveform.\nRST pulls up to HBS_VCC: GPIO3 HIGH enables TX through Q6; LOW or floating disables TX.\nPower budget: VRAW active inductor 200mA maximum minus internal use; actual bus allowance is model dependent.',20,258,1.15)
    p.add('#FLG03','FLAG','PWR_FLAG','',{'1':'BUS_NEG'},363.22,224.79,0,0,bom=False)
    p.add('#FLG04','FLAG','PWR_FLAG','',{'1':'HBS_HP'},388.62,224.79,0,0,bom=False)

    x.note('X10A — isolated from controller/P1P2 ground across both data and power',20,20,1.8)
    x.note('J2 is the CARRIER connector. Cable maps 1:1 only after confirming the mating-side pin numbering.\nFive-pin X10A convention: 1=5V, 2=Daikin TX, 3=Daikin RX, 4=NC, 5=GND.',20,31)
    x.add('J2','J5','X10A 5-pin EH','JST_EH_5',{'1':'X10A_5V','2':'DAIKIN_TX','3':'DAIKIN_RX','5':'X10A_GND'},50.8,78.74,60,59,90)
    x.add('U4','TMR_0511','TRACO TMR 0511','TRACO_TMR_0511',
          {'1':'X10A_GND','2':'X10A_5V','6':'X10A_ISO_5V','7':'GND'},152.4,78.74,73,57)
    x.add('D9','D','SS14','SMA',{'1':'+5V_SYS','2':'X10A_ISO_5V'},238.76,78.74,100,60)
    x.add('U5','ISO6721','ISO6721BDR','SOIC8',
          {'1':'X10A_5V','2':'DAIKIN_RX','3':'DAIKIN_TX','4':'X10A_GND',
           '5':'GND','6':'X10A_RX','7':'X10A_TX','8':'+3V3'},152.4,152.4,89,76)
    for ref,sym,val,fp,a,b,sx_,sy,bx,by in [
        ('C20','C','10uF 16V','C0805','X10A_5V','X10A_GND',40.64,203.2,68,62),
        ('C21','C','100nF 16V','C0805','X10A_5V','X10A_GND',91.44,203.2,83,76),
        ('C22','C','10uF 16V','C0805','X10A_ISO_5V','GND',142.24,203.2,95,64),
        ('C23','C','100nF 16V','C0805','+3V3','GND',193.04,203.2,95,76),
        ('R20','R','10k 1%','R0805','X10A_5V','DAIKIN_TX',243.84,203.2,78,78),
        ('R21','R','10k 1%','R0805','+3V3','X10A_TX',294.64,203.2,99,72),
    ]: x.add(ref,sym,val,fp,{'1':a,'2':b},sx_,sy,bx,by)
    x.note('ISO6721BDR: default HIGH (UART idle) when the opposite side loses power.\nIts 5V and 3.3V supply domains provide level translation as well as isolation.\nTMR 0511 REMOTE pin is intentionally open (enabled); pins 5 and 8 are NC.\nDiodes D8 and D9 prevent either source from driving the other source.\nActual X10A current allowance must be measured; the converter rating is not the port rating.',270,75,1.2)
    x.note('ISOLATION: keep copper and test equipment grounds apart across the marked barrier.\nFunctional isolation for the Daikin interfaces; no mains switching is provided on this PCB.',30,249,1.3)
    x.add('#FLG05','FLAG','PWR_FLAG','',{'1':'X10A_5V'},350.52,203.2,0,0,bom=False)
    x.add('#FLG06','FLAG','PWR_FLAG','',{'1':'X10A_GND'},375.92,203.2,0,0,bom=False)

    o.note('FOUR EXTERNAL RELAY CONTROLS — active-low module inputs; separately powered relay modules',20,18,1.7)
    o.note('J7..J10: pin 1=external relay supply, pin 2=CTRL sink, pin 3=GND.\nJ11 feeds VRELAY_EXT (nominal 5V). Never connect mains, relay coils or Daikin dry-contact wiring to these outputs.',20,29)
    for i,label in enumerate(['J1 thermostat','SG1','SG2','Relay 4 / pump']):
        col=45.72+i*96.52
        rowy=92
        bx=104+i*14
        o.note(label,col-20,49)
        o.add(f'Q{i+1}','NPN','MMBT3904','SOT23',{'1':f'BASE_{i+1}','2':'GND','3':f'CTRL_{i+1}'},col,76.2,bx,137)
        o.add(f'R{40+i*3}','R','1k 1%','R0805',{'1':f'RELAY_{i+1}','2':f'BASE_{i+1}'},col-15.24,111.76,bx-4,133)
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
    o.note('THREE DS18B20 CONNECTIONS — powered 3-wire; shared 1-Wire bus',240,194,1.4)
    for i,label in enumerate(['Tank input','Tank output','Room']):
        o.add(f'J{i+3}','J3',label,'JST_EH_3',{'1':'+3V3','2':f'TEMP_DQ{i+1}','3':'GND'},256.54+i*55.88,220.98,130+i*14,80,90)
        o.add(f'R{61+i}','R','100R 1%','R0805',{'1':'ONEWIRE','2':f'TEMP_DQ{i+1}'},256.54+i*55.88,254,132+i*14,89)
    o.add('R60','R','4.7k 1%','R0805',{'1':'+3V3','2':'ONEWIRE'},226.06,254,127,93)
    o.note('Sensors require unique ROM IDs in firmware. No parasite power.\nCable lengths and pull-up strength require bench validation.',240,272,1.0)

    # Review placement has generous working room; enclosure is intentionally TBD.
    placement = {
        'U1':(120,90),'U2':(88,107.5),'U6':(145,108),'J13':(160,95),
        'J1':(56,100),'D1':(65,90),'D2':(73,90),'D3':(65,99),'D4':(73,99),
        'D5':(82,90),'R1':(82,96),'C1':(64,107),'C2':(64,114),'C3':(71,107),'C4':(71,114),
        'R2':(78,104),'R3':(78,110),'D6':(65,122),'D7':(74,122),
        'R6':(82.5,101),'R7':(82.5,105),'R8':(82.5,109),
        'C5':(94,109),'C6':(86,112),'C7':(94,113),'R4':(94,117),'C8':(85,130),
        'C9':(94,103),'C10':(94,99),'R5':(86,116),'R9':(94,106),
        'R10':(99,99),'R11':(99,103),'R12':(99,107),
        'U3':(101,126),'C11':(95,124),'C12':(100,121),'L1':(108,126),
        'C13':(106,133),'C14':(113,133),'D8':(120,131),
        'JP3':(120,78),'C30':(131,81),'C31':(105,85),'C32':(109,81),
        'R30':(137,103),'R31':(137,107),'C33':(145,101),
        'TP1':(138,88),'TP2':(104,81),'TP3':(129,75),'TP4':(103,99),
        'J3':(144,75),'J4':(160,75),'J5':(176,75),'R61':(146,84),'R62':(160,84),'R63':(176,84),'R60':(140,85),
        'Q5':(175,125),'R52':(169,122),'R53':(175,119),'J12':(180,112),'J11':(178,145),
    }
    for i in range(4):
        bx=112+i*20
        placement.update({f'Q{i+1}':(bx,150), f'J{i+7}':(bx-2,168),
            f'R{40+i*3}':(bx-4,144),f'R{41+i*3}':(bx+1,143),f'R{42+i*3}':(bx+4,150)})
    for part in parts:
        if part['ref'] in placement:
            part['x'],part['y']=placement[part['ref']]
    from schematic_layout import apply_layout
    for sheet in [c,p,x,o]:
        apply_layout(sheet, symbols)
    c.save([p,x,o]); p.save(); x.save(); o.save()
    (OUT/'design.json').write_text(json.dumps(parts,indent=2)+'\n')
    with (OUT/'review/bom.csv').open('w') as f:
        writer=csv.DictWriter(f,fieldnames=['Reference','Value','Footprint','Datasheet'])
        writer.writeheader()
        for part in parts:
            writer.writerow(dict(Reference=part['ref'],Value=part['value'],Footprint='Altherma:'+part['footprint'],Datasheet=part['datasheet']))
    print(f'Generated {len(parts)} placed components, {len(symbols)} symbols and {len(footprints)} footprints.')


if __name__ == '__main__':
    setup_libraries()
    make_circuit()
