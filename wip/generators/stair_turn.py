"""C-02 L-shaped and C-03 U-shaped stairs: two flights and a landing; flight 2 is built in its own
frame and turned onto the landing. Usage: stair_turn.py L|U"""
import sys, yaml, copy; sys.path.insert(0, '/home/claude/stage/objects')
from stair_rails import fixing, instance, NESTED, GUARD
from emit import dump
KIND = sys.argv[1]
T = yaml.safe_load(open('/tmp/exp/object.yaml'))
STUB = yaml.safe_load(open(f'/tmp/stair-{KIND}-stub.yaml'))
L = lambda d, lab, grp, lo, hi, desc=None, vis=None: {k: v for k, v in [('type', 'length'), ('default', d), ('label', lab), ('group', grp), ('visible', vis), ('limits', {'min': lo, 'max': hi}), ('description', desc)] if v is not None}
P = {k: copy.deepcopy(T['parameters'][k]) for k in ['rise_mode', 'rise_value', 'max_riser', 'going', 'width']}
P['max_riser']['description'] = 'Generic default (no EN/ISO stair geometry norm); the stairs rule sets set regional limits.'
P['turn'] = {'type': 'choice', 'default': 'left', 'label': 'Turn', 'group': 'Plan', 'options': ['left', 'right']}
P['landing_after'] = {'type': 'integer', 'default': 9, 'label': 'Landing after riser', 'group': 'Landing', 'limits': {'min': 2, 'max': 40}}
if KIND == 'U':
    P['well'] = L(0.2, 'Stairwell gap between the flights', 'Plan', 0.0, 3.0)
    P['landing_depth'] = L(1.0, 'Landing depth', 'Landing', 0.5, 5.0)
P['nosing'] = L(0.03, 'Nosing', 'Treads', 0.0, 0.06, 'Tread overhang over the riser below (drawn in plan).')
P['structure'] = {'type': 'choice', 'default': 'waist', 'label': 'Structure', 'group': 'Structure', 'options': ['waist', 'solid'], 'option_labels': {'waist': 'Concrete waist slab', 'solid': 'Solid (on fill or masonry)'}}
P['waist_thickness'] = L(0.15, 'Waist and landing thickness', 'Structure', 0.06, 0.5, vis='structure = "waist"')
P['material'] = copy.deepcopy(T['parameters']['material'])
P['railing_outer'] = {'type': 'boolean', 'default': True, 'label': 'Handrail on the outer side', 'group': 'Railings', 'description': 'A nested railing along both flights and round the landing; the top rail is the handrail.'}
P['railing_outer_fixing'] = fixing('outer')
P['railing_inner'] = {'type': 'boolean', 'default': False, 'label': 'Handrail on the inner side', 'group': 'Railings'}
P['railing_inner_fixing'] = fixing('inner')
P['handrail_height'] = L(0.9, 'Handrail height above the pitch line', 'Railings', 0.6, 1.2)
P['arrow_label'] = copy.deepcopy(T['parameters']['arrow_label'])
for k, v in T['parameters'].items():
    if v.get('type') == 'property_set': P[k] = v
