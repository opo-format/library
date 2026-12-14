"""One-off authoring aid (not committed): writes library rulesets/<id>/<variant>.yaml from the
tables in opo/spec/objects/rulesets.md. Every value is to_verify: the sources there are
secondary summaries, not the norm texts."""
import json, os, sys
OUT = sys.argv[1]
q = lambda v: json.dumps(v, ensure_ascii=False)
def write(rid, variant, label, uri, source, values, note=None):
    L = ['kind: "ruleset"', f'id: {q(rid)}', f'label: {q(label)}', f'uri: {q(uri)}', f'source: {q(source)}']
    if note: L.append(f'note: {q(note)}')
    L.append('values:')
    for k, (expr, ref, what) in values.items():
        if ref is None:
            L.append(f'  {k}: {q(expr)}')
        else:
            L += [f'  {k}:', f'    value: {q(expr)}', f'    source: {q(ref)}', '    status: "to_verify"', f'    note: {q(what)}']
    os.makedirs(f'{OUT}/rulesets/{rid}', exist_ok=True)
    open(f'{OUT}/rulesets/{rid}/{variant}.yaml', 'w').write('\n'.join(L) + '\n')
U = 'https://opo-format.org/rulesets'
ADK, ADM, IRC, IBC, ADA, ISO, EN1116, USK = 'uk-approved-document-k', 'uk-approved-document-m', 'us-irc', 'us-ibc', 'us-ada-2010-standards', 'iso-21542-2021', 'en-1116-2018', 'us-kitchen-cabinet-practice'
V = lambda e, r, w: (e, r, w)
# ---- stairs (fields of the flight archetype, plus pitch_max and headroom_min)
write('stairs', 'uk-adk-private', 'UK Approved Document K, private stair', f'{U}/stairs/uk-adk-private@0.1', 'Approved Document K (England), private stair: rise, going, 2R + G, pitch.', {
  'riser_min': V('mm(150)', ADK, 'Minimum rise, private stair.'), 'riser_max': V('mm(220)', ADK, 'Maximum rise, private stair.'),
  'going_min': V('mm(220)', ADK, 'Minimum going, private stair.'), 'going_max': V('mm(300)', ADK, 'Maximum going, private stair.'),
  'rule_min': V('mm(550)', ADK, 'Minimum 2R + G.'), 'rule_max': V('mm(700)', ADK, 'Maximum 2R + G.'),
  'width_min': V('null', None, None), 'pitch_max': V('42', ADK, 'Maximum pitch of a private stair, degrees.')})
write('stairs', 'uk-adk-utility', 'UK Approved Document K, utility stair', f'{U}/stairs/uk-adk-utility@0.1', 'Approved Document K (England), utility stair: rise, going, 2R + G.', {
  'riser_min': V('mm(150)', ADK, 'Minimum rise, utility stair.'), 'riser_max': V('mm(190)', ADK, 'Maximum rise, utility stair.'),
  'going_min': V('mm(250)', ADK, 'Minimum going, utility stair.'), 'going_max': V('mm(400)', ADK, 'Maximum going, utility stair.'),
  'rule_min': V('mm(550)', ADK, 'Minimum 2R + G.'), 'rule_max': V('mm(700)', ADK, 'Maximum 2R + G.'), 'width_min': V('null', None, None)})
write('stairs', 'uk-adk-general', 'UK Approved Document K, general access stair', f'{U}/stairs/uk-adk-general@0.1', 'Approved Document K (England), general access stair: rise, going, 2R + G.', {
  'riser_min': V('mm(150)', ADK, 'Minimum rise, general access stair.'), 'riser_max': V('mm(170)', ADK, 'Maximum rise, general access stair.'),
  'going_min': V('mm(250)', ADK, 'Minimum going, general access stair.'), 'going_max': V('mm(400)', ADK, 'Maximum going, general access stair.'),
  'rule_min': V('mm(550)', ADK, 'Minimum 2R + G.'), 'rule_max': V('mm(700)', ADK, 'Maximum 2R + G.'), 'width_min': V('null', None, None)})
