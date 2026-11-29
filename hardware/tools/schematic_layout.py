"""Readable schematic layout; board placement and circuit definitions stay separate.

All dimensions are millimetres on KiCad's 1.27 mm schematic grid. Wires are
split at real junctions. Labels are reserved for page/logical-block boundaries.
"""
import copy
import json
import math
from collections import defaultdict

from sexpr import Atom as A, child, children, parse, prop


def point(x,y):
    return round(x,4),round(y,4)


def on(p,a,b):
    return (a[0]==b[0]==p[0] and min(a[1],b[1])<=p[1]<=max(a[1],b[1])) or (
        a[1]==b[1]==p[1] and min(a[0],b[0])<=p[0]<=max(a[0],b[0]))


class Layout:
    def __init__(self,sheet,symbols,labelled_nets):
        from build_design import uid, effects
        self.sheet,self.symbols=sheet,symbols
        self.uid,self.effects=uid,effects
        self.items=[]; self.pins={}; self.placed=set(); self.lines=[]; self.tags=[]
        self.labelled_nets=set(labelled_nets)

    def place(self,ref,x,y,angle=0,mirror=None):
        record=self.sheet.components[ref]
        item=copy.deepcopy(record['item'])
        item=[n for n in item if not (isinstance(n,list) and n and n[0]=='mirror')]
        child(item,'at')[1:]=[A(str(x)),A(str(y)),A(str(angle))]
        if mirror: item.append([A('mirror'),A(mirror)])
        self.placed.add(ref)
        symbol=self.symbols[record['symbol']]
        pins=[p for g in children(symbol,'symbol') for p in children(g,'pin')]
        cc,ss=round(math.cos(math.radians(angle))),round(math.sin(math.radians(angle)))
        for pin in pins:
            px,py,d=map(float,child(pin,'at')[1:])
            dx,dy=math.cos(math.radians(d)),math.sin(math.radians(d))
            if mirror=='y': px=-px; dx=-dx
            if mirror=='x': py=-py; dy=-dy
            number=child(pin,'number')[1]
            pos=point(x+cc*px-ss*py,y-ss*px-cc*py)
            direction=round(math.degrees(math.atan2(ss*dx+cc*dy,cc*dx-ss*dy)))%360
            self.pins[ref+'.'+number]=(pos,direction,record['nets'].get(number))
        top=min(self.pins[ref+'.'+child(p,'number')[1]][0][1] for p in pins)
        if len(pins)>5 or record['symbol']=='LVC1G126':
            fields=[('Reference',x,top-6.35),('Value',x,top-3.81)]
        elif record['symbol'] in ['R','C','CP','L'] and angle in [90,270]:
            fields=[('Reference',x,y-5.08),('Value',x,y-2.54)]
        elif record['symbol'] in ['D','TVS'] and angle in [0,180]:
            fields=[('Reference',x,y-5.08),('Value',x,y-2.54)]
        elif record['symbol'].startswith('J') or record['symbol']=='NPN':
            fields=[('Reference',x+6.35,y-1.27),('Value',x+6.35,y+1.27)]
        else:
            fields=[('Reference',x+5.08,y-1.27),('Value',x+5.08,y+1.27)]
        for name,fx,fy in fields:
            field=prop(item,name)
            field[3]=parse(f'(at {fx} {fy} {90 if angle in [90,270] else 0})')
            field[-1]=parse(self.effects(1,'(justify left)' if len(pins)<=5 and angle not in [90,270] else ''))
        self.items.append(item)
        return item

    def p(self,pin): return self.pins[pin][0]
    def net(self,pin): return self.pins[pin][2]

    def wire(self,net,*pts):
        pts=[point(*p) for p in pts]
        for a,b in zip(pts,pts[1:]):
            if a==b: continue
            if a[0]!=b[0] and a[1]!=b[1]:
                raise ValueError(f'Diagonal schematic wire {net}: {a} -> {b}')
            self.lines.append((net,a,b))

    def join(self,a,b,*via):
        if self.net(a)!=self.net(b): raise ValueError(f'Different nets: {a}, {b}')
        self.wire(self.net(a),self.p(a),*via,self.p(b))

    def tag(self,net,x,y,angle=0):
        if net in self.labelled_nets:
            self.tags.append((net,point(x,y),angle))

    def note(self,text,x,y,size=1.27):
        self.items.append(parse(f'(text {json.dumps(text)} (at {x} {y} 0) '
            f'{self.effects(size,"(justify left)")} (uuid "{self.uid(self.sheet.name+text+str(x)+str(y))}"))'))

    def finish(self):
        if self.placed!=set(self.sheet.components):
            raise ValueError(f'{self.sheet.name}: unplaced {set(self.sheet.components)-self.placed}')
        # Pins which are not part of a drawn local circuit keep an explicit port.
        for name,(pos,d,net) in self.pins.items():
            if net is None:
                self.items.append(parse(f'(no_connect (at {pos[0]} {pos[1]}) (uuid "{self.uid(name+":nc")}"))'))
            elif not any(n==net and on(pos,a,b) for n,a,b in self.lines):
                if net not in self.labelled_nets:
                    raise ValueError(f'{self.sheet.name}: wire internal pin {name} ({net}) directly')
                dx,dy={0:(-5.08,0),180:(5.08,0),90:(0,5.08),270:(0,-5.08)}[d]
                end=point(pos[0]+dx,pos[1]+dy)
                self.wire(net,pos,end); self.tag(net,*end,d)

        # Name only groups which connect distinct logical blocks or pages.
        groups=[]
        for net,a,b in self.lines:
            hits=[g for g in groups if g['net']==net and any(
                on(a,c,d) or on(b,c,d) or on(c,a,b) or on(d,a,b)
                for c,d in g['lines'])]
            if not hits: groups.append(dict(net=net,lines=[(a,b)]))
            else:
                hits[0]['lines'].append((a,b))
                for g in hits[1:]: hits[0]['lines'].extend(g['lines']); groups.remove(g)
        for g in groups:
            if g['net'] not in self.labelled_nets: continue
            if any(net==g['net'] and any(on(pos,a,b) for a,b in g['lines']) for net,pos,_ in self.tags): continue
            # Short branches place names between wires, away from IC bodies
            # and passive fields. Dense signal banks use half a grid pitch.
            horizontal=[(a,b) for a,b in g['lines'] if a[1]==b[1] and abs(a[0]-b[0])>=7.62]
            if horizontal:
                a,b=max(horizontal,key=lambda ab: abs(ab[0][0]-ab[1][0]))
                middle=round((a[0]+b[0])/2/1.27)*1.27
                found=False
                for shift in [0,-1.27,1.27,-2.54,2.54,-3.81,3.81]:
                    pos=point(middle+shift,a[1])
                    if not on(pos,a,b) or any(n!=g['net'] and on(pos,c,d) for n,c,d in self.lines): continue
                    for offset in [1.27,-1.27]:
                        end=point(pos[0],pos[1]+offset)
                        if not any(n!=g['net'] and on(end,c,d) for n,c,d in self.lines):
                            self.wire(g['net'],pos,end); self.tag(g['net'],*end,0)
                            found=True; break
                    if found: break
                if not found: raise ValueError(f'No clear label position on {g["net"]}')
            else:
                a,b=max(g['lines'],key=lambda ab: abs(ab[0][0]-ab[1][0])+abs(ab[0][1]-ab[1][1]))
                self.tag(g['net'],*min(a,b),0)

        # Normalize T connections and place dots only on true branches. A wire
        # crossing with no dot does not join different nets.
        segments=set()
        for net,a,b in self.lines:
            split={a,b}
            for other,c,d in self.lines:
                if other!=net: continue
                for p in [c,d]:
                    if on(p,a,b): split.add(p)
                if a[0]==b[0] and c[1]==d[1]:
                    p=point(a[0],c[1])
                    if on(p,a,b) and on(p,c,d): split.add(p)
                if a[1]==b[1] and c[0]==d[0]:
                    p=point(c[0],a[1])
                    if on(p,a,b) and on(p,c,d): split.add(p)
            split.update(pos for name,(pos,_,n) in self.pins.items() if n==net and on(pos,a,b))
            split.update(pos for n,pos,_ in self.tags if n==net and on(pos,a,b))
            ordered=sorted(split)
            for c,d in zip(ordered,ordered[1:]): segments.add((net,c,d))
        degree=defaultdict(int)
        for net,a,b in sorted(segments):
            degree[(net,a)]+=1; degree[(net,b)]+=1
            self.items.append(parse(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) '
                f'(stroke (width 0) (type default)) (uuid "{self.uid(self.sheet.name+net+str(a)+str(b))}"))'))
        for (net,pos),count in degree.items():
            if count>=3:
                self.items.append(parse(f'(junction (at {pos[0]} {pos[1]}) (diameter 0) (color 0 0 0 0) '
                    f'(uuid "{self.uid(self.sheet.name+net+str(pos)+":junction")}"))'))
        for i,(net,pos,angle) in enumerate(self.tags):
            self.items.append(parse(f'(global_label "{net}" (shape input) (at {pos[0]} {pos[1]} {angle}) '
                f'{self.effects(.9,"(justify left)" if angle==180 else "(justify right)")} '
                f'(uuid "{self.uid(self.sheet.name+net+str(pos)+str(i))}") '
                f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {pos[0]} {pos[1]} {angle}) '
                f'{self.effects(.8,"(hide yes)")}))'))
        from schematic_power import ground_symbols, GROUND_NAMES
        self.items,count=ground_symbols(self.items,self.sheet.name,self.sheet.uuid,self.uid('controller'))
        if count:
            self.sheet.used.update(str(child(n,'lib_id')[1]).split(':')[-1]
                for n in self.items if n[0]=='symbol' and
                str(child(n,'lib_id')[1]).split(':')[-1] in GROUND_NAMES)
        self.sheet.items=self.items