U = KIND == 'U'
DER = {
 'total_rise': 'if rise_mode = "storey" then level.height else rise_value',
 'risers': 'ceiling(total_rise / max_riser)', 'riser': 'total_rise / risers', 'treads': 'risers - 1',
 'k': {'expr': 'min(max(landing_after, 2), risers - 2)', 'note': 'Risers of flight 1; flight 2 has the rest.'},
 'n2': 'risers - k', 'z_land': 'k * riser',
 'run1': '(k - 1) * going', 'run2': '(n2 - 1) * going',
 'pitch': 'atan2(riser, going)', 'step_rule': {'expr': '2 * riser + going', 'note': 'Shown for information; checked by a rule set.'},
 'waist_v': 'waist_thickness / cos(pitch)', 'hw': 'width / 2',
 'land_len': 'landing_depth' if U else 'width',
 'land_w': '2 * width + well' if U else 'width',
 'origin2': {'expr': '[run1, width + well, 0]' if U else '[run1 + hw, hw, 0]', 'note': 'Where flight 2 starts, in the frame of flight 1 (turning left).'},
 'turn2': '180' if U else '90',
 'under_x0': {'expr': 'waist_v * going / riser', 'note': 'Where the underside meets the floor: the waist is measured square to the line through the inner corners of the steps.'}, 'under_z0': '0',
 'steps1': 'for i in 1..2 * (k - 1) return if modulo(i, 2) = 1 then [(i - 1) / 2 * going, (i + 1) / 2 * riser] else [i / 2 * going, i / 2 * riser]',
 'steps2': 'for i in 1..2 * (n2 - 1) return if modulo(i, 2) = 1 then [(i - 1) / 2 * going, z_land + (i + 1) / 2 * riser] else [i / 2 * going, z_land + i / 2 * riser]',
 'ua': '(waist_v - waist_thickness) * going / riser',
 'has_landing': 'true' if U else 'corner = "landing"',
 'x_m': {'expr': 'min(under_x0 + (z_land - waist_thickness) * going / riser, run1 + land_len)', 'note': 'Where the underside of flight 1 meets the underside of the landing, so the two read as one slab.'},
 'profile1_points': 'if structure = "waist" then concatenate([[0, 0]], steps1, [[run1, z_land]], if has_landing then [[x_m, z_land], [x_m, z_land - waist_thickness]] else [[run1, z_land - riser - waist_v]], [[under_x0, under_z0]]) else concatenate([[0, 0]], steps1, [[run1, z_land], [run1, 0]])',
 'profile2_points': 'if structure = "waist" then concatenate([[0, z_land]], steps2, [[run2, total_rise], [run2, total_rise - riser - waist_v]], if ua >= 0 then [[ua, z_land - waist_thickness], [0, z_land - waist_thickness]] else [[0, z_land + riser - waist_v]]) else concatenate([[0, z_land]], steps2, [[run2, total_rise], [run2, 0], [0, 0]])',
 'mirror_y': {'expr': 'turn = "right"', 'note': 'A right turn is the left turn mirrored across the axis of flight 1.'},
 'j_cut': 'floor(view.cut_height / riser)',
 'cut_in_1': 'j_cut < k',
 'x_cut1': 'if j_cut < 1 then 0 else min(run1, (j_cut - 0.5) * going)',
 'u_cut2': 'min(run2, max(0, (j_cut - k - 0.5) * going))',
 'rail_y': 'hw - 0.05',
}
# outer handrail (turning left, the outer side is y = -hw on flight 1)
if U:
    DER['rail_outer'] = {'expr': 'concatenate(for j in 1..k - 1 return [(j - 1) * going, -rail_y, j * riser + handrail_height], [[run1, -rail_y, z_land + handrail_height], [run1 + land_len - 0.05, -rail_y, z_land + handrail_height], [run1 + land_len - 0.05, land_w - hw - 0.05 + 0 * hw, z_land + handrail_height], [run1, land_w - hw - 0.05, z_land + handrail_height]], for j in 1..n2 - 1 return [run1 - (j - 1) * going, land_w - hw - 0.05, z_land + j * riser + handrail_height], [[run1 - run2, land_w - hw - 0.05, total_rise + handrail_height]])',
                         'note': 'Outer handrail: flight 1, round the landing, flight 2.'}
    DER['rail_inner'] = 'concatenate(for j in 1..k - 1 return [(j - 1) * going, rail_y, j * riser + handrail_height], [[run1, rail_y, z_land + handrail_height]])'
else:
    DER['rail_outer'] = {'expr': 'concatenate(for j in 1..k - 1 return [(j - 1) * going, -rail_y, j * riser + handrail_height], [[run1, -rail_y, z_land + handrail_height], [run1 + width - 0.05, -rail_y, z_land + handrail_height], [run1 + width - 0.05, hw, z_land + handrail_height]], for j in 1..n2 - 1 return [run1 + width - 0.05, hw + (j - 1) * going, z_land + j * riser + handrail_height], [[run1 + width - 0.05, hw + run2, total_rise + handrail_height]])',
                         'note': 'Outer handrail: flight 1, round the landing, flight 2.'}
    DER['rail_inner'] = 'concatenate(for j in 1..k - 1 return [(j - 1) * going, rail_y, j * riser + handrail_height], [[run1, rail_y, z_land + handrail_height]], for j in 1..n2 - 1 return [run1 + 0.05, hw + (j - 1) * going, z_land + j * riser + handrail_height], [[run1 + 0.05, hw + run2, total_rise + handrail_height]])'
