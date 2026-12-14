"""O-08 casement / tilt-turn window with an editable outline."""
import sys, yaml, copy; sys.path.insert(0, '/home/claude/stage/objects')
from emit import dump
T = yaml.safe_load(open('/tmp/expw/object.yaml'))
STUB = yaml.safe_load(open('/tmp/window-stub.yaml'))
L = lambda d, lab, grp, lo, hi, desc=None, vis=None: {k: v for k, v in [('type', 'length'), ('default', d), ('label', lab), ('group', grp), ('visible', vis), ('limits', {'min': lo, 'max': hi}), ('description', desc)] if v is not None}
OPS = ['fixed', 'side_left', 'side_right', 'tilt_turn_left', 'tilt_turn_right', 'tilt', 'top_hung', 'sliding_left', 'sliding_right']
RECT = 'outline_mode = "rectangle"'
P = {}
P['outline_mode'] = copy.deepcopy(T['parameters']['outline_mode'])
P['width'] = copy.deepcopy(T['parameters']['width']); P['width']['default'] = 1.2
P['height'] = copy.deepcopy(T['parameters']['height']); P['height']['default'] = 1.35
P['sill_height'] = copy.deepcopy(T['parameters']['sill_height']); P['sill_height']['default'] = 0.9
P['nominal_reference'] = {'type': 'choice', 'default': 'opening', 'label': 'Width and height refer to', 'group': 'Size', 'options': ['opening', 'frame_outside', 'rough_opening'],
    'option_labels': {'opening': 'Wall opening', 'frame_outside': 'Frame outside', 'rough_opening': 'Rough opening (US framing; the same as the wall opening here)'}}
P['fitting_gap'] = L(0.01, 'Fitting gap round the frame', 'Frame', 0.0, 0.05)
P['panels'] = {'type': 'integer', 'default': 2, 'label': 'Panels', 'group': 'Panels', 'visible': RECT, 'limits': {'min': 1, 'max': 3}}
for i, d in [(1, 'side_left'), (2, 'tilt_turn_right'), (3, 'fixed')]:
    P[f'panel_{i}_operation'] = {'type': 'choice', 'default': d, 'label': f'Panel {i}', 'group': 'Panels', 'options': OPS, 'visible': f'{RECT} and panels >= {i}',
        'option_labels': {'fixed': 'Fixed', 'side_left': 'Side-hung, hinges left', 'side_right': 'Side-hung, hinges right', 'tilt_turn_left': 'Tilt-turn, hinges left', 'tilt_turn_right': 'Tilt-turn, hinges right', 'tilt': 'Bottom-hung, tilts in', 'top_hung': 'Top-hung, projects out', 'sliding_left': 'Sliding, opens to the left', 'sliding_right': 'Sliding, opens to the right'}}