write('stairs', 'us-irc', 'US International Residential Code, R311.7', f'{U}/stairs/us-irc@0.1', 'IRC R311.7 (dwellings): riser, tread depth, width, headroom.', {
  'riser_min': V('null', None, None), 'riser_max': V('inch(7.75)', IRC, 'R311.7: maximum riser height.'),
  'going_min': V('inch(10)', IRC, 'R311.7: minimum tread depth (with nosing).'), 'going_max': V('null', None, None),
  'rule_min': V('null', None, None), 'rule_max': V('null', None, None),
  'width_min': V('inch(36)', IRC, 'R311.7: minimum stair width.'), 'headroom_min': V('inch(80)', IRC, 'R311.7: minimum headroom.')})
write('stairs', 'us-ibc', 'US International Building Code, 1011', f'{U}/stairs/us-ibc@0.1', 'IBC 1011 (other buildings): riser, tread depth, width, headroom.', {
  'riser_min': V('inch(4)', IBC, '1011: minimum riser height.'), 'riser_max': V('inch(7)', IBC, '1011: maximum riser height.'),
  'going_min': V('inch(11)', IBC, '1011: minimum tread depth.'), 'going_max': V('null', None, None),
  'rule_min': V('null', None, None), 'rule_max': V('null', None, None),
  'width_min': V('inch(44)', IBC, '1011: minimum stair width.'), 'headroom_min': V('inch(80)', IBC, '1011: minimum headroom.')})
# ---- guards
write('guards', 'us-ibc', 'US International Building Code, 1015', f'{U}/guards/us-ibc@0.1', 'IBC 1015: guard height and openings.', {
  'height_min': V('inch(42)', IBC, '1015: minimum guard height.'),
  'opening_max': V('inch(4)', IBC, '1015: sphere that must not pass, up to 36 in.'),
  'opening_upper_max': V('inch(4.375)', IBC, '1015: sphere that must not pass, 36 to 42 in.')})
write('guards', 'us-irc', 'US International Residential Code, R312', f'{U}/guards/us-irc@0.1', 'IRC R312: guard height and openings.', {
  'height_min': V('inch(36)', IRC, 'R312: minimum guard height.'),
  'opening_max': V('inch(4)', IRC, 'R312: sphere that must not pass.'),
  'stair_side_opening_max': V('inch(4.375)', IRC, 'R312: sphere on the open sides of stairs.')})
# ---- handrails
write('handrails', 'iso-21542', 'ISO 21542:2021', f'{U}/handrails/iso-21542-2021@0.1', 'ISO 21542:2021 handrail heights.', {
  'height_min': V('mm(850)', ISO, 'Top handrail, lowest height.'), 'height_max': V('mm(1000)', ISO, 'Top handrail, highest height.'),
  'lower_min': V('mm(600)', ISO, 'Second, lower handrail, lowest height.'), 'lower_max': V('mm(750)', ISO, 'Second, lower handrail, highest height.')})
write('handrails', 'uk-adk', 'UK Approved Document K', f'{U}/handrails/uk-adk@0.1', 'Approved Document K (England): handrail height and sides.', {
  'height_min': V('mm(900)', ADK, 'Handrail height above pitch line or floor, lowest.'), 'height_max': V('mm(1000)', ADK, 'Handrail height, highest.'),
  'both_sides_width': V('mm(1000)', ADK, 'Handrails on both sides when the stair is at least this wide.')})
write('handrails', 'us-irc', 'US International Residential Code, R311.7.8', f'{U}/handrails/us-irc@0.1', 'IRC R311.7: handrail height and grip size.', {
  'height_min': V('inch(34)', IRC, 'Handrail height above the nosing line, lowest.'), 'height_max': V('inch(38)', IRC, 'Handrail height, highest.'),
  'grip_min': V('inch(1.25)', IRC, 'Round handrail, smallest diameter.'), 'grip_max': V('inch(2)', IRC, 'Round handrail, largest diameter.')})
# ---- accessibility (door fields as the door object uses them, plus more)
write('accessibility', 'iso-21542', 'ISO 21542:2021', f'{U}/accessibility/iso-21542-2021@0.1', 'ISO 21542:2021 door, control and ramp criteria. EN 17210 (EU) states the functional requirements.', {
  'min_clear_width': V('mm(800)', ISO, 'Door clear opening width, measured with the door open.'), 'measure': V('"usable_clear_width"', None, None),
  'handle_min': V('mm(800)', ISO, 'Door hardware height, lowest.'), 'handle_max': V('mm(1000)', ISO, 'Door hardware height, highest.'),
  'clear_height_min': V('mm(2000)', ISO, 'Door clear height.'), 'threshold_max': V('mm(20)', ISO, 'Threshold height.'),
  'controls_min': V('mm(800)', ISO, 'Controls and switches, lowest height.'), 'controls_max': V('mm(1100)', ISO, 'Controls and switches, highest height.'),
  'ramp_width_min': V('mm(1000)', ISO, 'Ramp clear width between handrails.')})
