import sys, yaml, copy; sys.path.insert(0, '/home/claude/stage/objects')
from stair_rails import fixing, instance, NESTED, GUARD
from emit import dump
T = yaml.safe_load(open('/tmp/exp/object.yaml'))
L = lambda d, lab, grp, lo, hi, desc=None, vis=None: {k: v for k, v in [('type', 'length'), ('default', d), ('label', lab), ('group', grp), ('visible', vis), ('limits', {'min': lo, 'max': hi}), ('description', desc)] if v is not None}
S = lambda j: f'(if landing and {j} > k then (k - 1) * going + landing_depth + ({j} - k - 1) * going else ({j} - 1) * going)'
D = lambda j: f'(if landing and {j} = k then landing_depth else going)'
P = {}
for k in ['rise_mode', 'rise_value', 'max_riser', 'going', 'width']:
    P[k] = T['parameters'][k]
P['max_riser']['description'] = 'Generic default (no EN/ISO stair geometry norm); the stairs rule sets set regional limits.'
P['going']['label'] = 'Going (when set)'
P['going']['visible'] = 'going_mode = "fixed"'
P['going_mode'] = {'type': 'choice', 'default': 'step_rule', 'label': 'Going', 'group': 'Geometry', 'options': ['step_rule', 'fixed'],
                   'option_labels': {'step_rule': 'From the step rule (2R + G = target)', 'fixed': 'Set the going'}}
P['target_step'] = L(0.63, 'Target step (2R + G)', 'Geometry', 0.55, 0.7, 'The classic step formula value; not a norm value. The stairs rule sets check the result.', vis='going_mode = "step_rule"')
P['last_tread_flush'] = {'type': 'boolean', 'default': True, 'label': 'Upper floor is the last tread', 'group': 'Geometry', 'description': 'Off: the stair has its own top tread, level with the upper floor, one going longer.'}
P['first_riser_offset'] = L(0.0, 'First riser offset', 'Placement', -2.0, 2.0, 'Distance from the placement point to the first riser, along the run.')
P['nosing'] = L(0.03, 'Nosing', 'Treads', 0.0, 0.06, 'Tread overhang over the riser below.')
P['structure'] = {'type': 'choice', 'default': 'waist', 'label': 'Structure', 'group': 'Structure', 'options': ['waist', 'solid', 'timber_stringers', 'steel_stringers'],
                  'option_labels': {'waist': 'Concrete waist slab', 'solid': 'Solid (on fill or masonry)', 'timber_stringers': 'Timber stringers', 'steel_stringers': 'Steel stringers'}}
P['waist_thickness'] = L(0.15, 'Waist and landing thickness', 'Structure', 0.06, 0.5, vis='structure = "waist"')
P['tread_thickness'] = L(0.04, 'Tread thickness', 'Treads', 0.02, 0.1, vis='structure = "timber_stringers" or structure = "steel_stringers"')
P['riser_type'] = {'type': 'choice', 'default': 'closed', 'label': 'Risers', 'group': 'Treads', 'options': ['closed', 'open'], 'visible': 'structure = "timber_stringers" or structure = "steel_stringers"'}
P['riser_thickness'] = L(0.02, 'Riser board thickness', 'Treads', 0.01, 0.05, vis='riser_type = "closed" and (structure = "timber_stringers" or structure = "steel_stringers")')
P['stringer_width'] = L(0.05, 'Stringer width', 'Structure', 0.01, 0.2, vis='structure = "timber_stringers" or structure = "steel_stringers"')
P['stringer_depth'] = L(0.25, 'Stringer depth', 'Structure', 0.1, 0.5, vis='structure = "timber_stringers" or structure = "steel_stringers"')
P['landing'] = {'type': 'boolean', 'default': False, 'label': 'Landing part-way', 'group': 'Landing', 'description': 'Makes a TWO_STRAIGHT_RUN_STAIR.'}
P['landing_after'] = {'type': 'integer', 'default': 8, 'label': 'Landing after riser', 'group': 'Landing', 'visible': 'landing', 'limits': {'min': 2, 'max': 40}}
P['landing_depth'] = L(1.0, 'Landing depth', 'Landing', 0.5, 5.0, vis='landing')
P['material'] = T['parameters']['material']
P['material']['label'] = 'Concrete or fill'
P['tread_material'] = {'type': 'material', 'default': 'timber', 'label': 'Treads and risers', 'group': 'Materials', 'options': 'materials', 'visible': 'structure = "timber_stringers" or structure = "steel_stringers"'}
P['stringer_material'] = {'type': 'material', 'default': 'timber', 'label': 'Timber stringers', 'group': 'Materials', 'options': 'materials', 'visible': 'structure = "timber_stringers"', 'description': 'Steel stringers are steel.'}
for side in ['left', 'right']:
    P[f'railing_{side}'] = {'type': 'boolean', 'default': side == 'left', 'label': f'Handrail on the {side}', 'group': 'Railings', 'description': 'A nested railing along the flight; the top rail is the handrail.'}
    P[f'railing_{side}_fixing'] = fixing(side)
