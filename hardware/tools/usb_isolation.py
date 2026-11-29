"""USB full-speed isolation, regulated power and analog Type-C current qualification.

All USB-facing nets start USB_H_; only U4 and U9 cross to controller ground.
CC comparators continuously qualify either orientation; no MCU startup needed.
"""

def setup_symbols(custom,rect):
    custom('ADUM3160',[(1,'VBUS1','power_in'),(2,'GND1','power_in'),(3,'VDD1','power_in'),
        (4,'PDEN','input'),(5,'SPU','input'),(6,'UD-','bidirectional'),(7,'UD+','bidirectional'),(8,'GND1','power_in')],
        [(16,'VBUS2','power_in'),(15,'GND2','power_in'),(14,'VDD2','power_in'),(13,'SPD','input'),
        (12,'PIN','input'),(11,'DD-','bidirectional'),(10,'DD+','bidirectional'),(9,'GND2','power_in')],
        'SOIC16W','https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf',
        'ADuM3160BRWZ-RL; full speed 12Mbps; both VBUS/VDD pairs tied to local 3.3V; 24R series on each USB pin')
    custom('LM393LV',[(2,'IN1-','input'),(3,'IN1+','input'),(6,'IN2-','input'),(5,'IN2+','input'),
        (8,'VCC','power_in'),(4,'GND','power_in')],[(1,'OUT1','open_collector'),(7,'OUT2','open_collector')],
        'SOIC8','https://www.ti.com/lit/ds/symlink/lm393lv.pdf','LM393LVDR; dual low-voltage comparator; open drain outputs; POR high impedance; -40 to 125C')
    custom('TPS2552',[(1,'IN','power_in'),(3,'EN_N','input'),(2,'GND','power_in')],
        [(6,'OUT','power_out'),(5,'ILIM','passive'),(4,'FAULT_N','open_collector')],
        'SOT23_6','https://www.ti.com/lit/ds/symlink/tps2552.pdf','TPS2552DBVR; active-low enable; 22.1k ILIM approx 1.17A; current limited soft-start')
    custom('TPS3808G09',[(6,'VDD','power_in'),(5,'SENSE','input'),(3,'MR_N','input'),(2,'GND','power_in')],
        [(1,'RESET_N','open_collector'),(4,'CT','passive')],
        'SOT23_6','https://www.ti.com/lit/ds/symlink/tps3808.pdf',
        'TPS3808G09DBVR; 0.84V nominal sense threshold; external VBUS divider; CT open gives 12/20/28ms reset release delay')
    custom('LVC1G126',[(2,'A','input'),(1,'OE','input'),(5,'VCC','power_in'),(3,'GND','power_in')],
        [(4,'Y','tri_state')],'SOT23_5','https://www.ti.com/lit/ds/symlink/sn74lvc1g126.pdf',
        'SN74LVC1G126DBVR; active-high OE; low OE forces output high impedance; Ioff partial-power-down protection')
    rect('EVISUN_WRB_S3WR2',[(n,(n-1)*2.54,0) for n in [1,2,3,5,6,7,8]],
         (-2.11,-3.2,19.79,6),'EVISUN WRB0505S-3WR2; 21.9x9.2mm; regulated 5V600mA; 1mm holes',drill=1)
    custom('WRB0505',[(1,'-VIN','power_in'),(2,'+VIN','power_in'),(3,'CTRL','input')],
        [(6,'+VOUT','power_out'),(7,'-VOUT','power_out'),(5,'NC','no_connect'),(8,'NC','no_connect')],
        'EVISUN_WRB_S3WR2','https://www.lcsc.com/datasheet/C7500948.pdf','Regulated isolated 5V600mA; CTRL open enables; minimum output load 30mA')


