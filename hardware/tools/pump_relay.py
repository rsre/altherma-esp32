"""Onboard WITA pump mains relay; externally supplied 5 V coil.

The 8 mm PCB separation is a project constraint, not a safety certification.
See PUMP-RELAY.md for installation limits and outstanding hardware tests.
"""
from sexpr import Atom as A, child, children, parse

MAINS_NETS = ('PUMP_L_IN', 'PUMP_L_OUT')
# Main ground plane excludes the mains corner, on both copper layers.
MAIN_GROUND_POLYGON = [(50.5,85.5),(83,85.5),(83,45.5),(184.5,45.5),
                       (184.5,179.5),(114,179.5),(114,141),(50.5,141)]
BARRIERS = [[(50,141),(114,141),(114,149),(50,149)],
            [(106,149),(114,149),(114,180),(106,180)]]


def setup(b):
    b.standard('NMOS', 'Transistor_FET:AO3400A')
    # Manufacturer bottom view mirrored horizontally into a TOP view.
    # Coil 1/8; COM 3/6 and NO 4/5 are internally paired terminals.
    fp=b.rect_footprint('G5RL_1A_E_HR',
        [('1',0,0),('8',0,7.5),('3',-20,0),('6',-20,7.5),('4',-25,0),('5',-25,7.5)],
        (-26.7,-2.6,2.3,10.1),
        'Omron G5RL-1A-E-HR; six 1.3mm holes; 20/5 x 7.5mm; manufacturer drawing p5',drill=1.3)
    for pad in children(fp,'pad'):child(pad,'size')[1:]=[A('2'),A('2')]
    fp=b.rect_footprint('KF128_7.62_2P', [('1',0,0),('2',7.62,0)],
        (-3.81,-5.3,11.43,5.2), 'KEFA KF128-7.62-2P; manufacturer drawing; wire entry +Y',drill=1.4)
    for pad in children(fp,'pad'):child(pad,'size')[1:]=[A('3'),A('3')]
    # A relay drawing with all six physical pins visible; external wires join
    # each contact pair, so the PCB uses both terminals for every contact.
    s=parse('''(symbol "G5RL" (pin_names hide) (in_bom yes) (on_board yes)
      (property "Reference" "K" (at 0 10.16 0) (effects (font (size 1.27 1.27))))
      (property "Value" "G5RL" (at 0 12.7 0) (effects (font (size 1.27 1.27))))
      (property "Footprint" "Altherma:G5RL_1A_E_HR" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
      (property "Datasheet" "https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5rl.pdf" (at 0 0 0) (effects (font (size 1 1)) (hide yes)))
      (symbol "G5RL_0_1"
       (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width .254) (type default)) (fill (type background)))
       (rectangle (start -5.08 2.54) (end -2.54 -5.08) (stroke (width .254) (type default)) (fill (type none)))
       (polyline (pts (xy 5.08 5.08) (xy 2.54 5.08) (xy 2.54 2.54) (xy 5.08 2.54)) (stroke (width .254) (type default)) (fill (type none)))
       (polyline (pts (xy 5.08 -5.08) (xy 2.54 -5.08) (xy 2.54 -2.54) (xy 5.08 -2.54)) (stroke (width .254) (type default)) (fill (type none)))
       (polyline (pts (xy 2.54 -2.54) (xy 0 1.27)) (stroke (width .254) (type default)) (fill (type none)))
       (polyline (pts (xy -2.54 -1.27) (xy 1 -1.27)) (stroke (width .15) (type dash)) (fill (type none))))
      (symbol "G5RL_1_1"))''')
    group=children(s,'symbol')[-1]
    for num,x,y,angle,label in [('1',-10.16,2.54,0,'COIL+'),('8',-10.16,-5.08,0,'COIL-'),
                              ('3',10.16,5.08,180,'COM'),('6',10.16,2.54,180,'COM'),
                              ('4',10.16,-2.54,180,'NO'),('5',10.16,-5.08,180,'NO')]:
        group.append(parse(f'(pin passive line (at {x} {y} {angle}) (length 5.08) '
                           f'(name "{label}" (effects (font (size 1 1)))) '
                           f'(number "{num}" (effects (font (size 1 1)))))'))
    b.symbols['G5RL']=s
    for name,model in [('G5RL_1A_E_HR','G5RL-1A-E-HR'),('KF128_7.62_2P','KF128-7.62-2P')]:
        b.footprints[name].append(parse(f'(model "${{KIPRJMOD}}/lib/3dmodels/{model}.step" '
            '(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))'))


def populate(o):
    o.add('Q4','NMOS','AO3400A','SOT23',{'1':'RELAY_GATE','2':'GND','3':'RELAY_COIL_LOW'},50.8,106.68,125,155)
    o.add('R49','R','100R 1%','R0805',{'1':'PUMP_RELAY','2':'RELAY_GATE'},30.48,106.68,132,145)
    o.add('R50','R','100k 1%','R0805',{'1':'RELAY_GATE','2':'GND'},40.64,123.19,126,149)
    o.add('K1','G5RL','G5RL-1A-E-HR-DC5','G5RL_1A_E_HR',
          {'1':'VRELAY_EXT','8':'RELAY_COIL_LOW','3':'PUMP_L_IN','6':'PUMP_L_IN','4':'PUMP_L_OUT','5':'PUMP_L_OUT'},
          78.74,76.2,116,151)
    o.add('D8','D','SS14','SMA',{'1':'VRELAY_EXT','2':'RELAY_COIL_LOW'},60.96,88.9,123,163,90)
    o.add('J10','J2','PUMP LIVE IN / OUT','KF128_7.62_2P',{'1':'PUMP_L_IN','2':'PUMP_L_OUT'},106.68,104.14,74,168)
    o.add('J11','J2','EXTERNAL 5V COIL SUPPLY','JST_EH_2',{'1':'VRELAY_EXT','2':'GND'},33.02,63.5,125,172,90)
    o.add('C40','C','22uF 25V X7R','C1210',{'1':'VRELAY_EXT','2':'GND'},40.64,78.74,119,173.5,90)
    o.add('C41','C','100nF 50V X7R','C0805',{'1':'VRELAY_EXT','2':'GND'},50.8,78.74,120,167,90)