DER['rail_outer_m'] = 'if mirror_y then for p in rail_outer return [p[1], -p[2], p[3]] else rail_outer'
DER['rail_inner_m'] = 'if mirror_y then for p in rail_inner return [p[1], -p[2], p[3]] else rail_inner'
CHK = copy.deepcopy(T['rules']['checks']); CHK.pop('straight_only')
CHK['landing_fits'] = {'expr': 'landing_after >= 2 and landing_after <= risers - 2', 'severity': 'warning', 'message': 'The landing must leave at least two risers on each flight; it was moved.'}
CHK['pitch_range'] = {'expr': 'rules.stairs = null or rules.stairs.pitch_max = null or pitch <= rules.stairs.pitch_max', 'severity': 'warning', 'message': 'The pitch is steeper than the active rule set allows.'}
CHK['handrail_range'] = {'expr': 'rules.handrails = null or (handrail_height >= rules.handrails.height_min and handrail_height <= rules.handrails.height_max)', 'severity': 'warning', 'message': 'The handrail height is outside the active rule set.'}
RS = copy.deepcopy(T['rules']['rulesets'])
RS['stairs']['note'] = 'Off by default. Shared variants (library rulesets/stairs); there is no EN/ISO stair geometry norm.'
RS['stairs']['fields']['pitch_max'] = 'number'
RS['handrails'] = {'default': None, 'note': 'Off by default. Shared variants (library rulesets/handrails).', 'fields': {'height_min': 'length', 'height_max': 'length'}}
RAIL = 'opo-format.org/library/templates/IfcRailing'
M = lambda g: f'if mirror_y then mirror({g}, "y") else {g}'
R = {
 'profile1': {'op': 'polygon', 'plane': 'xz', 'args': {'points': 'profile1_points'}},
 'profile2': {'op': 'polygon', 'plane': 'xz', 'args': {'points': 'profile2_points'}},
 'flight1': {'op': 'extrude', 'plane': 'xz', 'args': {'profile': 'profile1', 'from': '-hw', 'to': 'hw'}},
 'flight2_local': {'op': 'extrude', 'plane': 'xz', 'args': {'profile': 'profile2', 'from': '-hw', 'to': 'hw'}},
 'flight2': {'op': 'move', 'args': {'geometry': 'rotate(flight2_local, [0, 0, 0], turn2)', 'by': 'origin2'}},
 'landing_slab': {'op': 'box', 'args': {'min': '[run1, -hw, if structure = "waist" then z_land - waist_thickness else 0]', 'max': '[run1 + land_len, land_w - hw, z_land]'}},
 'body': {'op': 'union', 'args': {'items': f'[{M("flight1")}, {M("flight2")}, {M("landing_slab")}]'}},
 # plan, built for a left turn, then mirrored
 'p1_below': {'op': 'rectangle', 'plane': 'xy', 'args': {'min': '[0, -hw]', 'max': '[if cut_in_1 then x_cut1 else run1, hw]'}},
 'p1_above': {'op': 'rectangle', 'plane': 'xy', 'when': 'cut_in_1', 'args': {'min': '[x_cut1, -hw]', 'max': '[run1, hw]'}},
 'p_landing': {'op': 'rectangle', 'plane': 'xy', 'args': {'min': '[run1, -hw]', 'max': '[run1 + land_len, land_w - hw]'}},
 'p2_local': {'op': 'union', 'plane': 'xy', 'args': {'items': '[rectangle([0, -hw], [run2, hw])]'}},
 'p1_treads': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..k - 1 return j', 'as': 'j', 'do': 'line([j * going, -hw], [j * going, hw])'}},
 'p2_treads_local': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..n2 - 1 return j', 'as': 'j', 'do': 'line([j * going, -hw], [j * going, hw])'}},
 'p2_outline': {'op': 'move', 'plane': 'xy', 'args': {'geometry': 'rotate(p2_local, [0, 0], turn2)', 'by': '[origin2[1], origin2[2]]'}},
 'p2_treads': {'op': 'move', 'plane': 'xy', 'args': {'geometry': 'rotate(p2_treads_local, [0, 0], turn2)', 'by': '[origin2[1], origin2[2]]'}},
 'p1_over': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..k - 1 return j', 'as': 'j', 'do': 'if not(cut_in_1) or j * going >= x_cut1 then line([j * going, -hw], [j * going, hw]) else null'}},
 'p1_numbers': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..k - 1 return j', 'as': 'j', 'do': 'text([(j - 0.5) * going, -hw * 0.6], j, 0.002)'}},
 'p2_numbers_local': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..n2 - 1 return j', 'as': 'j', 'do': 'text([(j - 0.5) * going, -hw * 0.6], risers - n2 + j, 0.002)'}},
 'p2_numbers': {'op': 'move', 'plane': 'xy', 'args': {'geometry': 'rotate(p2_numbers_local, [0, 0], turn2)', 'by': '[origin2[1], origin2[2]]'}},
 'p1_nosings': {'op': 'for_each', 'plane': 'xy', 'when': 'nosing > 0', 'args': {'items': 'for j in 1..k - 1 return j', 'as': 'j', 'do': 'line([j * going - nosing, -hw], [j * going - nosing, hw])'}},
 'p2_nosings_local': {'op': 'for_each', 'plane': 'xy', 'when': 'nosing > 0', 'args': {'items': 'for j in 0..n2 - 1 return j', 'as': 'j', 'do': 'line([j * going - nosing, -hw], [j * going - nosing, hw])'}},
 'p2_nosings': {'op': 'move', 'plane': 'xy', 'when': 'nosing > 0', 'args': {'geometry': 'rotate(p2_nosings_local, [0, 0], turn2)', 'by': '[origin2[1], origin2[2]]'}},
 'cut_local': {'op': 'polyline', 'plane': 'xy', 'args': {'points': '[[-0.15, -hw], [-0.05, -0.1 * width], [0.05, 0.1 * width], [0.15, hw]]'}},
 'cut_line_l': {'op': 'move', 'plane': 'xy', 'args': {'geometry': 'if cut_in_1 then move(cut_local, [x_cut1, 0]) else move(rotate(move(cut_local, [u_cut2, 0]), [0, 0], turn2), [origin2[1], origin2[2]])', 'by': '[0, 0]'}},
 'walk_l': {'op': 'polyline', 'plane': 'xy', 'args': {'points': ('[[going / 2, 0], [run1 + land_len / 2, 0], [run1 + land_len / 2, width + well], [run1 - run2, width + well]]' if U else '[[going / 2, 0], [run1 + hw, 0], [run1 + hw, hw + run2]]')}},
 'arrow_l': {'op': 'polyline', 'plane': 'xy', 'args': {'points': ('[[run1 - run2 + 0.15, width + well - 0.075], [run1 - run2, width + well], [run1 - run2 + 0.15, width + well + 0.075]]' if U else '[[run1 + hw - 0.075, hw + run2 - 0.15], [run1 + hw, hw + run2], [run1 + hw + 0.075, hw + run2 - 0.15]]')}},
 'label': copy.deepcopy(T['recipe']['label']),
 'railing_outer_obj': instance('outer', 'rail_outer_m', 'if mirror_y then "left" else "right"', 'if structure = "waist" then min(riser + 0.05, waist_thickness - 0.01) else riser + 0.05'),
 'railing_inner_obj': instance('inner', 'rail_inner_m', 'if mirror_y then "right" else "left"', 'if structure = "waist" then min(riser + 0.05, waist_thickness - 0.01) else riser + 0.05'),
}
for name in ['p1_below', 'p1_above', 'p_landing', 'p1_treads', 'p2_outline', 'p2_treads', 'cut_line_l', 'walk_l', 'arrow_l']:
    pass