def populate_interlock(u):
    """Valid USB input voltage and reset delay must precede USB power enable."""
    u.add('U13','TPS3808G09','TPS3808G09DBVR','SOT23_6',
        {'1':'USB_H_READY','2':'USB_H_GND','3':'USB_H_SUP_VDD','5':'USB_H_SUP_SENSE','6':'USB_H_SUP_VDD'},0,0,103,67)
    u.add('U14','LVC1G126','SN74LVC1G126DBVR','SOT23_5',
        {'1':'USB_H_READY','2':'USB_H_CC_OK_N','3':'USB_H_GND','4':'USB_H_EN_N','5':'USB_H_3V3'},0,0,103,89.8)
    for ref,value,a,b,x,y in [
        ('R75','100k 1%','USB_H_SUP_VDD','USB_H_READY',97,71.5),
        ('R76','100k 1%','USB_H_READY','USB_H_READY_PD',97,73.5),
        ('R84','10k 1%','USB_H_READY_PD','USB_H_GND',97,95.5),
        ('R77','10k 1%','USB_H_VBUS','USB_H_EN_N',107,77.5),
        ('R78','1k 1%','USB_H_VBUS','USB_H_SUP_VDD',97,77.5),
        ('R85','20k 1%','USB_H_VBUS','USB_H_SUP_MID',97,100),
        ('R87','20k 1%','USB_H_SUP_MID','USB_H_SUP_SENSE',97,91),
        ('R86','10k 1%','USB_H_SUP_SENSE','USB_H_GND',107,83)]:
        u.add(ref,'R',value,'R0805',{'1':a,'2':b},0,0,x,y)
    u.add('C49','C','1uF 50V X7R','C0805',{'1':'USB_H_SUP_VDD','2':'USB_H_GND'},0,0,102.4,63)
    u.add('C50','C','100nF 50V X7R','C0805',{'1':'USB_H_3V3','2':'USB_H_GND'},0,0,107,88.2)
    u.add('#FLG10','FLAG','PWR_FLAG','',{'1':'USB_H_SUP_VDD'},0,0,0,0,bom=False)