def controller(l):
    from c6_controller import layout
    layout(l)


def relay_channel(l,ox,index):
    q=f'Q{index+1}'; rb=f'R{40+3*index}'; rd=f'R{41+3*index}'; rp=f'R{42+3*index}'; j=f'J{index+7}'
    l.place(q,ox+35.56,99.06); l.place(rb,ox+12.7,99.06,90)
    l.place(rd,ox+25.4,116.84); l.place(rp,ox+50.8,68.58)
    l.place(j,ox+71.12,81.28)
    l.join(rb+'.2',q+'.1')
    l.join(rd+'.1',q+'.1',(ox+25.4,99.06))
    l.join(q+'.3',j+'.2',(ox+38.1,81.28))
    l.join(rp+'.2',j+'.2',(ox+50.8,81.28))
    l.join(rp+'.1',j+'.1',(ox+50.8,58.42),(ox+60.96,58.42),(ox+60.96,78.74))
    l.join(q+'.2',rd+'.2',(ox+38.1,130.81),(ox+25.4,130.81))
    l.join(j+'.3',rd+'.2',(ox+60.96,83.82),(ox+60.96,130.81),(ox+25.4,130.81))
    l.tag('VRELAY_EXT',ox+50.8,58.42)
    l.tag('GND',ox+25.4,130.81)
    l.tag(f'BASE_{index+1}',ox+25.4,113.03)
    l.tag(f'CTRL_{index+1}',ox+38.1,86.36)


