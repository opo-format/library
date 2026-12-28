#!/usr/bin/env python3
"""Check that the plan of the floor above draws an object as long as its own plan does.

`opo scene --view above` draws the objects that arrive at a floor (`plan_above`). It must use the
storey height of the spec, as the plan and the section do: a stair or ramp takes its rise from it.
For each object that has `plan_above`, at two storey heights and, where it has one, two
gradients, the script compares the extent of the drawing seen from above with the extent of the
plan of the same object (the plan has a slope arrow and text inside its outline, so a few
decimetres of difference are allowed; the fault it looks for is metres).

Usage: python3 ci/check_plan_above.py [BUILT_ROOT [OBJECT...]]   (run `just build` first; OPO = opo command)
"""
import json, os, re, subprocess, sys, tempfile

OPO = os.environ.get("OPO", "opo")
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "build")
OBJECTS = sys.argv[2:] or ["stair-straight", "stair-l-shaped", "stair-u-shaped", "stair-walkline",
                           "stair-curved", "stair-spiral", "ramp"]
HEIGHTS = [2.6, 3.4]
TOLERANCE = 0.6
# options per object: the layouts of the ramp and two gradients
VARIANTS = {"ramp": [{"layout": l, "gradient": g} for l in ("straight", "l_left", "u_left")
                     for g in (0.05, 0.0833)]}


def extent(spec, view):
    # the plan is cut above the top of the object, so that all of it is drawn
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "spec.json")
        json.dump(spec, open(path, "w"))
        cmd = [OPO, "scene", path] + (["--view", "above"] if view else ["--cut-height", str(spec["floor_z"] + 1.5)])
        r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        return None, r.stderr.strip()
    # the extent of the lines drawn (not the view box, which has a margin and may be framed on
    # other things): all the points of paths made of straight lines, and of polylines
    xs, ys = [], []
    for d in re.findall(r' d="([^"]+)"', r.stdout):
        if re.search(r"[A-KN-Za-km-z]", d.replace("Z", "")):
            continue  # curves: not measured
        n = [float(v) for v in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", d)]
        xs += n[0::2]
        ys += n[1::2]
    for pts in re.findall(r' points="([^"]+)"', r.stdout):
        n = [float(v) for v in re.findall(r"-?\d+\.?\d*(?:e-?\d+)?", pts)]
        xs += n[0::2]
        ys += n[1::2]
    if not xs:
        return None, "nothing drawn"
    return (max(xs) - min(xs), max(ys) - min(ys)), ""


def main():
    bad = 0
    for obj in OBJECTS:
        folder = f"{ROOT}/library/objects/{obj}"
        if not os.path.exists(folder):
            continue
        for values in VARIANTS.get(obj, [{}]):
            for height in HEIGHTS:
                values = {**values, "rise_mode": "storey"} if obj == "ramp" else values
                spec = {"root": ROOT, "lod": "medium", "floor_z": height, "cut_height": height + 1.5,
                        "context": {"level_elevation": 0.0, "level_height": height, "cut_height": height + 1.5},
                        "objects": [{"folder": f"library/objects/{obj}", "values": values, "inputs": {},
                                     "at": [0, 0], "angle": 0.0}]}
                above, e1 = extent(spec, True)
                if above is None and "plan_above" in e1:
                    break  # this object has no plan of the floor above
                plan, e2 = extent(spec, False)
                ok = above and plan and all(abs(a - b) <= TOLERANCE for a, b in zip(above, plan))
                bad += not ok
                print(f"{'ok  ' if ok else 'FAIL'} {obj} {values} storey {height}: above {above}, plan {plan} {e1 or e2}")
            else:
                continue
            break
    sys.exit(1 if bad else 0)


main()