def populate(u):
    def add(ref,sym,value,fp,nets,x,y,angle=0,bom=True):u.add(ref,sym,value,fp,nets,0,0,x,y,angle,bom)
    usb={p:'USB_H_GND' for p in ['A1','A12','B1','B12','SH']}
    usb.update({p:'USB_H_VBUS' for p in ['A4','A9','B4','B9']})
    usb.update({'A5':'USB_H_CC1','B5':'USB_H_CC2','A6':'USB_H_DP','B6':'USB_H_DP','A7':'USB_H_DM','B7':'USB_H_DM'})
    add('J14','USB_C','TYPE-C 16PIN 2MD(073)','USB_C_SH_2MD073',usb,101,48.5,180)
    add('U8','USB_ESD','USBLC6-2SC6','SOT23_6',{'1':'USB_H_DM','6':'USB_H_DM','3':'USB_H_DP','4':'USB_H_DP','2':'USB_H_GND','5':'USB_H_VBUS'},101,57.5,270)
    add('R35','R','5.1k 1%','R0805',{'1':'USB_H_CC1','2':'USB_H_GND'},96,56)
    add('R36','R','5.1k 1%','R0805',{'1':'USB_H_CC2','2':'USB_H_GND'},105,56)
    add('C37','C','100nF 50V X7R','C0805',{'1':'USB_H_VBUS','2':'USB_H_GND'},107,59.5)
    add('U9','ADUM3160','ADUM3160BRWZ-RL','SOIC16W',
        {'1':'USB_H_3V3','2':'USB_H_GND','3':'USB_H_3V3','4':'USB_H_3V3','5':'USB_H_3V3',
         '6':'USB_H_UP_DM','7':'USB_H_UP_DP','8':'USB_H_GND','9':'GND','10':'USB_ISO_DP','11':'USB_ISO_DM',
         '12':'+3V3','13':'+3V3','14':'+3V3','15':'GND','16':'+3V3'},111.5,70)
    add('U10','LM393LV','LM393LVDR','SOIC8',{'1':'USB_H_CC_OK_N','7':'USB_H_CC_OK_N','2':'USB_H_CC1','3':'USB_H_CC_REF',
        '6':'USB_H_CC2','5':'USB_H_CC_REF','8':'USB_H_VBUS','4':'USB_H_GND'},101,85)
    add('U11','AP2112K','AP2112K-3.3TRG1','SOT23_5',{'1':'USB_H_VBUS','2':'USB_H_GND','3':'USB_H_VBUS','5':'USB_H_3V3'},96,64)
    add('U12','TPS2552','TPS2552DBVR','SOT23_6',{'1':'USB_H_VBUS','2':'USB_H_GND','3':'USB_H_EN_N','5':'USB_H_ILIM','6':'USB_H_SW5V'},99,78)
    add('U4','WRB0505','WRB0505S-3WR2','EVISUN_WRB_S3WR2',{'1':'USB_H_GND','2':'USB_H_SW5V','6':'USB_ISO_5V','7':'GND'},100,96)
    for ref,net1,net2,value,fp,x,y in [
        ('R70','USB_H_3V3','USB_H_REF_MID','20k 1%','R0805',96,89),
        ('R71','USB_H_REF_MID','USB_H_CC_REF','20k 1%','R0805',96,93),
        ('R72','USB_H_CC_REF','USB_H_GND','10k 1%','R0805',96,98),
        ('R73','USB_H_3V3','USB_H_CC_OK_N','10k 1%','R0805',105,81),
        ('R74','USB_H_ILIM','USB_H_GND','22.1k 1%','R0805',95.5,75.5),
        ('R79','USB_ISO_5V','GND','150R 1% 0.25W','R1206',123,106),
        ('R80','USB_H_DM','USB_H_UP_DM','24R 1%','R0805',102,73),
        ('R81','USB_H_DP','USB_H_UP_DP','24R 1%','R0805',102,76.5),
        ('R82','USB_ISO_DM','USB_CTRL_DM','24R 1%','R0805',121,75),
        ('R83','USB_ISO_DP','USB_CTRL_DP','24R 1%','R0805',121,78.5)]:
        add(ref,'R',value,fp,{'1':net1,'2':net2},x,y)
    for ref,a,b,value,fp,x,y in [
        ('C40','USB_H_VBUS','USB_H_GND','4.7uF 25V X7R','C0805',95,60.5),
        ('C41','USB_H_3V3','USB_H_GND','4.7uF 25V X7R','C0805',95,67.5),
        ('C42','USB_H_VBUS','USB_H_GND','100nF 50V X7R','C0805',105,88),
        ('C43','USB_H_VBUS','USB_H_GND','100nF 50V X7R','C0805',95.5,79.5),
        ('C44','USB_H_SW5V','USB_H_GND','10uF 16V X7R','C0805',101,91),
        ('C45','USB_ISO_5V','GND','22uF 25V X7R','C1210',122,100),
        ('C46','USB_H_3V3','USB_H_GND','100nF 50V X7R','C0805',102,63),
        ('C47','+3V3','GND','100nF 50V X7R','C0805',120,66),
        ('C48','USB_H_CC_REF','USB_H_GND','100nF 50V X7R','C0805',94.5,101.5)]:
        add(ref,'C',value,fp,{'1':a,'2':b},x,y)
    add('#FLG08','FLAG','PWR_FLAG','',{'1':'USB_H_VBUS'},0,0,bom=False)
    add('#FLG09','FLAG','PWR_FLAG','',{'1':'USB_H_GND'},0,0,bom=False)
    populate_interlock(u)