def layout(l):
    l.note('ONBOARD PUMP RELAY — WITA Delta MIDI 40 / 230VAC',22.86,20.32,2)
    l.note('J10 switches LIVE only. Neutral and PE bypass the PCB. External fuse / enclosed installation required.',22.86,31.75)
    for ref,x,y,a in [('Q4',50.8,106.68,0),('R49',30.48,106.68,90),('R50',40.64,123.19,0),
                      ('K1',78.74,76.2,0),('D8',60.96,88.9,270),('J10',106.68,104.14,0),
                      ('J11',33.02,63.5,0),('C40',40.64,78.74,0),('C41',55.88,78.74,0)]:
        l.place(ref,x,y,a)
    # Keep the long purchasing values clear of the capacitor and supply wires.
    from sexpr import prop
    for ref,field,x,y,size,justify in [
        ('J11','Reference',33.02,43.18,1,'left'),('J11','Value',33.02,45.72,1,'left'),
        ('C40','Reference',45.72,83.82,.8,'left'),('C40','Value',45.72,86.36,.7,'left'),
        ('C41','Reference',53.34,67.31,.8,'right'),('C41','Value',53.34,69.85,.7,'right')]:
        symbol=next(n for n in l.items if n[0]=='symbol' and prop(n,'Reference')[2]==ref)
        f=prop(symbol,field);child(f,'at')[1:]=[A(str(x)),A(str(y)),A('0')]
        f[-1]=parse(f'(effects (font (size {size} {size})) (justify {justify}))')
    l.join('R49.2','Q4.1')
    l.join('R50.1','Q4.1',(40.64,106.68))
    l.join('Q4.2','R50.2',(53.34,135.89),(40.64,135.89))
    l.join('K1.8','Q4.3',(68.58,97.79),(53.34,97.79))
    l.join('D8.2','Q4.3',(60.96,97.79),(53.34,97.79))
    l.join('D8.1','K1.1',(60.96,73.66))
    l.join('J11.1','K1.1',(22.86,63.5),(22.86,53.34),(68.58,53.34))
    l.join('C40.1','K1.1',(40.64,53.34),(68.58,53.34))
    l.join('C41.1','K1.1',(55.88,53.34),(68.58,53.34))
    l.join('J11.2','C40.2',(25.4,66.04),(25.4,91.44),(40.64,91.44))
    l.join('C41.2','C40.2',(55.88,91.44),(40.64,91.44))
    l.tag('GND',40.64,91.44);l.tag('GND',40.64,135.89)
    l.join('K1.3','K1.6',(93.98,71.12),(93.98,73.66))
    l.join('K1.6','J10.1',(96.52,73.66),(96.52,104.14))
    l.join('K1.4','K1.5',(91.44,78.74),(91.44,81.28))
    l.join('K1.5','J10.2',(93.98,81.28),(93.98,106.68))
    l.note('1: LIVE IN (fused)\n2: SWITCHED LIVE to pump',78.74,120.65,.9)
    l.note('HIGH = ON; reset = OFF. J11: regulated 5V, >=150mA.\nWait >=60 seconds after OFF before restart (WITA manual 2.9).',22.86,146.05,1)


def configure_project(project, aliases):
    import copy
    classes=project['net_settings']['classes']
    mains=next((c for c in classes if c['name']=='Pump mains'),None)
    if mains is None:
        mains=copy.deepcopy(classes[0]);mains['name']='Pump mains';classes.append(mains)
    coil=next((c for c in classes if c['name']=='Relay coil'),None)
    if coil is None:
        coil=copy.deepcopy(classes[0]);coil['name']='Relay coil';classes.append(coil)
    coil.update(clearance=.15,track_width=.65)
    mains.update(clearance=3,track_width=1.5)
    patterns=project['net_settings'].setdefault('netclass_patterns',[])
    patterns[:]=[p for p in patterns if p.get('netclass') not in ['Pump mains','Relay coil']]
    patterns.extend({'netclass':'Pump mains','pattern':aliases[n]} for n in MAINS_NETS)
    patterns.extend({'netclass':'Relay coil','pattern':aliases[n]} for n in ['VRELAY_EXT','RELAY_COIL_LOW'])


def rules(aliases):
    a='('+' || '.join("A.NetName == '"+aliases[n]+"'" for n in MAINS_NETS)+')'
    b=a.replace('A.NetName','B.NetName')
    return (f'(rule "Pump mains to low voltage"\n'
        f' (condition "(({a} && !{b}) || ({b} && !{a})) && A.NetName != \'\' && B.NetName != \'\'")\n'
        ' (constraint clearance (min 8mm)))\n'
        f'(rule "Pump open contacts" (condition "{a} && {b} && A.NetName != B.NetName")\n'
        ' (constraint clearance (min 3mm)))\n'
        f'(rule "Pump mains track width" (condition "{a}") (constraint track_width (min 1.5mm)))\n'
        f'(rule "Pump mains board edge" (condition "{a}") (constraint edge_clearance (min 3mm)))\n')
