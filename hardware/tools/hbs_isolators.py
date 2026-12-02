"""Greg Davill's two-chip HBS signal interface, with existing shared-ground power.

The receiving supply must be valid for CA-IS3720HS default-HIGH behavior.
U7/U8 supervise DIN/RST during controller power transitions. Both returns use GND.
"""
DATASHEET='https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250123/CAIS372xdatasheetVersion1.08en20241217.pdf'


def setup_symbols(custom):
    custom('CA_IS3720',[(1,'VDDA','power_in'),(2,'VI1','input'),(3,'VI2','input'),(4,'GNDA','power_in')],
        [(8,'VDDB','power_in'),(7,'VO1','output'),(6,'VO2','output'),(5,'GNDB','power_in')],
        'SOIC8',DATASHEET,'CA-IS3720HS; two forward channels; default HIGH; SOIC8 narrow body; 2.5-5.5V supplies')


def populate(h):
    from hbs_power_guard import populate as guard_populate
    guard_populate(h)
    h.add('R11','R','20k 1%','R0805',{'1':'+3V3','2':'P1P2_ENABLE'},0,0,99,73)
    h.add('U5','CA_IS3720','CA-IS3720HS','SOIC8',
          {'1':'+3V3','2':'P1P2_TX','3':'P1P2_ENABLE','4':'GND',
           '8':'+3V3_BUCK','7':'HBS_DIN_ISO','6':'HBS_RST_ISO','5':'GND'},0,0,105,69)
    h.add('U6','CA_IS3720','CA-IS3720HS','SOIC8',
          {'1':'+3V3_BUCK','2':'HBS_DOUT','3':'GND','4':'GND',
           '8':'+3V3','7':'P1P2_RX','5':'GND'},0,0,105,83)
    for ref,net,x,y,angle in [('C15','+3V3',99.0,66,180),('C16','+3V3_BUCK',110.4,65.5,0),
                             ('C17','+3V3_BUCK',99.0,80,180),('C18','+3V3',110.4,79.5,0)]:
        h.add(ref,'C','100nF 50V X7R','C0805',{'1':net,'2':'GND'},0,0,x,y,angle)
    h.add('R16','R','20k 1%','R0805',{'1':'+3V3_BUCK','2':'HBS_DOUT'},0,0,99.8,87)


def layout(l):
    from hbs_power_guard import layout as guard_layout
    guard_layout(l)
    l.note('HBS SIGNAL INTERFACE — two CA-IS3720HS devices as fitted in Greg Davill\'s design',20.32,20.32,1.7)
    l.note('Existing P1/P2 power joins both GND references. These signal isolators do not provide\ncomplete controller/UART galvanic isolation with the shared-ground power supply.',20.32,30.48,1.15)
    l.note('TRANSMIT AND RESET: MCU 3.3 V to buck-side 3.3 V',63.5,60.96,1.4)
    l.place('U5',152.4,83.82)
    l.place('C15',81.28,90.17); l.place('C16',195.58,90.17)
    for cap,power,ground,xx,gx in [('C15','U5.1','U5.4',81.28,124.46),('C16','U5.8','U5.5',195.58,182.88)]:
        if cap=='C15':
            l.join(cap+'.1',power,(xx,77.47),(134.62,77.47))
        else:
            l.join(cap+'.1',power,(xx,l.p(power)[1]))
        l.join(cap+'.2',ground,(xx,104.14),(gx,104.14),(gx,l.p(ground)[1]))
        l.tag(l.net(power),xx,77.47 if cap=='C15' else l.p(power)[1]); l.tag('GND',xx,104.14)
    item=l.place('R11',111.76,81.28)
    from sexpr import prop, parse
    for name,y in [('Reference',80.01),('Value',82.55)]:
        field=prop(item,name);field[3]=parse(f'(at 107.95 {y} 0)')
        field[-1]=parse(l.effects(1,'(justify right)'))
    l.join('R11.2','U5.3')
    l.tag('P1P2_ENABLE',111.76,85.09,180)
    l.note('RECEIVE: buck-side 3.3 V to MCU 3.3 V',63.5,124.46,1.4)
    l.place('U6',152.4,154.94)
    l.place('C17',111.76,161.29);l.place('C18',195.58,161.29)
    l.place('R16',99.06,144.78)
    l.join('R16.1','U6.1',(99.06,130.81),(111.76,130.81),(111.76,151.13))
    l.join('R16.2','U6.2',(99.06,153.67))
    for cap,power,ground,xx,gx in [('C17','U6.1','U6.4',111.76,124.46),('C18','U6.8','U6.5',195.58,182.88)]:
        l.join(cap+'.1',power,(xx,l.p(power)[1]))
        l.join(cap+'.2',ground,(xx,175.26),(gx,175.26),(gx,l.p(ground)[1]))
        l.tag(l.net(power),xx,l.p(power)[1]);l.tag('GND',xx,175.26)
    l.join('U6.3','U6.4',(124.46,l.p('U6.3')[1]),(124.46,l.p('U6.4')[1]))
    l.note('HS suffix: default HIGH on input-power loss. U7/U8 supervise DIN/RST; VCC supplies local input bias only.\nGPIO3 directly drives U5 pin 3: LOW = TX enabled; HIGH/high-impedance = disabled via R11.\nInitialize GPIO3 HIGH before enabling its output; R11 is the 20k pull-up to 3.3 V.\nR16 pulls the open-drain HBS DOUT up to +3V3_BUCK. U6 unused input is grounded; unused output is NC.\nC15-C18 bypass each local supply. UART firmware installation remains on J3.',20.32,203.2,1.1)