P['transom'] = {'type': 'boolean', 'default': False, 'label': 'Transom with a fixed top light', 'group': 'Panels', 'visible': RECT}
P['top_light_height'] = L(0.4, 'Top light height', 'Panels', 0.15, 1.5, vis=f'{RECT} and transom')
P['opening_direction'] = {'type': 'choice', 'default': 'in', 'label': 'Sashes open', 'group': 'Panels', 'options': ['in', 'out'], 'description': 'Inward is usual in continental Europe, outward for UK and US casements.'}
P['frame_width'] = copy.deepcopy(T['parameters']['frame_width']); P['frame_width']['label'] = 'Frame width (lining thickness)'
P['frame_depth'] = copy.deepcopy(T['parameters']['frame_depth']); P['frame_depth']['default'] = 0.08
P['sash_width'] = L(0.06, 'Sash width', 'Sash', 0.03, 0.15)
P['sash_depth'] = L(0.07, 'Sash depth', 'Sash', 0.03, 0.15)
P['glass_thickness'] = copy.deepcopy(T['parameters']['glass_thickness'])
P['bar_rows'] = {'type': 'integer', 'default': 0, 'label': 'Glazing bar rows', 'group': 'Glazing bars', 'limits': {'min': 0, 'max': 8}}
P['bar_columns'] = {'type': 'integer', 'default': 0, 'label': 'Glazing bar columns (per panel)', 'group': 'Glazing bars', 'limits': {'min': 0, 'max': 8}}
P['bar_width'] = L(0.025, 'Glazing bar width', 'Glazing bars', 0.01, 0.06, vis='bar_rows > 0 or bar_columns > 0')
P['reveal_offset'] = L(0.0, 'Frame offset from the wall centre', 'Placement', -0.3, 0.3, 'Positive towards the outside (+y).')
P['interior_sill'] = {'type': 'boolean', 'default': True, 'label': 'Interior sill board', 'group': 'Sills'}
P['exterior_sill'] = {'type': 'boolean', 'default': True, 'label': 'Exterior sill', 'group': 'Sills'}
P['sill_projection'] = L(0.04, 'Sill projection beyond the wall face', 'Sills', 0.0, 0.15)
P['handle_height'] = L(0.0, 'Handle height above the sash bottom (0: centre)', 'Hardware', 0.0, 2.0)
P['frame_material'] = copy.deepcopy(T['parameters']['frame_material'])
P['lintel'] = {'type': 'boolean', 'default': False, 'label': 'Lintel over the opening', 'group': 'Lintel', 'description': 'A nested IfcBeam (LINTEL) the width of the wall, bearing on each side of the opening.'}
P['lintel_height'] = L(0.2, 'Lintel height', 'Lintel', 0.05, 1.0, vis='lintel')
P['lintel_bearing'] = L(0.15, 'Bearing on each side', 'Lintel', 0.05, 0.5, vis='lintel')
P['lintel_profile'] = {'type': 'choice', 'default': 'rectangle', 'label': 'Lintel profile', 'group': 'Lintel', 'options': ['rectangle', 'angle', 'channel', 'i_section'], 'visible': 'lintel',
                      'option_labels': {'rectangle': 'Solid rectangle (concrete, timber, stone)', 'angle': 'Steel angle', 'channel': 'Steel channel', 'i_section': 'Steel I-section'}}
P['lintel_width'] = L(0.1, 'Lintel width (steel profiles)', 'Lintel', 0.03, 0.6, 'A solid lintel takes the full wall thickness.', vis='lintel and lintel_profile != "rectangle"')
P['surround'] = {'type': 'boolean', 'default': False, 'label': 'Surround on the outside face', 'group': 'Surround',
                 'description': 'A frame round the opening on the outside of the wall (stone, render band, precast): its profile swept along the outline of the opening, so it follows arched and other outlines too.'}
P['surround_profile'] = {'type': 'choice', 'default': 'flat', 'label': 'Surround profile', 'group': 'Surround', 'options': ['flat', 'stepped'], 'visible': 'surround',
                         'option_labels': {'flat': 'Flat band', 'stepped': 'Stepped (two bands)'}}
P['surround_width'] = L(0.15, 'Surround width', 'Surround', 0.02, 0.6, vis='surround')
P['surround_depth'] = L(0.04, 'Surround projection from the wall', 'Surround', 0.005, 0.3, vis='surround')
P['surround_material'] = {'type': 'material', 'default': 'render', 'label': 'Surround material', 'group': 'Surround', 'options': 'materials', 'visible': 'surround'}
P['lintel_material'] = {'type': 'material', 'default': 'reinforced_concrete', 'label': 'Lintel material', 'group': 'Lintel', 'options': 'materials', 'visible': 'lintel'}
for k, v in T['parameters'].items():
    if v.get('type') == 'property_set': P[k] = v
for k in ['host_kind', 'predefined_type', 'object_type', 'recess_depth', 'recess_side']:
    pass
DER = copy.deepcopy(T['rules']['derived'])
for k in ['is_recess', 'y_from', 'y_to', 'z_from', 'z_to', 'depth']:
    DER.pop(k)
