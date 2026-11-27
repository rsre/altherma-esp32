"""Pre-route native USB and the C6 regulator before general signal routing.

USB uses paired 0.20 mm tracks with a 0.16 mm edge gap on its main run.
The final fabrication stackup still needs a 90-ohm differential-impedance review.
"""
import pcbnew as pcb
from build_board import v


def preroute(board):
    def track(net,points,width=.2,layer=pcb.F_Cu):
        for a,b in zip(points,points[1:]):
            t=pcb.PCB_TRACK(board);t.SetStart(v(*a));t.SetEnd(v(*b))
            t.SetWidth(pcb.FromMM(width));t.SetLayer(layer);t.SetNet(board.FindNet(net))
            t.SetLocked(True);board.Add(t)
    def via(net,x,y):
        t=pcb.PCB_VIA(board);t.SetPosition(v(x,y));t.SetViaType(pcb.VIATYPE_THROUGH)
        t.SetWidth(pcb.FromMM(.6));t.SetDrill(pcb.FromMM(.3))
        t.SetLayerPair(pcb.F_Cu,pcb.B_Cu);t.SetNet(board.FindNet(net));t.SetLocked(True);board.Add(t)
    track('ESP_USB_DM',[(119.2,56.1),(119.2,56.8),(117.6,58.0875)])
    track('ESP_USB_DP',[(120,56.1),(120,57.4875),(120.6,58.0875)])
    track('USB_DM',[(117.6,59.9125),(117.6,62.2),(118.6,63.2),(147.8,63.2),(151.95,59.05),(151.95,58.6375)])
    track('USB_DP',[(120.6,59.9125),(120.6,61.84),(121.6,62.84),(147.6509,62.84),(150.05,60.4409),(150.05,58.6375)])
    for net,x in [('USB_DM',151.95),('USB_DP',150.05)]:
        track(net,[(x,56.3625),(x,58.6375)])
    # Single-row SMT contacts; cross one branch of each reversible data pair
    # on the bottom layer, then join at the connector-side ESD pads.
    track('USB_DM',[(150.75,52.18),(150.75,53.0),(150.45,53.3),(150.45,54.4)])
    via('USB_DM',150.45,54.4);via('USB_DM',151.95,55.9)
    track('USB_DM',[(150.45,54.4),(151.95,55.9)],layer=pcb.B_Cu)
    track('USB_DM',[(151.95,55.9),(151.95,56.3625)])
    track('USB_DM',[(151.75,52.18),(151.75,52.9),(152.35,53.5),(152.35,54.5),(151.95,54.9),(151.95,56.3625)])
    track('USB_DP',[(151.25,52.18),(151.25,53.3),(151.55,53.6)])
    via('USB_DP',151.55,53.6);via('USB_DP',150.05,55.35)
    track('USB_DP',[(151.55,53.6),(149.4,53.6),(149.4,54.7),(150.05,55.35)],layer=pcb.B_Cu)
    track('USB_DP',[(150.05,55.35),(150.05,56.3625)])
    track('USB_DP',[(150.25,52.18),(150.25,53.0),(149.85,53.4),(149.65,54.4),(150.05,55.2),(150.05,56.3625)])
    track('+5V_MCU',[(125.55,92),(125.55,89.6),(126.85,88.3)],.65)
    track('+3V3',[(121.05,86),(121.05,84.5),(124,84.5),(125.5,86),(126.85,86),(133.15,86)],.8)
    track('+3V3',[(121.05,86),(119,86)],.8);via('+3V3',119,86)
    track('+3V3',[(119,86),(105,86),(105,48.8),(109.5,48.8)],.8,pcb.B_Cu)
    via('+3V3',109.5,48.8)
    track('+3V3',[(109.5,48.8),(110.15,49),(110.15,47.5),(113.1,47.5),(113.1,48.8),(114.1,48.8)],.25)