P['handrail_height'] = L(0.9, 'Handrail height above the pitch line', 'Railings', 0.6, 1.2, 'Measured vertically above the nosings; the handrails rule sets check it.')
P['arrow_label'] = T['parameters']['arrow_label']
for k, v in T['parameters'].items():
    if v.get('type') == 'property_set': P[k] = v

DER = {
 'total_rise': 'if rise_mode = "storey" then level.height else rise_value',
 'risers': 'ceiling(total_rise / max_riser)', 'riser': 'total_rise / risers', 'treads': {'expr': 'if last_tread_flush then risers - 1 else risers', 'note': 'With a flush top, the upper floor is the last tread; otherwise the stair has its own top tread at floor level.'},
 'tread_going': {'expr': 'if going_mode = "step_rule" then target_step - 2 * riser else going', 'note': 'Going of every tread.'},
 'k': {'expr': 'if landing then min(max(landing_after, 2), risers - 2) else risers', 'note': 'Risers below the landing (all risers without one).'},
 'tread_x': {'expr': f'for j in 1..treads return {S("j")}', 'note': 'Front (nosing line) of each tread; the landing takes the place of tread k.'},
 'tread_d': f'for j in 1..treads return {D("j")}',
 'run': 'tread_x[treads] + tread_d[treads]',
 'pitch': 'atan2(riser, going)',
 'step_rule': {'expr': '2 * riser + going', 'note': 'Shown for information (2R + G); checked only by a rule set.'},
 'waist_v': {'expr': 'waist_thickness / cos(pitch)', 'note': 'Waist thickness measured vertically.'},
 'z_land': 'k * riser',
 'land_end': 'if landing then tread_x[k] + landing_depth else 0',
 'under_x0': {'expr': 'waist_v * going / riser', 'note': 'Where the underside meets the floor: the waist is measured square to the line through the inner corners of the steps.'}, 'under_z0': '0',
 'xa': 'max(tread_x[min(k, treads)], land_end + (waist_v - waist_thickness) * going / riser)',
 'xb': 'min(land_end, (z_land - waist_thickness + waist_v) * going / riser)',
 'steps': {'expr': 'for i in 1..2 * treads return if modulo(i, 2) = 1 then [tread_x[(i + 1) / 2], (i + 1) / 2 * riser] else [tread_x[i / 2] + tread_d[i / 2], i / 2 * riser]', 'note': 'Front and back of each tread and of the landing.'},
 'underside': 'if landing then [[run, treads * riser - waist_v], [xa, z_land - waist_thickness], [xb, z_land - waist_thickness], [under_x0, under_z0]] else [[run, treads * riser - waist_v], [under_x0, under_z0]]',
 'profile_points': 'if structure = "waist" then concatenate([[0, 0]], steps, [[run, total_rise]], underside) else concatenate([[0, 0]], steps, [[run, total_rise], [run, 0]])',
 'has_stringers': 'structure = "timber_stringers" or structure = "steel_stringers"',
 'j_cut': 'floor(view.cut_height / riser)',
 'x_cut': {'expr': 'if j_cut < 1 then 0 else if j_cut >= treads then run else tread_x[j_cut] + tread_d[j_cut] / 2', 'note': 'Where the plan cut height meets the stair.'},
 'hw': 'width / 2',
 'rail_path_left': {'expr': 'concatenate(for j in 1..min(k, treads) return [tread_x[j], hw - 0.05, j * riser + handrail_height], if landing then [[land_end, hw - 0.05, z_land + handrail_height]] else [], if landing then for j in k + 1..treads return [tread_x[j], hw - 0.05, j * riser + handrail_height] else [], [[run, hw - 0.05, total_rise + handrail_height]])',
   'note': 'Handrail over the nosings, level along the landing.'},
 'rail_path_right': 'for p in rail_path_left return [p[1], -p[2], p[3]]',
}
CHK = copy.deepcopy(T['rules']['checks'])
CHK.pop('straight_only')
CHK['landing_fits'] = {'expr': 'not(landing) or (landing_after >= 2 and landing_after <= risers - 2)', 'severity': 'warning', 'message': 'The landing must leave at least two risers on each flight; it was moved.'}
CHK['pitch_range'] = {'expr': 'rules.stairs = null or rules.stairs.pitch_max = null or pitch <= rules.stairs.pitch_max', 'severity': 'warning', 'message': 'The pitch is steeper than the active rule set allows.'}
CHK['nosing_fits'] = {'expr': 'nosing < going / 2', 'severity': 'error', 'message': 'The nosing is too deep for the going.'}
CHK['handrail_range'] = {'expr': 'rules.handrails = null or (handrail_height >= rules.handrails.height_min and handrail_height <= rules.handrails.height_max)', 'severity': 'warning', 'message': 'The handrail height is outside the active rule set.'}
RS = copy.deepcopy(T['rules']['rulesets'])
RS['stairs']['note'] = 'Off by default. Shared variants (library rulesets/stairs) give UK and US limits; there is no EN/ISO stair geometry norm.'
RS['stairs']['fields']['pitch_max'] = 'number'
RS['handrails'] = {'default': None, 'note': 'Off by default. Shared variants (library rulesets/handrails).', 'fields': {'height_min': 'length', 'height_max': 'length'}}