# mirrored plan steps
for out, src in [('plan_below', 'union([p1_below, p_landing])'), ('plan_above', 'union([p1_above, p2_outline])'), ('plan_treads', 'union([p1_treads, p2_treads])'),
                 ('cut_line', 'cut_line_l'), ('walk_line', 'walk_l'), ('arrow', 'arrow_l')]:
    R[out] = {'op': 'union', 'plane': 'xy', 'args': {'items': f'[{M(src)}]'}}
R['treads_over'] = {'op': 'union', 'plane': 'xy', 'args': {'items': f'[{M("p1_over")}, {M("p2_treads")}]'}, 'note': 'Treads above the cut, drawn dashed.'}
R['step_numbers'] = {'op': 'union', 'plane': 'xy', 'args': {'items': f'[{M("p1_numbers")}, {M("p2_numbers")}]'}, 'note': 'Tread numbers, counted up the stair.'}
R['nosings'] = {'op': 'union', 'plane': 'xy', 'when': 'nosing > 0', 'args': {'items': f'[{M("p1_nosings")}, {M("p2_nosings")}]'}, 'note': 'Nosing overhangs, hidden.'}
R['plan_rails'] = {'op': 'union', 'plane': 'xy', 'args': {'items': '[if railing_outer then polyline(for p in rail_outer_m return [p[1], p[2]]) else null, if railing_inner then polyline(for p in rail_inner_m return [p[1], p[2]]) else null]'}, 'note': 'Railings as single lines.'}
R['plan_above']['args']['items'] = f'[if cut_in_1 then {M("p1_above")} else null, if cut_in_1 then {M("p_landing")} else null, {M("p2_outline")}]'
R['plan_below']['args']['items'] = f'[{M("p1_below")}, {M("p_landing")}]'
rep = lambda ctx, lod, items, scale, tv, ic: {'context': ctx, 'lod': lod, 'scale': scale, 'source': 'authored', 'ifc': {'context': ic, 'targetView': tv}, 'items': items}
model = [{'geometry': 'body', 'material': 'material'}, {'geometry': 'railing_outer_obj', 'part': 'Railing'}, {'geometry': 'railing_inner_obj', 'part': 'Railing'}]
plan = [{'geometry': 'plan_above', 'class': 'overhead'}, {'geometry': 'treads_over', 'class': 'overhead'},
        {'geometry': 'cut_line', 'class': 'cut', 'role': 'break_line'}, {'geometry': 'walk_line', 'class': 'annotation', 'role': 'walking_line'}, {'geometry': 'arrow', 'class': 'annotation', 'role': 'walking_line'}, {'geometry': 'label', 'class': 'annotation'}]