def io(l):
    l.note('PUMP RELAY CONTROL — one active-low input sink',22.86,20.32,2)
    l.note('External relay power enters J11. J10 carries VRELAY_EXT / CTRL / GND; no relay coils or mains wiring.',22.86,31.75)
    l.note('Pump relay (ESP32 GPIO22)',22.86,45.72,1.5)
    relay_channel(l,22.86,3)
    l.note('RELAY SUPPLY',25.4,166.37,1.5)
    l.place('J11',60.96,195.58)
    l.note('Separately powered pump relay module.\nLogic high turns the sink ON.',25.4,220.98)
    l.note('PUMP PWM — external pull-up',114.3,166.37,1.5)
    l.place('Q5',160.02,208.28); l.place('R52',129.54,208.28,90)
    l.place('R53',147.32,228.6); l.place('J12',210.82,195.58)
    l.join('R52.2','Q5.1'); l.join('R53.1','Q5.1',(147.32,208.28))
    l.join('Q5.3','J12.1',(162.56,195.58))
    l.join('Q5.2','R53.2',(162.56,243.84),(147.32,243.84))
    l.join('J12.2','R53.2',(200.66,198.12),(200.66,243.84),(147.32,243.84))
    l.tag('GND',147.32,243.84); l.tag('PWM_BASE',147.32,220.98)
    l.tag('PWM_OC',162.56,198.12)
    l.note('Inverted PWM; external pull-up <=24V, sink <=10mA.\nConfirm pump frequency, polarity and stop duty.',114.3,260.35,1.0)
    l.note('FIVE DS18B20 SENSORS — shared powered 1-Wire bus / GPIO20',119.38,45.72,1.5)
    l.place('R60',119.38,91.44)
    l.wire('+3V3',(119.38,58.42),(349.25,58.42))
    l.wire('+3V3',l.p('R60.1'),(119.38,58.42)); l.tag('+3V3',119.38,58.42)
    l.wire('ONEWIRE',l.p('R60.2'),(119.38,142.24),(323.85,142.24))
    for i,(j,jx,jy) in enumerate([('J3',180.34,83.82),('J4',269.24,83.82),('J5',359.41,83.82),
                                 ('J6',224.79,119.38),('J7',314.96,119.38)]):
        r=f'R{i+61}'
        l.place(j,jx,jy); l.place(r,jx-22.86,jy,90)
        l.join(r+'.2',j+'.2')
        l.wire('ONEWIRE',l.p(r+'.1'),(jx-35.56,jy),(jx-35.56,142.24))
        l.wire('+3V3',l.p(j+'.1'),(jx-10.16,jy-2.54),(jx-10.16,58.42))
        l.wire('GND',l.p(j+'.3'),(jx-10.16,jy+2.54),(jx-10.16,154.94))
    l.wire('GND',(170.18,154.94),(349.25,154.94))
    l.tag('ONEWIRE',119.38,142.24); l.tag('GND',170.18,154.94)
    l.note('Powered sensors; identify each by ROM address. No parasite power.',22.86,273.05,1.0)


