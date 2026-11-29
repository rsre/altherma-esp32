"""Logical block boundaries and pin-based verification of KiCad net names.

Circuit recipes use descriptive names. Unlabelled internal wires receive KiCad
names on export; verify their complete pin sets instead of adding label clutter.
"""
from collections import defaultdict
import xml.etree.ElementTree as ET


BLOCKS = {
    'controller': [
        {'U1','R32','R33','R34','C31','C32','C36','SW1','SW2','TP4'},
        {'U6','R30','R31','C33','J13'},
        {'JP3','D10','D11','C30','TP3'}, {'U7','C34','C35','TP1','TP2'},
        {'R37','R38'}, {'J15'},
    ],
    'p1p2': [
        {'J1','D1','D2','D3','D4','D5','R1'},
        {'C1','C2','C3','C4','R2','R3','R9','D6','D7'},
        {'U2','R4','R5','R6','R7','R8','R10','R12','R15','C5','C6','C7','C8','C9','C10'},
        {'Q6','R11','R54','R55'}, {'U3','L1','C11','C12','C13','C14'},
    ],
    'x10a': [{'J2','C20'}, {'U5','R20','R21','C21','C23'}],
    'io': [
        {'Q4','R49','R50','R51','J10'}, {'J11'}, {'Q5','R52','R53','J12'},
        {'J3','J4','J5','J6','J16','R60','R61','R62','R63','R64','R65'},
    ],
    'usb': [
        {'J14','U8','R35','R36','C37'}, {'U9','R80','R81','R82','R83','C46','C47'},
        {'U10','R70','R71','R72','R73','C48'}, {'U12','R74','C42','C43'},
        {'U4','C44','C45','R79'}, {'U11','C40','C41'},
        {'U13','U14','R75','R76','R77','R78','R84','R85','R86','R87','C49','C50'},
    ],
}


def boundary_nets(parts):
    """Only nets shared by distinct blocks/pages need schematic labels."""
    blocks = {}
    for sheet, groups in BLOCKS.items():
        for index, refs in enumerate(groups):
            for ref in refs:
                assert ref not in blocks, ref
                blocks[ref] = sheet, index
    usage = defaultdict(set)
    for part in parts:
        block = blocks[part['ref']]
        assert block[0] == part['sheet'], part['ref']
        for net in part['nets'].values():
            usage[net].add(block)
    return {net for net, groups in usage.items() if len(groups) > 1}


def verified_netlist(parts, path):
    """Return recipe-to-KiCad aliases and pin nets, rejecting splits or shorts."""
    named = boundary_nets(parts)
    actual = {}
    actual_groups = defaultdict(set)
    for net in ET.parse(path).getroot().find('nets'):
        name = net.get('name')
        for node in net.findall('node'):
            key = node.get('ref'), node.get('pin')
            actual[key] = name
            actual_groups[name].add(key)
    expected = defaultdict(set)
    for part in parts:
        for pin, name in part['nets'].items():
            expected[name].add((part['ref'], pin))
    aliases = {}
    for logical, pins in expected.items():
        names = {actual.get(pin) for pin in pins}
        if None in names or len(names) != 1:
            raise ValueError(f'Missing or split net {logical}: {sorted(pins)} / {names}')
        name = names.pop()
        if logical in named and name != logical:
            raise ValueError(f'Boundary net {logical} was renamed to {name}')
        if actual_groups[name] != pins:
            raise ValueError(f'Shorted or unexpected pins on {logical}: {actual_groups[name] ^ pins}')
        aliases[logical] = name
    return aliases, actual