def layout_interlock(l):
    l.place('U13',160.02,203.2);l.place('U14',223.52,203.2)
    l.place('R75',190.5,186.69);l.place('R76',190.5,213.36);l.place('R84',190.5,226.06);l.place('R77',261.62,190.5)
    l.place('R78',104.14,194.31)
    l.place('R85',76.2,181.61);l.place('R87',76.2,194.31);l.place('R86',76.2,209.55)
    l.join('R85.2','R87.1');l.join('R87.2','R86.1')
    l.join('R87.2','U13.5',(76.2,201.93))
    l.wire('USB_H_GND',l.p('R86.2'),(76.2,218.44));l.tag('USB_H_GND',76.2,218.44,180)
    l.place('C49',124.46,208.28)
    flag=l.place('#FLG10',134.62,199.39)
    from sexpr import child,prop,parse
    for name in ['Reference','Value']:child(prop(flag,name),'effects').append(parse('(hide yes)'))
    l.join('U13.6','U13.3',(134.62,l.p('U13.6')[1]),(134.62,l.p('U13.3')[1]))
    l.join('C49.1','U13.6',(124.46,l.p('U13.6')[1]))
    l.join('R78.2','C49.1',(104.14,l.p('U13.6')[1]),(124.46,l.p('U13.6')[1]))
    l.join('R75.1','U13.6',(190.5,180.34),(134.62,180.34),(134.62,l.p('U13.6')[1]))
    l.join('C49.2','U13.2',(124.46,219.71),(134.62,219.71),(134.62,l.p('U13.2')[1]))
    y=l.p('U13.1')[1]
    l.join('U13.1','U14.1',(190.5,y),(190.5,l.p('U14.1')[1]))
    l.join('R75.2','U13.1',(190.5,y))
    l.join('R76.1','U13.1',(190.5,y))
    l.join('R76.2','R84.1')
    l.tag('USB_H_READY_PD',190.5,219.71,180)
    l.wire('USB_H_GND',l.p('R84.2'),(190.5,234.95));l.tag('USB_H_GND',190.5,234.95,180)
    l.join('U14.4','R77.2',(261.62,l.p('U14.4')[1]))
    l.note('STARTUP INTERLOCK: U13 qualifies VBUS at 4.20V nominal, then waits >=12ms. R78/C49 slow supervisor VDD.\nU14 OE pull-down and R77 inhibit U4 until the reference settles, including slow ramps. R75 returns to filtered VDD.',20.32,281.94,1.0)


def layout(l):
    l.note('USB — isolated full-speed Serial/JTAG and qualified isolated power',20.32,15.24,2)
    l.note('USB_H_GND is the computer domain. GND is the controller/P1P2 domain. Only U4 and U9 cross the barrier.',20.32,25.4,1.2)
    l.place('J14',48.26,68.58);l.place('U8',116.84,76.2);l.place('U9',218.44,68.58)
    for pin in ['J14.A7','J14.B7']:
        p=l.p(pin);l.wire('USB_H_DM',p,(93.98,p[1]),(93.98,76.2),l.p('U8.1'))
    for pin in ['J14.A6','J14.B6']:
        p=l.p(pin);l.wire('USB_H_DP',p,(99.06,p[1]),(99.06,78.74),l.p('U8.3'))
    l.place('R80',160.02,76.2,90);l.place('R81',160.02,86.36,90)
    l.join('U8.6','R80.1')
    l.join('U8.4','R81.1',(137.16,78.74),(137.16,86.36))
    l.join('R80.2','U9.6',(180.34,76.2),(180.34,l.p('U9.6')[1]))
    l.join('R81.2','U9.7',(185.42,86.36),(185.42,l.p('U9.7')[1]))
    for n in ['1','3','4','5']:
        p=l.p('U9.'+n);l.wire('USB_H_3V3',p,(190.5,p[1]),(190.5,55.88))
    for n in ['2','8']:
        p=l.p('U9.'+n);l.wire('USB_H_GND',p,(195.58,p[1]),(195.58,95.25))
    for n in ['16','14','13','12']:
        p=l.p('U9.'+n);l.wire('+3V3',p,(243.84,p[1]),(243.84,55.88))
    for n in ['15','9']:
        p=l.p('U9.'+n);l.wire('GND',p,(238.76,p[1]),(238.76,95.25))
    l.tag('USB_H_3V3',190.5,55.88);l.tag('USB_H_GND',195.58,95.25)
    l.tag('+3V3',243.84,55.88);l.tag('GND',238.76,95.25)
    l.place('R82',269.24,76.2,90);l.place('R83',269.24,86.36,90)
    l.join('U9.11','R82.1',(251.46,l.p('U9.11')[1]),(251.46,76.2))
    l.join('U9.10','R83.1',(256.54,l.p('U9.10')[1]),(256.54,86.36))
    l.note('U9: VBUS/VDD tied to each local 3.3V supply; SPU/SPD HIGH selects 12Mbps. PDEN and PIN HIGH.',20.32,106.68,1.1)
    l.note('TYPE-C CURRENT QUALIFICATION — CC > 0.66V plus supervisor READY permits USB power',20.32,119.38,1.4)
    l.place('U10',81.28,161.29);l.place('R70',30.48,138.43);l.place('R71',30.48,151.13);l.place('R72',30.48,177.8);l.place('C48',45.72,182.88)
    l.join('R70.2','R71.1');l.join('R71.2','R72.1')
    l.join('R71.2','U10.3',(30.48,157.48),(55.88,157.48))
    l.join('U10.3','U10.5',(55.88,l.p('U10.3')[1]),(55.88,l.p('U10.5')[1]))
    l.join('C48.1','R72.1',(45.72,170.18),(30.48,170.18))
    l.join('C48.2','R72.2',(45.72,193.04),(30.48,193.04))
    l.place('R73',111.76,139.7)
    l.join('U10.1','U10.7',(111.76,l.p('U10.1')[1]),(111.76,l.p('U10.7')[1]))
    l.join('R73.2','U10.1',(111.76,l.p('U10.1')[1]))
    l.place('U12',162.56,161.29);l.place('R74',203.2,167.64)
    # The supervisor-controlled buffer, rather than the comparator itself,
    # drives EN_N. A low reference during startup cannot enable the converter.
    l.join('U12.5','R74.1',(203.2,l.p('U12.5')[1]))
    l.place('U4',264.16,161.29)
    l.join('U12.6','U4.2',(226.06,l.p('U12.6')[1]),(226.06,l.p('U4.2')[1]))
    l.place('C44',218.44,185.42);l.join('C44.1','U4.2',(218.44,l.p('U4.2')[1]))
    l.place('C45',309.88,185.42);l.place('R79',337.82,185.42)
    l.join('U4.6','C45.1',(309.88,l.p('U4.6')[1]))
    l.join('U4.6','R79.1',(337.82,l.p('U4.6')[1]))
    l.join('C45.2','R79.2',(309.88,200.66),(337.82,200.66))
    l.join('U4.7','C45.2',(294.64,l.p('U4.7')[1]),(294.64,200.66),(309.88,200.66))
    l.place('U11',81.28,232.41);l.place('C40',40.64,246.38);l.place('C41',121.92,246.38)
    l.join('U11.1','U11.3',(60.96,l.p('U11.1')[1]),(60.96,l.p('U11.3')[1]))
    l.join('C40.1','U11.1',(40.64,l.p('U11.1')[1]))
    l.join('C41.1','U11.5',(121.92,l.p('U11.5')[1]))
    l.join('C40.2','C41.2',(40.64,261.62),(121.92,261.62))
    l.join('U11.2','C40.2',(81.28,261.62),(40.64,261.62))
    l.place('#FLG08',20.32,220.98);l.place('#FLG09',20.32,261.62)
    layout_interlock(l)
    local_usb_parts(l)
    l.note('USB power: Type-C source advertising >=1.5A; no PD voltage request. U13/U14 hold startup disabled; TPS2552 limits input to about 1.17A.\nR79 supplies the 30mA minimum converter load. CTRL open enables U4. Check startup at >=4.75V loaded connector voltage.\nDefault-current/USB-A ports: data works with P1/P2 power; isolated converter remains off.',218.44,248.92,1.05)


