#!/usr/bin/env python3
"""Check the automatic cut of a stair in the floor above (proposal 0068).

For each stair and a few options the script builds a scene: the stair at the origin, a slab whose
top is at the stair's total rise, the stair's `slab_cut.upper` on `auto`. `opo audit --floor` then
cuts the slab as `opo scene` does and checks two things: stair and slab share no space, and the
stair lifted by the headroom still shares none, so the clearance under the slab is nowhere
less than the headroom (railings are left out: a guard may stand beside the opening).

Usage: python3 ci/check_slab_cut.py [BUILT_ROOT [STAIR...]]   (run `just build` first; OPO = opo command)
"""
import json, os, subprocess, sys, tempfile

OPO = os.environ.get("OPO", "opo")
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "build")
RISE = 3.0
HEADROOM = 2.0
STAIRS = ["stair-straight", "stair-l-shaped", "stair-u-shaped", "stair-curved",
          "stair-walkline", "stair-spiral", "ramp"]
# options besides the top: the last riser made by the floor, or a flush last tread
VARIANTS = [{}, {"floor_makes_last_riser": True}, {"floor_makes_last_riser": False},
            {"max_riser": 0.2}, {"max_riser": 0.15}]
# and, per stair, options that change the plan
MORE = {
    "stair-straight": [{"landing": True}, {"landing": True, "floor_makes_last_riser": False}],
    "stair-l-shaped": [{"corner": "winders"}, {"turn": "right"},
                       {"corner": "winders", "floor_makes_last_riser": False}],
    "stair-u-shaped": [{"turn": "right"}, {"well_width": 0.0}],
    "stair-spiral": [{"direction": "cw"}, {"structure": "blocks"}, {"structure": "slab"},
                     {"tread_angle": 20}, {"direction": "cw", "tread_angle": 24}],
    "stair-walkline": [{"landing_edges": "arc", "corner_1": "landing"},
                       {"landing_edges": "arc", "corner_1": "landing", "landing_inner_radius": 0.3},
                       {"corner_1": "winders"}, {"corner_1": "winders", "corner_2": "winders"},
                       {"corner_1": "winders", "floor_makes_last_riser": False}],
    "ramp": [{"layout": "l_left"}, {"layout": "l_right"}, {"layout": "u_left"},
             {"layout": "u_right"}, {"layout": "u_left", "end_landings": False},
             {"layout": "l_left", "end_landings": False}, {"end_landings": False},
             {"layout": "u_left", "max_flight_rise": 0.3},
             {"max_flight_rise": 1.5}, {"layout": "l_left", "max_flight_rise": 1.5, "gradient": 0.083},
             {"structure": "slab"}],
}


def check(stair, values, headroom=HEADROOM):
    boundary = [[-8, -8], [14, -8], [14, 8], [-8, 8]]
    if stair == "ramp":
        # the ramp's rise comes from the storey, and at 5 % it is long
        values = {"rise_mode": "storey", **values}
        boundary = [[-10, -60], [200, -60], [200, 60], [-10, 60]]
    spec = {
        "root": ROOT, "lod": "medium", "floor_z": RISE,
        **({"headroom": headroom} if headroom else {}),
        "context": {"level_elevation": 0.0, "level_height": RISE},
        "elements": [{"folder": "library/templates/IfcSlab",
                      # as thick as the stair's `floor_thickness` (0.2 m)
                      "values": {"layers": [{"material": "reinforced_concrete", "thickness": 0.2,
                                             "function": "structure", "core": True}]},
                      "inputs": {"boundary": boundary},
                      "opened_by": [{"object": 0, "level": "upper", **({"clearance": 0.002} if stair == "ramp" else {})}]}],
        "objects": [{"folder": f"library/objects/{stair}", "values": values, "inputs": {},
                     "at": [0, 0], "angle": 0.0, "slab_cut": {"upper": {"mode": "auto"}}}],
    }
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "spec.json")
        json.dump(spec, open(path, "w"))
        r = subprocess.run([OPO, "audit", "--floor", path], capture_output=True, text=True)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def main():
    bad = 0
    for stair in (sys.argv[2:] or STAIRS):
        if not os.path.exists(f"{ROOT}/library/objects/{stair}"):
            continue
        # the ramp has no riser options: its own variants only
        for v in ([{}] if stair == "ramp" else VARIANTS) + MORE.get(stair, []):
            if stair != "ramp":
                ok, out = check(stair, v)
            else:
                # A kerb stands above the surface and may be closer to the slab than the headroom, so
                # the clearance is tested without it. The cut has 2 mm clearance and the lift is a
                # hair less than the headroom, so faces that meet exactly (the sides of the ramp
                # and the walls of the cut, the sloping top and the slab) give no boolean noise.
                # With the kerb on, only sharing of space is tested.
                ok, out = check(stair, {**v, "edge_protection": "none"}, HEADROOM - 0.001)
                ok2, out2 = check(stair, v, None)
                ok, out = ok and ok2, (out + "\n" + out2).strip()
            bad += not ok
            print(f"{'ok  ' if ok else 'FAIL'} {stair} {v or 'defaults'}")
            if not ok:
                print("     " + out.replace("\n", "\n     "))
    sys.exit(1 if bad else 0)


main()
