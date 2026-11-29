#!/usr/bin/env python3
"""Check the actual KiCad netlist, CC threshold corners, and optional DRC negative control.

Run after exporting review/netlist.xml. With --negative-control, use KiCad's
Python: it adds two deliberately too-close tracks in a temporary board and
checks that the project's isolation rule rejects them. The design is untouched.
"""
import argparse
import itertools
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

OUT=Path(__file__).resolve().parents[1]/'altherma'


def check_netlist():
    from circuit_nets import verified_netlist
    design=json.loads((OUT/'design.json').read_text())
    aliases,_=verified_netlist(design,OUT/'review/netlist.xml')
    logical_names={actual:logical for logical,actual in aliases.items()}
    nets={};domains={}
    for net in ET.parse(OUT/'review/netlist.xml').getroot().find('nets'):
        name=logical_names.get(net.get('name'),net.get('name'))
        for n in net.findall('node'):
            key=n.get('ref'),n.get('pin');nets[key]=name
            if name.startswith('unconnected-'):continue
            domains.setdefault(key[0],set()).add('host' if name.startswith('USB_H_') else 'controller')
    crossing={ref for ref,sides in domains.items() if len(sides)>1}
    assert crossing=={'U4','U9'},crossing
    expected={
        ('J14','SH'):'USB_H_GND',('J14','A1'):'USB_H_GND',('J14','B1'):'USB_H_GND',
        ('J14','A5'):'USB_H_CC1',('J14','B5'):'USB_H_CC2',
        ('J14','A6'):'USB_H_DP',('J14','B6'):'USB_H_DP',
        ('J14','A7'):'USB_H_DM',('J14','B7'):'USB_H_DM',
        ('U8','1'):'USB_H_DM',('U8','6'):'USB_H_DM',('U8','3'):'USB_H_DP',('U8','4'):'USB_H_DP',
        ('U8','2'):'USB_H_GND',('U8','5'):'USB_H_VBUS',
        ('U4','1'):'USB_H_GND',('U4','2'):'USB_H_SW5V',('U4','6'):'USB_ISO_5V',('U4','7'):'GND',
        ('U9','1'):'USB_H_3V3',('U9','2'):'USB_H_GND',('U9','3'):'USB_H_3V3',('U9','4'):'USB_H_3V3',('U9','5'):'USB_H_3V3',
        ('U9','6'):'USB_H_UP_DM',('U9','7'):'USB_H_UP_DP',('U9','8'):'USB_H_GND',
        ('U9','9'):'GND',('U9','10'):'USB_ISO_DP',('U9','11'):'USB_ISO_DM',
        ('U9','12'):'+3V3',('U9','13'):'+3V3',('U9','14'):'+3V3',('U9','15'):'GND',('U9','16'):'+3V3',
        ('U10','1'):'USB_H_CC_OK_N',('U10','7'):'USB_H_CC_OK_N',('U10','2'):'USB_H_CC1',('U10','6'):'USB_H_CC2',
        ('U10','3'):'USB_H_CC_REF',('U10','5'):'USB_H_CC_REF',('U10','8'):'USB_H_VBUS',('U10','4'):'USB_H_GND',
        ('U12','1'):'USB_H_VBUS',('U12','2'):'USB_H_GND',('U12','3'):'USB_H_EN_N',('U12','5'):'USB_H_ILIM',('U12','6'):'USB_H_SW5V',
        ('U13','1'):'USB_H_READY',('U13','2'):'USB_H_GND',('U13','3'):'USB_H_SUP_VDD',('U13','5'):'USB_H_SUP_SENSE',('U13','6'):'USB_H_SUP_VDD',
        ('U14','1'):'USB_H_READY',('U14','2'):'USB_H_CC_OK_N',('U14','3'):'USB_H_GND',('U14','4'):'USB_H_EN_N',('U14','5'):'USB_H_3V3',
        ('R73','1'):'USB_H_3V3',('R73','2'):'USB_H_CC_OK_N',
        ('R75','1'):'USB_H_SUP_VDD',('R75','2'):'USB_H_READY',
        ('R76','1'):'USB_H_READY',('R76','2'):'USB_H_READY_PD',('R84','1'):'USB_H_READY_PD',('R84','2'):'USB_H_GND',
        ('R77','1'):'USB_H_VBUS',('R77','2'):'USB_H_EN_N',('R78','1'):'USB_H_VBUS',('R78','2'):'USB_H_SUP_VDD',
        ('R85','1'):'USB_H_VBUS',('R85','2'):'USB_H_SUP_MID',('R87','1'):'USB_H_SUP_MID',('R87','2'):'USB_H_SUP_SENSE',
        ('R86','1'):'USB_H_SUP_SENSE',('R86','2'):'USB_H_GND',
        ('D10','2'):'USB_ISO_5V',('D10','1'):'+5V_MCU',('D11','1'):'+5V_MCU',('D11','2'):'DAIKIN_5V_FEED',
        ('U5','1'):'X10A_5V',('U5','4'):'X10A_GND',('U5','5'):'GND',
        ('D6','1'):'HBS_AC_A',('D6','2'):'GND',('D7','1'):'HBS_AC_B',('D7','2'):'GND',
        ('R2','1'):'HBS_AC_A',('R2','2'):'HBS_AIO',('R3','1'):'HBS_AC_B',('R3','2'):'HBS_BIO',
        ('U2','11'):'HBS_AIO',('U2','7'):'HBS_BIO',('U2','17'):'HBS_VCC',
        ('C9','1'):'HBS_VCC',('C9','2'):'GND',('C10','1'):'HBS_VCC',('C10','2'):'GND'}
    for key,name in expected.items():assert nets[key]==name,(key,nets[key],name)
    for part in design:
        for pin,name in part['nets'].items():assert nets[(part['ref'],pin)]==name,(part['ref'],pin)
    manifest=json.loads((OUT/'lcsc-parts.json').read_text())
    selections={ref:p for p in manifest['parts'] for ref in p['references']}
    assert selections.keys()=={p['ref'] for p in design if not p['ref'].startswith('TP')}
    for ref in ['R80','R81','R82','R83']:assert selections[ref]['value']=='24R 1%'
    assert selections['U10']['mpn']=='LM393LVDR' and selections['U12']['mpn']=='TPS2552DBVR'
    assert selections['U13']['mpn']=='TPS3808G09DBVR' and selections['U14']['mpn']=='SN74LVC1G126DBVR'
    assert {key for key,net in nets.items() if net=='USB_H_EN_N'}=={('U12','3'),('U14','4'),('R77','2')}
    assert nets[('U13','4')].startswith('unconnected-') # CT open selects the specified 12ms minimum.
    actual_values={c.get('ref'):c.findtext('value') for c in ET.parse(OUT/'review/netlist.xml').getroot().find('components')}
    for ref,value in {'R75':'100k 1%','R76':'100k 1%','R84':'10k 1%','R78':'1k 1%',
            'R85':'20k 1%','R87':'20k 1%','R86':'10k 1%',
            'C49':'1uF 50V X7R','R2':'4.7R 1% 0.5W anti-surge','R3':'4.7R 1% 0.5W anti-surge',
            'C9':'1uF 50V X7R','C10':'22uF 25V X7R'}.items():assert actual_values[ref]==value,(ref,actual_values[ref])
    assert all(selections[ref]['mpn']=='SMAJ5.0A' for ref in ['D6','D7'])
    assert selections['C10']['footprint']=='C1210'
    return dict(barrier_crossing_components=sorted(crossing),fitted_references=len(selections),purchasing_lines=len(manifest['parts']))


