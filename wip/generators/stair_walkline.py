"""C-04 stair on a drawn walkline. FEEL only: corners are landings or winders split evenly
along the outer edge (no balancing; a script step proposal may add it later)."""
import sys, yaml, copy; sys.path.insert(0, '/home/claude/stage/objects')
from stair_rails import fixing, instance, NESTED, GUARD
from emit import dump
T = yaml.safe_load(open('/tmp/ss_main.yaml'))  # stair-straight as on main
STUB = yaml.safe_load(open('/tmp/walk-stub.yaml'))
L = lambda d, lab, grp, lo, hi, desc=None, vis=None: {k: v for k, v in [('type', 'length'), ('default', d), ('label', lab), ('group', grp), ('visible', vis), ('limits', {'min': lo, 'max': hi}), ('description', desc)] if v is not None}

# --- tiny vector helpers that write FEEL ---------------------------------------------
def V(name):            # a 2D point stored as a list: name[1], name[2]
    return (f'{name}[1]', f'{name}[2]')
def add(*vs):
    return tuple(' + '.join(f'({v[i]})' if (' ' in v[i]) else v[i] for v in vs) for i in range(2))
def scale(k, v):
    return tuple(f'{k} * ({c})' if ' ' in c else f'{k} * {c}' for c in v)
def neg(v):
    return scale('-1', v)
def pt(v):              # as a context, so flatten keeps it whole
    return '{x: ' + v[0] + ', y: ' + v[1] + '}'
def lst(v):
    return '[' + v[0] + ', ' + v[1] + ']'

P = {k: copy.deepcopy(T['parameters'][k]) for k in ['rise_mode', 'rise_value', 'max_riser']}
P['left_width'] = L(0.45, 'Width left of the walkline', 'Plan', 0.2, 2.0, 'Measured square to the walkline, looking up the stair.')
P['right_width'] = L(0.45, 'Width right of the walkline', 'Plan', 0.2, 2.0)
P['corners'] = {'type': 'choice', 'default': 'winders', 'label': 'Corners', 'group': 'Corners', 'options': ['landings', 'winders'],
                'option_labels': {'landings': 'Landing at every corner', 'winders': 'Winders at every corner'},
                'description': 'Applies to every corner unless a corner below is set on its own.'}
for i in range(1, 5):
    P[f'corner_{i}'] = {'type': 'choice', 'default': 'same', 'label': f'Corner {i}', 'group': 'Corners', 'options': ['same', 'landing', 'winders'],
                        'option_labels': {'same': 'As set for all corners', 'landing': 'Landing', 'winders': 'Winders'},
                        'description': 'Corners count from the bottom of the walkline; corners after the fourth follow the setting for all corners.'}
P['winders'] = {'type': 'integer', 'default': 3, 'label': 'Winders per corner', 'group': 'Corners', 'limits': {'min': 2, 'max': 6}}
P['nosing'] = copy.deepcopy(T['parameters']['nosing'])
for side, dflt in [('right', True), ('left', False)]:
    P[f'railing_{side}'] = {'type': 'boolean', 'default': dflt, 'label': f'Handrail on the {side}', 'group': 'Railings', 'description': 'A nested railing over the tread fronts, mitred at the corners; the top rail is the handrail.'}
    P[f'railing_{side}_fixing'] = fixing(side)
P['handrail_height'] = copy.deepcopy(T['parameters']['handrail_height'])
P['waist_thickness'] = L(0.15, 'Thickness under each step', 'Structure', 0.04, 0.5, 'Slab thickness under the flights and winders, square to the pitch; landings are this much deeper than one riser.')
P['material'] = copy.deepcopy(T['parameters']['material'])
P['arrow_label'] = copy.deepcopy(T['parameters']['arrow_label'])
for k, v in T['parameters'].items():
    if v.get('type') == 'property_set': P[k] = copy.deepcopy(v)
for pr in P['Pset_StairCommon']['properties']:
    if pr['name'] == 'WaistThickness': pr.pop('value', None)
    if pr['name'] == 'WalkingLineOffset': pr['value'] = 'min(left_width, right_width)'
    if pr.get('value') == 'tread_going': pr['value'] = 'going'

SLOTS = {'walkline': {'type': 'polyline', 'plane': 'xy', 'default': [[0.0, 0.0], [2.4, 0.0], [2.4, 1.8], [1.2, 1.8]],
                      'description': 'The walkline, drawn up the stair from the first riser to the top. Straight segments; each corner becomes a landing or winders.'}}

