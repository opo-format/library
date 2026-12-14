"""One-off: catalogue sheets (opo/spec/objects) -> library object.yaml stubs. Not committed."""
import re, json, sys, os
SPEC = '/home/claude/opo/spec/objects'
OUT = sys.argv[1]
SLUGS = {
 'O-02':'door-double-swing','O-03':'door-sliding','O-04':'door-pocket','O-05':'door-folding',
 'O-06':'door-entrance-assembly','O-07':'door-garage','O-08':'window-casement','O-09':'window-hung',
 'O-10':'window-sliding','O-11':'window-fixed','O-12':'window-top-bottom-hung','O-14':'window-roof',
 'O-15':'opening-niche','O-16':'curtain-wall-stick','O-17':'curtain-wall-unitised','O-18':'curtain-wall-structural-glass',
 'C-01':'stair-straight','C-02':'stair-l-shaped','C-03':'stair-u-shaped','C-04':'stair-walkline',
 'C-05':'stair-spiral','C-06':'ramp','C-07':'railing-guard','C-08':'handrail-wall',
 'F-01':'sanitary-wc','F-02':'sanitary-bidet','F-03':'sanitary-urinal','F-04':'sanitary-washbasin',
 'F-05':'sanitary-shower','F-06':'sanitary-bathtub','F-07':'sanitary-kitchen-sink','F-08':'kitchen-base-unit',
 'F-09':'kitchen-wall-unit','F-10':'kitchen-tall-unit','F-11':'kitchen-worktop','F-12':'kitchen-run',
 'F-13':'appliance-kitchen-laundry','F-14':'storage-built-in-wardrobe',
 'E-01':'furniture-table','E-02':'furniture-chair','E-03':'furniture-sofa','E-04':'furniture-bed',
 'E-05':'furniture-desk','E-06':'furniture-shelving','E-07':'furniture-storage','E-08':'light-fixture',
 'S-01':'shading-louvres','S-02':'shading-fins','S-03':'shading-venetian-blind','S-04':'shading-roller-shutter',
 'S-05':'shading-shutters','S-06':'shading-awning','S-07':'shading-screen',
 'T-01':'transport-lift','T-02':'transport-escalator','T-03':'transport-moving-walkway',
 'K-01':'structure-column','K-02':'structure-beam','K-03':'structure-member','K-04':'covering-suspended-ceiling',
 'K-05':'covering-raised-floor','K-06':'covering-cladding','K-07':'covering-profile-trim','K-08':'chimney-fireplace',
 'M-01':'heating-radiator','M-02':'air-terminal','M-03':'electrical-socket-outlet','M-04':'electrical-switch',
 'M-05':'fire-sprinkler-head','M-06':'fire-hose-reel','G-01':'site-tree','G-02':'site-furniture','G-03':'site-sign',
}
# Catalogue table
rows = {}
for line in open(f'{SPEC}/README.md'):
    m = re.match(r'^\| \**([A-Z]-\d\d)\** \| (.+?) \| (.+?) \| (P\d|—) \|', line)
    if m: rows[m.group(1)] = (m.group(2).strip(), m.group(3).strip(), m.group(4))
FIELDS = {'IFC':'ifc','Scope':'scope','Based on':'based_on','Inputs':'inputs','Parameters':'parameters',
          'Rules':'rules','Size catalogues':'sizes','LOD':'lod','Open':'open'}
EXTRA = {'Support types':'parameters','Fixings in IFC':'ifc'}
sheets = {}
for fam in ['openings','circulation','fixtures','furniture','shading','transport','structure','mep-site']:
    text = open(f'{SPEC}/{fam}.md').read()
    for block in re.split(r'\n(?=## )', text):
        m = re.match(r'## ([A-Z]-\d\d) (.+)', block)
        if not m: continue
        cid = m.group(1); s = {}
        paras = [p.strip() for p in re.split(r'\n\s*\n', block.split('\n',1)[1]) if p.strip() and p.strip() != '---']
        for p in paras:
            mm = re.match(r'\*\*([A-Za-z ]+)\*\* ?(.*)', p, re.S)
            if not mm:
                if s: s.setdefault('_extra', []).append(p)
                continue
            key, body = mm.group(1), ' '.join(mm.group(2).split())
            body = re.sub(r'\s*·\s*\*\*P\d\*\*\s*$', '', body)
            body = re.sub(r'\s*·\s*\*\*P\d\*\*\s*\((.*)\)\s*$', r' · Priority: \1.', body)
            if key in FIELDS: s[FIELDS[key]] = body
            elif key in EXTRA:
                f = EXTRA[key]; s[f] = (s.get(f, '') + ' · ' if s.get(f) else '') + f'{key}: {body}'
            else: print('unknown', cid, key, file=sys.stderr)
        sheets[cid] = s
def q(t): return json.dumps(t, ensure_ascii=False)
made = 0
for cid, slug in SLUGS.items():
    name, ifc, pri = rows[cid]; s = sheets[cid]
    if '_extra' in s:
        parts = []
        for p in s['_extra']:
            if p.startswith('|'):
                rows_ = [r.strip('|').split('|') for r in p.split('\n')[2:]]
                parts.append('; '.join('type ' + r[0].strip() + ': car ' + r[1].strip() + ' mm, door ' + r[2].strip() + ' mm (' + r[3].strip() + ')' for r in rows_) + '.')
            else:
                parts.append(' '.join(p.replace('**', '').split()))
        s['rules'] = (s.get('rules', '') + ' · ' if s.get('rules') else '') + ' '.join(parts)
    name = re.sub(r'\s*\(test object #2 with a custom outline\)', '', name)
    cm = re.match(r'(Ifc[A-Za-z]+)(?: · ([A-Z_]+)(?: \(([A-Z_]+)\))?)?', ifc)
    cls, pdt, otype = cm.group(1), cm.group(2), cm.group(3)
    # predefined type only when the table gives exactly one
    single = pdt and re.fullmatch(r'(Ifc[A-Za-z]+) · ([A-Z_]+)( \([A-Z_]+\))?', ifc)
    scope = s.get('scope', '')
    nots = []
    sm = re.match(r'(.*?)\s*\*Not:\*\s*(.*)$', scope)
    if sm:
        scope = sm.group(1).strip()
        nots = [x.strip().rstrip('.') for x in re.split(r';|,(?![^()]*\))', sm.group(2)) if x.strip()]
    L = [f'id: {q(slug)}', f'name: {q(name)}', 'status: "planned"', f'priority: {q(pri)}', f'catalogue_id: {q(cid)}', 'ifc:', f'  class: {q(cls)}']
    if single:
        L.append(f'  predefinedType: {q(pdt)}')
        if otype: L.append(f'  objectType: {q(otype)}')
    L.append('sheet:'); L.append(f'  scope: {q(scope)}')
    if nots:
        L.append('  not_in_scope:'); L += [f'    - {q(n)}' for n in nots]
    for f in ['ifc','based_on','inputs','parameters','rules','sizes','lod']:
        if s.get(f): L.append(f'  {f}: {q(s[f])}')
    if s.get('open'):
        L.append('  open_questions:'); L.append(f'    - {q(s["open"])}')
    os.makedirs(f'{OUT}/objects/{slug}', exist_ok=True)
    open(f'{OUT}/objects/{slug}/object.yaml', 'w').write('\n'.join(L) + '\n'); made += 1
print(made, 'stubs')
