#!/usr/bin/env python3
"""Validate the current UART-only design and optional isolation DRC control.

Run after exporting review/netlist.xml. The negative control uses KiCad's
Python and a temporary board; it never modifies the design.
"""
import argparse
import json
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

OUT=Path(__file__).resolve().parents[1]/'altherma'


def check_netlist():
    from circuit_nets import verified_netlist
    design=json.loads((OUT/'design.json').read_text())
    aliases,pins=verified_netlist(design,OUT/'review/netlist.xml')
    logical={actual:name for name,actual in aliases.items()}
    nets={pin:logical.get(name,name) for pin,name in pins.items()}
    expected={
        ('TP1','1'):'+3V3_BUCK',('TP2','1'):'P1P2_RX',
        ('J3','1'):'GND',('J3','2'):'UART0_TX',('J3','3'):'UART0_RX',('J3','4'):'+3V3',
        ('U1','30'):'UART0_RX',('U1','31'):'UART0_TX',
        ('U1','12'):'P1P2_ENABLE',('U1','13'):'P1P2_TX',('U1','15'):'P1P2_RX',
        ('U2','1'):'HBS_DOUT',('U2','2'):'HBS_DIN',('U2','3'):'HBS_RST',
        ('U5','1'):'+3V3',('U5','2'):'P1P2_TX',('U5','3'):'P1P2_ENABLE',('U5','4'):'GND',
        ('U5','8'):'+3V3_BUCK',('U5','7'):'HBS_DIN',('U5','6'):'HBS_RST',('U5','5'):'GND',
        ('U6','1'):'+3V3_BUCK',('U6','2'):'HBS_DOUT',('U6','3'):'GND',('U6','4'):'GND',
        ('U6','8'):'+3V3',('U6','7'):'P1P2_RX',('U6','5'):'GND',
        ('R15','1'):'+3V3_BUCK',('R15','2'):'HBS_DOUT',
        ('JP1','1'):'+3V3_BUCK',('JP1','2'):'+3V3',
        ('U3','1'):'+3V3_BUCK',('U3','2'):'HBS_VRAW',('U3','3'):'HBS_VRAW',
        ('U3','4'):'GND',('U3','5'):'BUCK_SW',('U3','6'):'BUCK_BST',
        ('L1','1'):'BUCK_SW',('L1','2'):'+3V3_BUCK',
        ('C13','1'):'+3V3_BUCK',('C14','1'):'+3V3_BUCK',
        ('C11','1'):'HBS_VRAW',('C11','2'):'GND',
        ('C26','1'):'HBS_VRAW',('C26','2'):'GND',
        ('C12','1'):'BUCK_BST',('C12','2'):'BUCK_SW',
        ('C13','2'):'GND',('C14','2'):'GND',
        ('C24','1'):'+3V3',('C24','2'):'GND',
        ('J1','1'):'P1',('J1','2'):'P2',
        ('D1','1'):'P1',('D1','2'):'BUS_NEG',('D2','1'):'P2',('D2','2'):'BUS_NEG',
        ('D3','1'):'BUS_POS',('D3','2'):'P1',('D4','1'):'BUS_POS',('D4','2'):'P2',
        ('D5','1'):'BUS_POS',('D5','2'):'BUS_NEG',
        ('R1','1'):'BUS_POS',('R1','2'):'HBS_HP',('U2','10'):'HBS_HP',('U2','8'):'BUS_NEG',
        ('D6','1'):'HBS_AC_A',('D6','2'):'GND',('D7','1'):'HBS_AC_B',('D7','2'):'GND',
        ('R2','1'):'HBS_AC_A',('R2','2'):'HBS_AIO',('R3','1'):'HBS_AC_B',('R3','2'):'HBS_BIO',
        ('R13','1'):'HBS_AIO',('R13','2'):'HBS_BIO',
        ('U2','24'):'HBS_DTA',('R14','2'):'HBS_DTA',('R14','1'):'GND',
        ('R11','1'):'+3V3',('R11','2'):'P1P2_ENABLE',
        ('J2','1'):'X10A_5V',('J2','5'):'X10A_GND',
        ('U4','1'):'X10A_5V',('U4','2'):'DAIKIN_RX',('U4','3'):'DAIKIN_TX',('U4','4'):'X10A_GND',
        ('U4','5'):'GND',('U4','6'):'X10A_RX',('U4','7'):'X10A_TX',('U4','8'):'+3V3',
    }
    assert {pin for pin,net in nets.items() if net=='HBS_VCC'} == {
        ('U2','17'),('C9','1'),('C10','1'),('R6','1')}, 'VCC must not power external logic'
    for pin,net in expected.items():
        assert nets.get(pin)==net,(pin,nets.get(pin),net)
    for pin in ['6','17','18','26','27','28']:
        assert nets['U1',pin].startswith('unconnected-'),('Unused GPIO connected',pin)
    assert nets['U6','6'].startswith('unconnected-')
    assert {pin for pin,net in nets.items() if net=='P1P2_ENABLE'}=={('U1','12'),('U5','3'),('R11','2')}
    for ref,power in [('C15','+3V3'),('C16','+3V3_BUCK'),('C17','+3V3_BUCK'),('C18','+3V3')]:
        assert nets[ref,'1']==power and nets[ref,'2']=='GND',(ref,'isolator bypass')
    domains={}
    for (ref,pin),name in nets.items():
        if name.startswith('unconnected-'):continue
        domains.setdefault(ref,set()).add('x10a' if name in ['X10A_5V','X10A_GND','DAIKIN_TX','DAIKIN_RX'] else 'controller')
    crossing={ref for ref,sides in domains.items() if len(sides)>1}
    assert crossing=={'U4'},crossing
    assert aliases['X10A_GND']!=aliases['GND']
    assert not any('USB' in name for name in aliases),aliases
    assert {p['sheet'] for p in design}=={'controller','p1p2','x10a','hbs'}
    assert not any(name.startswith(('PUMP_','PWM_','TEMP_','RELAY_','VRELAY','ONEWIRE')) for name in aliases)
    reference_groups={}
    for part in design:
        match=re.fullmatch(r'([A-Z]+)(\d+)',part['ref'])
        assert match,part['ref']
        reference_groups.setdefault(match[1],[]).append(int(match[2]))
    for prefix,numbers in reference_groups.items():
        assert sorted(numbers)==list(range(1,len(numbers)+1)),(prefix,'non-sequential references',numbers)
    assert {p['ref'] for p in design if p['ref'].startswith('TP')}=={'TP1','TP2'}
    assert aliases['+3V3_BUCK'] != aliases['+3V3'], 'JP1 must disconnect the controller'
    # AP63203 Figure 21: fixed-output FB senses the output directly; the
    # bootstrap capacitor is between BST and SW, never BST and ground.
    for name,group_pins in {
        'BUCK_BST':{('U3','6'),('C12','1')},
        'BUCK_SW':{('U3','5'),('C12','2'),('L1','1')},
    }.items():
        assert {pin for pin,net in nets.items() if net==name}==group_pins,(name,'buck pin group')
    manifest=json.loads((OUT/'lcsc-parts.json').read_text())
    fitted={ref for line in manifest['parts'] for ref in line['references']}
    assert fitted=={p['ref'] for p in design if not p['ref'].startswith('TP')}
    values={c.get('ref'):c.findtext('value') for c in ET.parse(OUT/'review/netlist.xml').getroot().find('components')}
    assert set(values)=={p['ref'] for p in design}, 'Schematic and design component lists differ'
    for ref,value in {'D5':'SMBJ16A','D6':'SMAJ5.0A','D7':'SMAJ5.0A','R14':'180k 1%',
                      'C10':'22uF 25V X7R','U1':'ESP32-C6-MINI-1-H8',
                      'U5':'CA-IS3720HS','U6':'CA-IS3720HS','U3':'AP63203WU-7','R11':'20k 1%','R13':'1k 1%'}.items():
        assert values[ref]==value,(ref,values[ref])
    # Table 2 lists nominal capacitor values. Bias derating and ripple-current
    # heating require manufacturer curves/bench checks; this is not that proof.
    buck_caps={}
    for ref,capacitance,min_voltage in [('C11',10,32),('C26',.1,50),('C12',.1,6.3),
                                        ('C13',22,6.3),('C14',22,6.3)]:
        match=re.fullmatch(r'(\d+(?:\.\d+)?)(u|n)F (\d+(?:\.\d+)?)V (X[57]R)',values[ref])
        assert match,(ref,'buck capacitor specification',values[ref])
        nominal=float(match[1])*(.001 if match[2]=='n' else 1)
        voltage=float(match[3])
        assert abs(nominal-capacitance)<1e-9 and voltage>=min_voltage,(ref,'buck capacitor specification',values[ref])
        buck_caps[ref]={'nominal_uF':nominal,'rated_V':voltage,'dielectric':match[4]}
    assert values['L1'].startswith('3.9uH '),('L1','AP63203 Table 2 inductance',values['L1'])
    return dict(scope='Daikin P1/P2 and X10A only',unused_gpios=[20,21,22],
                barrier_crossing_components=sorted(crossing),fitted_references=len(fitted),
                purchasing_lines=len(manifest['parts']),programming='J3 UART0, 3.3 V logic',
                controller_power='P1/P2, AP63203 single-stage 3.3 V buck, JP1 disconnect',hbs_signal_isolators=['U5','U6'],
                hbs_isolator_default_output='HIGH when the receiving supply is valid',
                hbs_drive_guard='none; U5 directly drives U2 DIN/RST',
                hbs_external_logic_supply='+3V3_BUCK; controller side +3V3 after JP1',
                hbs_transmit_enable='GPIO0 directly to U5.3; active LOW; R11=20k pull-up',
                hbs_whole_board_galvanic_isolation=False,shared_power_return='GND',
                test_points={'TP1':'+3V3_BUCK before JP1','TP2':'P1P2_RX after U6'},
                supply_probe_access='J3.1 GND; J3.4 +3V3 after JP1',
                buck_converter=dict(part='AP63203WU-7',inductance_uH=3.9,
                                    capacitors=buck_caps,feedback='direct output sense before JP1',
                                    enable='tied to VIN',bootstrap='BST to SW',
                                    validation_scope='Nominal values and schematic topology; bias, ripple heating, layout and thermal behavior need separate verification'))


