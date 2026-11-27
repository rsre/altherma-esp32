"""Small KiCad S-expression reader/writer used by the hardware build scripts."""
import json
import re


class Atom(str):
    pass


def parse(text):
    stack = []
    root = None
    for token in re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', text):
        if token == '(':
            node = []
            if stack:
                stack[-1].append(node)
            else:
                root = node
            stack.append(node)
        elif token == ')':
            stack.pop()
        else:
            stack[-1].append(json.loads(token) if token.startswith('"') else Atom(token))
    if stack:
        raise ValueError('Unclosed S-expression')
    return root


def dump(node, level=0):
    if not isinstance(node, list):
        return str(node) if isinstance(node, Atom) else json.dumps(node, ensure_ascii=False)
    if all(not isinstance(item, list) for item in node):
        return '(' + ' '.join(dump(item) for item in node) + ')'
    return '(' + ' '.join(dump(item) for item in node if not isinstance(item, list)) + ''.join(
        '\n' + '  ' * (level + 1) + dump(item, level + 1)
        for item in node if isinstance(item, list)
    ) + ')'


def children(node, key):
    return [item for item in node if isinstance(item, list) and item and item[0] == key]


def child(node, key):
    return next(iter(children(node, key)), None)


def prop(node, name):
    return next((item for item in children(node, 'property') if item[1] == name), None)
