"""ESP32-C6-MINI-1 controller circuit and wired schematic layout.

Module pins follow Espressif's MINI-1 datasheet, not development-board headers.
"""

def populate(c):
    ground = {str(i): 'GND' for i in [1,2,11,14,*range(36,54)]}
    pins = dict(ground, **{'3':'+3V3','8':'ESP_EN',
        '12':'P1P2_ENABLE','13':'P1P2_TX','15':'P1P2_RX',
        '22':'BOOT_IO8','23':'BOOT_IO9',
        '24':'X10A_TX','25':'X10A_RX','30':'UART0_RX','31':'UART0_TX'})
    def add(ref,sym,value,fp,nets,x,y,angle=0,bom=True):
        c.add(ref,sym,value,fp,nets,0,0,x,y,angle,bom)
    add('U1','ESP32_C6_MINI_1','ESP32-C6-MINI-1-H8','ESP32_C6_MINI_1',pins,120,51.2)
    add('JP1','J2','DAIKIN POWER ENABLE','Header2',{'1':'+3V3_BUCK','2':'+3V3'},119,78,90)
    add('C16','C','100nF 16V','C0805',{'1':'+3V3','2':'GND'},130,47.5)
    add('C17','C','10uF 10V X7R','C0805',{'1':'+3V3','2':'GND'},130,51)
    add('C18','C','22uF 25V X7R','C1210',{'1':'+3V3','2':'GND'},122,86)
    add('C19','C','1uF 10V X7R','C0805',{'1':'ESP_EN','2':'GND'},130,54.5)
    for ref,net,x,y in [('R17','ESP_EN',133,58.5),('R18','BOOT_IO8',125,60),('R19','BOOT_IO9',129,60)]:
        pins={'1':net,'2':'+3V3'} if ref=='R18' else {'1':'+3V3','2':net}
        add(ref,'R','10k 1%','R0805',pins,x,y,180 if ref=='R18' else 0)
    add('SW1','SW','RESET','SW_TS5215A',{'1':'ESP_EN','2':'GND'},128,68)
    add('SW2','SW','BOOT','SW_TS5215A',{'1':'GND','2':'BOOT_IO9'},140,64,180)
    add('R10','R','4.7k 1%','R0805',{'1':'+3V3','2':'P1P2_RX'},142,94)
    add('R12','R','10k 1%','R0805',{'1':'+3V3','2':'P1P2_TX'},137,111)
    add('J3','J4','UART0 FLASH 3V3 LOGIC','Header4',{'1':'GND','2':'UART0_TX','3':'UART0_RX','4':'+3V3'},144,85)
    for ref,net,x,y in [('TP1','+3V3_BUCK',115,86),('TP2','P1P2_RX',103,99)]:
        add(ref,'TP',net,'TP1',{'1':net},x,y,bom=False)
    add('#FLG01','FLAG','PWR_FLAG','',{'1':'+3V3'},0,0,bom=False)
    add('#FLG07','FLAG','PWR_FLAG','',{'1':'+3V3_BUCK'},0,0,bom=False)
    add('#FLG02','FLAG','PWR_FLAG','',{'1':'GND'},0,0,bom=False)


def layout(l):
    l.note('ESP32-C6-MINI-1 — Daikin interfaces and UART firmware installation',20.32,17.78,2)
    l.note('GPIO4/5/15 reserved; GPIO8/9 used only for boot. Hold BOOT, tap RESET, release BOOT to download.',20.32,27.94,1.1)
    l.place('U1',96.52,78.74)
    l.place('C16',43.18,44.45); l.place('C17',60.96,44.45)
    l.join('C16.1','C17.1'); l.join('C17.1','U1.3',(96.52,40.64))
    l.join('C16.2','C17.2')
    l.wire('GND',l.p('C16.2'),(43.18,111.76),(96.52,111.76),l.p('U1.1'))
    l.place('R17',25.4,66.04); l.place('C19',25.4,87.63)
    l.join('R17.2','C19.1'); l.join('U1.8','R17.2',(35.56,l.p('U1.8')[1]),(35.56,l.p('R17.2')[1]))
    l.place('SW1',48.26,93.98)
    l.join('SW1.1','C19.1',(35.56,93.98),(35.56,80.01),(25.4,80.01))
    l.join('SW1.2','U1.1',(58.42,93.98),(58.42,111.76),(96.52,111.76))
    l.join('C19.2','C16.2',(25.4,111.76),(43.18,111.76))
    l.place('R18',139.7,88.9,180); l.place('R19',157.48,88.9); l.place('SW2',177.8,104.14,180)
    l.join('R18.2','R19.1')
    # Keep both boot straps wired within the controller block.
    l.join('U1.22','R18.1',(76.2,83.82),(76.2,124.46),(139.7,124.46))
    l.join('U1.23','R19.2',(73.66,86.36),(73.66,127),(157.48,127))
    l.join('SW2.2','R19.2',(165.1,104.14),(165.1,97.79),(157.48,97.79))
    l.place('TP2',132.08,69.85)
    l.note('C6 GPIO18/19: X10A TX/RX; GPIO20/21/22 are unused.',20.32,121.92,1.1)

    l.note('POWER — P1/P2 supply; fit JP1 to power the controller',20.32,132.08,1.4)
    l.place('JP1',40.64,148.59,mirror='y')
    l.place('C18',96.52,175.26)
    l.join('JP1.2','C18.1',(96.52,151.13))
    l.place('#FLG07',20.32,148.59); l.place('TP1',20.32,148.59); l.join('TP1.1','JP1.1')
    l.place('#FLG01',96.52,151.13)
    l.place('#FLG02',96.52,179.07)

    l.place('R10',55.88,35.56); l.place('R12',68.58,35.56)
    l.join('R10.1','R12.1')
    l.tag('+3V3',55.88,31.75)
    l.join('R10.2','U1.15',(55.88,l.p('U1.15')[1]))
    l.join('R12.2','U1.13',(68.58,l.p('U1.13')[1]))
    l.place('J3',365.76,151.13)
    l.note('UART0 firmware install: GND / TX / RX / 3V3 (reference only). Cross adapter TX/RX.\nUse 3.3 V logic; power the board from P1/P2 with JP1 fitted.',20.32,198.12,1.05)

    # Keep regulator and power-flag fields clear of wires and neighbouring parts.
    from sexpr import prop, parse
    for item in l.items:
        ref=prop(item,'Reference') if item[0]=='symbol' else None
        if not ref: continue
        if ref[2].startswith('#FLG'):
            for name in ['Reference','Value']:
                prop(item,name).append(parse('(hide yes)'))
        elif ref[2].startswith('TP'):
            x,y=l.p(ref[2]+'.1')
            prop(item,'Reference')[3]=parse(f'(at {x} {y-5.08} 0)')
            prop(item,'Value').append(parse('(hide yes)'))
        elif ref[2]=='JP1':
            for name,y in [('Reference',139.7),('Value',142.24)]:
                field=prop(item,name);field[3]=parse(f'(at 43.18 {y} 0)')
                field[-1]=parse(l.effects(1))



def adjust_placement(parts):
    """Retain reviewed PCB positions and orientations during regeneration."""
    import json
    from build_design import OUT
    path=OUT/'design.json'
    existing={p['ref']:p for p in json.loads(path.read_text())} if path.exists() else {}
    for part in parts:
        if part['ref'] in existing:
            for key in ['x','y','angle']:
                part[key]=existing[part['ref']][key]