def x10a(l):
    l.note('X10A — isolated UART; no controller power feed',25.4,20.32,2)
    l.note('Carrier J2 pin order: +5V / Daikin TX / Daikin RX / NC / X10A GND. Verify the cable mating orientation.',25.4,31.75)
    l.place('J2',40.64,106.68,mirror='y')
    l.place('C20',101.6,66.04)
    l.join('J2.1','C20.1',(81.28,101.6),(81.28,55.88),(101.6,55.88))
    l.join('J2.5','C20.2',(71.12,111.76),(71.12,91.44),(101.6,91.44))
    l.tag('X10A_5V',101.6,55.88); l.tag('X10A_GND',101.6,91.44)
    l.place('#FLG05',119.38,55.88); l.join('#FLG05.1','C20.1',(119.38,55.88),(101.6,55.88))
    l.place('#FLG06',119.38,91.44); l.join('#FLG06.1','C20.2',(101.6,91.44))
    l.place('U5',180.34,175.26)
    l.place('R20',139.7,139.7); l.place('C21',111.76,175.26)
    l.place('R21',220.98,139.7); l.place('C23',246.38,175.26)
    l.join('J2.2','U5.3',(91.44,104.14),(91.44,175.26))
    l.join('J2.3','U5.2',(81.28,106.68),(81.28,160.02),(160.02,160.02),(160.02,172.72))
    l.join('R20.2','U5.3',(139.7,175.26))
    l.join('R21.2','U5.7',(220.98,172.72))
    l.join('C21.1','U5.1',(111.76,157.48),(165.1,157.48),(165.1,170.18))
    l.join('R20.1','C21.1',(139.7,127),(111.76,127))
    l.join('C21.2','U5.4',(111.76,200.66),(160.02,200.66),(160.02,177.8))
    l.join('C20.1','C21.1',(101.6,55.88),(127,55.88),(127,116.84),(111.76,116.84))
    l.join('C20.2','C21.2',(101.6,91.44),(96.52,91.44),(96.52,200.66),(111.76,200.66))
    l.items.append(parse(f'(label "X10A_GND" (at 96.52 200.66 0) '
        f'{l.effects(1,"(justify left bottom)")} (uuid "{l.uid("x10a:ground-name")}"))'))
    l.join('C23.1','U5.8',(246.38,157.48),(200.66,157.48),(200.66,170.18))
    l.join('R21.1','C23.1',(220.98,127),(246.38,127))
    l.join('C23.2','U5.5',(246.38,200.66),(200.66,200.66),(200.66,177.8))
    l.tag('X10A_5V',111.76,127); l.tag('X10A_GND',111.76,200.66)
    l.tag('+3V3',220.98,127); l.tag('GND',200.66,200.66)
    l.note('ISOLATION BARRIER\nOnly UART data crosses through U5.',276.86,104.14,1.5)
    l.note('X10A pin 1 powers only the Daikin-side isolator and pull-up.\nThe ESP32 is powered from P1/P2 or USB.\nISO6721BDR defaults to HIGH when input power is lost.',276.86,142.24)
    l.note('X10A_GND and GND are separate domains.\nFunctional isolation; no mains switching on this PCB.',25.4,238.76,1.3)


