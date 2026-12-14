"""prev.py OUT.png obj:rep[:valuesjson] ... — renders a grid (3 per row) at paper-fitting scales."""
import sys, json, glob, os
src = open('/home/claude/stage/review.py').read()
exec(src[:src.index('W = {')])
from PIL import Image
out, specs = sys.argv[1], sys.argv[2:]
ims = []
for sp in specs:
    parts = sp.split(':', 2)
    o, r = parts[0], parts[1]
    v = json.loads(parts[2]) if len(parts) > 2 else None
    kind = r.split('.')[0]
    rep = r if kind == 'plan' else None
    sc = fit_scale(o, kind, v, None, rep) if kind in ('plan', 'elevation') else None
    view(o, kind, v, None, sc, rep, width=450)
    ims.append(Image.open(sorted(glob.glob(TMP + '/*.png'), key=os.path.getmtime)[-1]).copy())
rows = [ims[i:i + 3] for i in range(0, len(ims), 3)]
W = max(sum(i.width for i in r) + 40 for r in rows); H = sum(max(i.height for i in r) for r in rows) + 20 * len(rows)
img = Image.new('RGB', (W, H), 'white'); y = 0
for r in rows:
    x = 0
    for i in r: img.paste(i, (x, y)); x += i.width + 20
    y += max(i.height for i in r) + 20
img.save(out)
