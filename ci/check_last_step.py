#!/usr/bin/env python3
"""Check the top of every stair: with `floor_makes_last_riser` on, the highest step is one
riser below the upper floor; off, it is level with the upper floor (the total rise).

Usage: python3 ci/check_last_step.py [BUILT_ROOT]   (run `just build` first; OPO = opo command)
Railings are switched off so only the stair body is measured. Section views sweep the plan.
"""
import json, os, re, subprocess, sys, tempfile

OPO = os.environ.get("OPO", "opo")
ROOT = sys.argv[1] if len(sys.argv) > 1 else "build"
RISE = 3.0  # storey height default
MAX_RISER = {"stair-spiral": 0.2}  # largest riser by default; others 0.18


def riser(stair):
    m = MAX_RISER.get(stair, 0.18)
    return RISE / -(-RISE // m)
OFF = {k: False for k in ("railing_left", "railing_outer", "railing_inner", "railing_right",
                          "handrail_left", "handrail_right", "handrail", "balusters")}
STAIRS = ["stair-straight", "stair-l-shaped", "stair-u-shaped", "stair-curved",
          "stair-walkline", "stair-spiral"]


def top(stair, values):
    best = 0.0
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "s.svg")
        for axis in ("x", "y"):
            for at in [i * 0.35 for i in range(0, 11)]:
                r = subprocess.run([OPO, "render", f"{ROOT}/library/objects/{stair}", "--root", ROOT,
                                    "--view", "section", "--axis", axis, "--at", str(at),
                                    "--values", json.dumps(values), "-o", out], capture_output=True)
                if r.returncode or not os.path.exists(out):
                    continue
                s = open(out).read()
                os.remove(out)
                for dd in re.findall(r' d="([^"]*)"', s):
                    for _, y in re.findall(r"(-?\d+\.?\d*) (-?\d+\.?\d*)", dd):
                        best = max(best, -float(y))
    return best


def main():
    bad = 0
    for stair in STAIRS:
        for on in (True, False):
            if not os.path.exists(f"{ROOT}/library/objects/{stair}"):
                continue
            src = open(f"objects/{stair}/object.yaml").read()
            if "floor_makes_last_riser" not in src:
                continue
            z = top(stair, {**OFF, "floor_makes_last_riser": on})
            want = RISE - riser(stair) if on else RISE
            ok = abs(z - want) < 0.005
            bad += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {stair} floor_makes_last_riser={on}: top {z:.3f}, expected {want:.3f}")
    sys.exit(1 if bad else 0)


main()
