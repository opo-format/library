"""Builds the P1 review page from the library build: renders every view with opo and embeds them."""
import base64, json, subprocess, sys, os
from datetime import date

LIB = '/home/claude/library'
OPO = '/home/claude/opo-rs/target/release/opo'
TMP = '/tmp/gal2'
os.makedirs(TMP, exist_ok=True)


def fit_scale(obj, kind, values, inputs, rep):
    """A drawing scale at which the object is about 120 mm wide on paper, so line weights look
    as they would on a printed sheet."""
    import re
    tmp = f'{TMP}/fit.svg'
    cmd = [OPO, 'render', f'{LIB}/build/library/objects/{obj}', '--root', f'{LIB}/build', '--view', kind, '-o', tmp, '--scale', '50']
    if values: cmd += ['--values', json.dumps(values)]
    if inputs: cmd += ['--inputs', json.dumps(inputs)]
    if rep: cmd += ['--representation', rep]
    subprocess.run(cmd, check=True)
    vb = re.search(r'viewBox="([^"]+)"', open(tmp).read()).group(1).split()
    w, h = float(vb[2]), float(vb[3])
    return max(5.0, max(w, h) * 1000 / 120)


def view(obj, kind, values=None, inputs=None, scale=None, rep=None, width=900):
    name = f'{obj}-{abs(hash((kind, json.dumps(values), json.dumps(inputs), scale, rep)))}'
    svg, png = f'{TMP}/{name}.svg', f'{TMP}/{name}.png'
    cmd = [OPO, 'render', f'{LIB}/build/library/objects/{obj}', '--root', f'{LIB}/build', '--view', kind, '-o', svg]
    if values: cmd += ['--values', json.dumps(values)]
    if inputs: cmd += ['--inputs', json.dumps(inputs)]
    if scale: cmd += ['--scale', str(scale)]
    if rep: cmd += ['--representation', rep]
    subprocess.run(cmd, check=True)
    subprocess.run(['rsvg-convert', '-w', str(width), '-b', 'white', svg, '-o', png], check=True)
    return 'data:image/png;base64,' + base64.b64encode(open(png, 'rb').read()).decode()


W = {'panels': 3, 'panel_3_operation': 'sliding_left'}
SHEETS = [
 ('O-01', 'Single swing door', 'door-single-swing', [
   ('3D', 'model', None, None), ('Plan, made from the 3D', 'plan', None, None), ('Elevation: opening lines meet at the middle of the opening side', 'elevation', None, None)],
  'Plans at every level of detail are now cut from the 3D; the open leaf and its swing are drawn on top. The ISO 21542 accessibility layer waits for a check against the standard (library#48).'),
 ('O-08', 'Window', 'window-casement', [
   ('3D: steel angle lintel and a stepped surround', 'model', {**W, 'lintel': True, 'lintel_profile': 'angle', 'surround': True, 'surround_profile': 'stepped'}, None),
   ('Elevation: side-hung, tilt-turn and sliding to the left', 'elevation', W, None),
   ('Plan of the same window, made from the 3D: the slide arrow points the same way', 'plan', W, None),
   ('Elevation: bottom-hung, top-hung, sliding', 'elevation', {'panels': 3, 'panel_1_operation': 'tilt', 'panel_2_operation': 'top_hung', 'panel_3_operation': 'sliding_right'}, None)],
  'New: lintel profiles (solid, steel angle, channel, I-section); a surround band swept round the opening on the outside face (flat or stepped, follows arched outlines too); slide arrows in plan and elevation come from one setting, so they always agree.'),
 ('C-01', 'Straight stair', 'stair-straight', [
   ('3D: balustrade standing on the steps (left), handrail on wall brackets (right)', 'model', {'railing_right': True, 'railing_right_fixing': 'wall'}, None),
   ('Elevation: every post and baluster reaches its tread', 'elevation', None, None), ('Plan, made from the 3D', 'plan', None, None)],
  'New: the stair hands its steps to the railing, so posts and balusters stand on the treads.'),
 ('C-02', 'L-shaped stair', 'stair-l-shaped', [
   ('3D', 'model', None, None), ('Elevation', 'elevation', None, None), ('Plan, made from the 3D', 'plan', None, None)],
  'Balusters stand on the steps; plans cut from the 3D.'),
 ('C-03', 'U-shaped stair', 'stair-u-shaped', [
   ('3D, railings on both sides', 'model', {'railing_inner': True}, None), ('Elevation', 'elevation', None, None), ('Plan, made from the 3D', 'plan', None, None)],
  'Balusters stand on the steps; plans cut from the 3D.'),
 ('C-04', 'Stair on a walkline', 'stair-walkline', [
   ('3D', 'model', None, None), ('Elevation', 'elevation', None, None), ('Plan, made from the 3D', 'plan', None, None)],
  'Smooth underside at the winders; balusters stand on the steps.'),
 ('C-07', 'Railing / guard', 'railing-guard', [
   ('3D, balusters', 'model', None, None), ('3D, glass: separate panels, no top rail', 'model', {'infill': 'glass', 'glass_fixing': 'base_channel'}, None),
   ('3D, handrail on wall brackets along a stair', 'model', {'mount': 'wall', 'outside': 'left', 'height': 0.9}, {'path': [[0, 0, 0.17], [2.8, 0, 1.87], [3.8, 0, 1.87]]}),
   ('Elevation, glass', 'elevation', {'infill': 'glass', 'glass_fixing': 'base_channel'}, None)],
  'New: frameless glass by default: upright panels at most 1.2 m wide with a 10 mm gap, no top rail (a rail can be switched on). A railing stands on whatever it is given as the surface below.'),
 ('O-16', 'Stick curtain wall', 'curtain-wall-stick', [
   ('3D, outside corner', 'model', None, None),
   ('Elevation', 'elevation', None, None),
   ('Plan, made from the 3D', 'plan', None, None),
   ('Plan at an inside corner', 'plan', None, {'surface': {'baseline': [[0, 0], [3, 0], [3, -3]], 'base': 0, 'top': 3.3}})],
  'Fixed: the yellow strip under the upper spandrels was the fire stop seen through the glass; fire stops now sit behind the spandrel panels and are mitred at corners.'),
]

