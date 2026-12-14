"""O-16 stick curtain wall and its two component objects (proposal 0001).
Usage: curtain_wall.py mullion|panel|stick"""
import sys, yaml; sys.path.insert(0, '/home/claude/stage/objects')
from emit import dump
KIND = sys.argv[1]
L = lambda d, lab, grp, lo, hi, desc=None, vis=None: {k: v for k, v in [('type', 'length'), ('default', d), ('label', lab), ('group', grp), ('visible', vis), ('limits', {'min': lo, 'max': hi}), ('description', desc)] if v is not None}

def frame_of(d, n):
    """FEEL for the sweep frame of direction d (as opo's sweep builds it) and the roll that turns
    the profile's u axis onto the normal n."""
    return {
        'up_ref': f'if abs({d}[3]) < 0.99 then [0, 0, 1] else [1, 0, 0]',
        'across_raw': f'[up_ref[2] * {d}[3] - up_ref[3] * {d}[2], up_ref[3] * {d}[1] - up_ref[1] * {d}[3], up_ref[1] * {d}[2] - up_ref[2] * {d}[1]]',
        'across': 'for k in 1..3 return across_raw[k] / sqrt(across_raw[1] * across_raw[1] + across_raw[2] * across_raw[2] + across_raw[3] * across_raw[3])',
        'vert': f'[{d}[2] * across[3] - {d}[3] * across[2], {d}[3] * across[1] - {d}[1] * across[3], {d}[1] * across[2] - {d}[2] * across[1]]',
        'roll': {'expr': f'atan2({n}[1] * vert[1] + {n}[2] * vert[2] + {n}[3] * vert[3], {n}[1] * across[1] + {n}[2] * across[2] + {n}[3] * across[3])',
                 'note': 'Turns the profile so its u axis points to the front (the normal).'},
    }

MODEL = lambda items, lods=('low', 'medium', 'high'): {f'model.{l}': {'context': 'model', 'lod': l, 'source': 'authored',
    'ifc': {'context': 'Body', 'targetView': 'MODEL_VIEW'}, 'items': items} for l in lods}
PLAN = lambda items: {f'plan.{l}': {'context': 'plan', 'lod': l, 'source': 'authored',
    'ifc': {'context': 'Plan', 'targetView': 'PLAN_VIEW'}, 'items': items} for l in ('low', 'medium', 'high')}
REF_IFC = lambda cls, used: {'ref': f'ifc-4.3-add2-{cls.lower()}', 'role': 'IFC parameters', 'used': used}