lw, rw = 'left_width', 'right_width'
Pc = V('walkline[c + 1]')
da, db, na, nb = V('sd[c]'), V('sd[c + 1]'), V('sn[c]'), V('sn[c + 1]')
DER = {
 'total_rise': 'if rise_mode = "storey" then level.height else rise_value',
 'risers': 'ceiling(total_rise / max_riser)', 'riser': 'total_rise / risers', 'treads': 'risers - 1',
 'nseg': 'count(walkline) - 1', 'nc': 'nseg - 1',
 'sl': {'expr': 'for i in 1..nseg return sqrt((walkline[i + 1][1] - walkline[i][1]) * (walkline[i + 1][1] - walkline[i][1]) + (walkline[i + 1][2] - walkline[i][2]) * (walkline[i + 1][2] - walkline[i][2]))', 'note': 'Segment lengths.'},
 'sd': {'expr': 'for i in 1..nseg return [(walkline[i + 1][1] - walkline[i][1]) / sl[i], (walkline[i + 1][2] - walkline[i][2]) / sl[i]]', 'note': 'Segment directions (unit).'},
 'sn': {'expr': 'for d in sd return [-d[2], d[1]]', 'note': 'Left normals.'},
 # corners: c = 1..nc, at walkline[c + 1], between segments c and c + 1
 'cidx': 'if nc > 0 then for c in 1..nc return c else []',
 'ccos': 'for c in cidx return sd[c][1] * sd[c + 1][1] + sd[c][2] * sd[c + 1][2]',
 'cleft': {'expr': 'for c in cidx return sd[c][1] * sd[c + 1][2] - sd[c][2] * sd[c + 1][1] > 0', 'note': 'The stair turns left at this corner (the inner side is the left).'},
 'ce': {'expr': f'for c in cidx return max({lw}, {rw}) * sqrt(max(0, (1 - ccos[c]) / (1 + ccos[c])))', 'note': 'How far each flight stops short of the corner point.'},
 'cbis': 'for c in cidx return [(sn[c][1] + sn[c + 1][1]) / (1 + ccos[c]), (sn[c][2] + sn[c + 1][2]) / (1 + ccos[c])]',
 'c_left': 'for c in cidx return ' + lst(add(Pc, scale(lw, V('cbis[c]')))),
 'c_right': 'for c in cidx return ' + lst(add(Pc, scale(f'-{rw}', V('cbis[c]')))),
 'c_end_left': 'for c in cidx return ' + lst(add(Pc, scale('-ce[c]', da), scale(lw, na))),
 'c_end_right': 'for c in cidx return ' + lst(add(Pc, scale('-ce[c]', da), scale(f'-{rw}', na))),
 'c_start_left': 'for c in cidx return ' + lst(add(Pc, scale('ce[c]', db), scale(lw, nb))),
 'c_start_right': 'for c in cidx return ' + lst(add(Pc, scale('ce[c]', db), scale(f'-{rw}', nb))),
 'c_inner': 'for c in cidx return if cleft[c] then c_left[c] else c_right[c]',
 'c_outer': 'for c in cidx return if cleft[c] then c_right[c] else c_left[c]',
 'c_end_inner': 'for c in cidx return if cleft[c] then c_end_left[c] else c_end_right[c]',
 'c_end_outer': 'for c in cidx return if cleft[c] then c_end_right[c] else c_end_left[c]',
 'c_start_inner': 'for c in cidx return if cleft[c] then c_start_left[c] else c_start_right[c]',
 'c_start_outer': 'for c in cidx return if cleft[c] then c_start_right[c] else c_start_left[c]',
 'cl1': 'for c in cidx return sqrt((c_outer[c][1] - c_end_outer[c][1]) * (c_outer[c][1] - c_end_outer[c][1]) + (c_outer[c][2] - c_end_outer[c][2]) * (c_outer[c][2] - c_end_outer[c][2]))',
 'cl2': 'for c in cidx return sqrt((c_start_outer[c][1] - c_outer[c][1]) * (c_start_outer[c][1] - c_outer[c][1]) + (c_start_outer[c][2] - c_outer[c][2]) * (c_start_outer[c][2] - c_outer[c][2]))',
 # flights
 'fe0': 'for i in 1..nseg return if i = 1 then 0 else ce[i - 1]',
 'fe1': 'for i in 1..nseg return if i = nseg then 0 else ce[i]',
 'fl': {'expr': 'for i in 1..nseg return sl[i] - fe0[i] - fe1[i]', 'note': 'Flight lengths along the walkline, between the corners.'},
 'ckind': {'expr': 'for c in cidx return if c <= 4 and [corner_1, corner_2, corner_3, corner_4][c] != "same" then [corner_1, corner_2, corner_3, corner_4][c] else (if corners = "landings" then "landing" else "winders")',
           'note': 'Landing or winders at each corner.'},
 'cu': {'expr': 'for c in cidx return if ckind[c] = "landing" then 1 else winders', 'note': 'Treads used by each corner (a landing counts as one).'},
 'nflight_treads': 'treads - sum(cu)',
 'fcum': 'for i in 1..nseg return sum(for j in 1..i return max(fl[j], 0))',
 'nf': {'expr': 'for i in 1..nseg return round(nflight_treads * fcum[i] / fcum[nseg]) - (if i = 1 then 0 else round(nflight_treads * fcum[i - 1] / fcum[nseg]))',
        'note': 'Treads per flight, shared out by flight length.'},
 'fg': {'expr': 'for i in 1..nseg return if nf[i] > 0 then fl[i] / nf[i] else 0', 'note': 'Going of each flight at the walkline.'},
 'going': {'expr': 'sum(fl) / max(1, sum(nf))', 'note': 'Mean flight going at the walkline (reported to IFC).'},
 'pitch': 'atan2(riser, going)',
 'step_rule': {'expr': '2 * riser + going', 'note': 'Shown for information; checked by a rule set.'},
 'fbase': 'for i in 1..nseg return sum(for j in 1..i return if j < i then nf[j] + cu[j] else 0)',
 'cbase': 'for c in cidx return sum(for j in 1..c return nf[j] + (if j < c then cu[j] else 0))',
}
S = add(V('walkline[i]'), scale('fe0[i]', V('sd[i]')))
def fpt(k, side):   # point on flight i at tread boundary k, side +lw / -rw
    return add(S, scale(f'{k} * fg[i]', V('sd[i]')), scale(side, V('sn[i]')))
