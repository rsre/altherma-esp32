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
        ('J3','1'):'GND',('J3','2'):'UART0_TX',('J3','3'):'UART0_RX',('J3','4'):'+3V3',
        ('U1','30'):'UART0_RX',('U1','31'):'UART0_TX',
        ('U1','12'):'P1P2_ENABLE',('U1','13'):'P1P2_TX',('U1','15'):'P1P2_RX',
        ('U2','1'):'P1P2_RX',('U2','2'):'P1P2_TX',('U2','3'):'P1P2_ENABLE',
        ('JP1','1'):'+3V3_BUCK',('JP1','2'):'+3V3',
        ('U3','1'):'GND',('U3','2'):'BUCK_SW',('U3','3'):'HBS_VRAW',
        ('U3','4'):'BUCK_FB',('U3','5'):'HBS_VRAW',('U3','6'):'BUCK_BST',
        ('R20','1'):'+3V3_BUCK',('R20','2'):'BUCK_FB',
        ('R21','1'):'BUCK_FB',('R21','2'):'GND',
        ('L1','1'):'BUCK_SW',('L1','2'):'+3V3_BUCK',
        ('C11','1'):'+3V3_BUCK',
        ('C9','1'):'HBS_VRAW',('C9','2'):'GND',
        ('C18','1'):'HBS_VRAW',('C18','2'):'GND',
        ('C10','1'):'BUCK_BST',('C10','2'):'BUCK_SW',
        ('C11','2'):'GND',
        ('C16','1'):'+3V3',('C16','2'):'GND',
        ('J1','1'):'P1',('J1','2'):'P2',
        ('D1','1'):'P1',('D1','2'):'BUS_NEG',('D2','1'):'P2',('D2','2'):'BUS_NEG',
        ('D3','1'):'BUS_POS',('D3','2'):'P1',('D4','1'):'BUS_POS',('D4','2'):'P2',
        ('D5','1'):'BUS_POS',('D5','2'):'BUS_NEG',
        ('R1','1'):'BUS_POS',('R1','2'):'HBS_HP',('U2','10'):'HBS_HP',('U2','8'):'BUS_NEG',
        ('D6','1'):'HBS_AC_A',('D6','2'):'GND',('D7','1'):'HBS_AC_B',('D7','2'):'GND',
        ('R2','1'):'HBS_AC_A',('R2','2'):'HBS_AIO',('R3','1'):'HBS_AC_B',('R3','2'):'HBS_BIO',
        ('R13','1'):'HBS_AIO',('R13','2'):'HBS_BIO',
        ('C1','1'):'P1',('C1','2'):'HBS_AC_A',('C2','1'):'P2',('C2','2'):'HBS_AC_B',
        ('U2','24'):'HBS_DTA',('R14','2'):'HBS_DTA',('R14','1'):'GND',
        ('R11','1'):'+3V3',('R11','2'):'P1P2_ENABLE',
        ('J2','1'):'X10A_5V',('J2','5'):'X10A_GND',
        ('U4','1'):'X10A_5V',('U4','2'):'DAIKIN_RX',('U4','3'):'DAIKIN_TX',('U4','4'):'X10A_GND',
        ('U4','5'):'GND',('U4','6'):'X10A_RX',('U4','7'):'X10A_TX',('U4','8'):'+3V3',
    }
    assert {pin for pin,net in nets.items() if net=='HBS_VCC'} == {
        ('U2','17'),('C7','1'),('C8','1'),('R6','1')}, 'VCC must not power external logic'
    for pin,net in expected.items():
        assert nets.get(pin)==net,(pin,nets.get(pin),net)
    for pin in ['6','17','18','26','27','28']:
        assert nets['U1',pin].startswith('unconnected-'),('Unused GPIO connected',pin)
    for name,pins_expected in {
        'P1P2_ENABLE':{('U1','12'),('U2','3'),('R11','2')},
        'P1P2_TX':{('U1','13'),('U2','2'),('R12','2')},
        'P1P2_RX':{('U1','15'),('U2','1'),('R10','2')},
    }.items():
        assert {pin for pin,net in nets.items() if net==name}==pins_expected,(name,'direct HBS GPIO path')
    assert nets['R10','1']==nets['R11','1']==nets['R12','1']=='+3V3'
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
    assert not any(p['ref'].startswith('TP') for p in design)
    assert aliases['+3V3_BUCK'] != aliases['+3V3'], 'JP1 must disconnect the controller'
    # LMR51420 uses a 0.6 V feedback divider and CB-to-SW bootstrap capacitor.
    for name,group_pins in {
        'BUCK_BST':{('U3','6'),('C10','1')},
        'BUCK_SW':{('U3','2'),('C10','2'),('L1','1')},
        'BUCK_FB':{('U3','4'),('R20','2'),('R21','1')},
    }.items():
        assert {pin for pin,net in nets.items() if net==name}==group_pins,(name,'buck pin group')
    manifest=json.loads((OUT/'lcsc-parts.json').read_text())
    fitted={ref for line in manifest['parts'] for ref in line['references']}
    assert fitted=={p['ref'] for p in design if p.get('bom') is not False and not p['ref'].startswith('TP')}
    values={c.get('ref'):c.findtext('value') for c in ET.parse(OUT/'review/netlist.xml').getroot().find('components')}
    assert set(values)=={p['ref'] for p in design}, 'Schematic and design component lists differ'
    for ref,value in {'C1':'22uF 50V X7R','C2':'22uF 50V X7R',
                      'C3':'470nF 50V X7R','C4':'470nF 50V X7R','R5':'62k 1%','R9':'82R 1%','D5':'SMBJ24A','D6':'SMAJ5.0A','D7':'SMAJ5.0A','R14':'180k 1%',
                      'C8':'22uF 25V X7R','C15':'100nF 50V X7R','C16':'22uF 25V X7R','U1':'ESP32-C6-MINI-1-H8',
                      'U3':'LMR51420YDDCR','R20':'100k 1%','R21':'22.1k 1%',
                      'R11':'20k 1%','R13':'240R 1%'}.items():
        assert values[ref]==value,(ref,values[ref])
    # Capacitors meet nominal TI requirements. Bias derating and ripple-current
    # heating require manufacturer curves/bench checks; this is not that proof.
    buck_caps={}
    for ref,capacitance,min_voltage in [('C9',10,36),('C18',.1,50),('C10',.1,16),
                                        ('C11',22,6.3)]:
        match=re.fullmatch(r'(\d+(?:\.\d+)?)(u|n)F (\d+(?:\.\d+)?)V (X[57]R)',values[ref])
        assert match,(ref,'buck capacitor specification',values[ref])
        nominal=float(match[1])*(.001 if match[2]=='n' else 1)
        voltage=float(match[3])
        assert abs(nominal-capacitance)<1e-9 and voltage>=min_voltage,(ref,'buck capacitor specification',values[ref])
        buck_caps[ref]={'nominal_uF':nominal,'rated_V':voltage,'dielectric':match[4]}
    assert values['L1']=='3.3uH HCTC-4030-3R3-M',('L1','TI Table 9-2 inductance',values['L1'])
    assert next(p for p in design if p['ref']=='U3')['footprint']=='TI_DDC_6'
    assert all(p['footprint']=='R0603' for p in design if p['ref'] in ['R20','R21'])
    vout=.6*(1+100/22.1)
    # Divider worst-case resistance and reference tolerance, excluding PFM ripple.
    vout_min=.591*(1+100*.99/(22.1*1.01))
    vout_max=.609*(1+100*1.01/(22.1*.99))
    assert 3.0<vout_min<vout<vout_max<3.6
    assert all(p['footprint']=='C1812' for p in design if p['ref'] in ['C1','C2'])
    assert next(p for p in design if p['ref']=='J3')['footprint']=='Header2x2'
    return dict(hbs_bitrate_target=9600,hbs_coupling_uF_per_leg=22,hbs_active_inductor_nF=470,
                hbs_static_termination_ohms=240,hbs_dynamic_termination_ohms=82,
                hbs_dta_resistance_ohms=180000,hbs_dta_nominal_us=180,
                hbs_validation_scope='Nominal values and connectivity only; CA/Daikin signaling, combined termination loading, active-inductor load transients and PCB layout require separate validation',scope='Daikin P1/P2 and X10A only',unused_gpios=[20,21,22],
                barrier_crossing_components=sorted(crossing),fitted_references=len(fitted),
                purchasing_lines=len(manifest['parts']),programming='J3 2x2 2.54mm UART0 header, 3.3 V logic',
                controller_power='P1/P2, LMR51420YDDCR single-stage 3.3 V buck, JP1 disconnect',hbs_signal_isolators=[],
                hbs_logic='direct GPIO; DOUT open-drain with R10 pull-up to +3V3',
                hbs_drive_guard='none; GPIOs directly drive U2 DIN/RST',
                hbs_external_logic_supply='+3V3 pull-ups after JP1; shared GND',
                hbs_transmit_enable='GPIO0 directly to U2.3; active LOW; R11=20k pull-up',
                hbs_whole_board_galvanic_isolation=False,shared_power_return='GND',
                test_points={},
                supply_probe_access='J3.1 GND; J3.4 +3V3 after JP1',
                buck_converter=dict(part='LMR51420YDDCR',inductance_uH=3.3,
                                    capacitors=buck_caps,feedback='R20/R21 divider senses C11 before JP1',
                                    feedback_upper_ohms=100000,feedback_lower_ohms=22100,
                                    nominal_output_V=vout,divider_reference_bounds_V=[vout_min,vout_max],
                                    switching_Hz=1100000,mode='PFM at light load',
                                    enable='tied to VIN',bootstrap='CB to SW',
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
        pair=[('X10A_GND',155),('GND',156.2)]
        minimum=1.5
        gap=1.0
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
        assert f'{minimum:.4f} mm' in matches[0]['description'],matches[0]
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