if KIND == 'mullion':
    P = {
     'profile_width': L(0.05, 'Face width', 'Profile', 0.02, 0.2, 'Visible width of the member.'),
     'profile_depth': L(0.15, 'Depth behind the glass', 'Profile', 0.03, 0.6),
     'joint': {'type': 'choice', 'default': 'captured', 'label': 'Glazing joint', 'group': 'Profile', 'options': ['captured', 'butt_joint', 'ssg'],
               'option_labels': {'captured': 'Captured (pressure plate and cap)', 'butt_joint': 'Butt joint (silicone, no cap)', 'ssg': 'Structural silicone glazing (flush)'}},
     'cap_depth': L(0.02, 'Cap depth', 'Profile', 0.005, 0.1, vis='joint = "captured"'),
     'glass_thickness': L(0.032, 'Glass pocket (glass thickness)', 'Profile', 0.006, 0.08),
     'glass_offset': L(0.0, 'Gap from the glass to the mullion face', 'Profile', 0.0, 0.05, 'Gasket or pressure space between the back of the glass and the front of the member.'),
     'shape': {'type': 'choice', 'default': 'straight', 'label': 'Shape', 'group': 'Profile', 'options': ['straight', 'corner_outside', 'corner_inside'],
               'option_labels': {'straight': 'Straight member', 'corner_outside': 'Outside corner post', 'corner_inside': 'Inside corner post'},
               'description': 'A corner post takes the directions of the two faces from the cells on either side and follows both glass planes. Outside corner: a post square to both faces, the glass stopping at it. Inside corner: an L-shaped post behind the meeting glass.'},
     'glass_shift': L(0.0, 'Glass centre in front of the grid line', 'Placement', -0.5, 0.5, 'Passed by the curtain wall from where its drawn line sits on the glass (outer face, centre or inner face) and its offset; the member moves with the glass.'),
     'trim_start': L(0.0, 'Trim at the start', 'Placement', -0.5, 1.0, 'Passed by the curtain wall: half the width of the member it stops at, or negative to run past a border.'),
     'trim_end': L(0.0, 'Trim at the end', 'Placement', -0.5, 1.0),
     'material': {'type': 'material', 'default': 'aluminium', 'label': 'Material', 'group': 'Material', 'options': 'materials'},
    }
    SL = {'path': {'type': 'polyline3', 'default': [[0.0, 0.0, 0.0], [0.0, 0.0, 3.0]], 'description': 'The grid segment the member runs along (frame interface).'},
          'normal': {'type': 'point', 'default': [0.0, -1.0, 0.0], 'description': 'Front of the façade (frame interface).'}}
    DER = {
     'length': 'sqrt((path[2][1] - path[1][1]) * (path[2][1] - path[1][1]) + (path[2][2] - path[1][2]) * (path[2][2] - path[1][2]) + (path[2][3] - path[1][3]) * (path[2][3] - path[1][3]))',
     'dir': 'for k in 1..3 return (path[2][k] - path[1][k]) / length',
     'p_start': 'for k in 1..3 return path[1][k] + dir[k] * trim_start + normal[k] * glass_shift',
     'p_end': 'for k in 1..3 return path[2][k] - dir[k] * trim_end + normal[k] * glass_shift',
     'side': '[dir[2] * normal[3] - dir[3] * normal[2], dir[3] * normal[1] - dir[1] * normal[3], dir[1] * normal[2] - dir[2] * normal[1]]',
     **frame_of('dir', 'normal'),
     'vertical': 'abs(dir[3]) > 0.99',
 'is_corner': {'expr': 'shape != "straight" and vertical and left_cell != null and right_cell != null', 'note': 'A corner post needs the cells on both sides.'},
 'ca': {'expr': 'if not(is_corner) then null else if (path[1][1] - left_cell.origin[1]) * left_cell.x_axis[1] + (path[1][2] - left_cell.origin[2]) * left_cell.x_axis[2] > 0.000001 then left_cell else right_cell', 'note': 'The cell before the corner along the baseline.'},
 'cb': 'if not(is_corner) then null else if ca = left_cell then right_cell else left_cell',
 'da': 'if is_corner then ca.x_axis else [1, 0, 0]', 'db': 'if is_corner then cb.x_axis else [1, 0, 0]',
 'na': 'if is_corner then ca.normal else normal', 'nb': 'if is_corner then cb.normal else normal',
 'convex': {'expr': 'da[1] * db[2] - da[2] * db[1] > 0', 'note': 'The baseline turns left here: the front of the façade goes round the outside of the corner.'},
 'mden': {'expr': 'max(1 + na[1] * nb[1] + na[2] * nb[2], 0.01)', 'note': 'Mitre: a point offset o from both glass planes is the corner plus o (na + nb) / mden.'},
 'node': {'expr': 'if is_corner then [path[1][1] + glass_shift * (na[1] + nb[1]) / mden, path[1][2] + glass_shift * (na[2] + nb[2]) / mden] else [path[1][1] + normal[1] * glass_shift, path[1][2] + normal[2] * glass_shift]', 'note': 'The grid point moved with the glass (at a corner, the same distance from both glass planes).'},
     'cut_pts': {'expr': 'for c in [[-1, -profile_depth - glass_offset - glass_thickness / 2], [1, -profile_depth - glass_offset - glass_thickness / 2], [1, glass_thickness / 2 + (if joint = "captured" then cap_depth else 0)], [-1, glass_thickness / 2 + (if joint = "captured" then cap_depth else 0)]] return [node[1] + side[1] * c[1] * profile_width / 2 + normal[1] * c[2], node[2] + side[2] * c[1] * profile_width / 2 + normal[2] * c[2]]',
                 'note': 'Plan cut through a vertical member.'},
 'leg': {'expr': 'profile_depth + glass_offset + glass_thickness / 2', 'note': 'How far an outside corner post reaches along each face from the corner.'},
 'cap_leg': {'expr': 'if convex then leg else profile_width', 'note': 'Cap legs: to the end of the post outside, one face width inside.'},
 'q1': '[node[1] + (-(glass_offset + glass_thickness / 2)) * (na[1] + nb[1]) / mden, node[2] + (-(glass_offset + glass_thickness / 2)) * (na[2] + nb[2]) / mden]', 'q3': '[node[1] + (-leg) * (na[1] + nb[1]) / mden, node[2] + (-leg) * (na[2] + nb[2]) / mden]',
 'la': '(q1[1] - q3[1]) * da[1] + (q1[2] - q3[2]) * da[2]', 'lb': '(q3[1] - q1[1]) * db[1] + (q3[2] - q1[2]) * db[2]',
 'corner_body_pts': {'expr': 'if convex then [q1, [q1[1] + lb * db[1], q1[2] + lb * db[2]], q3, [q1[1] - la * da[1], q1[2] - la * da[2]]] else '
                         '[[path[1][1] - profile_width * da[1] - (glass_offset + glass_thickness / 2) * na[1], path[1][2] - profile_width * da[2] - (glass_offset + glass_thickness / 2) * na[2]], q1, '
                         '[path[1][1] + profile_width * db[1] - (glass_offset + glass_thickness / 2) * nb[1], path[1][2] + profile_width * db[2] - (glass_offset + glass_thickness / 2) * nb[2]], '
                         '[path[1][1] + profile_width * db[1] - leg * nb[1], path[1][2] + profile_width * db[2] - leg * nb[2]], q3, '
                         '[path[1][1] - profile_width * da[1] - leg * na[1], path[1][2] - profile_width * da[2] - leg * na[2]]]',
                         'note': 'Outside: a post behind the glass, its faces parallel and square to both glass planes. Inside: an L wrapped round the back of the corner, one face width under each pane.'},
 'corner_cap_pts': {'expr': '[[node[1] - cap_leg * da[1] + glass_thickness / 2 * na[1], node[2] - cap_leg * da[2] + glass_thickness / 2 * na[2]], [node[1] + (glass_thickness / 2) * (na[1] + nb[1]) / mden, node[2] + (glass_thickness / 2) * (na[2] + nb[2]) / mden], [node[1] + cap_leg * db[1] + glass_thickness / 2 * nb[1], node[2] + cap_leg * db[2] + glass_thickness / 2 * nb[2]], [node[1] + cap_leg * db[1] + (glass_thickness / 2 + cap_depth) * nb[1], node[2] + cap_leg * db[2] + (glass_thickness / 2 + cap_depth) * nb[2]], [node[1] + (glass_thickness / 2 + cap_depth) * (na[1] + nb[1]) / mden, node[2] + (glass_thickness / 2 + cap_depth) * (na[2] + nb[2]) / mden], [node[1] - cap_leg * da[1] + (glass_thickness / 2 + cap_depth) * na[1], node[2] - cap_leg * da[2] + (glass_thickness / 2 + cap_depth) * na[2]]]', 'note': 'An L-shaped cap in front of the glass, mitred at the corner.'},
 'face_width': {'expr': 'if shape = "corner_outside" then 2 * (profile_depth + glass_offset + glass_thickness / 2) else if shape = "corner_inside" then 0 else profile_width', 'note': 'Reported to the curtain wall (frame interface). An outside corner post reaches one leg along each face, so the glass stops that far from the corner; at an inside corner the glass runs to the corner.'},
     'depth': {'expr': 'profile_depth + glass_offset + glass_thickness / 2 + (if joint = "captured" then cap_depth else 0)', 'note': 'Reported: overall depth.'},
     'offset': {'expr': 'glass_shift + (if joint = "captured" then glass_thickness / 2 + cap_depth else glass_thickness / 2)', 'note': 'Reported: from the grid line to the front face.'},
    }
    CHK = {'length_positive': {'expr': 'length - trim_start - trim_end > 0.001', 'severity': 'error', 'message': 'The member is shorter than its trims.'}}
    R = {
     'body_profile': {'op': 'rectangle', 'plane': 'profile', 'args': {'min': '[-profile_depth - glass_offset - glass_thickness / 2, -profile_width / 2]', 'max': '[-glass_offset - glass_thickness / 2, profile_width / 2]'}},
     'cap_profile': {'op': 'rectangle', 'plane': 'profile', 'when': 'joint = "captured"', 'args': {'min': '[glass_thickness / 2, -profile_width / 2]', 'max': '[glass_thickness / 2 + cap_depth, profile_width / 2]'}},
     'body': {'op': 'sweep', 'when': 'not(is_corner)', 'args': {'profile': 'body_profile', 'path': '[p_start, p_end]', 'roll': 'roll'}},
     'cap': {'op': 'sweep', 'when': 'joint = "captured" and not(is_corner)', 'args': {'profile': 'cap_profile', 'path': '[p_start, p_end]', 'roll': 'roll'}},
     'plan_cut': {'op': 'polygon', 'plane': 'xy', 'when': 'vertical and not(is_corner)', 'args': {'points': 'cut_pts'}},
 'corner_body_2d': {'op': 'polygon', 'plane': 'xy', 'when': 'is_corner', 'args': {'points': 'corner_body_pts'}},
 'corner_cap_2d': {'op': 'polygon', 'plane': 'xy', 'when': 'is_corner and joint = "captured"', 'args': {'points': 'corner_cap_pts'}},
 'corner_body': {'op': 'extrude', 'plane': 'xy', 'when': 'is_corner', 'args': {'profile': 'corner_body_2d', 'from': 'p_start[3]', 'to': 'p_end[3]'}},
 'corner_cap': {'op': 'extrude', 'plane': 'xy', 'when': 'is_corner and joint = "captured"', 'args': {'profile': 'corner_cap_2d', 'from': 'p_start[3]', 'to': 'p_end[3]'}},
    }
    reps = {**MODEL([{'geometry': 'body', 'material': 'material', 'part': 'Mullion'}, {'geometry': 'cap', 'material': 'material', 'part': 'Cap'},
                     {'geometry': 'corner_body', 'material': 'material', 'part': 'Mullion'}, {'geometry': 'corner_cap', 'material': 'material', 'part': 'Cap'}]),
            **PLAN([{'geometry': 'plan_cut', 'class': 'cut'}, {'geometry': 'corner_body_2d', 'class': 'cut'}, {'geometry': 'corner_cap_2d', 'class': 'cut'}])}
    OBJ = {'id': 'curtain-wall-mullion', 'name': 'Curtain wall mullion or transom', 'version': '0.1.0', 'status': 'draft', 'priority': 'P1',
     'description': 'A stick curtain wall member along one grid segment: a box profile behind the glass and, for captured glazing, a pressure plate and cap in front. Fills the frame interface; trims and the front come from the curtain wall. Defaults are illustrative design values.',
     'tags': ['curtain wall', 'mullion', 'transom', 'component'], 'template': 'IfcMember',
     'references': [REF_IFC('IfcMember', 'Class and the MULLION predefined type.')],
     'sheet': {'scope': 'Member of a stick curtain wall (mullion, transom, boundary or corner) placed by O-16 on each grid segment.', 'ifc': 'IfcMember · MULLION',
               'parameters': 'Face width, depth behind the glass, joint (captured | butt_joint | ssg), cap depth, glass pocket, shape (straight | corner post), trims and neighbouring cells (from the parent).'},
     'parameters': P, 'slots': SL, 'interface': {'name': 'frame', 'inputs': ['path', 'normal', 'trim_start', 'trim_end', 'left_cell', 'right_cell'], 'reports': ['face_width', 'depth', 'offset']},
     'rules': {'derived': DER, 'checks': CHK}, 'recipe': R, 'representations': reps,
     'materials': ['aluminium', 'steel', 'timber'],
     'ifc': {'class': 'IfcMember', 'predefinedType': '"MULLION"', 'parameter_pset': 'OPO_Parameters'}}