DER['flight_treads'] = {'expr': 'flatten(for i in 1..nseg return if nf[i] < 1 then [] else for t in 1..nf[i] return {n: fbase[i] + t, pts: [' + ', '.join(
    pt(fpt(k, s)) for k, s in [('(t - 1)', lw), ('(t - 1)', f'-{rw}'), ('t', f'-{rw}'), ('t', lw)]) + ']})', 'note': 'Plan outline and number of every flight tread.'}
land = ', '.join(pt(V(n + '[c]')) for n in ['c_end_left', 'c_end_right', 'c_right', 'c_start_right', 'c_start_left', 'c_left'])
q = lambda t: (f'(if {t} <= cl1[c] then c_end_outer[c][1] + (c_outer[c][1] - c_end_outer[c][1]) * {t} / max(cl1[c], 1e-9) else c_outer[c][1] + (c_start_outer[c][1] - c_outer[c][1]) * ({t} - cl1[c]) / max(cl2[c], 1e-9))',
               f'(if {t} <= cl1[c] then c_end_outer[c][2] + (c_outer[c][2] - c_end_outer[c][2]) * {t} / max(cl1[c], 1e-9) else c_outer[c][2] + (c_start_outer[c][2] - c_outer[c][2]) * ({t} - cl1[c]) / max(cl2[c], 1e-9))')
t0, t1 = '((j - 1) * (cl1[c] + cl2[c]) / winders)', '(j * (cl1[c] + cl2[c]) / winders)'
wind = ('flatten([if j = 1 then [' + pt(V('c_end_inner[c]')) + '] else [], [' + pt(q(t0)) + '], if ' + t0 + ' < cl1[c] and ' + t1 + ' > cl1[c] then [' + pt(V('c_outer[c]')) +
        '] else [], [' + pt(q(t1)) + '], if j = winders then [' + pt(V('c_start_inner[c]')) + '] else [], [' + pt(V('c_inner[c]')) + ']])')
DER['corner_treads'] = {'expr': f'flatten(for c in cidx return if ckind[c] = "landing" then [{{n: cbase[c] + 1, pts: [{land}]}}] else for j in 1..winders return {{n: cbase[c] + j, pts: {wind}}})',
                        'note': 'Landings (one hexagon) or winders, split evenly along the outer edge and fanned from the inner corner.'}
