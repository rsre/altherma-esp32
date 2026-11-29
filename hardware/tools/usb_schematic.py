"""Page 5: explicit USB wiring; labels only at the controller-page boundary."""
from sexpr import child, prop, parse


def fields(l, item, x, y, justify=''):
    for name, offset in [('Reference', 0), ('Value', 2.54)]:
        field = prop(item, name)
        child(field, 'at')[1:] = parse(f'(at {x} {y+offset} 0)')[1:]
        field[-1] = parse(l.effects(1, justify))


def data(l):
    l.place('J14',48.26,72.39)
    esd=l.place('U8',116.84,76.2)
    fields(l,esd,127,55.88,'(justify left)')
    l.place('U9',218.44,68.58)
    for pin in ['J14.A7','J14.B7']:
        p=l.p(pin);l.wire('USB_H_DM',p,(93.98,p[1]),(93.98,76.2),l.p('U8.1'))
    for pin in ['J14.A6','J14.B6']:
        p=l.p(pin);l.wire('USB_H_DP',p,(99.06,p[1]),(99.06,78.74),l.p('U8.3'))
    l.join('U8.1','U8.6',(106.68,76.2),(106.68,68.58),(124.46,68.58),(124.46,76.2))
    l.join('U8.3','U8.4',(106.68,78.74),(106.68,92.71),(129.54,92.71),(129.54,78.74))
    l.place('R80',160.02,76.2,90);l.place('R81',160.02,86.36,90)
    l.join('U8.6','R80.1')
    l.join('U8.4','R81.1',(137.16,78.74),(137.16,86.36))
    l.join('R80.2','U9.6',(180.34,76.2),(180.34,l.p('U9.6')[1]))
    l.join('R81.2','U9.7',(185.42,86.36),(185.42,l.p('U9.7')[1]))
    for n in ['1','3','4','5']:
        p=l.p('U9.'+n);l.wire('USB_H_3V3',p,(190.5,p[1]),(190.5,55.88))
    for n in ['2','8']:
        p=l.p('U9.'+n);l.wire('USB_H_GND',p,(195.58,p[1]),(195.58,101.6))
    for n in ['16','14','13','12']:
        p=l.p('U9.'+n);l.wire('+3V3',p,(243.84,p[1]),(243.84,55.88))
    for n in ['15','9']:
        p=l.p('U9.'+n);l.wire('GND',p,(238.76,p[1]),(238.76,95.25))
    l.tag('+3V3',243.84,55.88)
    l.place('R82',269.24,76.2,90);l.place('R83',269.24,86.36,90)
    l.join('U9.11','R82.1',(251.46,l.p('U9.11')[1]),(251.46,76.2))
    l.join('U9.10','R83.1',(256.54,l.p('U9.10')[1]),(256.54,86.36))

    for ref,xx in [('C37',76.2),('R35',88.9),('R36',101.6)]:
        item=l.place(ref,xx,41.91,180);fields(l,item,xx,27.94)
        l.wire('USB_H_GND',l.p(ref+'.2'),(xx,33.02),(27.94,33.02))
    for ref,pin in [('C37','A4'),('R35','A5'),('R36','B5')]:
        x,y=l.p(ref+'.1');px,py=l.p('J14.'+pin)
        l.join(ref+'.1','J14.'+pin,(x,py))
    l.join('J14.SH','J14.A1')
    l.wire('USB_H_GND',(27.94,33.02),(27.94,101.6),(48.26,101.6),l.p('J14.A1'))
    l.wire('USB_H_GND',l.p('U8.2'),(116.84,101.6))
    l.wire('USB_H_GND',(12.7,101.6),(195.58,101.6))
    l.wire('USB_H_VBUS',l.p('U8.5'),(116.84,55.88),(109.22,55.88),(109.22,115.57))
    l.wire('USB_H_VBUS',l.p('J14.A4'),(76.2,57.15),(76.2,115.57))

    l.place('C46',187.96,43.18,90)
    l.join('C46.1','U9.3',(180.34,43.18),(180.34,55.88),(190.5,55.88),(190.5,64.77))
    l.join('C46.2','U9.2',(198.12,43.18),(198.12,62.23))
    l.place('C47',248.92,43.18,270)
    l.join('C47.1','U9.14',(257.81,43.18),(257.81,55.88),(243.84,55.88),(243.84,64.77))
    l.join('C47.2','U9.15',(238.76,43.18),(238.76,62.23))
    l.wire('GND',(238.76,95.25),(365.76,95.25),(365.76,176.53))
    l.note('U9: each VBUS/VDD pair uses its local 3.3V supply.\nSPU/SPD HIGH selects 12Mbps; PDEN and PIN HIGH.',248.92,104.14,.95)