def threshold_corners():
    # Conservative engineering assumptions. AP2112's total +/-2% error over
    # temperature must be verified; this calculation is not certification.
    tolerance=.01+100e-6*65
    limits=[]
    for supply,r1,r2,r3,offset,bias in itertools.product([3.3*.98,3.3*1.02],
            [20000*(1-tolerance),20000*(1+tolerance)],
            [20000*(1-tolerance),20000*(1+tolerance)],
            [10000*(1-tolerance),10000*(1+tolerance)],[-.004,.004],[-50e-9,50e-9]):
        rth=1/(1/(r1+r2)+1/r3)
        limits.append(supply*r3/(r1+r2+r3)+offset+bias*(2*rth+5100*1.01))
    low,high=min(limits),max(limits)
    assert .61<low<high<.70,(low,high)
    return dict(nominal_volts=.66,minimum_volts=round(low,6),maximum_volts=round(high,6),
        assumptions='host 3.3V +/-2%; resistors +/-1% plus 100ppm/C over 65C; comparator +/-4mV and conservative +/-50nA bias bound; validate on bench')


def negative_control(cli):
    import pcbnew as pcb
    from circuit_nets import verified_netlist
    aliases,_=verified_netlist(json.loads((OUT/'design.json').read_text()),OUT/'review/netlist.xml')
    with tempfile.TemporaryDirectory(prefix='altherma-usb-drc-') as folder:
        folder=Path(folder)
        for ext in ['kicad_pro','kicad_dru']:shutil.copyfile(OUT/('altherma.'+ext),folder/('altherma.'+ext))
        from sexpr import parse,dump,child
        # Remove routed copper in the temporary file before loading it; some
        # KiCad SWIG builds invalidate zone wrappers after bulk Remove calls.
        tree=parse((OUT/'altherma.kicad_pcb').read_text())
        tree=[node for node in tree if not (isinstance(node,list) and node and
              (node[0] in ['segment','via','arc'] or
               (node[0]=='zone' and child(node,'keepout') is None)))]
        temporary_board=folder/'altherma.kicad_pcb'
        temporary_board.write_text(dump(tree)+'\n')
        (folder/'fp-lib-table').write_text((OUT/'fp-lib-table').read_text().replace('${KIPRJMOD}',str(OUT)))
        board=pcb.LoadBoard(str(temporary_board))
        ids=[]
        for net,y in [('USB_H_GND',155),('GND',157)]:
            item=pcb.PCB_TRACK(board);item.SetNet(board.FindNet(aliases.get(net,net)));item.SetLayer(pcb.F_Cu)
            item.SetWidth(pcb.FromMM(.2));item.SetStart(pcb.VECTOR2I(pcb.FromMM(160),pcb.FromMM(y)))
            item.SetEnd(pcb.VECTOR2I(pcb.FromMM(165),pcb.FromMM(y)));ids.append(item.m_Uuid.AsString());board.Add(item)
        pcb.SaveBoard(str(folder/'altherma.kicad_pcb'),board)
        result=subprocess.run([cli,'pcb','drc',str(folder/'altherma.kicad_pcb'),'--format','json','-o',str(folder/'drc.json')],capture_output=True,text=True)
        assert result.returncode==0,result.stderr
        report=json.loads((folder/'drc.json').read_text())
        matches=[v for v in report['violations'] if v['type']=='clearance' and set(ids).issubset({i['uuid'] for i in v['items']})]
        assert matches,'Custom 3mm rule failed to reject the injected 1.8mm clearance'
        return dict(passed=True,required_clearance_mm=3,deliberate_clearance_mm=1.8,rule_report=matches[0]['description'])


