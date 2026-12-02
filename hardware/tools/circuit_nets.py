"""Logical block boundaries and pin-based verification of KiCad net names.

Circuit recipes use descriptive names. Unlabelled internal wires receive KiCad
names on export; verify their complete pin sets instead of adding label clutter.
"""
from collections import defaultdict
import xml.etree.ElementTree as ET


BLOCKS = {
    'controller': [
        {'U1','R32','R33','R34','C31','C32','C36','SW1','SW2','TP2','R10','R12'},
        {'JP1','TP1','C35'},
        {'J3'},
    ],
    'p1p2': [
        {'J1','D1','D2','D3','D4','D5','R1'},
        {'C1','C2','C3','C4','R2','R3','R9','D6','D7'},
        {'U2','R4','R5','R6','R7','R8','R15','C5','C6','C7','C8','C9','C10'},
        {'U3','L1','C11','C12','C13','C14'},
    ],
    'x10a': [{'J2','C20','U4','R20','R21','C21','C23'}],
    'hbs': [{'U5','U6','C15','C16','C17','C18','R16','R11'},
            {'U7','U8','R17','R18','R19','R22','C19','C22'}],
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
    """Return recipe-to-KiCad aliases and pin nets, rejecting splits or shorts.

    The editable schematic may rename even boundary nets. Complete pin sets,
    rather than generated net names, establish electrical equivalence.
    """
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
        if actual_groups[name] != pins:
            raise ValueError(f'Shorted or unexpected pins on {logical}: {actual_groups[name] ^ pins}')
        aliases[logical] = name
    return aliases, actual