def power(l):
    # Shared connector VBUS and host-ground wiring, with separate controller ground.
    l.wire('USB_H_VBUS',(20.32,115.57),(285.75,115.57))
    l.wire('USB_H_GND',(12.7,101.6),(12.7,261.62),(241.3,261.62))
    l.wire('USB_H_GND',(12.7,176.53),(312.42,176.53))
    # Name the physically continuous return once. This identifies the isolated
    # ground domain for ERC; no connections depend on matching local labels.
    l.items.append(parse(f'(label "USB_H_GND" (at 12.7 176.53 0) '
        f'{l.effects(1,"(justify left bottom)")} (uuid "{l.uid("usb:host-ground-name")}"))'))
    l.place('#FLG08',20.32,115.57);l.place('#FLG09',12.7,261.62)

    reg=l.place('U11',157.48,139.7);fields(l,reg,157.48,125.73)
    l.place('C40',124.46,153.67);l.place('C41',187.96,153.67)
    l.join('U11.1','U11.3',(137.16,137.16),(137.16,139.7))
    l.wire('USB_H_VBUS',(137.16,137.16),(137.16,115.57))
    l.join('C40.1','U11.1',(124.46,137.16))
    l.join('U11.5','C41.1',(187.96,137.16))
    l.join('C40.2','C41.2',(124.46,173.99),(187.96,173.99))
    l.wire('USB_H_GND',l.p('U11.2'),(157.48,176.53))
    l.wire('USB_H_3V3',(190.5,55.88),(175.26,55.88),(175.26,137.16))
    l.wire('USB_H_3V3',(30.48,121.92),(198.12,121.92),(198.12,247.65))

    l.place('U12',266.7,139.7)
    cap=l.place('C42',231.14,127);fields(l,cap,226.06,125.73,'(justify right)')
    l.wire('USB_H_VBUS',l.p('C42.1'),(231.14,115.57))
    l.wire('USB_H_VBUS',l.p('U12.1'),(243.84,137.16),(243.84,115.57))
    l.join('C42.2','U12.2',(238.76,130.81),(238.76,142.24))
    l.wire('USB_H_GND',(238.76,142.24),(238.76,176.53))
    l.place('R74',292.1,154.94)
    l.join('U12.5','R74.1',(292.1,139.7))
    l.wire('USB_H_GND',l.p('R74.2'),(292.1,176.53))
    l.place('U4',335.28,138.43)
    l.place('C44',312.42,158.75);l.place('C45',373.38,158.75)
    load=l.place('R79',393.7,158.75);fields(l,load,389.89,146.05)
    l.join('U12.6','U4.2')
    l.join('C44.1','U4.2',(312.42,137.16))
    l.wire('USB_H_GND',l.p('C44.2'),(312.42,176.53))
    l.wire('USB_H_GND',l.p('U4.1'),(308.61,134.62),(308.61,176.53))
    l.join('U4.6','C45.1',(373.38,134.62))
    l.join('U4.6','R79.1',(393.7,134.62))
    l.join('C45.2','R79.2',(373.38,176.53),(393.7,176.53))
    l.join('U4.7','C45.2',(361.95,137.16),(361.95,176.53),(373.38,176.53))
    l.wire('USB_ISO_5V',(373.38,134.62),(373.38,132.08));l.tag('USB_ISO_5V',373.38,132.08)
    l.tag('GND',365.76,176.53)


