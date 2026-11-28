"""ESP32-C6-MINI-1 controller circuit and wired schematic layout.

Module pins follow Espressif's MINI-1 datasheet, not development-board headers.
"""

def populate(c):
    ground = {str(i): 'GND' for i in [1,2,11,14,*range(36,54)]}
    pins = dict(ground, **{'3':'+3V3','6':'P1P2_ENABLE','8':'ESP_EN',
        '12':'P1P2_TX','13':'P1P2_RX','15':'I2C_SDA','16':'I2C_SCL',
        '17':'ESP_USB_DM','18':'ESP_USB_DP','22':'BOOT_IO8','23':'BOOT_IO9',
        '24':'X10A_TX','25':'X10A_RX','26':'ONEWIRE','27':'PUMP_PWM',
        '30':'UART0_RX','31':'UART0_TX'})
    def add(ref,sym,value,fp,nets,x,y,angle=0,bom=True):
        c.add(ref,sym,value,fp,nets,0,0,x,y,angle,bom)
    add('U1','ESP32_C6_MINI_1','ESP32-C6-MINI-1-N4','ESP32_C6_MINI_1',pins,120,51.2)
    add('JP3','J2','DAIKIN POWER ENABLE','Header2',{'1':'+5V_SYS','2':'DAIKIN_5V_FEED'},119,78,90)
    add('D10','D','SS14','SMA',{'1':'+5V_MCU','2':'USB_VBUS'},156,64,90)
    add('D11','D','SS14','SMA',{'1':'+5V_MCU','2':'DAIKIN_5V_FEED'},130,74,90)
    add('U7','AP2114H','AP2114H-3.3TRG1','SOT223',{'1':'GND','2':'+3V3','3':'+5V_MCU'},130,86)
    add('C30','CP','470uF 10V low ESR','CP8',{'1':'+5V_SYS','2':'GND'},131,97)
    add('C31','C','100nF 16V','C0805',{'1':'+3V3','2':'GND'},111.1,49)
    add('C32','C','10uF 10V X7R','C0805',{'1':'+3V3','2':'GND'},111.1,52)
    add('C34','C','4.7uF 10V X7R','C0805',{'1':'+5V_MCU','2':'GND'},126.5,92)
    add('C35','C','22uF 25V X7R','C1210',{'1':'+3V3','2':'GND'},122,86)
    add('C36','C','1uF 10V X7R','C0805',{'1':'ESP_EN','2':'GND'},111.1,55)
    for ref,net,x,y in [('R32','ESP_EN',107,58.5),('R33','BOOT_IO8',125,60),('R34','BOOT_IO9',129,60)]:
        add(ref,'R','10k 1%','R0805',{'1':'+3V3','2':net},x,y)
    add('SW1','SW','RESET','SW_TS5215A',{'1':'ESP_EN','2':'GND'},108,65)
    add('SW2','SW','BOOT','SW_TS5215A',{'1':'BOOT_IO9','2':'GND'},124,68)
    usb = {p:'GND' for p in ['A1','A12','B1','B12','SH']}
    usb.update({p:'USB_VBUS' for p in ['A4','A9','B4','B9']})
    usb.update({'A5':'USB_CC1','B5':'USB_CC2','A6':'USB_DP','B6':'USB_DP','A7':'USB_DM','B7':'USB_DM'})
    add('J14','USB_C','TYPE-C 16PIN 2MD(073)','USB_C_SH_2MD073',usb,151,48.5,180)
    add('U8','USB_ESD','USBLC6-2SC6','SOT23_6',{'1':'USB_DM','6':'USB_DM','3':'USB_DP','4':'USB_DP','2':'GND','5':'USB_VBUS'},151,57.5,270)
    add('C37','C','100nF 16V','C0805',{'1':'USB_VBUS','2':'GND'},155,59)
    add('R35','R','5.1k 1%','R0805',{'1':'USB_CC1','2':'GND'},157,56)
    add('R36','R','5.1k 1%','R0805',{'1':'USB_CC2','2':'GND'},161,56)
    add('R37','R','22R 1%','R0805',{'1':'ESP_USB_DM','2':'USB_DM'},117.6,59,270)
    add('R38','R','22R 1%','R0805',{'1':'ESP_USB_DP','2':'USB_DP'},120.6,59,270)
    add('J15','J4','UART0 RECOVERY 3V3 LOGIC','Header4',{'1':'GND','2':'UART0_TX','3':'UART0_RX','4':'+3V3'},136,70)
    add('U6','TCA9534','TCA9534PWR','TSSOP16',
        {'1':'GND','2':'GND','3':'GND','4':'RELAY_1','5':'RELAY_2','6':'RELAY_3','7':'RELAY_4',
        '8':'GND','9':'IO_SPARE4','10':'IO_SPARE5','11':'IO_SPARE6','12':'IO_SPARE7',
        '14':'I2C_SCL','15':'I2C_SDA','16':'+3V3'},145,108)
    add('R30','R','4.7k 1%','R0805',{'1':'+3V3','2':'I2C_SDA'},137,103)
    add('R31','R','4.7k 1%','R0805',{'1':'+3V3','2':'I2C_SCL'},137,107)
    add('C33','C','100nF 16V','C0805',{'1':'+3V3','2':'GND'},145,101)
    add('J13','J4','SPARE EXPANDER I/O','Header4',{'1':'IO_SPARE4','2':'IO_SPARE5','3':'IO_SPARE6','4':'IO_SPARE7'},160,95)
    for i,(net,x,y) in enumerate([('GND',138,88),('+3V3',104,81),('+5V_SYS',115,86),('P1P2_RX',103,99)]):
        add(f'TP{i+1}','TP',net,'TP1',{'1':net},x,y,bom=False)
    for i,net in enumerate(['+5V_MCU','+5V_SYS']):
        add(f'#FLG0{i+1}','FLAG','PWR_FLAG','',{'1':net},0,0,bom=False)
    add('#FLG07','FLAG','PWR_FLAG','',{'1':'GND'},0,0,bom=False)


