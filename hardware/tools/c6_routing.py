"""Pre-route the C6 controller supply before general signal routing."""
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
    track('+5V_MCU',[(125.55,92),(125.55,89.6),(126.85,88.3)],.65)
    track('+3V3',[(120.55,86),(120.55,88.8),(125,88.8),(125,86),(126.85,86),(133.15,86)],.8)
    track('+3V3',[(120.55,86),(119,86)],.8);via('+3V3',119,86)
    track('+3V3',[(119,86),(136,86),(136,48.8),(123.8,48.8)],.8,pcb.B_Cu)
    via('+3V3',123.8,48.8)
    track('+3V3',[(123.8,48.8),(123.1,48.8)],.25)
    track('+3V3',[(136,48.8),(136.8,48.8),(136.8,47.5)],.4,pcb.B_Cu)
    via('+3V3',136.8,47.5)
    track('+3V3',[(136.8,47.5),(138.05,47.5),(138.05,51)],.25)