DER['all_treads'] = {'expr': 'for s in concatenate(flight_treads, corner_treads) return {n: s.n, pts: for k in 1..count(s.pts) return if abs(s.pts[k].x - s.pts[modulo(k - 2 + count(s.pts), count(s.pts)) + 1].x) + abs(s.pts[k].y - s.pts[modulo(k - 2 + count(s.pts), count(s.pts)) + 1].y) > 1e-6 then [s.pts[k].x, s.pts[k].y] else null}',
                     'note': 'Every tread as a list of points; repeated points come out as null and are dropped below.'}
DER['tread_list'] = {'expr': 'for s in all_treads return {n: s.n, pts: flatten(for p in s.pts return if p = null then [] else [{x: p[1], y: p[2]}])}', 'note': 'Null points removed.'}
DER['treads_xy'] = 'for s in tread_list return {n: s.n, z: s.n * riser, poly: for p in s.pts return [p.x, p.y]}'
DER['waist_v'] = {'expr': 'waist_thickness / cos(atan2(riser, going))', 'note': 'Waist measured vertically, from the mean pitch.'}
DER['corner_ns'] = 'for s in corner_treads return s.n'
DER['flight_slabs'] = {'expr': 'for i in 1..nseg return if nf[i] < 1 then null else {'
    'pts: concatenate([{x: 0, z: fbase[i] * riser}], flatten(for t in 1..nf[i] return [{x: (t - 1) * fg[i], z: (fbase[i] + t) * riser}, {x: t * fg[i], z: (fbase[i] + t) * riser}]), '
    '[{x: fl[i], z: (fbase[i] + nf[i]) * riser - waist_v}], if i = 1 then [{x: waist_v * fg[i] / riser, z: 0}] else [{x: 0, z: fbase[i] * riser - waist_v}]), '
    'a: [walkline[i][1] + sd[i][1] * fe0[i] + sn[i][1] * left_width, walkline[i][2] + sd[i][2] * fe0[i] + sn[i][2] * left_width, 0], '
    'b: [walkline[i][1] + sd[i][1] * fe0[i] - sn[i][1] * right_width, walkline[i][2] + sd[i][2] * fe0[i] - sn[i][2] * right_width, 0]}',
    'note': 'Each straight flight as one sloping slab: the steps on top, the underside parallel to the pitch, waist_thickness below the inner corners.'}
DER['winder_ns'] = {'expr': 'flatten(for c in cidx return if ckind[c] = "winders" then for j in 1..winders return cbase[c] + j else [])', 'note': 'Numbers of the winder treads.'}
tj = '(j * (cl1[c] + cl2[c]) / winders)'
inner = ('(if j = 0 then c_end_inner[c][1] else if j = winders then c_start_inner[c][1] else c_inner[c][1])',
         '(if j = 0 then c_end_inner[c][2] else if j = winders then c_start_inner[c][2] else c_inner[c][2])')
outer = q(tj)
ztop, zbot = '(cbase[c] + j) * riser', '(cbase[c] + j) * riser - waist_v'
sec = f'[[{inner[0]}, {inner[1]}, {ztop}], [{outer[0]}, {outer[1]}, {ztop}], [{outer[0]}, {outer[1]}, {zbot}], [{inner[0]}, {inner[1]}, {zbot}]]'
DER['winder_slabs'] = {'expr': f'for c in cidx return if ckind[c] != "winders" then null else for j in 0..winders return {sec}',
                       'note': 'Cross-sections of the slab under each run of winders, one on every winder line (from the inner corner to the outer edge), rising one riser per winder; the first and last match the ends of the flights.'}
DER['j_cut'] = 'floor(view.cut_height / riser)'
def rail(off):
    fpt = ('[walkline[i][1] + sd[i][1] * (fe0[i] + (t - 1) * fg[i]) + sn[i][1] * ' + off + ', walkline[i][2] + sd[i][2] * (fe0[i] + (t - 1) * fg[i]) + sn[i][2] * ' + off
           + ', (fbase[i] + t) * riser + handrail_height]')
    cpt = '[walkline[i + 1][1] + cbis[i][1] * ' + off + ', walkline[i + 1][2] + cbis[i][2] * ' + off + ', (cbase[i] + (cu[i] + 1) / 2) * riser + handrail_height]'
    end = '[[walkline[nseg + 1][1] + sn[nseg][1] * ' + off + ', walkline[nseg + 1][2] + sn[nseg][2] * ' + off + ', total_rise + handrail_height]]'
    return ('flatten(for i in 1..nseg return concatenate(if nf[i] < 1 then [] else for t in 1..nf[i] return {p: ' + fpt + '}, if i < nseg then [{p: ' + cpt + '}] else []))'), end
