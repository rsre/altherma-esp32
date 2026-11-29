#!/usr/bin/env python3
"""Build the two-layer PCB placement from design.json using KiCad pcbnew.

This overwrites the PCB. Route and review the resulting board before fabrication.
"""
import json
import os
import shutil
import subprocess
from pathlib import Path
import pcbnew as pcb

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'hardware/altherma'
USB_POWER_NETS = ['USB_H_VBUS', 'USB_H_SW5V', 'USB_ISO_5V', '+5V_MCU']


def sync_dsn_netclasses(path,aliases=None):
    """Carry project supply widths into standalone pcbnew's routing export."""
    import copy
    import re
    from sexpr import Atom, parse, dump, child
    aliases=aliases or {}
    power_nets=[aliases.get(name,name) for name in USB_POWER_NETS]
    source=path.read_text().replace('(clearance 200)', '(clearance 150)')
    start=source.index('(class kicad_default ')
    depth=0
    for token in re.finditer(r'"(?:\\.|[^"\\])*"|[()]',source[start:]):
        if token.group()=='(':depth+=1
        elif token.group()==')':
            depth-=1
            if depth==0:
                end=start+token.end()
                break
    original=parse(source[start:end])
    assert set(power_nets).issubset(set(n for n in original[2:] if not isinstance(n,list)))
    default=[n for n in original if isinstance(n,list) or n not in power_nets]
    power=[Atom('class'),Atom('USB_Power')]+power_nets
    power.extend(copy.deepcopy(n) for n in original if isinstance(n,list))
    child(child(power,'rule'),'width')[1]=Atom('650')
    path.write_text(source[:start]+dump(default)+'\n    '+dump(power)+source[end:])


def v(x,y):
    return pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))


def text(board,label,x,y,size=1,layer=pcb.F_SilkS,angle=0):
    item=pcb.PCB_TEXT(board)
    item.SetText(label); item.SetPosition(v(x,y)); item.SetTextSize(v(size,size))
    item.SetTextThickness(pcb.FromMM(.15)); item.SetLayer(layer)
    item.SetTextAngle(pcb.EDA_ANGLE(angle,pcb.DEGREES_T))
    if layer==pcb.B_SilkS:
        item.SetMirrored(True)
    board.Add(item)


def polygon_zone(board, points, layer, net=None, keepout=False):
    zone=pcb.ZONE(board)
    zone.SetLayer(layer)
    if keepout:
        zone.SetIsRuleArea(True)
        zone.SetDoNotAllowTracks(True); zone.SetDoNotAllowVias(True)
        zone.SetDoNotAllowZoneFills(True); zone.SetDoNotAllowPads(False)
        zone.SetDoNotAllowFootprints(False)
    else:
        zone.SetNet(net)
        zone.SetLocalClearance(pcb.FromMM(.25)); zone.SetThermalReliefGap(pcb.FromMM(.25))
        zone.SetThermalReliefSpokeWidth(pcb.FromMM(.3))
        zone.SetMinThickness(pcb.FromMM(.2))
    poly=zone.Outline(); poly.NewOutline()
    for x,y in points:
        pos=v(x,y); poly.Append(pos.x,pos.y)
    board.Add(zone)
    return zone


def interface_legends(board):
    for xx in [144,160,176]:
        text(board,'1:3V3 2:DQ 3:G',xx,79.5,.8)
    for xx in [130,150]:
        text(board,'1:3V3 2:DQ 3:G',xx,159,.8)
    text(board,'1:V 2:CTRL 3:G',170,159,.8)
    text(board,'1:+5 2:G',178,153.5,.8)
    text(board,'1:PWM 2:G',178,116,.8)