DER = {'is_recess': 'false', 'y_from': 'host.y_min - 0.01', 'y_to': 'host.y_max + 0.01', 'z_from': 'host.bottom - 0.01', 'z_to': 'host.top + 0.01', 'depth': 'host.thickness', **DER}
DER.update({
 'rect': RECT,
 'n': 'if rect then panels else 1',
 'ops': {'expr': 'if rect then sublist([panel_1_operation, panel_2_operation, panel_3_operation], 1, n) else ["fixed"]', 'note': 'A custom outline has one fixed panel: sashes need straight hinge edges.'},
 'fy': 'reveal_offset', 'fd2': 'frame_depth / 2',
 'x0': '-width / 2 + fitting_gap', 'x1': 'width / 2 - fitting_gap', 'z0': 'sill_height + fitting_gap', 'z1': 'sill_height + height - fitting_gap',
 'zi1': 'if transom then z1 - frame_width - top_light_height - frame_width else z1 - frame_width',
 'pw': {'expr': '(x1 - x0 - 2 * frame_width - (n - 1) * frame_width) / n', 'note': 'Clear width of each panel inside the frame and mullions.'},
 'px': {'expr': 'for i in 1..n return x0 + frame_width + (i - 1) * (pw + frame_width)', 'note': 'Left edge of each panel.'},
 'sy': {'expr': 'if opening_direction = "in" then fy - fd2 + sash_depth / 2 else fy + fd2 - sash_depth / 2', 'note': 'Sash centre, on the opening side of the frame.'},
 'hinge_left': {'expr': 'for o in ops return o = "side_left" or o = "tilt_turn_left" or o = "sliding_left"', 'note': 'Side-hung with hinges on the left (or sliding to the left): the handle is on the right.'},
 'side_hung': 'for o in ops return o = "side_left" or o = "side_right" or o = "tilt_turn_left" or o = "tilt_turn_right"',
 'sliding': 'for o in ops return o = "sliding_left" or o = "sliding_right"',
 'sy_p': {'expr': 'for i in 1..n return if sliding[i] then fy + (if modulo(i, 2) = 1 then -1 else 1) * sash_depth / 2 else sy', 'note': 'Sash centre of each panel; sliding sashes run on two tracks.'},
 'zm': '(z0 + frame_width + zi1) / 2',
 'slide_from': {'expr': 'for i in 1..n return if ops[i] = "sliding_left" then px[i] + pw * 0.8 else px[i] + pw * 0.2', 'note': 'Tail of each sliding arrow.'},
 'slide_to': {'expr': 'for i in 1..n return if ops[i] = "sliding_left" then px[i] + pw * 0.2 else px[i] + pw * 0.8', 'note': 'Head of each sliding arrow: the way the sash slides, the same in plan and elevation.'},
 'slide_dir': 'for i in 1..n return if slide_to[i] > slide_from[i] then 1 else -1',
 'opens': 'for o in ops return o != "fixed"',
 'sash_inner_w': 'pw - 2 * sash_width', 'sash_inner_h': 'zi1 - (z0 + frame_width) - 2 * sash_width',
 'net_area': {'expr': 'if count(index_of(opens, true)) > 0 then sash_inner_w * sash_inner_h else 0', 'note': 'Net clear opening of one opening sash (for escape windows).'},
 'outline_closed': 'append(profile_points, profile_points[1])',
 'band_path': {'expr': 'concatenate([[(profile_points[1][1] + profile_points[2][1]) / 2, (profile_points[1][2] + profile_points[2][2]) / 2]], sublist(outline_closed, 2, count(outline_closed) - 1), [[(profile_points[1][1] + profile_points[2][1]) / 2, (profile_points[1][2] + profile_points[2][2]) / 2]])',
               'note': 'The outline as a path starting mid-edge, so the band closes without a corner at its ends.'},
 'outline_ccw': {'expr': 'sum(for i in 1..count(profile_points) return profile_points[i][1] * profile_points[modulo(i, count(profile_points)) + 1][2] - profile_points[modulo(i, count(profile_points)) + 1][1] * profile_points[i][2]) > 0', 'note': 'Counter-clockwise outlines have their inside on the left.'},
})
CHK = copy.deepcopy(T['rules']['checks'])
CHK.pop('rectangle_only', None); CHK.pop('recess_fits', None)
CHK.update({
 'panels_fit': {'expr': 'pw > 2 * sash_width + 0.05', 'severity': 'error', 'message': 'The panels are too narrow for frame, mullions and sashes.'},
 'transom_fits': {'expr': 'not(transom) or zi1 - z0 > 0.3', 'severity': 'error', 'message': 'The top light leaves no room for the panels below.'},
 'escape_area': {'expr': 'rules.escape_windows = null or net_area >= rules.escape_windows.net_area_min', 'severity': 'warning', 'message': 'No sash gives the net clear opening the active escape window rule set requires.'},
 'escape_sill': {'expr': 'rules.escape_windows = null or sill_height <= rules.escape_windows.sill_max', 'severity': 'warning', 'message': 'The sill is higher than the active escape window rule set allows.'},
 'guard_needed': {'expr': 'rules.guards = null or rules.guards.height_min = null or sill_height >= rules.guards.height_min', 'severity': 'warning', 'message': 'The sill is below the guard height: a guard or safety glazing is needed.'},
})
RS = {'escape_windows': {'default': None, 'note': 'Off by default. Shared variants (library rulesets/escape_windows).', 'fields': {'net_area_min': 'number', 'sill_max': 'length'}},
      'guards': {'default': None, 'note': 'Off by default. Shared variants (library rulesets/guards).', 'fields': {'height_min': 'length'}}}