def negative_control(cli):
    import pcbnew as pcb
    from sexpr import parse,dump,child
    from circuit_nets import verified_netlist
    aliases,_=verified_netlist(json.loads((OUT/'design.json').read_text()),OUT/'review/netlist.xml')
    with tempfile.TemporaryDirectory(prefix='altherma-x10a-drc-') as folder:
        folder=Path(folder)
        for ext in ['kicad_pro','kicad_dru']:
            shutil.copyfile(OUT/('altherma.'+ext),folder/('altherma.'+ext))
        tree=parse((OUT/'altherma.kicad_pcb').read_text())
        tree=[node for node in tree if not (isinstance(node,list) and node and
              (node[0] in ['segment','via','arc'] or
               (node[0]=='zone' and child(node,'keepout') is None)))]
        path=folder/'altherma.kicad_pcb';path.write_text(dump(tree)+'\n')
        board=pcb.LoadBoard(str(path));ids=[]
        pair=[('X10A_GND',155),('GND',157)]
        minimum=3
        gap=1.8
        for name,y in pair:
            t=pcb.PCB_TRACK(board);t.SetNet(board.FindNet(aliases[name]));t.SetLayer(pcb.F_Cu)
            t.SetWidth(pcb.FromMM(.2));t.SetStart(pcb.VECTOR2I(pcb.FromMM(160),pcb.FromMM(y)))
            t.SetEnd(pcb.VECTOR2I(pcb.FromMM(165),pcb.FromMM(y)));ids.append(t.m_Uuid.AsString());board.Add(t)
        pcb.SaveBoard(str(path),board)
        result=subprocess.run([cli,'pcb','drc',str(path),'--format','json','-o',str(folder/'drc.json')],capture_output=True,text=True)
        assert result.returncode==0,result.stdout+result.stderr
        report=json.loads((folder/'drc.json').read_text())
        matches=[v for v in report['violations'] if v['type']=='clearance' and set(ids).issubset({i['uuid'] for i in v['items']})]
        assert matches,('Clearance rule failed to reject the injected gap',minimum,gap)
        assert f'{minimum}.0000 mm' in matches[0]['description'],matches[0]
        return dict(passed=True,required_clearance_mm=minimum,deliberate_clearance_mm=gap,rule_report=matches[0]['description'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--negative-control',action='store_true')
    parser.add_argument('--kicad-cli',default='/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
    args=parser.parse_args()
    report=dict(status='passed',connectivity=check_netlist())
    if args.negative_control:
        report['isolation_drc_negative_control']=negative_control(args.kicad_cli)
    (OUT/'review/hardware-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
