"""Stair railings as nested railing-guard objects: a balustrade standing on the stair (default) or a handrail on wall brackets."""
GUARD = 'opo-format.org/library/objects/railing-guard'


def fixing(key):
    return {'type': 'choice', 'default': 'stair', 'label': 'Fixing', 'group': 'Railings', 'options': ['stair', 'wall'], 'visible': f'railing_{key}',
            'option_labels': {'stair': 'Balustrade standing on the stair', 'wall': 'Handrail on wall brackets'},
            'description': 'On the stair: posts set into the steps along the nosing line, balusters, top rail as the handrail. On a wall: the handrail alone, on brackets to a wall along the stair edge.'}


def ground(path):
    """The steps under a handrail line: from each nosing level to the next nosing, then up."""
    P = lambda i: f'[{path}[{i}][1], {path}[{i}][2], {path}[{i}][3] - handrail_height]'
    return (f'for e in concatenate(flatten(for k in 1..count({path}) - 1 return [{{p: {P("k")}}}, {{p: [{path}[k + 1][1], {path}[k + 1][2], {path}[k][3] - handrail_height]}}]), '
            f'[{{p: {P(f"count({path})")}}}]) return e.p')


def simple(path):
    """The handrail line lowered to the nosings, keeping only the points where it bends, so posts
    are spaced along each flight rather than set at every nosing."""
    d1 = lambda c: f'({path}[k][{c}] - {path}[k - 1][{c}])'
    d2 = lambda c: f'({path}[k + 1][{c}] - {path}[k][{c}])'
    cx = f'({d1(2)} * {d2(3)} - {d1(3)} * {d2(2)})'
    cy = f'({d1(3)} * {d2(1)} - {d1(1)} * {d2(3)})'
    cz = f'({d1(1)} * {d2(2)} - {d1(2)} * {d2(1)})'
    n1 = f'({d1(1)} * {d1(1)} + {d1(2)} * {d1(2)} + {d1(3)} * {d1(3)})'
    n2 = f'({d2(1)} * {d2(1)} + {d2(2)} * {d2(2)} + {d2(3)} * {d2(3)})'
    bend = f'({cx} * {cx} + {cy} * {cy} + {cz} * {cz} > 0.0001 * {n1} * {n2})'
    return (f'for e in flatten(for k in 1..count({path}) return if k = 1 or k = count({path}) or {bend} then [{{p: [{path}[k][1], {path}[k][2], {path}[k][3] - handrail_height]}}] else []) return e.p')


def instance(key, path, outside, embed=None):
    """path: handrail line (handrail_height above the nosings); outside: FEEL expression for the wall side seen along the path."""
    return {'op': 'instance', 'when': f'railing_{key}', 'args': {'object': f'"{GUARD}"',
            'values': (f'if railing_{key}_fixing = "wall" then {{predefined_type: "HANDRAIL", height: handrail_height, mount: "wall", outside: {outside}, wall_distance: 0.05, top_is_handrail: true}} '
                       f'else {{predefined_type: "BALUSTRADE", height: handrail_height, mount: "embedded", embed_depth: 0.1, top_is_handrail: true}}'),
            'inputs': f'{{path: {simple(path)}, ground: {ground(path)}}}'},
            'note': 'The guard follows the nosing line and stands on the steps: the stair passes its treads as the ground, so every post and baluster reaches the tread under it.'}


NESTED = {'objects': [GUARD], 'note': 'Railings are nested railing-guard objects along the nosing line (on the stair) or along the stair edge (on wall brackets).'}