R = copy.deepcopy(T['recipe'])
for k in ['frame', 'glass', 'plan_frame', 'plan_glass', 'plan_sill', 'plan_wall', 'plan_wall_cross', 'plan_slab_cross', 'elev_cross']:
    R.pop(k, None)
for k in ['profile_plan', 'void_slab']:
    R.pop(k, None)
R['void_wall'].pop('when', None)
R['void'] = {'op': 'union', 'args': {'items': '[void_wall]'}}
box_frame = '[box([x0, fy - fd2, z0], [x0 + frame_width, fy + fd2, z1]), box([x1 - frame_width, fy - fd2, z0], [x1, fy + fd2, z1]), box([x0 + frame_width, fy - fd2, z1 - frame_width], [x1 - frame_width, fy + fd2, z1]), box([x0 + frame_width, fy - fd2, z0], [x1 - frame_width, fy + fd2, z0 + frame_width])]'
R.update({
 'frame_rect': {'op': 'union', 'when': 'rect', 'args': {'items': box_frame + ' '}},
 'mullions': {'op': 'for_each', 'when': 'rect and n > 1', 'args': {'items': 'for i in 1..n - 1 return i', 'as': 'i', 'do': 'box([px[i] + pw, fy - fd2, z0 + frame_width], [px[i] + pw + frame_width, fy + fd2, zi1])'}},
 'transom_bar': {'op': 'box', 'when': 'rect and transom', 'args': {'min': '[x0 + frame_width, fy - fd2, zi1]', 'max': '[x1 - frame_width, fy + fd2, zi1 + frame_width]'}},
 'top_light': {'op': 'box', 'when': 'rect and transom', 'args': {'min': '[x0 + frame_width, fy - glass_thickness / 2, zi1 + frame_width]', 'max': '[x1 - frame_width, fy + glass_thickness / 2, z1 - frame_width]'}},
 'sashes': {'op': 'for_each', 'when': 'rect', 'args': {'items': 'for i in 1..n return i', 'as': 'i',
   'do': 'if opens[i] then union([box([px[i], sy_p[i] - sash_depth / 2, z0 + frame_width], [px[i] + sash_width, sy_p[i] + sash_depth / 2, zi1]), box([px[i] + pw - sash_width, sy_p[i] - sash_depth / 2, z0 + frame_width], [px[i] + pw, sy_p[i] + sash_depth / 2, zi1]), box([px[i] + sash_width, sy_p[i] - sash_depth / 2, zi1 - sash_width], [px[i] + pw - sash_width, sy_p[i] + sash_depth / 2, zi1]), box([px[i] + sash_width, sy_p[i] - sash_depth / 2, z0 + frame_width], [px[i] + pw - sash_width, sy_p[i] + sash_depth / 2, z0 + frame_width + sash_width])]) else null'}},
 'panes': {'op': 'for_each', 'when': 'rect', 'args': {'items': 'for i in 1..n return i', 'as': 'i',
   'do': 'if opens[i] then box([px[i] + sash_width, sy_p[i] - glass_thickness / 2, z0 + frame_width + sash_width], [px[i] + pw - sash_width, sy_p[i] + glass_thickness / 2, zi1 - sash_width]) else box([px[i], fy - glass_thickness / 2, z0 + frame_width], [px[i] + pw, fy + glass_thickness / 2, zi1])'}},
 'bars': {'op': 'for_each', 'when': 'rect and (bar_rows > 0 or bar_columns > 0)', 'args': {'items': 'for i in 1..n return i', 'as': 'i',
   'do': 'union(concatenate(for r in 1..max(bar_rows, 1) return if bar_rows > 0 then box([px[i], fy - glass_thickness, z0 + frame_width + r * (zi1 - z0 - frame_width) / (bar_rows + 1) - bar_width / 2], [px[i] + pw, fy + glass_thickness, z0 + frame_width + r * (zi1 - z0 - frame_width) / (bar_rows + 1) + bar_width / 2]) else null, for c in 1..max(bar_columns, 1) return if bar_columns > 0 then box([px[i] + c * pw / (bar_columns + 1) - bar_width / 2, fy - glass_thickness, z0 + frame_width], [px[i] + c * pw / (bar_columns + 1) + bar_width / 2, fy + glass_thickness, zi1]) else null))'},
   'note': 'Glazing bars across each panel, over the glass on both faces.'},
 'handles': {'op': 'for_each', 'when': 'rect', 'args': {'items': 'for i in 1..n return i', 'as': 'i',
   'do': 'if opens[i] then box([(if not(side_hung[i] or sliding[i]) then px[i] + pw / 2 else if hinge_left[i] then px[i] + pw - sash_width / 2 else px[i] + sash_width / 2) - 0.015, (if opening_direction = "in" then sy_p[i] - sash_depth / 2 - 0.05 else sy_p[i] + sash_depth / 2), (if ops[i] = "tilt" then zi1 - sash_width / 2 else if ops[i] = "top_hung" then z0 + frame_width + sash_width / 2 else if handle_height > 0 then z0 + frame_width + handle_height else zm) - 0.07], [(if not(side_hung[i] or sliding[i]) then px[i] + pw / 2 else if hinge_left[i] then px[i] + pw - sash_width / 2 else px[i] + sash_width / 2) + 0.015, (if opening_direction = "in" then sy_p[i] - sash_depth / 2 else sy_p[i] + sash_depth / 2 + 0.05), (if ops[i] = "tilt" then zi1 - sash_width / 2 else if ops[i] = "top_hung" then z0 + frame_width + sash_width / 2 else if handle_height > 0 then z0 + frame_width + handle_height else zm) + 0.07]) else null'}},
 # custom outline: frame ring and one fixed pane, following the outline
 'frame_ring_2d': {'op': 'band', 'plane': 'xz', 'when': 'not(rect)', 'args': {'path': 'band_path', 'left': 'if outline_ccw then frame_width else 0', 'right': 'if outline_ccw then 0 else -frame_width'}},
 'pane_2d': {'op': 'difference', 'plane': 'xz', 'when': 'not(rect)', 'args': {'a': 'profile', 'b': 'frame_ring_2d'}},
 'frame_custom': {'op': 'extrude', 'plane': 'xz', 'when': 'not(rect)', 'args': {'profile': 'frame_ring_2d', 'from': 'fy - fd2', 'to': 'fy + fd2'}},
 'pane_custom': {'op': 'extrude', 'plane': 'xz', 'when': 'not(rect)', 'args': {'profile': 'pane_2d', 'from': 'fy - glass_thickness / 2', 'to': 'fy + glass_thickness / 2'}},
 'sill_inside': {'op': 'box', 'when': 'interior_sill', 'args': {'min': '[x0 - 0.02, host.y_min - sill_projection, sill_height - 0.02]', 'max': '[x1 + 0.02, fy - fd2, sill_height]'}},
 'sill_outside': {'op': 'box', 'when': 'exterior_sill', 'args': {'min': '[x0 - 0.03, fy + fd2, sill_height - 0.03]', 'max': '[x1 + 0.03, host.y_max + sill_projection, sill_height]'}},
 # plan (cut through jambs and glass)
 'plan_frame': {'op': 'union', 'plane': 'xy', 'args': {'items': '[rectangle([x0, fy - fd2], [x0 + frame_width, fy + fd2]), rectangle([x1 - frame_width, fy - fd2], [x1, fy + fd2])]'}},
 'plan_mullions': {'op': 'for_each', 'plane': 'xy', 'when': 'rect and n > 1', 'args': {'items': 'for i in 1..n - 1 return i', 'as': 'i', 'do': 'rectangle([px[i] + pw, fy - fd2], [px[i] + pw + frame_width, fy + fd2])'}},
 'plan_glass': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for i in 1..n return i', 'as': 'i', 'do': 'line([px[i], fy], [px[i] + pw, fy])'}},
 'plan_sills': {'op': 'union', 'plane': 'xy', 'args': {'items': '[if interior_sill then rectangle([x0 - 0.02, host.y_min - sill_projection], [x1 + 0.02, fy - fd2]) else null, if exterior_sill then rectangle([x0 - 0.03, fy + fd2], [x1 + 0.03, host.y_max + sill_projection]) else null]'}},
 # elevation opening symbols (as seen from the inside, -y): two vertices on the hinge side, one on the opening side
 'elev_symbols': {'op': 'for_each', 'plane': 'xz', 'when': 'rect', 'args': {'items': 'for i in 1..n return i', 'as': 'i',
   'do': 'if not(opens[i]) then null else union(['
         'if side_hung[i] and hinge_left[i] then polyline([[px[i], z0 + frame_width], [px[i] + pw, zm], [px[i], zi1]]) else null, '
         'if side_hung[i] and not(hinge_left[i]) then polyline([[px[i] + pw, z0 + frame_width], [px[i], zm], [px[i] + pw, zi1]]) else null, '
         'if ops[i] = "tilt" or ops[i] = "tilt_turn_left" or ops[i] = "tilt_turn_right" then polyline([[px[i], z0 + frame_width], [px[i] + pw / 2, zi1], [px[i] + pw, z0 + frame_width]]) else null, '
         'if ops[i] = "top_hung" then polyline([[px[i], zi1], [px[i] + pw / 2, z0 + frame_width], [px[i] + pw, zi1]]) else null, '
         'if sliding[i] then union([line([slide_from[i], zm], [slide_to[i], zm]), polyline([[slide_to[i] - slide_dir[i] * 0.08, zm + 0.05], [slide_to[i], zm], [slide_to[i] - slide_dir[i] * 0.08, zm - 0.05]])]) else null])'},
   'note': 'Dashed in drawings (role opening). Lines meet on the opening side; tilt draws the bottom hinge; sliding draws an arrow.'},
 # plan opening symbols: side-hung sashes drawn open 90° with their swing arc
 'plan_swings': {'op': 'for_each', 'plane': 'xy', 'when': 'rect', 'args': {'items': 'for i in 1..n return i', 'as': 'i',
   'do': 'if not(side_hung[i]) then null else union(['
         'line([if hinge_left[i] then px[i] else px[i] + pw, sy_p[i]], [if hinge_left[i] then px[i] else px[i] + pw, sy_p[i] + (if opening_direction = "in" then -pw else pw)]), '
         'polyline(for a in 0..9 return [(if hinge_left[i] then px[i] + pw * cos(a * 10) else px[i] + pw - pw * cos(a * 10)), sy_p[i] + (if opening_direction = "in" then -1 else 1) * pw * sin(a * 10)])])'},
   'note': 'The open sash and its swing, dashed in drawings (role opening).'},
 'plan_slides': {'op': 'for_each', 'plane': 'xy', 'when': 'rect', 'args': {'items': 'for i in 1..n return i', 'as': 'i',
   'do': 'if not(sliding[i]) then null else union([line([slide_from[i], sy_p[i] - 0.06], [slide_to[i], sy_p[i] - 0.06]), polyline([[slide_to[i] - slide_dir[i] * 0.06, sy_p[i] - 0.03], [slide_to[i], sy_p[i] - 0.06], [slide_to[i] - slide_dir[i] * 0.06, sy_p[i] - 0.09]])])'}},
 # surround: the profile swept round the outline of the opening on the outside face
 'surround_2d': {'op': 'band', 'plane': 'xz', 'when': 'surround', 'args': {'path': 'band_path', 'left': 'if outline_ccw then 0 else surround_width', 'right': 'if outline_ccw then -surround_width else 0'}},
 'surround_outer_2d': {'op': 'band', 'plane': 'xz', 'when': 'surround and surround_profile = "stepped"', 'args': {'path': 'band_path', 'left': 'if outline_ccw then -surround_width / 2 else surround_width', 'right': 'if outline_ccw then -surround_width else surround_width / 2'}},
 'surround_body': {'op': 'extrude', 'plane': 'xz', 'when': 'surround', 'args': {'profile': 'surround_2d', 'from': 'host.y_max', 'to': 'host.y_max + (if surround_profile = "stepped" then surround_depth / 2 else surround_depth)'}},
 'surround_step': {'op': 'extrude', 'plane': 'xz', 'when': 'surround and surround_profile = "stepped"', 'args': {'profile': 'surround_outer_2d', 'from': 'host.y_max', 'to': 'host.y_max + surround_depth'}},
 # lintel over the opening (a nested IfcBeam LINTEL in the wall)
 'lintel_obj': {'op': 'instance', 'when': 'lintel', 'args': {'object': '"opo-format.org/library/templates/IfcBeam"',
   'values': '{predefined_type: "LINTEL", profile_kind: lintel_profile, width: if lintel_profile = "rectangle" then host.thickness else lintel_width, depth: lintel_height, justification_v: "bottom", material: lintel_material}',
   'inputs': '{path: [[x0 - fitting_gap - lintel_bearing, (host.y_min + host.y_max) / 2, z1 + fitting_gap], [x1 + fitting_gap + lintel_bearing, (host.y_min + host.y_max) / 2, z1 + fitting_gap]]}'},
   'note': 'Optional: the lintel belongs to the wall, but placing it with the window keeps it sized to the opening.'},
})
reps = copy.deepcopy(T['representations'])
model = [{'geometry': 'void', 'role': 'void'},
         {'geometry': 'frame_rect', 'material': 'frame_material', 'part': 'Frame'}, {'geometry': 'mullions', 'material': 'frame_material', 'part': 'Frame'},
         {'geometry': 'transom_bar', 'material': 'frame_material', 'part': 'Frame'}, {'geometry': 'frame_custom', 'material': 'frame_material', 'part': 'Frame'},
         {'geometry': 'sashes', 'material': 'frame_material', 'part': 'Sash'},
         {'geometry': 'panes', 'material': '"glass"', 'part': 'Glazing'}, {'geometry': 'top_light', 'material': '"glass"', 'part': 'Glazing'}, {'geometry': 'pane_custom', 'material': '"glass"', 'part': 'Glazing'},
         {'geometry': 'bars', 'material': 'frame_material', 'part': 'Glazing bars'},
         {'geometry': 'sill_inside', 'material': 'frame_material', 'part': 'Sill'}, {'geometry': 'sill_outside', 'material': '"aluminium"', 'part': 'Sill'}]
