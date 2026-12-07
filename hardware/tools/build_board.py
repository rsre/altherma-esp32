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
from footprint_references import apply_to_board as style_reference

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT/'hardware/altherma'
POWER_NETS = ['+3V3_BUCK', '+3V3', 'HBS_VRAW', 'HBS_VCC']
POWER_TRACK_WIDTH = .635  # 25 mil main supply routing
P1P2_INPUT_NETS = ['P1', 'P2', 'BUS_POS', 'BUS_NEG', 'HBS_HP',
                   'HBS_AC_A', 'HBS_AC_B', 'HBS_AIO', 'HBS_BIO', 'HBS_TERM']


def sync_dsn_netclasses(path,aliases=None):
    """Carry project supply/input widths into standalone pcbnew's routing export."""
    import copy
    import re
    from sexpr import Atom, parse, dump, child
    aliases=aliases or {}
    power_nets=[aliases.get(name,name) for name in POWER_NETS]
    input_nets=[aliases.get(name,name) for name in P1P2_INPUT_NETS]
    source=path.read_text().replace('(clearance 200)', '(clearance 150)')
    # KiCad may export explicit classes after a board has been saved by the
    # GUI/DRC; a fresh standalone board can put everything in kicad_default.
    # Normalize both forms without duplicate class membership.
    spans=[]
    for match in re.finditer(r'(?m)^[ \t]*\(class\s',source):
        start=source.index('(',match.start());depth=0
        for token in re.finditer(r'"(?:\\.|[^"\\])*"|[()]',source[start:]):
            if token.group()=='(':depth+=1
            elif token.group()==')':
                depth-=1
                if depth==0:
                    end=start+token.end();break
        spans.append((start,end,parse(source[start:end])))
    groups=[('Power',power_nets,round(POWER_TRACK_WIDTH*1000),150),
            ('P1P2',input_nets,round(POWER_TRACK_WIDTH*1000),150)]
    assigned={n for _,names,_,_ in groups for n in names}
    original=next(n for _,_,n in spans if n[1]=='kicad_default')
    members={n for _,_,c in spans for n in c[2:] if not isinstance(n,list)}
    assert assigned.issubset(members)
    normalized={'kicad_default',*[name for name,_,_,_ in groups]}
    retained={n for _,_,c in spans if c[1] not in normalized for n in c[2:] if not isinstance(n,list)}
    default=[Atom('class'),original[1]]+sorted(members-assigned-retained)
    default.extend(copy.deepcopy(n) for n in original if isinstance(n,list))
    classes=[default]
    for name,names,width,clearance in groups:
        group=[Atom('class'),name]+names
        group.extend(copy.deepcopy(n) for n in original if isinstance(n,list))
        child(child(group,'rule'),'width')[1]=Atom(str(width))
        child(child(group,'rule'),'clearance')[1]=Atom(str(clearance))
        classes.append(group)
    for start,end,node in reversed(spans):
        if node[1] in normalized:
            replacement='\n    '.join(dump(n) for n in classes) if node[1]=='kicad_default' else ''
            source=source[:start]+replacement+source[end:]
    path.write_text("\n".join(line.rstrip() for line in source.splitlines())+"\n")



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
    import xml.etree.ElementTree as ET
    from sexpr import parse, child
    root_uuid=child(parse((OUT/'altherma.kicad_sch').read_text()),'uuid')[1]
    components={c.get('ref'):c for c in ET.parse(OUT/'review/netlist.xml').getroot().find('components')}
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
        fp_name=part['footprint']
        library,name=fp_name.split(':',1) if ':' in fp_name else ('Altherma',fp_name)
        if library=='Altherma':
            library_path=OUT/'lib/Altherma.pretty'
        else:
            from build_design import KICAD
            library_path=KICAD/f'footprints/{library}.pretty'
        fp=pcb.FootprintLoad(str(library_path),name)
        if not fp:
            raise RuntimeError('Cannot load '+part['footprint'])
        fp.SetReference(part['ref']); fp.SetValue(part['value'])
        fp.SetField('Datasheet',part['datasheet'])
        for field,key in [('Manufacturer','manufacturer'),('MPN','mpn'),('LCSC','lcsc'),('LCSC URL','url')]:
            if key in part: fp.SetField(field,part[key])
        fp.SetFPID(pcb.LIB_ID(library,name))
        path=pcb.KIID_PATH()
        # Path links a board footprint to the exact hierarchical schematic instance.
        hierarchy=components[part['ref']].find('sheetpath').get('tstamps').strip('/')
        for id_ in [root_uuid]+([n for n in hierarchy.split('/') if n])+[part['uuid']]:
            path.push_back(pcb.KIID(id_))
        fp.SetPath(path)
        fp.SetUuid(pcb.KIID(part['uuid']))
        fp.SetPosition(v(part['x'],part['y']))
        fp.SetOrientationDegrees(part['angle'])
        if part.get('side')=='B.Cu':
            fp.Flip(fp.GetPosition(),False)
        fp.Reference().SetTextSize(v(.8,.8)); fp.Reference().SetTextThickness(pcb.FromMM(.12))
        style_reference(fp)
        for field in fp.GetFields():
            if field.GetName() in ['Manufacturer','MPN','LCSC','LCSC URL']:
                field.SetVisible(False)
        fp.Value().SetVisible(False)
        if part['ref'] in ['C14']:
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
        style_reference(hole)
        hole.SetAttributes(hole.GetAttributes() | pcb.FP_BOARD_ONLY | pcb.FP_EXCLUDE_FROM_BOM | pcb.FP_EXCLUDE_FROM_POS_FILES)
        board.Add(hole)

    # Primary X10A domain is bounded on its right and bottom. No copper crosses
    # this exclusion, except inside the UART isolator U4.
    barriers=[[(80,45),(83,45),(83,67),(80,67)],
              [(80,67),(90.2,67),(90.2,70),(80,70)],
              [(87.8,70),(90.2,70),(90.2,82),(87.8,82)],
              [(50,82),(90.2,82),(90.2,85),(50,85)]]
    for layer in [pcb.F_Cu,pcb.B_Cu]:
        for poly in barriers:
            polygon_zone(board,poly,layer,keepout=True)
        # Keep the raw P1/P2 conductors and their coupling capacitors off planes.
        raw=polygon_zone(board,[(55,86),(75,86),(75,118),(55,118)],layer,keepout=True)
        raw.SetDoNotAllowTracks(False)

    text(board,'ALTHERMA / ESP32-C6',133,118,1.8)
    text(board,'REV 0.6 — ENGINEERING DRAFT',133,121,1)
    text(board,'POWER: P1/P2',131,125,.9)
    text(board,'X10A / ISOLATED',65,69,.8)
    text(board,'P1 / P2',58,105,.9)
    text(board,'DAIKIN POWER JP1',117,82,.8)
    text(board,'RESET',128,73,.8); text(board,'BOOT',140,69,.8)
    text(board,'UART0',154,85.5,.8)
    text(board,'X10A_GND ISOLATED',68,80,.8,pcb.B_SilkS)
    text(board,'VERIFY PINOUTS AND CURRENT BUDGET BEFORE USE',114,60,.8,pcb.Dwgs_User)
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
    # Keep controller supply routes wider than signal tracks.
    import copy
    classes=project['net_settings']['classes']
    power=next((c for c in classes if c['name']=='Power'),None)
    if power is None:
        power=copy.deepcopy(classes[0]);power['name']='Power';classes.append(power)
    power.update(clearance=.15,track_width=POWER_TRACK_WIDTH,
                 via_diameter=1.0,via_drill=.65,priority=0)
    patterns=project['net_settings'].setdefault('netclass_patterns',[])
    patterns[:]=[p for p in patterns if p.get('netclass')!='Power']
    patterns.extend({'netclass':'Power','pattern':aliases.get(name,name)} for name in POWER_NETS)
    inputs=next((c for c in classes if c['name']=='P1P2'),None)
    if inputs is None:
        inputs=copy.deepcopy(classes[0]);inputs['name']='P1P2';classes.append(inputs)
    inputs.update(clearance=.15,track_width=POWER_TRACK_WIDTH,
                  via_diameter=.6,via_drill=.3,priority=0)
    patterns[:]=[p for p in patterns if p.get('netclass')!='P1P2']
    patterns.extend({'netclass':'P1P2','pattern':aliases.get(name,name)} for name in P1P2_INPUT_NETS)
    project['schematic']['top_level_sheets']=[{'filename':'altherma.kicad_sch','name':'altherma','uuid':root_uuid}]
    from sexpr import parse, children, child, prop
    sheets=children(parse((OUT/'altherma.kicad_sch').read_text()), 'sheet')
    project['sheets']=[[root_uuid,'altherma']]+[
        [child(sheet,'uuid')[1],prop(sheet,'Sheetname')[2]] for sheet in sheets]
    project_path.write_text(json.dumps(project,indent=2)+'\n')
    primary_names=[aliases[n] for n in ['X10A_5V','X10A_GND','DAIKIN_TX','DAIKIN_RX']]+['unconnected-(J2-Pin_4-Pad4)']
    primary='('+' || '.join("A.NetName == '"+n+"'" for n in primary_names)+')'
    other=primary.replace('A.NetName','B.NetName')
    (OUT/'altherma.kicad_dru').write_text('(version 1)\n(rule "X10A functional isolation"\n'
        f'  (condition "(({primary} && !{other}) || ({other} && !{primary})) && A.NetName != \'\' && B.NetName != \'\'")\n'
        '  (constraint clearance (min 1.5mm)))\n'
        '(rule "General hole clearance"\n'
        '  (constraint hole_clearance (min 0.25mm)))\n')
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
