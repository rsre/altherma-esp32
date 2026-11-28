#!/usr/bin/env python3
"""Check the actual KiCad netlist, CC threshold corners, and optional DRC negative control.

Run after exporting review/netlist.xml. With --negative-control, use KiCad's
Python: it adds two deliberately too-close tracks in a temporary board and
checks that the project's isolation rule rejects them. The design is untouched.
"""
import argparse
import itertools
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

OUT=Path(__file__).resolve().parents[1]/'altherma'


def check_netlist():
    nets={};domains={}
    for net in ET.parse(OUT/'review/netlist.xml').getroot().find('nets'):
        name=net.get('name')
        for n in net.findall('node'):
            key=n.get('ref'),n.get('pin');nets[key]=name
            if name.startswith('unconnected-'):continue
            domains.setdefault(key[0],set()).add('host' if name.startswith('USB_H_') else 'controller')
    crossing={ref for ref,sides in domains.items() if len(sides)>1}
    assert crossing=={'U4','U9'},crossing
    expected={
        ('J14','SH'):'USB_H_GND',('J14','A1'):'USB_H_GND',('J14','B1'):'USB_H_GND',
        ('J14','A5'):'USB_H_CC1',('J14','B5'):'USB_H_CC2',
        ('U8','2'):'USB_H_GND',('U8','5'):'USB_H_VBUS',
        ('U4','1'):'USB_H_GND',('U4','2'):'USB_H_SW5V',('U4','6'):'USB_ISO_5V',('U4','7'):'GND',
        ('U9','1'):'USB_H_3V3',('U9','2'):'USB_H_GND',('U9','3'):'USB_H_3V3',('U9','4'):'USB_H_3V3',('U9','5'):'USB_H_3V3',
        ('U9','6'):'USB_H_UP_DM',('U9','7'):'USB_H_UP_DP',('U9','8'):'USB_H_GND',
        ('U9','9'):'GND',('U9','10'):'USB_ISO_DP',('U9','11'):'USB_ISO_DM',
        ('U9','12'):'+3V3',('U9','13'):'+3V3',('U9','14'):'+3V3',('U9','15'):'GND',('U9','16'):'+3V3',
        ('U10','1'):'USB_H_EN_N',('U10','7'):'USB_H_EN_N',('U10','2'):'USB_H_CC1',('U10','6'):'USB_H_CC2',
        ('U10','3'):'USB_H_CC_REF',('U10','5'):'USB_H_CC_REF',('U10','8'):'USB_H_VBUS',('U10','4'):'USB_H_GND',
        ('U12','1'):'USB_H_VBUS',('U12','2'):'USB_H_GND',('U12','3'):'USB_H_EN_N',('U12','5'):'USB_H_ILIM',('U12','6'):'USB_H_SW5V',
        ('D10','2'):'USB_ISO_5V',('D10','1'):'+5V_MCU',('D11','1'):'+5V_MCU',('D11','2'):'DAIKIN_5V_FEED',
        ('U5','1'):'X10A_5V',('U5','4'):'X10A_GND',('U5','5'):'GND'}
    for key,name in expected.items():assert nets[key]==name,(key,nets[key],name)
    design=json.loads((OUT/'design.json').read_text())
    for part in design:
        for pin,name in part['nets'].items():assert nets[(part['ref'],pin)]==name,(part['ref'],pin)
    manifest=json.loads((OUT/'lcsc-parts.json').read_text())
    selections={ref:p for p in manifest['parts'] for ref in p['references']}
    assert selections.keys()=={p['ref'] for p in design if not p['ref'].startswith('TP')}
    for ref in ['R80','R81','R82','R83']:assert selections[ref]['value']=='24R 1%'
    assert selections['U10']['mpn']=='LM393LVDR' and selections['U12']['mpn']=='TPS2552DBVR'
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
            item=pcb.PCB_TRACK(board);item.SetNet(board.FindNet(net));item.SetLayer(pcb.F_Cu)
            item.SetWidth(pcb.FromMM(.2));item.SetStart(pcb.VECTOR2I(pcb.FromMM(160),pcb.FromMM(y)))
            item.SetEnd(pcb.VECTOR2I(pcb.FromMM(165),pcb.FromMM(y)));ids.append(item.m_Uuid.AsString());board.Add(item)
        pcb.SaveBoard(str(folder/'altherma.kicad_pcb'),board)
        result=subprocess.run([cli,'pcb','drc',str(folder/'altherma.kicad_pcb'),'--format','json','-o',str(folder/'drc.json')],capture_output=True,text=True)
        assert result.returncode==0,result.stderr
        report=json.loads((folder/'drc.json').read_text())
        matches=[v for v in report['violations'] if v['type']=='clearance' and set(ids).issubset({i['uuid'] for i in v['items']})]
        assert matches,'Custom 3mm rule failed to reject the injected 1.8mm clearance'
        return dict(passed=True,required_clearance_mm=3,deliberate_clearance_mm=1.8,rule_report=matches[0]['description'])


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--negative-control',action='store_true')
    parser.add_argument('--cli',default=shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli')
    args=parser.parse_args();report=dict(connectivity=check_netlist(),cc_threshold=threshold_corners())
    if args.negative_control:report['negative_control']=negative_control(args.cli)
    (OUT/'review/usb-validation.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