def local_usb_parts(l):
    """Wire connector biasing and bypass capacitors into the local circuits."""
    from sexpr import prop,parse
    x,y=l.p('J14.A4');gx,gy=l.p('J14.A1')
    top=y-24.13
    for ref,dx in [('C37',12.7),('R35',25.4),('R36',38.1)]:
        l.place(ref,x+dx,y-15.24,180)
        l.wire(l.net(ref+'.2'),l.p(ref+'.2'),(x+dx,top),(x+12.7,top))
    for ref,pin in [('C37','A4'),('R35','A5'),('R36','B5')]:
        px,py=l.p('J14.'+pin);cx,cy=l.p(ref+'.1')
        l.join(ref+'.1','J14.'+pin,(cx,py))
    left=l.p('J14.SH')[0]-12.7;bottom=gy+6.35
    l.join('C37.2','J14.A1',(x+12.7,top),(left,top),(left,bottom),(gx,bottom))
    l.join('J14.SH','J14.A1')
    l.tag('USB_H_VBUS',x+12.7,y-5.08)
    l.tag('USB_H_CC1',x+25.4,l.p('J14.A5')[1]-5.08)
    l.tag('USB_H_CC2',x+38.1,l.p('J14.B5')[1]-3.81)
    l.tag('USB_H_GND',left,bottom)

    # Both isolation domains have their own local bypass capacitor.
    x,y=l.p('U9.1');cy=y-16.51
    l.place('C46',x-12.7,cy,90)
    l.join('C46.1','U9.3',(x-20.32,cy),(x-20.32,y-3.81),(x-10.16,y-3.81),(x-10.16,l.p('U9.3')[1]))
    l.join('C46.2','U9.2',(x-2.54,cy),(x-2.54,l.p('U9.2')[1]))
    x,y=l.p('U9.16')
    l.place('C47',x+12.7,y-16.51,270)
    l.join('C47.1','U9.14',(x+21.59,y-16.51),(x+21.59,y-3.81),(x+7.62,y-3.81),(x+7.62,l.p('U9.14')[1]))
    l.join('C47.2','U9.15',(x+2.54,y-16.51),(x+2.54,l.p('U9.15')[1]))

    x,y=l.p('U12.1')
    item=l.place('C42',x-12.7,y-5.08)
    for name,fy in [('Reference',y-6.35),('Value',y-3.81)]:
        field=prop(item,name);field[3]=parse(f'(at {x-17.78} {fy} 0)')
        field[-1]=parse(l.effects(1,'(justify right)'))
    l.join('C42.1','U12.1',(x-12.7,y-12.7),(x-5.08,y-12.7),(x-5.08,y))
    l.join('C42.2','U12.2',(x-10.16,y-1.27),(x-10.16,l.p('U12.2')[1]))
    l.wire('USB_H_GND',(x-10.16,l.p('U12.2')[1]),(x-10.16,y+10.16))
    l.tag('USB_H_VBUS',x-5.08,y-12.7)
    l.tag('USB_H_GND',x-10.16,y+10.16)
    l.wire('USB_H_EN_N',l.p('U12.3'),(x-15.24,l.p('U12.3')[1]))
    l.tag('USB_H_EN_N',x-15.24,l.p('U12.3')[1])

    x,y=l.p('U10.8');_,ground=l.p('U10.4')
    l.place('C43',x+17.78,y-33.02,90)
    l.join('C43.1','U10.8',(x-2.54,y-33.02),(x-2.54,y))
    l.join('C43.2','U10.4',(x+26.67,y-33.02),(x+26.67,y-22.86),(x-1.27,y-22.86),(x-1.27,ground))

    x,y=l.p('U14.5');_,ground=l.p('U14.3')
    l.place('C50',x+7.62,y+20.32,90)
    l.join('C50.1','U14.5',(x+3.81,y+15.24),(x-7.62,y+15.24),(x-7.62,y))
    l.join('C50.2','U14.3',(x+11.43,y+25.4),(x+2.54,y+25.4),(x+2.54,ground))


