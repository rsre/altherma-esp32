"""Pre-route native USB and the C6 regulator before general signal routing.

USB uses paired 0.20 mm tracks with a 0.16 mm edge gap on its main run.
The final fabrication stackup still needs a 90-ohm differential-impedance review.
"""
import pcbnew as pcb
from build_board import v


def preroute(board,aliases=None):
    aliases=aliases or {}
    def find_net(name):
        net=board.FindNet(aliases.get(name,name))
        if net is None: raise ValueError(f'Missing routing net {name}')
        return net
    def track(net,points,width=.2,layer=pcb.F_Cu):
        for a,b in zip(points,points[1:]):
            t=pcb.PCB_TRACK(board);t.SetStart(v(*a));t.SetEnd(v(*b))
            t.SetWidth(pcb.FromMM(width));t.SetLayer(layer);t.SetNet(find_net(net))
            t.SetLocked(True);board.Add(t)
    def via(net,x,y):
        t=pcb.PCB_VIA(board);t.SetPosition(v(x,y));t.SetViaType(pcb.VIATYPE_THROUGH)
        t.SetWidth(pcb.FromMM(.6));t.SetDrill(pcb.FromMM(.3))
        t.SetLayerPair(pcb.F_Cu,pcb.B_Cu);t.SetNet(find_net(net));t.SetLocked(True);board.Add(t)
    # Lock the connector-to-switch power trunk at 0.65mm. Allowing the
    # autorouter to neck this whole connection would leave a long thin feed.
    track('USB_H_VBUS',[(103.4,52.18),(103.4,53.3)],.65)
    via('USB_H_VBUS',103.4,53.3)
    track('USB_H_VBUS',[(103.4,53.3),(104.8,54.7),(104.8,75.0125),(101.8625,77.95)],.65,pcb.B_Cu)
    via('USB_H_VBUS',101.8625,77.95)
    track('USB_H_VBUS',[(101.8625,77.95),(101.8625,79.05)],.65)
    track('ESP_USB_DM',[(128.2,56.1),(128.2,56.8),(126.6,58.0875)])
    track('ESP_USB_DP',[(129,56.1),(129,57.4875),(129.6,58.0875)])
    track('+5V_MCU',[(125.55,92),(125.55,89.6),(126.85,88.3)],.65)
    track('+3V3',[(120.55,86),(120.55,88.8),(125,88.8),(125,86),(126.85,86),(133.15,86)],.8)
    track('+3V3',[(120.55,86),(119,86)],.8);via('+3V3',119,86)
    track('+3V3',[(119,86),(136,86),(136,48.8),(123.8,48.8)],.8,pcb.B_Cu)
    via('+3V3',123.8,48.8)
    track('+3V3',[(123.8,48.8),(123.1,48.8)],.25)
    track('+3V3',[(136,48.8),(136.8,48.8),(136.8,47.5)],.4,pcb.B_Cu)
    via('+3V3',136.8,47.5)
    track('+3V3',[(136.8,47.5),(138.05,47.5),(138.05,51)],.25)
    # Controller-side paired USB segment, kept outside the computer domain.
    for net,x,y in [('USB_CTRL_DM',123.5,75),('USB_CTRL_DP',124.26,78.5)]:
        track(net,[(121.9125,y),(x,y)]);via(net,x,y)
    track('USB_CTRL_DM',[(123.5,75),(123.5,62),(124.5,61),(126.6,61),(126.6,60.6)],layer=pcb.B_Cu)
    track('USB_CTRL_DP',[(124.26,78.5),(124.26,74.6),(123.86,74.2),(123.86,62.1491),(124.6491,61.36),(129.6,61.36),(129.6,60.6)],layer=pcb.B_Cu)
    for net,x in [('USB_CTRL_DM',126.6),('USB_CTRL_DP',129.6)]:
        via(net,x,60.6);track(net,[(x,60.6),(x,59.9125)])
    track('USB_ISO_DM',[(116.9,71.905),(118.6,71.905),(120.0875,73.3925),(120.0875,75)])
    track('USB_ISO_DP',[(116.9,73.175),(118.2,73.175),(119.2,74.175),(119.2,77.6125),(120.0875,78.5)])
    # Upstream host segment and reversible connector contact fanouts.
    track('USB_H_DM',[(101.95,58.6375),(101.95,59.2),(100,61.15),(100,71.9125),(101.0875,73)])
    track('USB_H_DP',[(100.05,58.6375),(100.05,59.5),(99.64,59.91),(99.64,75.0525),(101.0875,76.5)])
    track('USB_H_UP_DM',[(102.9125,73),(104.0075,71.905),(106.1,71.905)])
    track('USB_H_UP_DP',[(102.9125,76.5),(104.2,75.2125),(104.2,73.175),(106.1,73.175)])
    for net,x in [('USB_H_DM',101.95),('USB_H_DP',100.05)]:
        track(net,[(x,56.3625),(x,58.6375)])
    track('USB_H_DM',[(100.75,52.18),(100.75,53),(100.45,53.3),(100.45,54.4)])
    via('USB_H_DM',100.45,54.4);via('USB_H_DM',101.95,55.9)
    track('USB_H_DM',[(100.45,54.4),(101.95,55.9)],layer=pcb.B_Cu)
    track('USB_H_DM',[(101.95,55.9),(101.95,56.3625)])
    track('USB_H_DM',[(101.75,52.18),(101.75,52.9),(102.35,53.5),(102.35,54.5),(101.95,54.9),(101.95,56.3625)])
    track('USB_H_DP',[(101.25,52.18),(101.25,53.3),(101.55,53.6)])
    via('USB_H_DP',101.55,53.6);via('USB_H_DP',100.05,55.35)
    track('USB_H_DP',[(101.55,53.6),(99.4,53.6),(99.4,54.7),(100.05,55.35)],layer=pcb.B_Cu)
    track('USB_H_DP',[(100.05,55.35),(100.05,56.3625)])
    track('USB_H_DP',[(100.25,52.18),(100.25,53),(99.85,53.4),(99.65,54.4),(100.05,55.2),(100.05,56.3625)])
