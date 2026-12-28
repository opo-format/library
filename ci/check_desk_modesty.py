#!/usr/bin/env python3
"""Check that the desk's modesty panel ends at the fixed pedestal instead of running through it.

The single-option audit never turns the panel and the pedestal on together, so this builds the
desk with modesty_panel, a fixed pedestal, back-to-back desks and the screen all on and runs
`opo audit` on it: it must report no overlap.

Usage: python3 ci/check_desk_modesty.py   (OPO = opo command)
"""
import os, re, shutil, subprocess, sys, tempfile

OPO = os.environ.get("OPO", "opo")
FORCE = [("modesty_panel", "true"), ("screen", "true"), ("pedestal", '"fixed"'), ("group", '"back_to_back"')]

tmp = tempfile.mkdtemp()
try:
    lib = os.path.join(tmp, "lib")
    shutil.copytree(".", lib, ignore=shutil.ignore_patterns("build", ".git", ".cache"))
    path = os.path.join(lib, "objects", "furniture-desk", "object.yaml")
    src = open(path).read()
    for name, value in FORCE:
        src, n = re.subn(rf"(\n  {name}:\n(?:    .*\n)*?    default: )\S+", rf"\g<1>{value}", src, count=1)
        if n != 1:
            sys.exit(f"cannot set the default of {name}")
    open(path, "w").write(src)
    out = os.path.join(tmp, "out")
    subprocess.run([OPO, "build", "objects/furniture-desk", "--library", ".", "-o", out],
                   cwd=lib, check=True, capture_output=True)
    res = subprocess.run([OPO, "audit", out, "furniture-desk"],
                         capture_output=True, text=True)
    errors = [l for l in res.stdout.splitlines() if l.startswith("error")]
    if errors or res.returncode != 0:
        print("\n".join(errors[:5]) or res.stdout[-500:])
        sys.exit("furniture-desk: the modesty panel overlaps the pedestal")
    print("furniture-desk: modesty panel and pedestal do not overlap")
finally:
    shutil.rmtree(tmp, ignore_errors=True)