def main():
    board=pcb.BOARD()
    board.SetCopperLayerCount(2)
    settings=board.GetDesignSettings()
    settings.SetBoardThickness(pcb.FromMM(1.6))
    parts=json.loads((OUT/'design.json').read_text())
    cli=os.environ.get('KICAD_CLI') or shutil.which('kicad-cli') or '/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli'
    result=subprocess.run([cli,'sch','export','netlist',str(OUT/'altherma.kicad_sch'),
        '--format','kicadxml','-o',str(OUT/'review/netlist.xml')],capture_output=True,text=True)
    if result.returncode:
        raise RuntimeError(result.stderr)
    from circuit_nets import verified_netlist
    aliases,pin_nets=verified_netlist(parts,OUT/'review/netlist.xml')
    schematic_nets={}
    for (ref,pin),name in pin_nets.items():
        schematic_nets.setdefault(ref,{})[pin]=name
    for part in parts:
        # Consume the independent KiCad netlist, including its synthetic NC nets.
        actual=schematic_nets[part['ref']]
        part['nets']=actual
    names=sorted({n for part in parts for n in part['nets'].values()})
    nets={}
    for i,name in enumerate(names,1):
        nets[name]=pcb.NETINFO_ITEM(board,name,i); board.Add(nets[name])
    for part in parts:
        fp=pcb.FootprintLoad(str(OUT/'lib/Altherma.pretty'),part['footprint'])
        if not fp:
            raise RuntimeError('Cannot load '+part['footprint'])
        fp.SetReference(part['ref']); fp.SetValue(part['value'])
        fp.SetField('Datasheet',part['datasheet'])
        for field,key in [('Manufacturer','manufacturer'),('MPN','mpn'),('LCSC','lcsc'),('LCSC URL','url')]:
            if key in part: fp.SetField(field,part[key])
        fp.SetFPID(pcb.LIB_ID('Altherma',part['footprint']))
        path=pcb.KIID_PATH()
        # Path links a board footprint to the exact hierarchical schematic instance.
        import sys
        sys.path.insert(0,str(Path(__file__).parent))
        from build_design import uid
        for id_ in [uid('controller')]+([part['sheet_uuid']] if part['sheet']!='controller' else [])+[part['uuid']]:
            path.push_back(pcb.KIID(id_))
        fp.SetPath(path)
        fp.SetUuid(pcb.KIID(part['uuid']))
        fp.SetPosition(v(part['x'],part['y']))
        fp.SetOrientationDegrees(part['angle'])
        fp.Reference().SetTextSize(v(.8,.8)); fp.Reference().SetTextThickness(pcb.FromMM(.12))
        if part['ref']=='U1':
            fp.Reference().SetPosition(v(147,49))
        if part['ref']=='R1':
            fp.Reference().SetPosition(v(part['x']+4,part['y']))
        for field in fp.GetFields():
            if field.GetName() in ['Manufacturer','MPN','LCSC','LCSC URL']:
                field.SetVisible(False)
        fp.Value().SetVisible(False)
        # The narrow USB computer-side island has little silkscreen room;
        # keep its SMD reference designators readable on the back instead.
        if part['sheet']=='usb' and part['ref'] not in ['J14','U4']:
            fp.Reference().SetLayer(pcb.B_SilkS)
            fp.Reference().SetMirrored(True)
            fp.Reference().SetPosition(v(part['x'],part['y']))
        if part['ref'] in ['C23','R37','R38']:
            fp.Reference().SetLayer(pcb.B_SilkS)
            fp.Reference().SetMirrored(True)
            fp.Reference().SetPosition(v(part['x'],part['y']))
        for pad in fp.Pads():
            if pad.GetNumber() in part['nets']:
                pad.SetNet(nets[part['nets'][pad.GetNumber()]])
        board.Add(fp)
    # Put the QFN exposed-pad vias in place BEFORE routing, so that signals
    # cannot run into them on the bottom layer.
    for x,y in [(87.4,106.9),(88.6,106.9),(87.4,108.1),(88.6,108.1)]+[(129+x,51.2+y) for x in [-.9875,.9875] for y in [-.9875,.9875]]:
        via=pcb.PCB_VIA(board); via.SetPosition(v(x,y)); via.SetViaType(pcb.VIATYPE_THROUGH)
        via.SetWidth(pcb.FromMM(.6)); via.SetDrill(pcb.FromMM(.3))
        via.SetLayerPair(pcb.F_Cu,pcb.B_Cu); via.SetNet(nets['GND']); board.Add(via)
    # Deliberately generous review outline; mechanical dimensions are not finalized.
    for a,b in [((50,45),(185,45)),((185,45),(185,180)),((185,180),(50,180)),((50,180),(50,45))]:
        line=pcb.PCB_SHAPE(board); line.SetShape(pcb.SHAPE_T_SEGMENT)
        line.SetStart(v(*a)); line.SetEnd(v(*b)); line.SetLayer(pcb.Edge_Cuts)
        line.SetWidth(pcb.FromMM(.05)); board.Add(line)
    for i,(xx,yy) in enumerate([(54,49),(181,49),(54,176),(181,176)],1):
        hole=pcb.FootprintLoad(str(OUT/'lib/Altherma.pretty'),'M3')
        hole.SetReference(f'H{i}'); hole.SetPosition(v(xx,yy)); hole.Value().SetVisible(False)
        hole.Reference().SetPosition(v(xx,yy+(4 if yy<100 else -4)))
        hole.SetAttributes(hole.GetAttributes() | pcb.FP_BOARD_ONLY | pcb.FP_EXCLUDE_FROM_BOM | pcb.FP_EXCLUDE_FROM_POS_FILES)
        board.Add(hole)

    # Primary X10A domain is bounded on its right and bottom. No copper crosses
    # this exclusion, except inside the UART isolator U5.
    barriers=[[(80,45),(83,45),(83,67),(80,67)],
              [(80,67),(90.2,67),(90.2,70),(80,70)],
              [(87.8,70),(90.2,70),(90.2,82),(87.8,82)],
              [(50,82),(90.2,82),(90.2,85),(50,85)]]
    usb_barriers=[[(92.3,45),(95.3,45),(95.3,108.5),(92.3,108.5)],
                  [(109.5,45),(112.5,45),(112.5,108.5),(109.5,108.5)],
                  [(92.3,105.5),(112.5,105.5),(112.5,108.5),(92.3,108.5)]]
    for layer in [pcb.F_Cu,pcb.B_Cu]:
        for poly in barriers:
            polygon_zone(board,poly,layer,keepout=True)
        for poly in usb_barriers:
            polygon_zone(board,poly,layer,keepout=True)
        # Keep the raw P1/P2 conductors and their coupling capacitors off planes.
        raw=polygon_zone(board,[(55,86),(75,86),(75,118),(55,118)],layer,keepout=True)
        raw.SetDoNotAllowTracks(False)

    text(board,'ALTHERMA / ESP32-C6',133,118,1.8)
    text(board,'REV 0.6 — ENGINEERING DRAFT',133,121,1)
    text(board,'POWER: P1/P2 OR ISOLATED USB',131,125,.9)
    text(board,'X10A / ISOLATED',65,69,.8)
    text(board,'P1 / P2',58,105,.9)
    text(board,'DAIKIN POWER JP3',117,82,.8)
    text(board,'RESET',128,73,.8); text(board,'BOOT',140,69,.8)
    text(board,'USB ISOLATED',101,108.8,.8,pcb.B_SilkS)
    text(board,'TYPE-C 1.5A+',102,104,.8)
    text(board,'UART0',154,85.5,.8)
    text(board,'TEMP 1',150,66,.8); text(board,'TEMP 3',164,65,.8)
    text(board,'TEMP 5',176,66,.8)
    text(board,'TEMP 2',130,174,.8); text(board,'TEMP 4',150,174,.8)
    text(board,'PWM / GND',176,104,.8)
    text(board,'RELAY SUPPLY',175,137,.8)
    text(board,'PUMP RELAY',170,174,.8)
    text(board,'RELAY / SENSOR SIGNALS ONLY',122,177,.9)
    text(board,'X10A_GND ISOLATED',68,80,.8,pcb.B_SilkS)
    text(board,'VERIFY PINOUTS AND CURRENT BUDGET BEFORE USE',114,60,.8,pcb.Dwgs_User)
    interface_legends(board)
    from logo_footprint import add_logo
    add_logo(board)
    title=board.GetTitleBlock(); title.SetTitle('Altherma ESP32-C6 controller — engineering draft')
    title.SetRevision('0.6'); title.SetDate('2026-11-28')
    project_path=OUT/'altherma.kicad_pro'
    project=json.loads(project_path.read_text())
    rules=project['board'].setdefault('design_settings',{}).setdefault('rules',{})
    rules.update(min_clearance=.15,min_track_width=.15,min_connection=.15,
                 min_copper_edge_clearance=.5,min_through_hole_diameter=.3,
                 min_hole_clearance=.15,min_via_diameter=.6)
    project['net_settings']['classes'][0].update(clearance=.15,track_width=.2)
    # The isolated USB converter can draw about 1A. Keep its supply routes
    # wider than signal tracks; local pad neck-down is handled by the router.
    import copy
    classes=project['net_settings']['classes']
    power=next((c for c in classes if c['name']=='USB_Power'),None)
    if power is None:
        power=copy.deepcopy(classes[0]);power['name']='USB_Power';classes.append(power)
    power.update(clearance=.15,track_width=.65)
    patterns=project['net_settings'].setdefault('netclass_patterns',[])
    patterns[:]=[p for p in patterns if p.get('netclass')!='USB_Power']
    patterns.extend({'netclass':'USB_Power','pattern':aliases.get(name,name)} for name in USB_POWER_NETS)
    project['schematic']['top_level_sheets']=[{'filename':'altherma.kicad_sch','name':'altherma','uuid':uid('controller')}]
    from sexpr import parse, children, child, prop
    sheets=children(parse((OUT/'altherma.kicad_sch').read_text()), 'sheet')
    project['sheets']=[[uid('controller'),'altherma']]+[
        [child(sheet,'uuid')[1],prop(sheet,'Sheetname')[2]] for sheet in sheets]
    project_path.write_text(json.dumps(project,indent=2)+'\n')
    primary_names=[aliases[n] for n in ['X10A_5V','X10A_GND','DAIKIN_TX','DAIKIN_RX']]+['unconnected-(J2-Pin_4-Pad4)']
    primary='('+' || '.join("A.NetName == '"+n+"'" for n in primary_names)+')'
    other=primary.replace('A.NetName','B.NetName')
    host_aliases={actual for logical,actual in aliases.items() if logical.startswith('USB_H_')}
    host_names=[n for n in names if n in host_aliases or n.startswith('unconnected-(U11-')
                or n.startswith('unconnected-(U12-') or n.startswith('unconnected-(U13-')
                or n.startswith('unconnected-(J14-') or n=='unconnected-(U4-CTRL-Pad3)']
    usb='('+' || '.join("A.NetName == '"+n+"'" for n in host_names)+')'
    usb_other=usb.replace('A.NetName','B.NetName')
    (OUT/'altherma.kicad_dru').write_text('(version 1)\n(rule "X10A functional isolation"\n'
        f'  (condition "(({primary} && !{other}) || ({other} && !{primary})) && A.NetName != \'\' && B.NetName != \'\'")\n'
        '  (constraint clearance (min 3mm)))\n'
        '(rule "USB functional isolation"\n'
        f'  (condition "(({usb} && !{usb_other}) || ({usb_other} && !{usb})) && A.NetName != \'\' && B.NetName != \'\'")\n'
        '  (constraint clearance (min 3mm)))\n'
        '(rule "General hole clearance"\n'
        '  (condition "!(A.memberOfFootprint(\'J14\') && B.memberOfFootprint(\'J14\'))")\n'
        '  (constraint hole_clearance (min 0.25mm)))\n'
        '(rule "USB connector alignment holes"\n'
        '  (condition "A.memberOfFootprint(\'J14\') && B.memberOfFootprint(\'J14\')")\n'
        '  (constraint hole_clearance (min 0.15mm)))\n')
    from c6_routing import preroute
    preroute(board,aliases)
    pcb.SaveBoard(str(OUT/'altherma.kicad_pcb'),board)
    # Re-load the board with its project rules for the routing export.
    board=pcb.LoadBoard(str(OUT/'altherma.kicad_pcb'))
    pcb.ExportSpecctraDSN(board,str(OUT/'review/altherma.dsn'))
    # Standalone pcbnew does not load the project's netclass assignments.
    sync_dsn_netclasses(OUT/'review/altherma.dsn',aliases)
    print(f'Placed {len(parts)} components plus 4 mounting holes; exported DSN.')


if __name__=='__main__':
    main()