RAIL = 'opo-format.org/library/templates/IfcRailing'
R = copy.deepcopy(T['recipe'])
R['profile'] = {'op': 'polygon', 'plane': 'xz', 'when': 'not(has_stringers)', 'args': {'points': 'profile_points'}}
R['body'] = {'op': 'extrude', 'plane': 'xz', 'when': 'not(has_stringers)', 'args': {'profile': 'profile', 'from': '-hw', 'to': 'hw'}}
R['tread_boards'] = {'op': 'for_each', 'when': 'has_stringers', 'args': {'items': 'for j in 1..treads return j', 'as': 'j',
  'do': 'box([tread_x[j] - nosing, -hw + stringer_width, j * riser - tread_thickness], [tread_x[j] + tread_d[j], hw - stringer_width, j * riser])'}}
R['risers_boards'] = {'op': 'for_each', 'when': 'has_stringers and riser_type = "closed"', 'args': {'items': 'for j in 1..risers return j', 'as': 'j',
  'do': 'box([(if j = 1 then 0 else tread_x[j - 1] + tread_d[j - 1]) - riser_thickness, -hw + stringer_width, (j - 1) * riser], [(if j = 1 then 0 else tread_x[j - 1] + tread_d[j - 1]), hw - stringer_width, j * riser - tread_thickness])'}}
str_profile = 'polygon(if landing then [[0, 0], [tread_x[k], z_land - stringer_depth / 2], [tread_x[k], z_land + stringer_depth / 2], [0, riser]] else [[0, 0], [run, total_rise - stringer_depth], [run, total_rise], [0, riser]])'
str2_profile = 'polygon([[land_end, z_land - stringer_depth / 2], [run, total_rise - stringer_depth], [run, total_rise], [land_end, z_land + stringer_depth / 2]])'
R['stringer_profile_1'] = {'op': 'polygon', 'plane': 'xz', 'when': 'has_stringers', 'args': {'points': 'if landing then [[0, 0], [tread_x[k], z_land - stringer_depth / 2], [tread_x[k], z_land + stringer_depth / 2], [0, riser]] else [[0, 0], [run, total_rise - stringer_depth], [run, total_rise], [0, riser]]'}}
R['stringer_profile_2'] = {'op': 'polygon', 'plane': 'xz', 'when': 'has_stringers and landing', 'args': {'points': '[[land_end, z_land - stringer_depth / 2], [run, total_rise - stringer_depth], [run, total_rise], [land_end, z_land + stringer_depth / 2]]'}}
R['stringers'] = {'op': 'union', 'when': 'has_stringers', 'args': {'items': '[extrude(stringer_profile_1, -hw, -hw + stringer_width), extrude(stringer_profile_1, hw - stringer_width, hw), if landing then extrude(stringer_profile_2, -hw, -hw + stringer_width) else null, if landing then extrude(stringer_profile_2, hw - stringer_width, hw) else null]'},
  'note': 'Side stringers along the pitch, one pair per flight; the landing frame is not modelled.'}
R['landing_slab'] = {'op': 'box', 'when': 'has_stringers and landing', 'args': {'min': '[tread_x[k], -hw, z_land - tread_thickness - stringer_depth / 2]', 'max': '[land_end, hw, z_land]'},
  'note': 'Landing as one block under the landing tread.'}