def p1p2(l):
    l.note('P1/P2 — HBS transceiver and bus-derived power',25.4,20.32,2)
    l.note('9600 bit/s target. Verify thresholds, signal margin and current allowance on the actual Daikin unit.',25.4,31.75)
    # Bridge: each bus line connects to one upper and one lower diode.
    l.place('J1',30.48,71.12,mirror='y')
    for ref,xx,yy in [('D1',63.5,58.42),('D2',101.6,58.42),('D3',63.5,88.9),('D4',101.6,88.9)]: l.place(ref,xx,yy,270)
    l.join('D1.1','D2.1',(63.5,45.72),(101.6,45.72))
    l.join('D3.2','D4.2',(63.5,104.14),(101.6,104.14))
    l.join('D1.2','D3.1')
    l.join('D2.2','D4.1')
    l.join('J1.1','D1.2',(45.72,71.12),(63.5,71.12))
    l.join('J1.2','D2.2',(101.6,73.66))
    l.place('D5',124.46,73.66,270); l.place('R1',142.24,45.72,90)
    l.join('D5.1','D2.1',(124.46,45.72),(101.6,45.72))
    l.join('D5.2','D4.2',(124.46,104.14),(101.6,104.14))
    l.join('R1.1','D2.1',(101.6,45.72))
    l.tag('P1',63.5,71.12); l.tag('P2',101.6,73.66)
    l.tag('BUS_POS',101.6,45.72); l.tag('BUS_NEG',101.6,104.14)
    l.place('#FLG03',114.3,104.14)
    l.place('#FLG04',154.94,45.72); l.join('#FLG04.1','R1.2')
    # Main transceiver, with a drawn threshold divider and common ground return.
    l.place('R15',233.68,139.7)
    l.place('U2',271.78,78.74)
    l.join('U2.24','R15.1',(246.38,l.p('U2.24')[1]),(246.38,135.89))
    l.place('R6',215.9,55.88); l.place('R7',215.9,78.74); l.place('R8',215.9,101.6)
    l.join('R6.2','R7.1'); l.join('R7.2','R8.1')
    l.join('R6.2','U2.21',(215.9,67.31),(241.3,67.31),(241.3,72.39))
    l.join('R7.2','U2.22',(215.9,90.17),(246.38,90.17),(246.38,74.93))
    l.place('R5',238.76,106.68)
    l.join('R5.1','U2.23',(238.76,77.47))
    for pin in ['U2.9','U2.16','U2.25']:
        p=l.p(pin); l.wire('GND',p,(251.46,p[1]),(251.46,121.92))
    l.join('R5.2','R8.2',(238.76,121.92),(215.9,121.92))
    l.wire('GND',(215.9,121.92),(251.46,121.92))
    l.tag('GND',215.9,121.92)
    l.tag('HBS_SRA',238.76,102.87)
    # Local 5V decoupling and VRAW storage, connected to the actual supply pins.
    l.place('C9',317.5,81.28); l.place('C10',337.82,81.28); l.place('C8',375.92,81.28)
    l.join('U2.17','C9.1',(307.34,l.p('U2.17')[1]),(307.34,67.31),(317.5,67.31))
    l.join('C9.1','C10.1',(317.5,67.31),(337.82,67.31))
    l.join('U2.18','C8.1',(302.26,l.p('U2.18')[1]),(302.26,50.8),(375.92,50.8))
    l.join('C9.2','C10.2',(317.5,96.52),(337.82,96.52))
    l.join('C10.2','C8.2',(337.82,96.52),(375.92,96.52))
    l.tag('HBS_VCC',317.5,67.31); l.tag('HBS_VRAW',375.92,50.8); l.tag('GND',317.5,96.52)
    # Active-inductor capacitors and damping RC, drawn as two real branches.
    l.place('C5',322.58,116.84,90); l.place('C7',322.58,139.7,90); l.place('R4',358.14,139.7,90)
    l.join('C7.2','R4.1')
    l.join('C5.1','C7.1',(309.88,116.84),(309.88,139.7))
    l.join('C5.2','R4.2',(375.92,116.84),(375.92,139.7))
    l.join('U2.15','C5.1',(299.72,l.p('U2.15')[1]),(299.72,116.84))
    l.join('U2.14','C5.2',(294.64,l.p('U2.14')[1]),(294.64,111.76),(383.54,111.76),(383.54,116.84))
    l.place('C6',322.58,160.02,90)
    l.join('U2.4','C6.1',(297.18,l.p('U2.4')[1]),(297.18,160.02))
    l.join('U2.5','C6.2',(292.1,l.p('U2.5')[1]),(292.1,152.4),(386.08,152.4),(386.08,160.02))
    # AC coupling: two capacitor branches, a protection diode and series resistor.
    for first,second,r,d,yy,bus,ac,out in [
        ('C1','C2','R2','D6',134.62,'P1','HBS_AC_A','HBS_AIO'),
        ('C3','C4','R3','D7',172.72,'P2','HBS_AC_B','HBS_BIO')]:
        l.place(first,63.5,yy,90); l.place(second,63.5,yy+15.24,90)
        l.place(r,127,yy,90); l.place(d,99.06,yy+15.24,270)
        l.join(first+'.1',second+'.1',(48.26,yy),(48.26,yy+15.24))
        l.join(first+'.2',second+'.2',(81.28,yy),(81.28,yy+15.24))
        l.join(first+'.2',r+'.1')
        l.join(d+'.1',r+'.1',(99.06,yy))
        l.tag(bus,48.26,yy); l.tag(ac,81.28,yy)
    # Startup transmitter inhibit. The ESP32 drives Q6, never the 5V RST node.
    l.place('Q6',208.28,170.18); l.place('R54',175.26,170.18,90)
    l.place('R55',193.04,187.96); l.place('R11',210.82,144.78)
    l.join('R54.2','Q6.1'); l.join('R55.1','Q6.1',(193.04,170.18))
    l.join('R11.2','Q6.3')
    l.join('R55.2','Q6.2',(193.04,198.12),(210.82,198.12))
    l.tag('HBS_RST',210.82,157.48); l.tag('HBS_ENABLE_BASE',193.04,180.34); l.tag('GND',193.04,198.12)
    hbs_local_parts(l)
    # Buck output: input bypass, bootstrap loop, inductor, feedback and output bank.
    l.note('5V BUCK — powered from VRAW',119.38,208.28,1.5)
    l.place('U3',180.34,232.41); l.place('C11',134.62,237.49)
    l.place('C12',218.44,246.38,90); l.place('L1',248.92,229.87,90)
    l.place('C13',281.94,237.49); l.place('C14',314.96,237.49)
    l.join('C11.1','U3.3',(134.62,229.87))
    l.join('U3.2','U3.3',(157.48,234.95),(157.48,229.87))
    l.join('U3.5','L1.1')
    l.join('U3.6','C12.1',(203.2,232.41),(203.2,246.38))
    l.join('C12.2','U3.5',(233.68,246.38),(233.68,229.87))
    l.join('L1.2','C14.1',(314.96,229.87))
    for pin in ['C13.1','C14.1']:
        p=l.p(pin); l.wire('+5V_SYS',p,(p[0],229.87))
    l.join('U3.1','C13.1',(198.12,234.95),(198.12,248.92),(266.7,248.92),(266.7,229.87),(281.94,229.87))
    l.join('C11.2','U3.4',(134.62,251.46),(180.34,251.46))
    l.join('C13.2','C14.2',(281.94,251.46),(314.96,251.46))
    l.wire('GND',(180.34,251.46),(314.96,251.46))
    l.tag('HBS_VRAW',134.62,229.87); l.tag('GND',134.62,251.46)
    l.tag('+5V_SYS',281.94,229.87)


