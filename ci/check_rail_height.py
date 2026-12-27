#!/usr/bin/env python3
"""Check that the railing of every object that places one stands at the height set.

The railing (railing-guard) puts its top rail `height` above the path it is given, so an
object must give it the line of the surface the rail stands on, not a line already at rail
height (that doubles the rail: found on the ramp and the balcony). For each object that
instances railing-guard, the object is built with its height parameter at two values and the
top of its 3D box (`opo fingerprint`) must rise by exactly the difference. Where the rail is
the highest part of the object this proves the rail top moves one for one with the setting.

Usage: python3 ci/check_rail_height.py [BUILT_ROOT]   (run `just build` first; OPO = opo command)
"""
import json, os, re, shutil, subprocess, sys, tempfile

OPO = os.environ.get("OPO", "opo")
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "build")
LOW, HIGH = 0.7, 1.0


def height_param(src):
    """The parameter an object passes as `height` to its railing-guard, or None."""
    for m in re.finditer(r'objects/railing-guard\\""\s*\n\s*values: "(.*)"', src):
        h = re.search(r"height: (\w+)", m.group(1))
        if h:
            return h.group(1)
    return None


def top_of(obj, param, value, tmp):
    """Top of the 3D box of the object (metres) with `param` defaulting to `value`."""
    lib = os.path.join(tmp, "lib")
    out = os.path.join(tmp, "out")
    for d in (lib, out):
        shutil.rmtree(d, ignore_errors=True)
    shutil.copytree(".", lib, ignore=shutil.ignore_patterns("build", ".git", ".cache"))
    shutil.copytree(ROOT, out)
    path = os.path.join(lib, "objects", obj, "object.yaml")
    src = open(path).read()
    new, n = re.subn(rf"(^  {param}:\n(?:    .*\n)*?    default: (?:\{{value: )?)[0-9.]+",
                     rf"\g<1>{value}", src, count=1, flags=re.M)
    if n != 1:
        sys.exit(f"{obj}: no default found for {param}")
    open(path, "w").write(new)
    r = subprocess.run([OPO, "build", f"objects/{obj}", "--library", lib, "-o", out],
                       capture_output=True, cwd=lib)
    if r.returncode:
        sys.exit(f"{obj}: build failed: " + r.stderr.decode())
    fp = os.path.join(tmp, "fp.json")
    r = subprocess.run([OPO, "fingerprint", out, "-o", fp, obj], capture_output=True)
    if r.returncode:
        sys.exit(f"{obj}: fingerprint failed: " + r.stderr.decode())
    return json.load(open(fp))["objects"][obj]["default"]["box"][1][2]


bad = 0
with tempfile.TemporaryDirectory() as tmp:
    for obj in sorted(os.listdir("objects")):
        path = f"objects/{obj}/object.yaml"
        if not os.path.exists(path):
            continue
        p = height_param(open(path).read())
        if p is None:
            continue
        a, b = top_of(obj, p, LOW, tmp), top_of(obj, p, HIGH, tmp)
        ok = abs((b - a) - (HIGH - LOW)) < 0.002
        print(f"{obj}: top of the object {a:.3f} m at {p}={LOW}, {b:.3f} m at {p}={HIGH}: "
              f"rises {b - a:.3f} for {HIGH - LOW:.3f} {'ok' if ok else 'WRONG'}")
        bad += not ok
sys.exit(1 if bad else 0)