REPS = {
 'model.low': rep('model', 'low', [{'geometry': 'body', 'material': 'material'}], {'min_scale': 200}, 'MODEL_VIEW', 'Body'),
 'model.medium': rep('model', 'medium', model, {'min_scale': 50, 'max_scale': 200}, 'MODEL_VIEW', 'Body'),
 'model.high': rep('model', 'high', model, {'max_scale': 50}, 'MODEL_VIEW', 'Body'),
 'plan.low': rep('plan', 'low', plan + [{'geometry': 'plan_rails', 'class': 'projected', 'role': 'railing_line'}], {'min_scale': 200}, 'PLAN_VIEW', 'Plan'),
 'plan.medium': rep('plan', 'medium', plan + [{'geometry': 'step_numbers', 'class': 'annotation', 'role': 'step_numbers'}], {'min_scale': 50, 'max_scale': 200}, 'PLAN_VIEW', 'Plan'),
 'plan.high': rep('plan', 'high', plan + [{'geometry': 'step_numbers', 'class': 'annotation', 'role': 'step_numbers'}, {'geometry': 'nosings', 'class': 'hidden'}], {'max_scale': 50}, 'PLAN_VIEW', 'Plan'),
 'section': copy.deepcopy(T['representations']['section']),
 'elevation': {'context': 'elevation', 'lod': 'all', 'source': 'derived', 'ifc': {'context': 'Profile', 'targetView': 'ELEVATION_VIEW'}, 'derive': {'from': 'model.{lod}', 'method': 'project'}},
}
import re
if not U:
    P['corner'] = {'type': 'choice', 'default': 'landing', 'label': 'Corner', 'group': 'Landing', 'options': ['landing', 'winders'],
                   'option_labels': {'landing': 'Quarter landing', 'winders': 'Winders'}}
    P['corner_winders'] = {'type': 'integer', 'default': 3, 'label': 'Winders in the corner', 'group': 'Landing', 'visible': 'corner = "winders"', 'limits': {'min': 2, 'max': 5}}
    P['landing_after']['label'] = 'Landing (or first winder) after riser'
    P['walkline_offset'] = L(0.5, 'Walking line from the inner side', 'Plan', 0.1, 2.0, 'Where the walking line is drawn and reported (Pset_StairCommon WalkingLineOffset).')
    R['walk_l']['args']['points'] = '[[going / 2, hw - min(walkline_offset, width)], [run1 + min(walkline_offset, width), hw - min(walkline_offset, width)], [run1 + min(walkline_offset, width), hw + run2]]'
    R['arrow_l']['args']['points'] = '[[run1 + min(walkline_offset, width) - 0.075, hw + run2 - 0.15], [run1 + min(walkline_offset, width), hw + run2], [run1 + min(walkline_offset, width) + 0.075, hw + run2 - 0.15]]'
    new = {}
    for key, v in DER.items():
        if key == 'n2':
            new['wn'] = {'expr': 'if corner = "winders" then corner_winders else 1', 'note': 'Treads in the corner: the landing counts as one.'}
            new['n2'] = 'risers - k - (wn - 1)'
            continue
        if key == 'z_land':
            new[key] = v
            new['z2'] = {'expr': 'z_land + (wn - 1) * riser', 'note': 'Where flight 2 starts: the top of the landing or of the last winder.'}
            continue
        new[key] = v
    DER.clear(); DER.update(new)
    for key in ['steps2', 'profile2_points']:
        DER[key] = re.sub(r'\bz_land\b', 'z2', DER[key])
    ro = DER['rail_outer']
    ro['expr'] = ro['expr'].replace('[[run1, -rail_y, z_land + handrail_height], [run1 + width - 0.05, -rail_y, z_land + handrail_height], [run1 + width - 0.05, hw, z_land + handrail_height]]',
                                    '[[run1, -rail_y, z_land + handrail_height], [run1 + width - 0.05, -rail_y, (z_land + z2) / 2 + handrail_height], [run1 + width - 0.05, hw, z2 + handrail_height]]')
    ro['expr'] = ro['expr'].replace('z_land + j * riser + handrail_height', 'z2 + j * riser + handrail_height')
    DER['rail_inner'] = DER['rail_inner'].replace('z_land + j * riser + handrail_height', 'z2 + j * riser + handrail_height')
    t = lambda x: f'(if {x} <= width then [run1 + {x}, -hw] else [run1 + width, -hw + {x} - width])'
    t0, t1 = '((j - 1) * 2 * width / wn)', '(j * 2 * width / wn)'
    q = lambda x: f'(if {x} <= width then [run1 + {x}, -hw] else [run1 + width, -hw + {x} - width])'
    DER['winder_polys'] = {'expr': f'if corner = "winders" then for j in 1..wn return concatenate([[run1, hw], {q(t0)}], if {t0} < width and {t1} > width then [[run1 + width, -hw]] else [], [{q(t1)}]) else []',
                           'note': 'Winders fanned from the inner corner, splitting the outer edges evenly (built for a left turn).'}
    R['winders'] = {'op': 'for_each', 'plane': 'xy', 'when': 'corner = "winders"', 'args': {'items': 'for j in 1..wn return j', 'as': 'j',
                    'do': 'extrude(polygon(winder_polys[j]), if structure = "waist" then max(0, z_land + (j - 2) * riser - waist_thickness) else 0, z_land + (j - 1) * riser)'}}
    R['landing_slab']['when'] = 'corner = "landing"'
    R['body']['args']['items'] = f'[{M("flight1")}, {M("flight2")}, if corner = "landing" then {M("landing_slab")} else null, if corner = "winders" then {M("winders")} else null]'
    R['p_landing']['when'] = 'corner = "landing"'
    R['p_winders'] = {'op': 'for_each', 'plane': 'xy', 'when': 'corner = "winders"', 'args': {'items': 'winder_polys', 'as': 'w', 'do': 'polyline(append(w, w[1]))'}}
    R['plan_below']['args']['items'] = f'[{M("p1_below")}, if corner = "landing" then {M("p_landing")} else null]'
    R['plan_treads']['args']['items'] = f'[{M("union([p1_treads, p2_treads])")}, if corner = "winders" then {M("p_winders")} else null]'
    order = list(R.keys())
    for name, before in [('winders', 'body'), ('p_winders', 'plan_below')]:
        order.remove(name); order.insert(order.index(before), name)
    R2 = {k: R[k] for k in order}; R.clear(); R.update(R2)
    OBJ_PDT = 'if corner = "winders" then "QUARTER_WINDING_STAIR" else "QUARTER_TURN_STAIR"'
