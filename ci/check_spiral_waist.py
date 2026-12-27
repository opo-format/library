#!/usr/bin/env python3
"""Check the waist of the concrete spiral stair with a smooth underside (`structure: slab`):
`waist_thickness` is the smallest upright thickness, at the far (second) radial edge of each
step. A vertical section through the axis just before the far edge of step k is cut for several
k; the cut of the step there must be at least `waist_thickness` high (and not much more: it is
`waist_thickness` plus the rise over the small angle left).

Usage: python3 ci/check_spiral_waist.py [BUILT_ROOT]   (run `just build` first; OPO = opo command)
"""
import json, os, re, subprocess, sys, tempfile

OPO = os.environ.get("OPO", "opo")
ROOT = sys.argv[1] if len(sys.argv) > 1 else "build"
OFF = {k: False for k in ("handrail", "balusters", "stringer")}
WAIST = 0.15
R_IN, R_OUT = 0.05, 0.8  # default column and outer diameters are 0.1 and 1.6


def cut_heights(values):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "s.svg")
        r = subprocess.run([OPO, "render", f"{ROOT}/library/objects/stair-spiral", "--root", ROOT,
                            "--view", "section", "--axis", "y", "--at", "0",
                            "--values", json.dumps(values), "-o", out], capture_output=True)
        if r.returncode or not os.path.exists(out):
            sys.exit("render failed: " + r.stderr.decode())
        s = open(out).read()
    heights = []
    for dd in re.findall(r'<clipPath[^>]*>\s*<path d="([^"]*)"', s):
        for sub in dd.split("Z"):
            pts = [(float(x), float(y)) for x, y in re.findall(r"(-?\d+\.?\d*) (-?\d+\.?\d*)", sub)]
            xs = [p[0] for p in pts]
            if xs and max(xs) < -R_IN * 0.99 and min(xs) > -R_OUT * 1.01 and max(xs) - min(xs) > 0.3:
                heights.append(max(p[1] for p in pts) - min(p[1] for p in pts))
    return heights


bad = 0
for k in (4, 5, 6, 8):
    ta = 180.05 / k  # the far edge of step k is 0.05 degrees past the plane at 180 degrees
    h = cut_heights({**OFF, "structure": "slab", "tread_angle": ta, "waist_thickness": WAIST,
                     "central_column": False})
    if not h:
        print(f"step {k}: no cut found")
        bad += 1
        continue
    t = min(h)
    ok = WAIST - 1e-4 <= t <= WAIST + 0.02
    print(f"step {k}: thickness at the far edge {t:.4f} m (waist {WAIST}) {'ok' if ok else 'WRONG'}")
    bad += not ok
sys.exit(1 if bad else 0)