elif KIND == 'panel':
    P = {
     'kind': {'type': 'choice', 'default': 'vision', 'label': 'Panel', 'group': 'Panel', 'options': ['vision', 'spandrel'],
              'option_labels': {'vision': 'Vision (insulating glass unit)', 'spandrel': 'Spandrel (opaque glass with an insulated back panel)'}},
     'glass_thickness': L(0.032, 'Glass unit thickness', 'Panel', 0.006, 0.08),
     'back_panel_thickness': L(0.1, 'Insulated back panel', 'Panel', 0.02, 0.3, vis='kind = "spandrel"'),
     'back_panel_gap': L(0.02, 'Gap behind the glass', 'Panel', 0.0, 0.1, vis='kind = "spandrel"'),
     'glass_material': {'type': 'material', 'default': 'glass', 'label': 'Glass', 'group': 'Material', 'options': 'materials'},
     'glass_shift': L(0.0, 'Glass centre in front of the grid line', 'Placement', -0.5, 0.5, 'Passed by the curtain wall from where its drawn line sits on the glass (outer face, centre or inner face) and its offset; the panel moves with the glass.'),
     'back_material': {'type': 'material', 'default': 'mineral_wool', 'label': 'Back panel', 'group': 'Material', 'options': 'materials', 'visible': 'kind = "spandrel"'},
    }
    SL = {'outline': {'type': 'polyline3', 'default': [[0.0, 0.0, 0.0], [1.5, 0.0, 0.0], [1.5, 0.0, 2.4], [0.0, 0.0, 2.4]],
                      'description': 'Panel outline, counter-clockwise from the front (panel interface: the cell inset by half the frame widths).'},
          'normal': {'type': 'point', 'default': [0.0, -1.0, 0.0], 'description': 'Front of the façade (panel interface).'}}
    DER = {
     'width': 'sqrt((outline[2][1] - outline[1][1]) * (outline[2][1] - outline[1][1]) + (outline[2][2] - outline[1][2]) * (outline[2][2] - outline[1][2]) + (outline[2][3] - outline[1][3]) * (outline[2][3] - outline[1][3]))',
     'height': 'sqrt((outline[4][1] - outline[1][1]) * (outline[4][1] - outline[1][1]) + (outline[4][2] - outline[1][2]) * (outline[4][2] - outline[1][2]) + (outline[4][3] - outline[1][3]) * (outline[4][3] - outline[1][3]))',
     'up': 'for k in 1..3 return (outline[4][k] - outline[1][k]) / height',
     **frame_of('up', 'normal'),
     'thickness': {'expr': 'glass_thickness', 'note': 'Reported to the curtain wall (panel interface).'},
     'offset': {'expr': 'glass_shift + glass_thickness / 2', 'note': 'Reported: from the grid line to the front face.'},
     'area': 'width * height',
    }
    CHK = {'size_positive': {'expr': 'width > 0.01 and height > 0.01', 'severity': 'error', 'message': 'The panel outline is too small (the frames are wider than the cell).'}}
    R = {
     'glass_profile': {'op': 'rectangle', 'plane': 'profile', 'args': {'min': '[glass_shift - glass_thickness / 2, 0]', 'max': '[glass_shift + glass_thickness / 2, width]'}},
     'back_profile': {'op': 'rectangle', 'plane': 'profile', 'when': 'kind = "spandrel"', 'args': {'min': '[glass_shift - glass_thickness / 2 - back_panel_gap - back_panel_thickness, 0]', 'max': '[glass_shift - glass_thickness / 2 - back_panel_gap, width]'}},
     'glass': {'op': 'sweep', 'args': {'profile': 'glass_profile', 'path': '[outline[1], outline[4]]', 'roll': 'roll'}},
     'back': {'op': 'sweep', 'when': 'kind = "spandrel"', 'args': {'profile': 'back_profile', 'path': '[outline[1], outline[4]]', 'roll': 'roll'}},
     'plan_glass': {'op': 'line', 'plane': 'xy', 'args': {'start': '[outline[1][1] + normal[1] * glass_shift, outline[1][2] + normal[2] * glass_shift]', 'end': '[outline[2][1] + normal[1] * glass_shift, outline[2][2] + normal[2] * glass_shift]'}},
    }
    reps = {**MODEL([{'geometry': 'glass', 'material': 'glass_material', 'part': 'Glazing'}, {'geometry': 'back', 'material': 'back_material', 'part': 'Back panel'}]),
            **PLAN([{'geometry': 'plan_glass', 'class': 'cut'}])}
    OBJ = {'id': 'curtain-wall-panel', 'name': 'Curtain wall panel', 'version': '0.1.0', 'status': 'draft', 'priority': 'P1',
     'description': 'A curtain wall infill panel for one grid cell: an insulating glass unit (vision) or opaque glass with an insulated back panel (spandrel). Fills the panel interface. Defaults are illustrative design values.',
     'tags': ['curtain wall', 'panel', 'glazing', 'component'], 'template': 'IfcPlate',
     'references': [REF_IFC('IfcPlate', 'Class and the CURTAIN_PANEL predefined type.')],
     'sheet': {'scope': 'Infill of a curtain wall cell placed by O-16: vision or spandrel.', 'ifc': 'IfcPlate · CURTAIN_PANEL',
               'parameters': 'Kind (vision | spandrel), glass unit thickness, back panel thickness and gap, materials.'},
     'parameters': P, 'slots': SL, 'interface': {'name': 'panel', 'inputs': ['outline', 'normal', 'insets'], 'reports': ['thickness', 'offset']},
     'rules': {'derived': DER, 'checks': CHK}, 'recipe': R, 'representations': reps,
     'materials': ['glass', 'mineral_wool', 'sheet_metal', 'aluminium'],
     'ifc': {'class': 'IfcPlate', 'predefinedType': '"CURTAIN_PANEL"', 'parameter_pset': 'OPO_Parameters'}}

