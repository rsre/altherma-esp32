#!/usr/bin/env python3
"""Validate the current UART-only design and optional isolation DRC control.

Run after exporting review/netlist.xml. The negative control uses KiCad's
Python and a temporary board; it never modifies the design.
"""
import argparse
import json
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
        ('Q4','1'):'RELAY_GATE',('Q4','2'):'GND',('Q4','3'):'RELAY_COIL_LOW',
        ('R49','1'):'PUMP_RELAY',('R49','2'):'RELAY_GATE',
        ('R50','1'):'RELAY_GATE',('R50','2'):'GND',
        ('K1','1'):'VRELAY_EXT',('K1','8'):'RELAY_COIL_LOW',
        ('K1','3'):'PUMP_L_IN',('K1','6'):'PUMP_L_IN',
        ('K1','4'):'PUMP_L_OUT',('K1','5'):'PUMP_L_OUT',
        ('D8','1'):'VRELAY_EXT',('D8','2'):'RELAY_COIL_LOW',
        ('J10','1'):'PUMP_L_IN',('J10','2'):'PUMP_L_OUT',
        ('J11','1'):'VRELAY_EXT',('J11','2'):'GND',
        ('C40','1'):'VRELAY_EXT',('C40','2'):'GND',
        ('C41','1'):'VRELAY_EXT',('C41','2'):'GND',
        ('TP1','1'):'+3V3_BUCK',('TP2','1'):'P1P2_RX',
        ('J15','1'):'GND',('J15','2'):'UART0_TX',('J15','3'):'UART0_RX',('J15','4'):'+3V3',
        ('U1','30'):'UART0_RX',('U1','31'):'UART0_TX',
        ('U1','6'):'P1P2_ENABLE',('U1','12'):'P1P2_TX',('U1','13'):'P1P2_RX',
        ('U2','1'):'HBS_DOUT',('U2','2'):'HBS_DIN',('U2','3'):'HBS_RST',
        ('U15','1'):'+3V3',('U15','2'):'P1P2_TX',('U15','3'):'P1P2_ENABLE',('U15','4'):'GND',
        ('U15','8'):'HBS_VCC',('U15','7'):'HBS_DIN',('U15','6'):'HBS_RST',('U15','5'):'GND',
        ('U16','1'):'HBS_VCC',('U16','2'):'HBS_DOUT',('U16','3'):'GND',('U16','4'):'GND',
        ('U16','8'):'+3V3',('U16','7'):'P1P2_RX',('U16','5'):'GND',
        ('R16','1'):'HBS_VCC',('R16','2'):'HBS_DOUT',
        ('U1','28'):'PUMP_RELAY',('U1','26'):'ONEWIRE',
        ('JP3','1'):'+3V3_BUCK',('JP3','2'):'+3V3',
        ('U3','1'):'+3V3_BUCK',('U3','2'):'HBS_VRAW',('U3','3'):'HBS_VRAW',
        ('U3','4'):'GND',('U3','5'):'BUCK_SW',('U3','6'):'BUCK_BST',
        ('L1','1'):'BUCK_SW',('L1','2'):'+3V3_BUCK',
        ('C13','1'):'+3V3_BUCK',('C14','1'):'+3V3_BUCK',
        ('C35','1'):'+3V3',('C35','2'):'GND',
        ('J1','1'):'P1',('J1','2'):'P2',
        ('D1','1'):'P1',('D1','2'):'BUS_NEG',('D2','1'):'P2',('D2','2'):'BUS_NEG',
        ('D3','1'):'BUS_POS',('D3','2'):'P1',('D4','1'):'BUS_POS',('D4','2'):'P2',
        ('D5','1'):'BUS_POS',('D5','2'):'BUS_NEG',
        ('R1','1'):'BUS_POS',('R1','2'):'HBS_HP',('U2','10'):'HBS_HP',('U2','8'):'BUS_NEG',
        ('D6','1'):'HBS_AC_A',('D6','2'):'GND',('D7','1'):'HBS_AC_B',('D7','2'):'GND',
        ('R2','1'):'HBS_AC_A',('R2','2'):'HBS_AIO',('R3','1'):'HBS_AC_B',('R3','2'):'HBS_BIO',
        ('U2','24'):'HBS_DTA',('R15','2'):'HBS_DTA',('R15','1'):'GND',
        ('R11','1'):'+3V3',('R11','2'):'P1P2_ENABLE',
        ('J2','1'):'X10A_5V',('J2','5'):'X10A_GND',
        ('U5','1'):'X10A_5V',('U5','2'):'DAIKIN_RX',('U5','3'):'DAIKIN_TX',('U5','4'):'X10A_GND',
        ('U5','5'):'GND',('U5','6'):'X10A_RX',('U5','7'):'X10A_TX',('U5','8'):'+3V3',
    }
    for pin,net in expected.items():
        assert nets.get(pin)==net,(pin,nets.get(pin),net)
    for pin in ['17','18']:
        assert nets['U1',pin].startswith('unconnected-'),('USB pin connected',pin)
    assert nets['U16','6'].startswith('unconnected-')
    assert {pin for pin,net in nets.items() if net=='P1P2_ENABLE'}=={('U1','6'),('U15','3'),('R11','2')}
    for ref,power in [('C15','+3V3'),('C16','HBS_VCC'),('C17','HBS_VCC'),('C18','+3V3')]:
        assert nets[ref,'1']==power and nets[ref,'2']=='GND',(ref,'isolator bypass')
    domains={}
    for (ref,pin),name in nets.items():
        if name.startswith('unconnected-'):continue
        domains.setdefault(ref,set()).add('x10a' if name in ['X10A_5V','X10A_GND','DAIKIN_TX','DAIKIN_RX'] else 'controller')
    crossing={ref for ref,sides in domains.items() if len(sides)>1}
    assert crossing=={'U5'},crossing
    assert aliases['X10A_GND']!=aliases['GND']
    assert not any('USB' in name for name in aliases),aliases
    assert not any(p['sheet']=='usb' for p in design)
    assert not ({p['ref'] for p in design} & {'U7','D11','C30','C34','Q6','R54','R55','R51'})
    assert {p['ref'] for p in design if p['ref'].startswith('TP')}=={'TP1','TP2'}
    assert aliases['+3V3_BUCK'] != aliases['+3V3'], 'JP3 must disconnect the controller'
    mains={aliases[n] for n in ['PUMP_L_IN','PUMP_L_OUT']}
    assert mains.isdisjoint({aliases[n] for n in ['GND','X10A_GND','+3V3','VRELAY_EXT']})
    assert {ref for (ref,pin),name in pins.items() if name in mains}=={'K1','J10'}
    assert {pin for pin,name in nets.items() if name=='VRELAY_EXT'}=={('J11','1'),('K1','1'),('D8','1'),('C40','1'),('C41','1')}
    manifest=json.loads((OUT/'lcsc-parts.json').read_text())
    fitted={ref for line in manifest['parts'] for ref in line['references']}
    assert fitted=={p['ref'] for p in design if not p['ref'].startswith('TP')}
    values={c.get('ref'):c.findtext('value') for c in ET.parse(OUT/'review/netlist.xml').getroot().find('components')}
    for ref,value in {'D5':'SMBJ16A','D6':'SMAJ5.0A','D7':'SMAJ5.0A','R15':'180k 1%',
                      'C10':'22uF 25V X7R','U1':'ESP32-C6-MINI-1-H8',
                      'U15':'CA-IS3720HS','U16':'CA-IS3720HS','U3':'AP63203WU-7','R11':'20k 1%',
                      'K1':'G5RL-1A-E-HR-DC5','Q4':'AO3400A','R49':'100R 1%','R50':'100k 1%'}.items():
        assert values[ref]==value,(ref,values[ref])
    return dict(pump_relay='K1 normally open; GPIO22 HIGH energizes; R50 pulls gate LOW during reset',
                pump_coil_supply='J11 external regulated 5V >=150mA; no Daikin coil-power feed',
                pump_mains='J10.1 fused live in; J10.2 switched live out; neutral/PE off board',
                pump_restart_minimum_off_seconds=60,
                barrier_crossing_components=sorted(crossing),fitted_references=len(fitted),
                purchasing_lines=len(manifest['parts']),programming='J15 UART0, 3.3 V logic',
                controller_power='P1/P2, AP63203 single-stage 3.3 V buck, JP3 disconnect',hbs_signal_isolators=['U15','U16'],
                hbs_isolator_default_output='HIGH: DIN idle, RST transmit disabled',
                hbs_transmit_enable='GPIO3 directly to U15.3; active LOW; R11=20k pull-up',
                hbs_whole_board_galvanic_isolation=False,shared_power_return='GND',
                test_points={'TP1':'+3V3_BUCK before JP3','TP2':'P1P2_RX after U16'},
                supply_probe_access='J15.1 GND; J15.4 +3V3 after JP3')


def negative_control(cli,mains=False):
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
        pair=[('PUMP_L_IN',145),('GND',150)] if mains else [('X10A_GND',155),('GND',157)]
        minimum=8 if mains else 3
        gap=4.8 if mains else 1.8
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
        report['pump_mains_drc_negative_control']=negative_control(args.kicad_cli,mains=True)
    (OUT/'review/hardware-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