reps['model.low']['items'] = [{'geometry': 'void', 'role': 'void'}, {'geometry': 'frame_rect', 'material': 'frame_material', 'part': 'Frame'}, {'geometry': 'mullions', 'material': 'frame_material', 'part': 'Frame'}, {'geometry': 'frame_custom', 'material': 'frame_material', 'part': 'Frame'}, {'geometry': 'pane_custom', 'material': '"glass"'}]
reps['model.medium']['items'] = model
model = model + [{'geometry': 'lintel_obj', 'part': 'Lintel'}, {'geometry': 'surround_body', 'material': 'surround_material', 'part': 'Surround'}, {'geometry': 'surround_step', 'material': 'surround_material', 'part': 'Surround'}]
reps['model.medium']['items'] = model
reps['model.high']['items'] = model + [{'geometry': 'handles', 'material': '"aluminium"', 'part': 'Hardware'}]
plan = [{'geometry': 'plan_frame', 'class': 'cut'}, {'geometry': 'plan_mullions', 'class': 'cut'}, {'geometry': 'plan_glass', 'class': 'cut'}, {'geometry': 'plan_sills', 'class': 'projected'}, {'geometry': 'plan_swings', 'class': 'annotation', 'role': 'opening'}, {'geometry': 'plan_slides', 'class': 'annotation', 'role': 'opening'}]
for r in ['plan.low', 'plan.medium', 'plan.high']: reps[r]['items'] = plan
reps['plan.low']['items'] = reps['plan.low']['items'] + [{'geometry': 'plan_glass', 'class': 'projected', 'role': 'glass_line'}]
reps['plan.medium']['items'] = reps['plan.medium']['items'] + [{'geometry': 'plan_glass', 'class': 'projected', 'role': 'glass_line'}]
OBJ_EXCLUDE = {'medium': ['Sash', 'Glazing', 'Glazing bars', 'Hardware']}
reps['elevation']['items'] = [{'geometry': 'elev_symbols', 'class': 'annotation', 'role': 'opening'}]
part = ('if not(rect) then "SINGLE_PANEL" else if not(transom) then (if n = 1 then "SINGLE_PANEL" else if n = 2 then "DOUBLE_PANEL_VERTICAL" else "TRIPLE_PANEL_VERTICAL") '
        'else if n = 1 then "DOUBLE_PANEL_HORIZONTAL" else "USERDEFINED"')