def layout(l):
    l.note('ESP32-C6-MINI-1 — 3.3 V module, native USB and GPIO expansion',20.32,17.78,2)
    l.note('GPIO4/5/15 reserved; GPIO8/9 used only for boot. Hold BOOT, tap RESET, release BOOT to download.',20.32,27.94,1.1)
    l.place('U1',96.52,78.74)
    l.place('C31',43.18,44.45); l.place('C32',60.96,44.45)
    l.join('C31.1','C32.1'); l.join('C32.1','U1.3',(96.52,40.64))
    l.join('C31.2','C32.2')
    l.wire('GND',l.p('C31.2'),(43.18,111.76),(96.52,111.76),l.p('U1.1'))
    l.place('R32',25.4,66.04); l.place('C36',25.4,87.63)
    l.join('R32.2','C36.1'); l.join('U1.8','R32.2',(35.56,l.p('U1.8')[1]),(35.56,l.p('R32.2')[1]))
    l.place('SW1',48.26,93.98)
    l.join('SW1.1','C36.1',(35.56,93.98),(35.56,80.01),(25.4,80.01))
    l.join('SW1.2','U1.1',(58.42,93.98),(58.42,111.76),(96.52,111.76))
    l.join('C36.2','C31.2',(25.4,111.76),(43.18,111.76))
    l.place('R33',139.7,88.9); l.place('R34',157.48,88.9); l.place('SW2',177.8,104.14)
    l.join('R33.1','R34.1')
    # Both boot straps are drawn to the module with labelled wire groups below.
    l.join('SW2.1','R34.2',(165.1,104.14),(165.1,97.79),(157.48,97.79))
    l.place('TP1',58.42,111.76); l.place('TP2',60.96,40.64)
    l.place('TP4',132.08,69.85)
    l.note('C6 GPIO18/19: X10A TX/RX; GPIO21: inverted pump PWM.',20.32,121.92,1.1)

    l.note('RELAY EXPANDER — TCA9534 / address 0x20',220.98,38.1,1.5)
    l.place('U6',281.94,88.9)
    l.place('R30',238.76,60.96); l.place('R31',254,60.96); l.place('C33',317.5,60.96)
    l.wire('+3V3',(238.76,45.72),(317.5,45.72))
    for pin in ['R30.1','R31.1','C33.1','U6.16']:
        p=l.p(pin); l.wire('+3V3',p,(p[0],45.72))
    l.join('R31.2','U6.14',(254,78.74)); l.join('R30.2','U6.15',(238.76,81.28))
    # Controller I2C pins are on its left edge; wrap beneath the module.
    l.join('U1.16','U6.14',(71.12,81.28),(71.12,116.84),(205.74,116.84),(205.74,78.74))
    l.join('U1.15','U6.15',(68.58,78.74),(68.58,119.38),(208.28,119.38),(208.28,81.28))
    for pin in ['U6.1','U6.2','U6.3']:
        p=l.p(pin); l.wire('GND',p,(264.16,p[1]),(264.16,121.92))
    l.wire('GND',(264.16,121.92),(317.5,121.92))
    for pin in ['U6.8','C33.2']:
        p=l.p(pin); l.wire('GND',p,(p[0],121.92))
    l.place('J13',365.76,91.44)
    for i in range(4): l.join(f'U6.{9+i}',f'J13.{i+1}')

    l.note('POWER — P1/P2 or USB; JP3 disconnects P1/P2; USB cannot feed +5V_SYS',20.32,132.08,1.4)
    l.place('JP3',40.64,148.59,mirror='y'); l.place('D11',73.66,151.13,180)
    l.join('JP3.2','D11.2')
    l.place('D10',73.66,163.83,180)
    l.join('D10.1','D11.1',(88.9,163.83),(88.9,151.13))
    l.place('U7',114.3,151.13); l.join('D11.1','U7.3')
    l.place('C34',96.52,175.26); l.join('C34.1','U7.3',(96.52,151.13))
    l.place('C35',139.7,175.26); l.join('C35.1','U7.2',(139.7,151.13))
    l.join('C34.2','C35.2'); l.join('U7.1','C34.2',(114.3,179.07),(96.52,179.07))
    l.place('C30',20.32,175.26); l.join('C30.1','JP3.1',(20.32,148.59))
    l.place('TP3',20.32,148.59)
    l.place('#FLG01',96.52,151.13); l.place('#FLG02',20.32,148.59)
    l.place('#FLG07',114.3,179.07)

    l.note('NATIVE USB-C — full-speed serial / JTAG',210.82,132.08,1.4)
    l.place('J14',234.95,163.83); l.place('U8',289.56,163.83)
    # Reversible receptacle data contacts are joined before ESD protection.
    for pin in ['J14.A7','J14.B7']:
        p=l.p(pin); l.wire('USB_DM',p,(269.24,p[1]),(269.24,163.83),l.p('U8.1'))
    for pin in ['J14.A6','J14.B6']:
        p=l.p(pin); l.wire('USB_DP',p,(274.32,p[1]),(274.32,166.37),l.p('U8.3'))
    l.place('R37',317.5,163.83,90); l.place('R38',337.82,177.8,90)
    # Symbol resistor pin 1 is MCU-side, pin 2 connector-side.
    l.join('U8.6','R37.2',(307.34,163.83),(307.34,156.21),(321.31,156.21),(321.31,163.83))
    l.join('U8.4','R38.2',(302.26,166.37),(302.26,187.96),(341.63,187.96),(341.63,177.8))
    l.place('R35',261.62,144.78); l.place('R36',281.94,144.78)
    l.join('R35.1','J14.A5',(261.62,139.7),(254,139.7),(254,153.67))
    l.join('R36.1','J14.B5',(281.94,138.43),(257.81,138.43),(257.81,156.21))
    l.place('C37',307.34,144.78)
    l.join('C37.1','U8.5',(307.34,135.89),(289.56,135.89))
    l.place('J15',378.46,160.02)
    l.note('UART0 recovery: GND / TX / RX / 3V3 (reference only). Use a 3.3 V logic adapter.\nWrite expander output 0x01 = 0x00 before direction 0x03 = 0xF0; MCU reset alone retains relay states.',20.32,198.12,1.05)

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
        elif ref[2]=='JP3':
            for name,y in [('Reference',139.7),('Value',142.24)]:
                field=prop(item,name);field[3]=parse(f'(at 43.18 {y} 0)')
                field[-1]=parse(l.effects(1))
        elif ref[2]=='U7':
            for name,y in [('Reference',139.7),('Value',142.24)]:
                field=prop(item,name);field[3]=parse(f'(at 114.3 {y} 0)')
                field[-1]=parse(l.effects(1))