def adjust_placement(parts):
    """Keep the computer-ground island clear of antenna and existing circuits."""
    positions={
        'U1':(129,51.2),'C31':(139,47.5),'C32':(139,51),'C36':(139,54.5),'R32':(142,58.5),
        'R37':(126.6,59),'R38':(129.6,59),'R33':(133,60),'R34':(137,60),'SW1':(128,68),'SW2':(140,64),
        'JP3':(129,78),'D10':(131,108),'D11':(138,75),'J15':(150,90),
        'R10':(142,94),'R11':(142,98),'R12':(137,111),'Q6':(112,112),
        'R54':(108,116),'R55':(116,115),'R15':(103,112),'R5':(84,116),'R9':(98,109.5),
        'C9':(89.5,117),'C10':(99,115),'C23':(91.2,81),'R21':(90.4,112.5),
        'TP2':(137,93),'TP4':(136,115),
        'U4':(102,96),'U11':(96.8,65),'U12':(103,80),
        'C40':(97,60.5),'C41':(97,68.5),'C42':(107,81),'C43':(97,80),
        'C44':(107,90.8),'C45':(126,100),'C46':(106,62),'C48':(97,102),
        'R35':(97,55.5),'R70':(97,89),'R71':(97,93),'R72':(97,98),'R73':(107,85),'R74':(97,75.5),'R79':(124,107.5)}
    for p in parts:
        if p['ref'] in positions:p['x'],p['y']=positions[p['ref']]
        if p['ref']=='C23':p['angle']=90