CHANGES = [
 'Door plans: low shows the frame jambs and a dashed swing; medium shows the frame lining only; high shows every frame part. In low and medium the open leaf now touches the frame.',
 'Window plans: low shows a rectangle for each frame jamb and mullion with a glass line; medium shows the frame without sashes; high shows everything.',
 'Stair plans: low has steps solid below the cut, dashed above, a break slash and the railing as one line; medium adds tread numbers and the railing posts and balusters; high adds the hidden nosing lines.',
 'Curtain wall: choose whether the drawn line is the outer face, centre or inner face of the glass, with an offset; frames and spandrels follow.',
]

css = open('/home/claude/stage/review.css').read()
out = []
for no, title, oid, views, note in SHEETS:
    figs = ''
    for c, k, v, i in views:
        if k == 'plan':
            for lod in ['low', 'medium', 'high']:
                cap = f'{c} ({lod} detail)'
                sc = fit_scale(oid, k, v, i, 'plan.' + lod)
                figs += f'<figure><img src="{view(oid, k, v, i, sc, "plan." + lod)}" alt="{cap}"><figcaption>{cap}</figcaption></figure>'
        else:
            sc = fit_scale(oid, k, v, i, None) if k == 'elevation' else None
            figs += f'<figure><img src="{view(oid, k, v, i, sc)}" alt="{c}"><figcaption>{c}</figcaption></figure>'
    out.append(f'<section class="sheet" id="{oid}">\n<header><span class="no">{no}</span><h2>{title}</h2><span class="id">{oid}</span></header>\n'
               f'<div class="views">{figs}</div>\n<p class="note">{note}</p>\n<label class="ok"><input type="checkbox" data-k="{oid}"> Previews look right</label>\n</section>')
nav = ''.join(f'<a href="#{oid}">{no}</a>' for no, _, oid, _, _ in SHEETS)
html = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>OPO P1 review</title>
<style>{css}</style></head><body>
<div class="band">
<h1>P1 objects: previews for your review</h1>
<div class="changes"><h2>Changed after your last look</h2><ul>{''.join(f'<li>{c}</li>' for c in CHANGES)}</ul></div>
<p class="lead">Look at each sheet; tick the ones that look right. Ticks stay in this browser only; tell me which ones you approve.</p>
<div class="top"><span class="count"><b id="n">0</b> of {len(SHEETS)} look right</span><nav class="scroll" aria-label="Objects">{nav}</nav></div>
{''.join(out)}
<p style="font-size:13px;opacity:.75">Rendered with the opo command from the library sources, {date.today().strftime('%-d %B %Y')}. Default values are illustrative design values.</p>
</div>
<script>{{
const boxes=[...document.querySelectorAll('input[data-k]')];
let saved={{}};try{{const s=JSON.parse(localStorage.getItem('opo-p1-review-6')||'null');if(s)saved=s}}catch(e){{}}
const upd=()=>{{let n=0;for(const b of boxes){{b.closest('.sheet').classList.toggle('done',b.checked);if(b.checked)n++}}document.getElementById('n').textContent=n;
 try{{localStorage.setItem('opo-p1-review-6',JSON.stringify(Object.fromEntries(boxes.map(b=>[b.dataset.k,b.checked]))))}}catch(e){{}}}};
for(const b of boxes){{b.checked=!!saved[b.dataset.k];b.addEventListener('change',upd)}}upd();
}}</script></body></html>'''
open('/home/claude/review/index.html', 'w').write(html)
print(len(html))