def qualifier(l):
    l.place('U10',81.28,204.47)
    for ref,y in [('R70',182.88),('R71',195.58),('R72',222.25)]:
        item=l.place(ref,30.48,y);fields(l,item,25.4,y-1.27,'(justify right)')
    l.join('R70.2','R71.1');l.join('R71.2','R72.1')
    l.wire('USB_H_3V3',l.p('R70.1'),(30.48,121.92))
    l.join('R71.2','U10.3',(30.48,213.36),(55.88,213.36),(55.88,200.66))
    l.join('U10.3','U10.5',(55.88,200.66),(55.88,205.74))
    l.place('C48',45.72,227.33)
    l.join('C48.1','R72.1',(45.72,213.36),(30.48,213.36))
    l.join('C48.2','R72.2',(45.72,247.65),(30.48,247.65))
    l.wire('USB_H_GND',(30.48,247.65),(30.48,261.62))
    l.join('R35.1','U10.2',(88.9,109.22),(45.72,109.22),(45.72,198.12))
    l.join('R36.1','U10.6',(101.6,111.76),(50.8,111.76),(50.8,203.2))
    l.place('R73',111.76,182.88)
    l.join('U10.1','U10.7',(111.76,198.12),(111.76,200.66))
    l.join('R73.2','U10.1',(111.76,198.12))
    l.wire('USB_H_3V3',l.p('R73.1'),(111.76,121.92))
    l.place('C43',104.14,223.52)
    l.join('C43.1','U10.8',(104.14,219.71),(60.96,219.71),(60.96,208.28))
    l.wire('USB_H_VBUS',(114.3,115.57),(114.3,219.71),(104.14,219.71))
    l.wire('USB_H_GND',l.p('C43.2'),(104.14,261.62))
    l.wire('USB_H_GND',l.p('U10.4'),(55.88,210.82),(55.88,247.65),(30.48,247.65))
    l.note('TYPE-C QUALIFIER',63.5,185.42,1.1)

    l.place('U13',172.72,233.68);l.place('U14',223.52,232.41)
    for ref,x,y in [('R85',129.54,210.82),('R87',129.54,223.52),('R86',129.54,241.3),
                    ('R78',152.4,210.82),('R75',203.2,210.82),('R76',203.2,241.3),
                    ('R84',203.2,254),('R77',281.94,208.28)]:
        l.place(ref,x,y)
    l.join('R85.2','R87.1');l.join('R87.2','R86.1')
    l.join('R87.2','U13.5',(129.54,232.41))
    l.wire('USB_H_VBUS',(114.3,207.01),l.p('R85.1'),l.p('R78.1'))
    l.place('C49',147.32,247.65)
    l.join('R78.2','U13.6',(152.4,219.71),(147.32,219.71),(147.32,229.87))
    l.join('U13.6','U13.3',(147.32,229.87),(147.32,234.95))
    l.join('C49.1','U13.6',(147.32,229.87))
    l.join('R75.1','U13.6',(203.2,200.66),(175.26,200.66),(175.26,219.71),(147.32,219.71),(147.32,229.87))
    l.place('#FLG10',147.32,219.71)
    l.join('R75.2','U13.1',(203.2,229.87))
    l.join('U13.1','U14.1',(203.2,229.87),(203.2,231.14))
    l.join('R76.1','U14.1',(203.2,231.14))
    l.join('R76.2','R84.1')
    for pin,x in [('R86.2',129.54),('C49.2',147.32),('R84.2',203.2)]:
        l.wire('USB_H_GND',l.p(pin),(x,261.62))
    l.wire('USB_H_GND',l.p('U13.2'),(139.7,237.49),(139.7,261.62))
    l.join('U10.1','U14.2',(116.84,198.12),(116.84,190.5),(205.74,190.5),(205.74,228.6))
    l.place('C50',241.3,254)
    l.join('C50.1','U14.5',(241.3,247.65),(198.12,247.65),(198.12,233.68))
    l.wire('USB_H_GND',l.p('C50.2'),(241.3,261.62))
    l.wire('USB_H_GND',l.p('U14.3'),(200.66,236.22),(200.66,261.62))
    l.join('U14.4','R77.2',(281.94,228.6))
    l.wire('USB_H_VBUS',l.p('R77.1'),(285.75,204.47),(285.75,115.57))
    l.join('U14.4','U12.3',(281.94,228.6),(281.94,151.13),(243.84,151.13),(243.84,139.7))


def layout(l):
    l.note('USB — isolated full-speed Serial/JTAG and qualified isolated power',20.32,15.24,2)
    l.note('Computer domain on the left; controller/P1P2 domain on the right. Only U4 and U9 cross the isolation barrier.',20.32,25.4,1.2)
    data(l);power(l);qualifier(l)
    l.note('USB power: Type-C source advertising >=1.5A; no PD request. U13/U14 inhibit startup; TPS2552 limits input to about 1.17A.\nR79 supplies the 30mA converter minimum load. CTRL open enables U4. Check startup at >=4.75V loaded connector voltage.\nDefault-current/USB-A ports: data works with P1/P2 power; the isolated converter remains off.',20.32,267.97,1)
    l.note('STARTUP: U13 qualifies VBUS at 4.20V nominal, then waits >=12ms. R78/C49 slow supervisor VDD.\nU14 OE pull-down and R77 inhibit U4 until the reference settles, including slow ramps; R75 uses filtered VDD.',20.32,281.94,1)
    for item in l.items:
        ref=prop(item,'Reference') if item[0]=='symbol' else None
        if ref and str(ref[2]).startswith('#FLG'):
            for name in ['Reference','Value']:
                child(prop(item,name),'effects').append(parse('(hide yes)'))
