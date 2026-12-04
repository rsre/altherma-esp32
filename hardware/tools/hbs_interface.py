"""Direct 3.3 V HBS GPIO interface with a transmit-disable pull-up.

U2 DOUT uses the controller's R10 pull-up; R12 biases DIN HIGH.
All P1/P2 digital signals share GND and connect directly to the ESP32.
"""


def populate(h):
    h.add('R11','R','20k 1%','R0805',{'1':'+3V3','2':'P1P2_ENABLE'},0,0,99,73)


def layout(l):
    l.note('HBS DIRECT GPIO INTERFACE — shared-ground 3.3 V logic',20.32,20.32,1.7)
    l.note('GPIO1 drives U2 DIN; GPIO6 reads open-drain DOUT through the R10 pull-up.\nGPIO0 drives RST directly: LOW enables TX; HIGH disables TX.\nR11 pulls RST HIGH while +3V3 is valid. Initialize GPIO0 HIGH before enabling its output.\nJP1 switches controller power; it does not disconnect the HBS signal pins.',20.32,33.02,1.1)
    l.place('R11',111.76,81.28)
    l.tag('+3V3',111.76,77.47)
    l.tag('P1P2_ENABLE',111.76,85.09,180)