r_right, e_right = rail('(-(right_width - 0.05))')
r_left, e_left = rail('(left_width - 0.05)')
DER['rail_path_right'] = {'expr': f'concatenate(for q in {r_right} return q.p, {e_right})', 'note': 'Right handrail over the tread fronts, at the middle corner tread height across each corner.'}
DER['rail_path_left'] = f'concatenate(for q in {r_left} return q.p, {e_left})'
DER['start_pt'] = 'walkline[1]'
DER['end_pt'] = 'walkline[count(walkline)]'
DER['end_dir'] = 'sd[nseg]'
DER['first_line'] = '[' + lst(add(V('walkline[1]'), scale(lw, V('sn[1]')))) + ', ' + lst(add(V('walkline[1]'), scale(f'-{rw}', V('sn[1]')))) + ']'
DER['top_line'] = '[' + lst(add(V('end_pt'), scale(lw, V('sn[nseg]')))) + ', ' + lst(add(V('end_pt'), scale(f'-{rw}', V('sn[nseg]')))) + ']'
DER['walk_points'] = 'concatenate([walkline[1]], for i in 2..count(walkline) return walkline[i])'

CHK = {
 'min_risers': copy.deepcopy(T['rules']['checks']['min_risers']),
 'walkline_points': {'expr': 'count(walkline) >= 2', 'severity': 'error', 'message': 'The walkline needs at least two points.'},
 'corner_angles': {'expr': 'nc = 0 or min(ccos) > -0.5', 'severity': 'error', 'message': 'A walkline corner turns by more than 120°: split a U-turn into two corners.'},
 'flights_fit': {'expr': 'min(fl) > 0', 'severity': 'error', 'message': 'A walkline segment is too short for the corners at its ends.'},
 'flight_treads': {'expr': 'min(nf) >= 1', 'severity': 'error', 'message': 'A flight gets no tread: the walkline is too long for the number of risers, or the corners use too many treads.'},
 'riser_range': copy.deepcopy(T['rules']['checks']['riser_range']),
 'going_range': {'expr': 'rules.stairs = null or (min(for g in fg return g) >= rules.stairs.going_min and max(for g in fg return g) <= rules.stairs.going_max)', 'severity': 'warning', 'message': 'A flight going is outside the active rule set.'},
 'step_rule_range': copy.deepcopy(T['rules']['checks']['step_rule_range']),
 'width_min': {'expr': 'rules.stairs = null or rules.stairs.width_min = null or left_width + right_width >= rules.stairs.width_min', 'severity': 'warning', 'message': 'Width is below the active rule set.'},
 'pitch_range': copy.deepcopy(T['rules']['checks']['pitch_range']),
}
RS = {'stairs': copy.deepcopy(T['rules']['rulesets']['stairs'])}
RS['handrails'] = copy.deepcopy(T['rules']['rulesets']['handrails'])
CHK['handrail_range'] = copy.deepcopy(T['rules']['checks']['handrail_range'])