else:
    OBJ_PDT = None
ptype = 'HALF_TURN_STAIR' if U else 'QUARTER_TURN_STAIR'
name = 'U-shaped stair' if U else 'L-shaped stair'
desc = ('Stair with two parallel flights in opposite directions and a half landing, with a stairwell gap between the flights' if U else 'Stair with two flights at right angles and a quarter landing') + ', turning left or right: risers from the rise and the maximum riser, going, a concrete waist or solid fill, and nested handrails on the outer and inner sides. Defaults are illustrative design values, not norm values; the shared stairs and handrails rule sets give UK and US limits.'
OBJ = {
 'id': 'stair-u-shaped' if U else 'stair-l-shaped', 'name': name, 'version': '0.1.0', 'status': 'draft', 'priority': 'P1', 'catalogue_id': 'C-03' if U else 'C-02',
 'description': desc, 'tags': ['stair', 'u-shaped' if U else 'l-shaped', 'landing', 'circulation'], 'template': 'IfcStair',
 'references': [
   {'ref': 'ifc-4.3-add2-ifcstair', 'role': 'IFC parameters', 'used': f'Class, predefined type {ptype}, Pset_StairCommon property names.'},
   {'ref': 'uk-approved-document-k', 'role': 'rules', 'used': 'Stair and handrail limits through the shared rule sets.'},
   {'ref': 'us-irc', 'role': 'rules', 'used': 'Stair and handrail limits through the shared rule sets.'},
   {'ref': 'us-ibc', 'role': 'rules', 'used': 'Stair limits through the shared rule sets.'}],
 'sheet': STUB['sheet'], 'parameters': P, 'slots': {},
 'rules': {'derived': DER, 'checks': CHK, 'rulesets': RS}, 'recipe': R, 'representations': REPS,
 'host': {'is_host': False, 'level': 'Base on a storey, top at the next storey (or a set rise).', 'slab_opening': {'note': 'The application cuts the upper slab over flight 2 and the landing plus headroom.'},
          'nested': NESTED},
 'handles': [{'parameter': 'width', 'view': ['plan'], 'at': '[run1 / 2, hw, 0]', 'axis': 'y'}],
 'materials': ['reinforced_concrete'],
 'ifc': {'class': 'IfcStair', 'predefinedType': f'"{ptype}"', 'property_sets': T['ifc']['property_sets'],
         'properties': {'Pset_StairCommon.NumberOfRiser': 'risers', 'Pset_StairCommon.NumberOfTreads': 'treads', 'Pset_StairCommon.RiserHeight': 'riser', 'Pset_StairCommon.TreadLength': 'going',
                        'Pset_StairCommon.NosingLength': 'nosing', 'Pset_StairCommon.WaistThickness': 'if structure = "waist" then waist_thickness else null'},
         'quantities': {}, 'parameter_pset': 'OPO_Parameters',
         'decomposition': 'IfcStair aggregating two IfcStairFlight and the landing as IfcSlab LANDING; nested railings as IfcRailing.'},
}
if OBJ_PDT: OBJ['ifc']['predefinedType'] = OBJ_PDT
if not U: OBJ['ifc']['properties']['Pset_StairCommon.WalkingLineOffset'] = 'walkline_offset'
if U:
    def wr(x, key=None):
        if isinstance(x, str): return x if key in ('note', 'message', 'label', 'description') else re.sub(r'(?<![\w.])well(?![\w])', 'well_width', x)
        if isinstance(x, dict): return {k: wr(v, k) for k, v in x.items()}
        if isinstance(x, list): return [wr(v, key) for v in x]
        return x
    OBJ['parameters'] = {('well_width' if k == 'well' else k): v for k, v in OBJ['parameters'].items()}
    for k in ['rules', 'recipe', 'handles']:
        OBJ[k] = wr(OBJ[k])
    OBJ['rules']['checks']['well_guard'] = {'expr': 'rules.guards = null or rules.guards.opening_max = null or well_width <= rules.guards.opening_max or railing_inner',
        'severity': 'warning', 'message': 'The stairwell is wider than the active guards rule set allows as an opening: guard the inner side.'}
    OBJ['rules']['rulesets']['guards'] = {'default': None, 'note': 'Off by default. Shared variants (library rulesets/guards).', 'fields': {'opening_max': 'length'}}
OBJ['_plan_method'] = 'project'  # stairs: what is seen below the cut, no section hatch
OBJ['_exclude_plan_by_lod'] = {'low': ['Railing']}
print(dump(OBJ), end='')