IFC = {'class': 'IfcWindow', 'predefinedType': '"WINDOW"', 'property_sets': T['ifc']['property_sets'],
       'properties': {'bsi::ifc::prop::OverallWidth': 'open_width', 'bsi::ifc::prop::OverallHeight': 'open_height', 'bsi::ifc::prop::PartitioningType': part,
                      'Pset_WindowLiningProperties.LiningDepth': 'frame_depth', 'Pset_WindowLiningProperties.LiningThickness': 'frame_width',
                      'Pset_WindowLiningProperties.MullionThickness': 'if n > 1 then frame_width else null', 'Pset_WindowLiningProperties.TransomThickness': 'if transom then frame_width else null'},
       'quantities': T['ifc']['quantities'], 'parameter_pset': 'OPO_Parameters',
       'decomposition': 'IfcWindow with one Pset_WindowPanelProperties per panel (OperationType from the panel operation).'}
OBJ = {
 'id': 'window-casement', 'name': 'Casement / tilt-turn window', 'version': '0.1.0', 'status': 'draft', 'priority': 'P1', 'catalogue_id': 'O-08',
 'description': 'Window in a wall opening with 1–3 panels, each fixed, side-hung or tilt-turn, opening in or out, an optional transom with a fixed top light, frame, mullions, sashes, glazing, glazing bars, interior and exterior sills and handles. In custom outline mode the frame follows the outline and the window has one fixed pane. Defaults are illustrative design values, not maker or norm values; the escape windows and guards rule sets add checks.',
 'tags': ['window', 'casement', 'tilt-turn', 'outline', 'openings'], 'template': 'IfcWindow',
 'references': [
   {'ref': 'ifc-4.3-add2-ifcwindow', 'role': 'IFC parameters', 'used': 'Class, PartitioningType, Pset_WindowLiningProperties and Pset_WindowPanelProperties names.'},
   {'ref': 'us-irc', 'role': 'rules', 'used': 'Escape window and guard checks through the shared rule sets.'}],
 'sheet': STUB['sheet'], 'parameters': P, 'slots': copy.deepcopy(T['slots']),
 'rules': {'derived': DER, 'checks': CHK, 'rulesets': RS}, 'recipe': R, 'representations': reps,
 'host': T['host'], 'handles': T['handles'],
 'materials': ['painted_timber', 'glass', 'aluminium', 'reinforced_concrete', 'steel', 'render'],
 'ifc': IFC,
}
import re
def nr(x):
    if isinstance(x, str): return re.sub(r'(?<![\w.])height(?![\w])', 'oh', re.sub(r'(?<![\w.])width(?![\w])', 'ow', x))
    if isinstance(x, dict): return {k: (v if k in ('note', 'message', 'parameter', 'label', 'description') else nr(v)) for k, v in x.items()}
    if isinstance(x, list): return [nr(v) for v in x]
    return x
der = {'ow': {'expr': 'if nominal_reference = "frame_outside" then width + 2 * fitting_gap else width', 'note': 'Width of the wall opening.'},
       'oh': {'expr': 'if nominal_reference = "frame_outside" then height + 2 * fitting_gap else height', 'note': 'Height of the wall opening.'}}
der.update({k: nr(v) for k, v in OBJ['rules']['derived'].items()})
OBJ['rules']['derived'] = der
OBJ['rules']['checks'] = nr(OBJ['rules']['checks'])
OBJ['recipe'] = nr(OBJ['recipe'])
OBJ['handles'] = nr(OBJ['handles'])
OBJ['_exclude_plan_by_lod'] = OBJ_EXCLUDE  # medium: frame and glass line, no sashes
print(dump(OBJ), end='')
