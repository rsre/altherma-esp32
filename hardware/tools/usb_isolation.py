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


def layout(l):
    from usb_schematic import layout as wired_layout
    wired_layout(l)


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
