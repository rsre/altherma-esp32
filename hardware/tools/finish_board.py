#!/usr/bin/env python3
"""Import an optional routing session and add ground pours and EP vias.

Run with KiCad's Python after build_board.py and routing. This edits the PCB.
Always run KiCad DRC, zone refill and schematic parity afterwards.
"""
import argparse
import json
from pathlib import Path
import pcbnew as pcb
from build_board import OUT, polygon_zone, v


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--session',type=Path)
    args=parser.parse_args()
    from circuit_nets import verified_netlist
    aliases,_=verified_netlist(json.loads((OUT/'design.json').read_text()),OUT/'review/netlist.xml')
    filename=OUT/'altherma.kicad_pcb'
    board=pcb.LoadBoard(str(filename))
    if args.session and not pcb.ImportSpecctraSES(board,str(args.session.resolve())):
        raise RuntimeError('Routing session import failed')
    if any(not z.GetIsRuleArea() for z in board.Zones()):
        raise RuntimeError('Board already has pours; do not add them twice')
    ground=board.FindNet('GND')
    primary=board.FindNet(aliases['X10A_GND'])
    mainpoly=[(50.5,85.5),(92.3,85.5),(92.3,108.5),(113,108.5),
              (113,45.5),(184.5,45.5),(184.5,179.5),(50.5,179.5)]
    primarypoly=[(50.5,45.5),(79.5,45.5),(79.5,70.5),(84.8,70.5),(84.8,81.5),(50.5,81.5)]
    usbpoly=[(95.3,45.5),(109.3,45.5),(109.3,103.5),(95.3,103.5)]
    for layer in [pcb.F_Cu,pcb.B_Cu]:
        polygon_zone(board,mainpoly,layer,ground)
        polygon_zone(board,primarypoly,layer,primary)
        polygon_zone(board,usbpoly,layer,board.FindNet(aliases['USB_H_GND']))
    # Copper spreader on the LDO's +3V3 output tab, above the ground pours.
    sink=polygon_zone(board,[(127.5,81),(136,81),(136,90),(127.5,90)],
                      pcb.F_Cu,board.FindNet('+3V3'))
    sink.SetAssignedPriority(1); sink.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    # C21 lies beside the isolation exclusion; use a solid primary-ground
    # connection rather than leaving a single narrow thermal spoke.
    for footprint in board.GetFootprints():
        if footprint.GetReference()=='C21':
            footprint.FindPadByNumber('2').SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
        if footprint.GetReference()=='J2':
            # Adjacent primary supply/signal pads can leave the bottom
            # thermal island detached; join the through-hole ground solidly.
            footprint.FindPadByNumber('5').SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
        if footprint.GetReference()=='J3':
            # The sensor connector sits beside the long 3V3 feed; a solid
            # join keeps its bottom ground land attached to the main plane.
            footprint.FindPadByNumber('3').SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
        if footprint.GetReference()=='U4':
            # Keep the converter's high-current ground returns solid. Narrow
            # thermal islands can otherwise be cut off by nearby routing.
            for number in ['1','7']:
                footprint.FindPadByNumber(number).SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
        # The C6 perimeter ground lands are small; join them directly to the
        # plane instead of forcing two thermal spokes between signal traces.
        if footprint.GetReference()=='U1':
            for pad in footprint.Pads():
                if pad.GetNetname()=='GND':
                    pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    pcb.ZONE_FILLER(board).Fill(board.Zones())
    pcb.SaveBoard(str(filename),board)
    print('Added separate ground pours; exposed-pad ground vias were placed before routing.')


if __name__=='__main__':
    main()