def hbs_local_parts(l):
    """Draw the termination and logic pull-ups at their transceiver pins."""
    x,rx=l.p('U2.1')
    _,tx=l.p('U2.2')
    top=tx-20.32
    l.place('R10',x-20.32,top);l.place('R12',x-7.62,top)
    l.join('R10.2','U2.1',(x-20.32,rx))
    l.join('R12.2','U2.2',(x-7.62,tx))
    rail=top-8.89
    l.join('R10.1','R12.1',(x-20.32,rail),(x-7.62,rail))
    l.tag('+3V3',x-20.32,rail)
    x,term=l.p('U2.12');_,bio=l.p('U2.7')
    l.place('R9',x+12.7,term+11.43)
    l.join('R9.1','U2.12',(x+12.7,term))
    l.join('R9.2','U2.7',(x+25.4,term+15.24),(x+25.4,bio))


def apply_layout(sheet,symbols,parts=None):
    from circuit_nets import boundary_nets
    if parts is None:
        from build_design import OUT
        parts=json.loads((OUT/'design.json').read_text())
    layout=Layout(sheet,symbols,boundary_nets(parts))
    from usb_isolation import layout as usb
    {'controller':controller,'p1p2':p1p2,'x10a':x10a,'io':io,'usb':usb}[sheet.name](layout)
    layout.finish()