write('accessibility', 'us-ada', '2010 ADA Standards', f'{U}/accessibility/us-ada-2010@0.1', '2010 ADA Standards: doors (404), ramps (405), toilet rooms (604, 606).', {
  'min_clear_width': V('inch(32)', ADA, '404.2.3: clear width with the door open 90°.'), 'measure': V('"usable_clear_width"', None, None),
  'handle_min': V('inch(34)', ADA, '404.2.7: operable parts, lowest height.'), 'handle_max': V('inch(48)', ADA, '404.2.7: operable parts, highest height.'),
  'threshold_max': V('inch(0.5)', ADA, '404: threshold height.'),
  'ramp_gradient_max': V('1 / 12', ADA, '405: running slope.'), 'ramp_rise_max': V('inch(30)', ADA, '405: rise of one ramp run.'),
  'ramp_width_min': V('inch(36)', ADA, '405: clear width between handrails.'), 'ramp_landing_min': V('inch(60)', ADA, '405: landing length.'),
  'wc_seat_min': V('inch(17)', ADA, '604: seat height, lowest.'), 'wc_seat_max': V('inch(19)', ADA, '604: seat height, highest.'),
  'basin_rim_max': V('inch(34)', ADA, '606: lavatory rim height.'), 'basin_knee_min': V('inch(27)', ADA, '606: knee clearance height.')})
write('accessibility', 'uk-adm', 'UK Approved Document M (ramps)', f'{U}/accessibility/uk-adm@0.1', 'Approved Document M (England), ramp gradients.', {
  'ramp_gradient_max': V('1 / 20', ADM, 'Ramp gradient for a going up to 10 m (500 mm rise); steeper gradients for shorter goings per the AD M table.')},
  note='Door values from AD M are still to be added.')
# ---- escape windows
write('escape_windows', 'us-irc', 'US International Residential Code, R310', f'{U}/escape_windows/us-irc@0.1', 'IRC R310: emergency escape and rescue openings.', {
  'net_area_min': V('0.53', IRC, 'R310: net clear opening, 5.7 sq ft, in m².'), 'net_area_grade_min': V('0.465', IRC, 'R310: net clear opening at grade floor, 5.0 sq ft, in m².'),
  'net_height_min': V('inch(24)', IRC, 'R310: net clear height.'), 'net_width_min': V('inch(20)', IRC, 'R310: net clear width.'),
  'sill_max': V('inch(44)', IRC, 'R310: sill height above the floor.')})
# ---- kitchen
write('kitchen', 'en-1116', 'EN 1116:2018', f'{U}/kitchen/en-1116-2018@0.1', 'EN 1116:2018 kitchen furniture co-ordinating sizes.', {
  'worktop_heights': V('[mm(850), mm(900), mm(950)]', EN1116, 'Worktop heights (+0 / +50 mm).'), 'worktop_depth_min': V('mm(600)', EN1116, 'Worktop depth.'),
  'base_depth_min': V('mm(550)', EN1116, 'Base unit depth under a 600 mm worktop.'), 'wall_depth_min': V('mm(310)', EN1116, 'Wall unit depth, smallest.'),
  'wall_depth_max': V('mm(400)', EN1116, 'Wall unit depth, largest.'), 'wall_unit_gap_min': V('mm(450)', EN1116, 'Worktop to wall unit.'),
  'plinth_min': V('mm(80)', EN1116, 'Plinth height.')})
write('kitchen', 'us-practice', 'US kitchen cabinet practice', f'{U}/kitchen/us-practice@0.1', 'US kitchen cabinet sizes: industry practice, not a code.', {
  'worktop_heights': V('[inch(36)]', USK, 'Finished worktop height.'), 'base_depth_min': V('inch(24)', USK, 'Base cabinet depth.'),
  'wall_depth_min': V('inch(12)', USK, 'Wall cabinet depth.'), 'wall_unit_gap_min': V('inch(18)', USK, 'Worktop to wall cabinet.')})