def startup_interlock(threshold):
    """Bound reference settling and early OE levels using stated component limits.

    This is an analytical circuit check, not a SPICE model or a bench result.
    The host LDO must meet the rail-error assumption in threshold_corners().
    """
    drift=.01+100e-6*65
    tau_reference=8000*(1+drift)*100e-9*1.2
    settle=-tau_reference*math.log(1-.61/threshold['minimum_volts'])
    reset_delay=.012
    assert settle<reset_delay
    # Monitor VBUS, not just a partly risen 3V3 rail. Include fixed-sense
    # loading, threshold tolerance and hysteresis so slow ramps are covered.
    falling=[];rising=[]
    for top,bottom,accuracy,bias in itertools.product([40000*(1-drift),40000*(1+drift)],
            [10000*(1-drift),10000*(1+drift)],[.985,1.015],[-1.7e-6,1.7e-6]):
        falling.append(.84*accuracy*(1+top/bottom)+bias*top)
        rising.append(.84*accuracy*1.025*(1+top/bottom)+bias*top)
    assert min(falling)>3.75 and max(rising)<4.75,(min(falling),max(rising))
    # R78=1k, C49=1uF. Even at 60% effective capacitance, the supervisor's
    # supply rises much more slowly than its specified 15us/V power-up limit.
    slew=1000*(1-drift)*1e-6*.6/5.5
    assert slew>15e-6
    # TPS3808 guarantees low reset at VDD=0.8V with <=15uA loading.
    assert .8/(100000*(1-drift))<15e-6
    # Include LVC input leakage +/-5uA and RESET leakage 300nA. R76+R84
    # forms a 110k pulldown, and R75 is 100k to filtered supervisor VDD.
    high=[];early=[]
    for top,bottom in itertools.product([100000*(1-drift),100000*(1+drift)],
            [110000*(1-drift),110000*(1+drift)]):
        rth=top*bottom/(top+bottom)
        # Conservative 50uA total supply load bounds the drop across R78.
        high.append((4.75-50e-6*1000*(1+drift))*bottom/(top+bottom)-5.3e-6*rth)
        early.append(.8*bottom/(top+bottom)+5e-6*rth)
    assert min(high)>2.0 and max(early)<.8,(min(high),max(early))
    return dict(minimum_release_delay_ms=12,maximum_default_current_reference_settle_ms=round(settle*1000,3),
        minimum_vbus_falling_threshold_volts=round(min(falling),3),maximum_vbus_rising_threshold_volts=round(max(rising),3),
        minimum_supervisor_supply_rise_us_per_volt=round(slew*1e6,3),
        minimum_ready_high_volts=round(min(high),3),maximum_early_ready_volts=round(max(early),3),
        behavior='OE low: buffer high impedance and R77 disables U12; OE high: comparator continuously qualifies CC current',
        limitations='Analytical bounds use the documented host-rail error, >=4.75V loaded VBUS and >=60% effective C49 capacitance; verify on bench')


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--negative-control',action='store_true')
    parser.add_argument('--cli',default=shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
    args=parser.parse_args();report=dict(connectivity=check_netlist(),cc_threshold=threshold_corners())
    report['startup_interlock']=startup_interlock(report['cc_threshold'])
    report['p1p2_protection']=dict(checked=True,series_limit_ohms=4.7,vcc_bulk_nominal_uF=22,
        topology='5V standoff TVS on AC coupling nodes, followed by series limiting into transceiver internal rail clamps; CA-IF42088 section 11.1',
        limitations='Topology and component checks do not establish a surge test rating or pin voltage under arbitrary waveforms')
    if args.negative_control:report['negative_control']=negative_control(args.cli)
    (OUT/'review/usb-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