R['outline_below'] = T['recipe']['outline_below']
R['outline_above'] = T['recipe']['outline_above']
R['treads_below'] = {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..treads return j', 'as': 'j', 'index': 'i', 'do': 'if tread_x[j] + tread_d[j] <= x_cut then line([tread_x[j] + tread_d[j], -hw], [tread_x[j] + tread_d[j], hw]) else null'}}
R['treads_above'] = {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..treads return j', 'as': 'j', 'index': 'i', 'do': 'if tread_x[j] + tread_d[j] > x_cut then line([tread_x[j] + tread_d[j], -hw], [tread_x[j] + tread_d[j], hw]) else null'}}
R['nosings'] = {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..treads return j', 'as': 'j', 'do': 'if nosing > 0 then line([tread_x[j] - nosing, -hw], [tread_x[j] - nosing, hw]) else null'}}
for k2 in ['cut_line', 'walk_line', 'arrow', 'label']: R[k2] = T['recipe'][k2]
R['railing_left_obj'] = instance('left', 'rail_path_left', '"left"', 'if structure = "waist" then min(riser + 0.05, waist_thickness - 0.01) else riser + 0.05')
R['railing_right_obj'] = instance('right', 'rail_path_right', '"right"', 'if structure = "waist" then min(riser + 0.05, waist_thickness - 0.01) else riser + 0.05')
R['plan_rails'] = {'op': 'union', 'plane': 'xy', 'args': {'items': '[if railing_left then line([0, hw - 0.05], [run, hw - 0.05]) else null, if railing_right then line([0, -hw + 0.05], [run, -hw + 0.05]) else null]'}}

reps = copy.deepcopy(T['representations'])
concrete = {'geometry': 'body', 'material': 'material'}
timber = [{'geometry': 'tread_boards', 'material': 'tread_material', 'part': 'Treads'}, {'geometry': 'risers_boards', 'material': 'tread_material', 'part': 'Risers'},
          {'geometry': 'stringers', 'material': 'if structure = "steel_stringers" then "steel" else stringer_material', 'part': 'Stringers'}, {'geometry': 'landing_slab', 'material': 'tread_material', 'part': 'Landing'}]
rails = [{'geometry': 'railing_left_obj', 'part': 'Railing'}, {'geometry': 'railing_right_obj', 'part': 'Railing'}]
reps['model.low']['items'] = [concrete, {'geometry': 'stringers', 'material': 'if structure = "steel_stringers" then "steel" else stringer_material'}, {'geometry': 'tread_boards', 'material': 'tread_material'}]
reps['model.medium']['items'] = [concrete] + timber + rails
reps['model.high']['items'] = [concrete] + timber + rails
R['step_numbers'] = {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for j in 1..treads return j', 'as': 'j', 'do': 'text([tread_x[j] + tread_d[j] / 2, -hw * 0.6], j, 0.002)'},
                     'note': 'Tread numbers, counted up the stair.'}
SYM = [{'geometry': 'outline_above', 'class': 'overhead'}, {'geometry': 'treads_above', 'class': 'overhead'}, {'geometry': 'cut_line', 'class': 'cut', 'role': 'break_line'},
       {'geometry': 'walk_line', 'class': 'annotation', 'role': 'walking_line'}, {'geometry': 'arrow', 'class': 'annotation', 'role': 'walking_line'}, {'geometry': 'label', 'class': 'annotation'}]
reps['plan.low']['items'] = SYM + [{'geometry': 'plan_rails', 'class': 'projected', 'role': 'railing_line'}]
reps['plan.medium']['items'] = SYM + [{'geometry': 'step_numbers', 'class': 'annotation', 'role': 'step_numbers'}]
reps['plan.high']['items'] = SYM + [{'geometry': 'step_numbers', 'class': 'annotation', 'role': 'step_numbers'}, {'geometry': 'nosings', 'class': 'hidden'}]
reps['elevation'] = {'context': 'elevation', 'lod': 'all', 'source': 'derived', 'ifc': {'context': 'Profile', 'targetView': 'ELEVATION_VIEW'}, 'derive': {'from': 'model.{lod}', 'method': 'project'}}

IFC = {'class': 'IfcStair', 'predefinedType': 'if landing then "TWO_STRAIGHT_RUN_STAIR" else "STRAIGHT_RUN_STAIR"',
       'property_sets': T['ifc']['property_sets'],
       'properties': {'Pset_StairCommon.NumberOfRiser': 'risers', 'Pset_StairCommon.NumberOfTreads': 'treads', 'Pset_StairCommon.RiserHeight': 'riser',
                      'Pset_StairCommon.TreadLength': 'going', 'Pset_StairCommon.NosingLength': 'nosing',
                      'Pset_StairCommon.WaistThickness': 'if structure = "waist" then waist_thickness else null'},
       'quantities': {}, 'parameter_pset': 'OPO_Parameters',
       'decomposition': 'IfcStair aggregating one IfcStairFlight per flight (two with a landing) and the landing as IfcSlab LANDING; nested railings as IfcRailing.'}
SHEET = yaml.safe_load(open('/tmp/stair-stub.yaml'))['sheet']
OBJ = {
 'id': 'stair-straight', 'name': 'Straight stair', 'version': '0.1.0', 'status': 'draft', 'priority': 'P1', 'catalogue_id': 'C-01',
 'description': 'Straight stair between two levels with an optional landing part-way: risers from the rise and the maximum riser, going, nosing, a concrete waist, solid fill, or timber or steel stringers with treads and open or closed risers, and nested handrails along the flight. Defaults are illustrative design values, not norm values; the shared stairs and handrails rule sets give UK and US limits.',
 'tags': ['stair', 'straight', 'landing', 'circulation'],
 'template': 'IfcStair',
 'references': [
   {'ref': 'ifc-4.3-add2-ifcstair', 'role': 'IFC parameters', 'used': 'Class, predefined types STRAIGHT_RUN_STAIR and TWO_STRAIGHT_RUN_STAIR, Pset_StairCommon property names.'},
   {'ref': 'uk-approved-document-k', 'role': 'rules', 'used': 'Stair and handrail limits through the shared rule sets.'},
   {'ref': 'us-irc', 'role': 'rules', 'used': 'Stair and handrail limits through the shared rule sets.'},
   {'ref': 'us-ibc', 'role': 'rules', 'used': 'Stair limits through the shared rule sets.'}],
 'sheet': SHEET,
 'parameters': P, 'slots': {},
 'rules': {'derived': DER, 'checks': CHK, 'rulesets': RS},
 'recipe': R, 'representations': reps,
 'host': {'is_host': False, 'level': 'Base on a storey, top at the next storey (or a set rise).',
          'slab_opening': {'note': 'The application cuts the upper slab over the run plus headroom; the stairs rule set headroom value is the target.'},
          'nested': NESTED},
 'handles': T['handles'],
 'materials': ['reinforced_concrete', 'timber', 'steel'],
 'ifc': IFC,
}
import re
def ren(x):
    if isinstance(x, str): return re.sub(r'(?<![\w.])going(?![\w])', 'tread_going', x)
    if isinstance(x, dict): return {k: ren(v) for k, v in x.items()}
    if isinstance(x, list): return [ren(v) for v in x]
    return x
DER2 = {}
for k, v in OBJ['rules']['derived'].items():
    DER2[k] = v if k == 'tread_going' else ren(v)
OBJ['rules']['derived'] = DER2
OBJ['rules']['checks'] = ren(OBJ['rules']['checks'])
OBJ['recipe'] = ren(OBJ['recipe'])
OBJ['ifc']['properties'] = ren(OBJ['ifc']['properties'])
for k, v in OBJ['parameters'].items():
    if v.get('type') == 'property_set':
        for pr in v.get('properties', []):
            if 'value' in pr: pr['value'] = ren(pr['value'])
# first riser offset: every drawn step is moved along the run
used = {it['geometry'] for r in OBJ['representations'].values() for it in r.get('items', [])}
plan = {it['geometry'] for n, r in OBJ['representations'].items() if n.startswith('plan') for it in r.get('items', [])}
for g in sorted(used):
    OBJ['recipe'][g + '_placed'] = {'op': 'move', **({'plane': 'xy'} if g in plan else {}), 'when': f'{g} != null', 'args': {'geometry': g, 'by': '[first_riser_offset, 0]' if g in plan else '[first_riser_offset, 0, 0]'}}
for r in OBJ['representations'].values():
    if 'items' in r:
        r['items'] = [{**it, 'geometry': it['geometry'] + '_placed'} for it in r['items']]
for h in OBJ['handles']:
    h['at'] = ren(h['at']).replace('[', '[first_riser_offset + ', 1)
OBJ['_plan_method'] = 'project'  # stairs: what is seen below the cut, no section hatch
OBJ['_exclude_plan_by_lod'] = {'low': ['Railing']}  # low: the railing is a single line
print(dump(OBJ), end='')