R = {
 'steps': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'treads_xy', 'as': 's', 'do': 'if count(index_of(winder_ns, s.n)) > 0 then extrude(polygon(s.poly), s.z - riser, s.z) else if count(index_of(corner_ns, s.n)) > 0 then extrude(polygon(s.poly), max(0, s.z - riser - waist_v), s.z) else null'},
           'note': 'Winders as one-riser steps on the winder slab; landings as blocks down to the waist line.'},
 'winder_soffits': {'op': 'for_each', 'args': {'items': 'winder_slabs', 'as': 'w', 'do': 'if w = null then null else loft(w)'},
           'note': 'A smooth slab under each run of winders, continuing the flight slabs on either side (proposal 0003).'},
 'flights': {'op': 'for_each', 'plane': 'profile', 'args': {'items': 'flight_slabs', 'as': 'f', 'do': 'if f = null then null else sweep(polygon(for p in f.pts return [p.x, p.z]), [f.a, f.b])'},
             'note': 'Each flight swept across its width from the left edge to the right edge.'},
 'treads_below': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'treads_xy', 'as': 's', 'do': 'if s.n <= j_cut then polygon(s.poly) else null'}},
 'treads_above': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'treads_xy', 'as': 's', 'do': 'if s.n > j_cut then polygon(s.poly) else null'}},
 'start_line': {'op': 'line', 'plane': 'xy', 'args': {'start': 'first_line[1]', 'end': 'first_line[2]'}},
 'walk_line': {'op': 'polyline', 'plane': 'xy', 'args': {'points': 'walkline'}},
 'arrow': {'op': 'polyline', 'plane': 'xy', 'args': {'points': '[' + ', '.join(lst(p) for p in [
     add(V('end_pt'), scale('-0.15', V('end_dir')), scale('0.075', V('sn[nseg]'))), V('end_pt'), add(V('end_pt'), scale('-0.15', V('end_dir')), scale('-0.075', V('sn[nseg]')))]) + ']'}},
 'railing_right_obj': instance('right', 'rail_path_right', '"right"', 'min(riser + 0.05, waist_thickness - 0.01)'),
 'railing_left_obj': instance('left', 'rail_path_left', '"left"', 'min(riser + 0.05, waist_thickness - 0.01)'),
 'plan_rails': {'op': 'union', 'plane': 'xy', 'args': {'items': '[if railing_right then polyline(for p in rail_path_right return [p[1], p[2]]) else null, if railing_left then polyline(for p in rail_path_left return [p[1], p[2]]) else null]'}},
 'cut_slash': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'treads_xy', 'as': 's', 'do': 'if s.n = j_cut + 1 then line(s.poly[1], s.poly[3]) else null'}, 'note': 'Break line: a slash across the tread the cut passes through.'},
 'step_numbers': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'treads_xy', 'as': 's', 'do': 'text([sum(for p in s.poly return p[1]) / count(s.poly), sum(for p in s.poly return p[2]) / count(s.poly)], s.n, 0.002)'}, 'note': 'Tread numbers at the middle of each tread.'},
 'nosings': {'op': 'for_each', 'plane': 'xy', 'when': 'nosing > 0', 'args': {'items': 'flight_treads', 'as': 's',
   'do': 'line([s.pts[1].x + nosing * (s.pts[2].y - s.pts[1].y) / sqrt((s.pts[2].x - s.pts[1].x) ** 2 + (s.pts[2].y - s.pts[1].y) ** 2), s.pts[1].y - nosing * (s.pts[2].x - s.pts[1].x) / sqrt((s.pts[2].x - s.pts[1].x) ** 2 + (s.pts[2].y - s.pts[1].y) ** 2)], [s.pts[2].x + nosing * (s.pts[2].y - s.pts[1].y) / sqrt((s.pts[2].x - s.pts[1].x) ** 2 + (s.pts[2].y - s.pts[1].y) ** 2), s.pts[2].y - nosing * (s.pts[2].x - s.pts[1].x) / sqrt((s.pts[2].x - s.pts[1].x) ** 2 + (s.pts[2].y - s.pts[1].y) ** 2)])'},
   'note': 'Nosing overhangs of the flight treads, hidden.'},
 'label': {'op': 'text', 'plane': 'xy', 'args': {'at': lst(add(V('walkline[1]'), scale('0.15', V('sd[1]')), scale('-0.12', V('sn[1]')))), 'value': 'arrow_label', 'height': '0.0025'}},
}
reps = copy.deepcopy(T['representations'])
for r in ['model.low', 'model.medium', 'model.high']:
    reps[r]['items'] = [{'geometry': 'flights', 'material': 'material', 'part': 'Flights'}, {'geometry': 'steps', 'material': 'material', 'part': 'Corner steps'}, {'geometry': 'winder_soffits', 'material': 'material', 'part': 'Flights'}] + ([{'geometry': 'railing_right_obj', 'part': 'Railing'}, {'geometry': 'railing_left_obj', 'part': 'Railing'}] if r != 'model.low' else [])
plan = [{'geometry': 'treads_above', 'class': 'overhead'}, {'geometry': 'cut_slash', 'class': 'cut', 'role': 'break_line'},
        {'geometry': 'walk_line', 'class': 'annotation', 'role': 'walking_line'}, {'geometry': 'arrow', 'class': 'annotation', 'role': 'walking_line'},
        {'geometry': 'label', 'class': 'annotation'}]
