"""HBS digital supplies and a supervised DIN/RST interface.

External logic runs from the buck, not the transceiver's VCC LDO. The
supervised, partial-power-down buffer leaves DIN/RST locally biased HIGH
when the controller rail or EN is invalid. Bench sequencing tests remain
required; see HBS-POWER-SUPPLY-ISSUE.md.
"""
BUFFER_DS='https://assets.nexperia.com/documents/data-sheet/74LVC2G126_Q100.pdf'
SUPERVISOR_DS='https://www.ti.com/lit/ds/symlink/tps3808.pdf'
REFS={'U7','U8','R17','R18','R19','R22','C19','C22'}


def setup(b):
    b.copy_footprint('VSSOP8_2x2_3','Package_SO:VSSOP-8_2.3x2mm_P0.5mm')
    b.custom('HBS_BUFFER',[(2,'DIN_ISO','input'),(5,'RST_ISO','input'),
                          (1,'OE1','input'),(7,'OE2','input')],
             [(6,'DIN','tri_state'),(3,'RST','tri_state'),(8,'VCC','power_in'),(4,'GND','power_in')],
             'VSSOP8_2x2_3',BUFFER_DS,
             'Nexperia 74LVC2G126DC-Q100H; Schmitt inputs; active-HIGH enables; Ioff; VSSOP8 SOT765-1')
    b.custom('HBS_SUPERVISOR',[(5,'SENSE','input'),(3,'MR_N','input'),(6,'VDD','power_in')],
             [(1,'RESET_N','open_collector'),(2,'GND','power_in'),(4,'CT','input')],
             'SOT23_6',SUPERVISOR_DS,'TPS3808G33DBVR; 3.07V nominal threshold; CT open gives 20ms typical release delay')


def populate(h):
    h.add('U7','HBS_BUFFER','74LVC2G126DC-Q100H','VSSOP8_2x2_3',
          {'1':'HBS_DRIVE_OK','2':'HBS_DIN_ISO','3':'HBS_RST','4':'GND',
           '5':'HBS_RST_ISO','6':'HBS_DIN','7':'HBS_DRIVE_OK','8':'+3V3'},0,0,131,100)
    h.add('U8','HBS_SUPERVISOR','TPS3808G33DBVR','SOT23_6',
          {'1':'HBS_DRIVE_OK','2':'GND','3':'ESP_EN','5':'+3V3','6':'+3V3'},0,0,136,104.5)
    for ref,value,a,z,x,y in [
        ('R17','10k 1%','+3V3','HBS_DRIVE_OK',131,108),
        ('R18','100k 1%','HBS_DRIVE_OK','GND',131,111),
        ('R19','100k 1%','HBS_VCC','HBS_DIN',127,99),
        ('R22','100k 1%','HBS_VCC','HBS_RST',127,102)]:
        h.add(ref,'R',value,'R0805',{'1':a,'2':z},0,0,x,y)
    for ref,x,y in [('C19',131,103),('C22',136,108)]:
        h.add(ref,'C','100nF 50V X7R','C0805',{'1':'+3V3','2':'GND'},0,0,x,y)


def layout(l):
    l.note('HBS DRIVE GUARD — buck-powered logic; VCC only biases transceiver inputs',230.0,92.71,1.05)
    for ref,x,y in [('U8',260.35,110.49),('U7',335.28,111.76),
                    ('C22',233.68,121.92),('R17',290.83,102.87),('R18',290.83,121.92),
                    ('R19',365.76,102.87),('R22',383.54,102.87),('C19',365.76,121.92)]:
        l.place(ref,x,y)
    l.join('U8.5','U8.6',(231.14,107.95),(231.14,113.03))
    l.join('U8.6','C22.1',(233.68,113.03))
    l.tag('+3V3',231.14,107.95)
    l.join('U8.1','R17.2',(290.83,107.95))
    l.join('U8.1','R18.1',(290.83,107.95))
    l.join('R18.1','U7.1',(300.99,118.11),(300.99,113.03))
    l.join('U7.7','U7.1',(308.61,115.57),(308.61,113.03))
    l.join('U8.2','R18.2',(283.21,110.49),(283.21,130.81),(290.83,130.81))
    l.tag('GND',290.83,130.81)
    l.join('C22.2','U8.2',(233.68,130.81),(283.21,130.81),(283.21,110.49))
    l.join('U7.6','R19.2',(365.76,107.95))
    l.wire('HBS_DIN',(365.76,107.95),(375.92,107.95));l.tag('HBS_DIN',375.92,107.95,180)
    l.join('U7.3','R22.2',(383.54,110.49))
    l.wire('HBS_RST',(383.54,110.49),(394.97,110.49));l.tag('HBS_RST',394.97,110.49,180)
    l.join('R19.1','R22.1')
    l.wire('HBS_VCC',l.p('R19.1'),(365.76,96.52));l.tag('HBS_VCC',365.76,96.52)
    l.join('U7.8','C19.1',(360.68,113.03),(360.68,118.11))
    l.wire('+3V3',l.p('C19.1'),(375.92,118.11));l.tag('+3V3',375.92,118.11,180)
    l.join('U7.4','C19.2',(356.87,115.57),(356.87,130.81),(365.76,130.81))
    l.tag('GND',365.76,130.81)
    l.note('U8: 3.07V nominal; CT open = 20ms typical. MR follows ESP_EN.\nU7 unpowered/disabled: inputs idle HIGH through R19/R22. Firmware TX polarity stays active LOW.',230.0,135.89,.8)
