"""Minimal YAML emitter in the library's style: plain keys, double-quoted strings, block lists and maps."""
import json
def q(v):
    if v is None: return 'null'
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, int): return str(v)
    if isinstance(v, float): return repr(v)
    return json.dumps(v, ensure_ascii=False)
def scalar_list(v):
    return all(not isinstance(x, (dict, list)) for x in v) and all(isinstance(x, (int, float)) for x in v)
def emit(v, ind=0):
    p = ' ' * ind
    out = []
    if isinstance(v, dict):
        if not v: return [p + '{}']
        for k, x in v.items():
            if isinstance(x, dict) and x:
                out.append(f'{p}{k}:'); out += emit(x, ind + 2)
            elif isinstance(x, list) and x and not (scalar_list(x) or (all(isinstance(y, list) for y in x) and all(scalar_list(y) for y in x))):
                out.append(f'{p}{k}:'); out += emit(x, ind + 2)
            elif isinstance(x, list):
                out.append(f'{p}{k}: ' + json.dumps(x).replace(',', ', ').replace(',  ', ', '))
            elif isinstance(x, dict):
                out.append(f'{p}{k}: {{}}')
            else:
                out.append(f'{p}{k}: {q(x)}')
    elif isinstance(v, list):
        for x in v:
            if isinstance(x, dict) and x:
                sub = emit(x, ind + 2)
                sub[0] = p + '- ' + sub[0].lstrip()
                out += sub
            else:
                out.append(f'{p}- {q(x)}')
    return out
def dump(v):
    return '\n'.join(emit(v)) + '\n'


GEOMETRY_CLASSES = {'cut', 'projected'}


def derive_plans(obj, exclude_parts=None, method=None, exclude_by_lod=None):
    """Plans at every LOD derived from the model at the same LOD (cut at the view height and
    the edges seen below it); symbols, overhead lines and annotations stay as overlay items."""
    reps = obj.get('representations') or {}
    for rid, r in reps.items():
        if not rid.startswith('plan.'):
            continue
        lod = rid.split('.', 1)[1]
        src = f'model.{lod}' if f'model.{lod}' in reps else 'model.medium'
        if src not in reps:
            continue
        items = r.get('items') or []
        overlay = [i for i in items if i.get('role') or i.get('class') not in GEOMETRY_CLASSES] + (r.get('overlay') or [])
        new = {k: v for k, v in r.items() if k not in ('items', 'overlay', 'derive', 'source')}
        new['source'] = 'derived'
        d = {'from': src, 'method': method or ('cut' if lod == 'low' else 'cut_or_project')}
        ex = list(exclude_parts or []) + list((exclude_by_lod or {}).get(lod, []))
        if ex:
            d['exclude_parts'] = ex
        new['derive'] = d
        if overlay:
            new['overlay'] = overlay
        reps[rid] = new
    return obj


_dump = dump


def dump(v):
    if isinstance(v, dict) and v.get('representations'):
        derive_plans(v, v.pop('_exclude_plan_parts', None), v.pop('_plan_method', None), v.pop('_exclude_plan_by_lod', None))
    return _dump(v)