else:
    STUB = yaml.safe_load(open('/tmp/cw-stub.yaml'))
    M, PN = 'opo-format.org/library/objects/curtain-wall-mullion', 'opo-format.org/library/objects/curtain-wall-panel'
    JOINT = {'type': 'choice', 'default': 'captured', 'group': 'Joints', 'options': ['captured', 'butt_joint', 'ssg'],
             'option_labels': {'captured': 'Captured (pressure plate and cap)', 'butt_joint': 'Butt joint (silicone, no cap)', 'ssg': 'Structural silicone glazing (flush)'}}
    P = {
     'module': L(1.5, 'Module (mullion spacing)', 'Grid', 0.6, 4.0, 'Target spacing; the bays are scaled to fit each straight run (best division).'),
     'storey_height': L(3.3, 'Storey height', 'Grid', 2.4, 6.0, 'The spandrel zone repeats in every storey.'),
     'spandrel_height': L(0.9, 'Spandrel zone height', 'Grid', 0.0, 2.0, 'Opaque zone at each floor, from the slab level up; 0 for full-height vision.'),
     'mullion_width': L(0.05, 'Mullion face width', 'Profiles', 0.02, 0.2),
     'mullion_depth': L(0.15, 'Mullion depth', 'Profiles', 0.03, 0.6),
     'transom_width': L(0.05, 'Transom face width', 'Profiles', 0.02, 0.2),
     'transom_depth': L(0.12, 'Transom depth', 'Profiles', 0.03, 0.6),
     'joint_vertical': {**JOINT, 'label': 'Vertical joints'},
     'joint_horizontal': {**JOINT, 'label': 'Horizontal joints'},
     'cap_depth': L(0.02, 'Cap depth', 'Joints', 0.005, 0.1),
     'glass_thickness': L(0.032, 'Glass unit thickness', 'Glazing', 0.006, 0.08),
     'glass_offset': L(0.0, 'Gap from the glass to the frame face', 'Glazing', 0.0, 0.05, 'Gasket space between the back of the glass and the frame members.'),
     'glass_plane': {'type': 'choice', 'default': 'centre', 'label': 'The drawn line is the glass', 'group': 'Glazing', 'options': ['outer', 'centre', 'inner'],
                     'option_labels': {'outer': 'Outer face', 'centre': 'Centre', 'inner': 'Inner face'},
                     'description': 'Where the baseline sits on the glass and spandrel panels; frames follow the glass.'},
     'glass_plane_offset': L(0.0, 'Glass offset from the drawn line', 'Glazing', -0.3, 0.3, 'Moves the glass, spandrels and frames forward (+, to the outside) or back (-).'),
     'fire_stops': {'type': 'boolean', 'default': True, 'label': 'Fire stops at the slab edges', 'group': 'Slab edge',
                    'description': 'A strip of mineral wool closing the gap between the frame and each slab edge above the base.'},
     'slab_edge_gap': L(0.05, 'Gap from the frame back to the slab edge', 'Slab edge', 0.0, 0.5, vis='fire_stops'),
     'fire_stop_depth': L(0.15, 'Fire stop depth (vertical)', 'Slab edge', 0.05, 0.5, vis='fire_stops'),
     'join': {'type': 'choice', 'default': 'u_continuous', 'label': 'Continuous members', 'group': 'Grid', 'options': ['u_continuous', 'v_continuous'],
              'option_labels': {'u_continuous': 'Mullions run through (stick system)', 'v_continuous': 'Transoms run through'}},
     'frame_classes': {'type': 'component', 'interface': 'frame', 'default': None, 'label': 'Frame members', 'group': 'Components', 'allowed': {'ifc_class': 'IfcMember'},
                       'classes': {'mullion': M, 'transom': M, 'jamb': M, 'head': M, 'sill': M, 'corner': M, 'corner_inside': M, 'boundary': M, 'default': M},
                       'description': 'One object per edge condition: mullion, transom, jamb (wall ends), head (top), sill (bottom) corner (outside, where the baseline turns left) and corner_inside (where it turns right).'},
     'panel_classes': {'type': 'component', 'interface': 'panel', 'default': None, 'label': 'Panels', 'group': 'Components',
                       'classes': {'vision': PN, 'spandrel': PN, 'default': PN}},
    }
    SL = {'surface': {'type': 'surface', 'default': {'baseline': [[0.0, 0.0], [6.0, 0.0], [6.0, 3.0]], 'base': 0.0, 'top': 6.6},
                      'description': 'Baseline in plan (the glass plane, front to the right) with base and top heights.'},
          'overrides': {'type': 'overrides', 'default': [], 'description': 'Edits of this placed wall: remove a transom or mullion to merge cells, change a class, put another object in a cell or on a segment.'}}
    DER = {
     'base': 'surface.base', 'top': 'surface.top', 'height': 'top - base',
     'glass_shift': {'expr': '(if glass_plane = "outer" then -glass_thickness / 2 else if glass_plane = "inner" then glass_thickness / 2 else 0) + glass_plane_offset', 'note': 'Centre of the glass in front of the baseline (+ is the outside).'},
 'corner_turns': {'expr': 'if count(surface.baseline) < 3 then [] else for k in 2..count(surface.baseline) - 1 return {x: surface.baseline[k][1], y: surface.baseline[k][2], left: (surface.baseline[k][1] - surface.baseline[k - 1][1]) * (surface.baseline[k + 1][2] - surface.baseline[k][2]) - (surface.baseline[k][2] - surface.baseline[k - 1][2]) * (surface.baseline[k + 1][1] - surface.baseline[k][1]) > 0}',
                  'note': 'Each baseline corner and whether the baseline turns left there (an outside corner, the front being to the right).'},
     'floors': {'expr': 'for k in 1..max(1, ceiling(height / storey_height - 0.001)) return (k - 1) * storey_height', 'note': 'Floor levels above the base inside the wall.'},
     'levels_within': {'expr': 'for f in floors return if f > 0 then f else null', 'note': 'Break points of the vertical layout.'},
     'v_pattern': {'expr': 'if spandrel_height > 0 then [{size: spandrel_height, cls: "spandrel"}, {size: storey_height - spandrel_height, flexible: true, cls: "vision"}] else [{size: storey_height, flexible: true, cls: "vision"}]',
                   'note': 'Per storey: a spandrel zone, then vision.'},
    }
    CHK = {
     'spandrel_fits': {'expr': 'spandrel_height < storey_height - 0.3', 'severity': 'error', 'message': 'The spandrel zone leaves no vision zone.'},
     'overrides_apply': {'expr': 'true', 'severity': 'warning', 'message': 'Checked in the recipe.'},
    }
    CHK.pop('overrides_apply')
    member_vals = ('{profile_width: if s.direction = "v" then mullion_width else transom_width, profile_depth: if s.direction = "v" then mullion_depth else transom_depth, '
                   'joint: if s.direction = "v" then joint_vertical else joint_horizontal, cap_depth: cap_depth, glass_thickness: glass_thickness, glass_offset: glass_offset, '
                   'shape: if s.cls = "corner" then "corner_outside" else if s.cls = "corner_inside" then "corner_inside" else "straight", glass_shift: glass_shift}')
    cell_of = lambda k: f'(if s.cls = "corner" or s.cls = "corner_inside" then flatten(for c in g.cells return if c.id = s.cells[{k}] then [c] else [])[1] else null)'
    R = {
     'g': {'op': 'grid', 'args': {
        'surface': 'surface',
        'u': '{pattern: [{size: module, flexible: true}], distribution: "best_division"}',
        'v': '{pattern: v_pattern, distribution: "best_division", within: flatten(for f in levels_within return if f = null then [] else [f])}',
        'join': 'join', 'overrides': 'overrides',
        'classes': {'segment': 'if segment.line_cls = "corner" then (if flatten(for t in corner_turns return if abs(t.x - segment.start[1]) + abs(t.y - segment.start[2]) < 0.001 then [t.left] else [])[1] = false then "corner_inside" else "corner") else if segment.line_cls = "border" then (if segment.direction = "v" then "jamb" else if segment.start[3] < surface.base + 0.001 then "sill" else "head") else if segment.direction = "v" then "mullion" else "transom"'},
        'widths': ('{mullion: reported(component_for(frame_classes, "mullion"), "face_width", {profile_width: mullion_width}), '
                   'jamb: reported(component_for(frame_classes, "jamb"), "face_width", {profile_width: mullion_width}), '
                   'head: reported(component_for(frame_classes, "head"), "face_width", {profile_width: transom_width}), '
                   'sill: reported(component_for(frame_classes, "sill"), "face_width", {profile_width: transom_width}), '
                   'corner: reported(component_for(frame_classes, "corner"), "face_width", {profile_width: mullion_width, profile_depth: mullion_depth, glass_offset: glass_offset, glass_thickness: glass_thickness, shape: "corner_outside"}), '
                   'corner_inside: reported(component_for(frame_classes, "corner_inside"), "face_width", {profile_width: mullion_width, shape: "corner_inside"}), '
                   'transom: reported(component_for(frame_classes, "transom"), "face_width", {profile_width: transom_width})}')},
        'note': 'Mullions on the module, a spandrel and a vision zone in every storey.'},
     'frames': {'op': 'for_each', 'args': {'items': 'g.segments', 'as': 's',
        'do': f'instance(if s.component != null then s.component else component_for(frame_classes, s.cls), if s.values != null then s.values else {member_vals}, {{path: s.path, normal: s.normal, trim_start: s.trim_start, trim_end: s.trim_end, left_cell: {cell_of(1)}, right_cell: {cell_of(2)}}})'}},
     'panels': {'op': 'for_each', 'args': {'items': 'g.cells', 'as': 'c',
        'do': 'instance(if c.component != null then c.component else component_for(panel_classes, c.cls), if c.values != null then c.values else {kind: if c.cls = "spandrel" then "spandrel" else "vision", glass_thickness: glass_thickness, glass_shift: glass_shift}, {outline: c.panel_outline, normal: c.normal, insets: c.insets})'}},
     'fire_stops_3d': {'op': 'for_each', 'plane': 'xy', 'when': 'fire_stops and slab_edge_gap > 0', 'args': {'items': 'flatten(for f in levels_within return if f = null then [] else [f])', 'as': 'f',
        'do': 'extrude(band(for p in surface.baseline return [p[1], p[2]], glass_thickness / 2 - glass_shift + glass_offset + max(mullion_depth, transom_depth) + slab_edge_gap, glass_thickness / 2 - glass_shift + glass_offset + max(mullion_depth, transom_depth)), base + f, base + f + fire_stop_depth)'},
        'note': 'Behind the frame at each floor above the base, in the spandrel zone (hidden behind the spandrel panels), mitred at the corners.'},
 'plan_frames': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for s in g.segments return if s.direction = "v" and s.start[3] < base + 0.001 then s else null', 'as': 's',
        'do': f'if s = null then null else instance(component_for(frame_classes, s.cls), {member_vals}, {{path: s.path, normal: s.normal, trim_start: 0, trim_end: 0, left_cell: {cell_of(1)}, right_cell: {cell_of(2)}}}, "plan.medium")'}},
     'plan_glass': {'op': 'for_each', 'plane': 'xy', 'args': {'items': 'for c in g.cells return if c.row = 0 then c else null', 'as': 'c',
        'do': 'if c = null then null else line([c.panel_outline[1][1], c.panel_outline[1][2]], [c.panel_outline[2][1], c.panel_outline[2][2]])'}},
    }
    reps = {**MODEL([{'geometry': 'frames', 'part': 'Frame members'}, {'geometry': 'panels', 'part': 'Panels'}, {'geometry': 'fire_stops_3d', 'material': '"mineral_wool"', 'part': 'Fire stops'}]),
            **PLAN([{'geometry': 'plan_frames', 'class': 'cut'}, {'geometry': 'plan_glass', 'class': 'cut'}])}
    sheet = STUB['sheet']
    OBJ = {'id': 'curtain-wall-stick', 'name': 'Stick curtain wall', 'version': '0.1.0', 'status': 'draft', 'priority': 'P1', 'catalogue_id': 'O-16',
     'description': 'Mullion-and-transom curtain wall on a drawn baseline: mullions on a module (best division per straight run), a spandrel and a vision zone in every storey, captured, butt-jointed or SSG joints, corners. Members and panels are swappable component objects; per-wall edits (merged cells, a door in a cell) are instance overrides. Defaults are illustrative design values.',
     'tags': ['curtain wall', 'facade', 'grid', 'stick system'], 'template': 'IfcCurtainWall',
     'references': [REF_IFC('IfcCurtainWall', 'Class, USERDEFINED predefined type with the STICK object type, aggregation of members and panels.')],
     'sheet': sheet, 'parameters': P, 'slots': SL, 'rules': {'derived': DER, 'checks': CHK}, 'recipe': R, 'representations': reps,
     'host': {'is_host': False, 'level': 'Base and top heights of the surface input.', 'nested': {'objects': [M, PN], 'note': 'Default components; others can be chosen or set per member.'}},
     'materials': ['aluminium', 'glass', 'mineral_wool'],
     'ifc': {'class': 'IfcCurtainWall', 'predefinedType': '"USERDEFINED"', 'objectType': '"STICK"', 'parameter_pset': 'OPO_Parameters',
             'decomposition': 'IfcCurtainWall aggregating one IfcMember per grid segment and one IfcPlate per cell (IfcRelAggregates).'}}

print(dump(OBJ), end='')