nums = {'geometry': 'step_numbers', 'class': 'annotation', 'role': 'step_numbers'}
plans = {'plan.low': plan + [{'geometry': 'plan_rails', 'class': 'projected', 'role': 'railing_line'}], 'plan.medium': plan + [nums], 'plan.high': plan + [nums, {'geometry': 'nosings', 'class': 'hidden'}]}
for r in ['plan.low', 'plan.medium', 'plan.high']:
    if r in reps: reps[r]['items'] = plans[r]
for r in list(reps):
    if not (r.startswith('model') or r.startswith('plan')): reps.pop(r)
pdt = ('if nc = 0 then "STRAIGHT_RUN_STAIR" else if count(index_of(ckind, "landing")) = 0 then (if nc = 1 then "QUARTER_WINDING_STAIR" else if nc = 2 then "TWO_QUARTER_WINDING_STAIR" else if nc = 3 then "THREE_QUARTER_WINDING_STAIR" else "CURVED_RUN_STAIR") '
       'else if count(index_of(ckind, "winders")) = 0 then (if nc = 1 then "QUARTER_TURN_STAIR" else if nc = 2 then "TWO_QUARTER_TURN_STAIR" else if nc = 3 then "THREE_QUARTER_TURN_STAIR" else "CURVED_RUN_STAIR") else "USERDEFINED"')
IFC = copy.deepcopy(T['ifc'])
IFC['predefinedType'] = pdt
IFC['properties'] = {'Pset_StairCommon.NumberOfRiser': 'risers', 'Pset_StairCommon.NumberOfTreads': 'treads', 'Pset_StairCommon.RiserHeight': 'riser',
                     'Pset_StairCommon.TreadLength': 'going', 'Pset_StairCommon.NosingLength': 'nosing', 'Pset_StairCommon.WalkingLineOffset': 'min(left_width, right_width)'}
IFC['decomposition'] = 'IfcStair aggregating one IfcStairFlight per flight and per run of winders, and each landing as IfcSlab LANDING.'
sheet = copy.deepcopy(STUB['sheet'])
sheet['scope'] = ('Stair defined by a drawn walkline (straight segments) whose corners are landings or winders. Winders are split evenly along the outer edge (no balancing yet; '
                  'balanced winders wait for a script step proposal, maintainer decision 25 Nov 2026). Free-form stairs, any number of turns.')
sheet['parameters'] = 'Rise, maximum riser, width left and right of the walkline, corners (landings | winders), winders per corner, nosing, waist, material, handrails left and right. Each of the first four corners can be set on its own. Planned: `balancing`, `min_inner_going`.'
sheet['lod'] = 'Plan: treads below the cut, treads above dashed, walkline and arrow. 3D: solid blocks per step (all LODs). Nested handrails. Planned: waist slab, timber treads.'
OBJ = {
 'id': 'stair-walkline', 'name': 'Stair on a walkline', 'version': '0.1.0', 'status': 'draft', 'priority': 'P1', 'catalogue_id': 'C-04',
 'description': 'Stair along a drawn walkline with any number of straight segments; each corner is a landing or a set of winders. Treads are shared out between flights by length, so every flight has an even going. Winders are not balanced in this version. Defaults are illustrative; the stairs rule sets add regional limits.',
 'tags': ['stair', 'walkline', 'winders', 'landing', 'circulation'], 'template': 'IfcStair',
 'references': [r for r in T['references'] if r['ref'] != 'ifc-4.3-add2-ifcstair'] + [
     {'ref': 'ifc-4.3-add2-ifcstair', 'role': 'IFC parameters', 'used': 'Class, the winding and turn stair predefined types, Pset_StairCommon property names.'}],
 'sheet': sheet, 'parameters': P, 'slots': SLOTS, 'rules': {'derived': DER, 'checks': CHK, 'rulesets': RS}, 'recipe': R, 'representations': reps,
 'host': T['host'], 'handles': [{'parameter': 'left_width', 'view': ['plan'], 'at': lst(add(V('walkline[1]'), scale(lw, V('sn[1]')))) , 'axis': 'y'}],
 'materials': ['reinforced_concrete', 'timber', 'steel'], 'ifc': IFC,
}
OBJ['references'] = [r for r in OBJ['references'] if r['ref'] != 'uk-approved-document-k' or True]
OBJ['_plan_method'] = 'project'  # stairs: what is seen below the cut, no section hatch
OBJ['_exclude_plan_by_lod'] = {'low': ['Railing']}
print(dump(OBJ), end='')
