#!/usr/bin/env python3
# SPDX-FileCopyrightText: OPO format contributors
# SPDX-License-Identifier: CC0-1.0
"""Every layered element is one solid; its layers are drawn, not modelled (decisions 0028, 0031).

Fails if a 3D representation (any context but plan, section or elevation) of an object, an
archetype or a class puts a layer geometry (a step whose id contains `layer`) into the shape.
A layer solid belongs in the model only as an item with `role: layer_solid`, which the engine
keeps out of the 3D shape and uses for hatches, cuts and quantities. A wall has no layer
geometry in 3D at all. Run: python3 ci/layered_one_solid.py
"""
import glob
import sys

import yaml

DRAWN = {"plan", "section", "elevation"}
bad = []


def walk(node, where, wall):
    if isinstance(node, dict):
        reps = node.get("representations")
        if isinstance(reps, dict):
            check(reps, where, wall)
        for k, v in node.items():
            walk(v, f"{where}/{k}", wall)
    elif isinstance(node, list):
        for v in node:
            walk(v, where, wall)


def check(reps, where, wall):
    for name, rep in reps.items():
        if not isinstance(rep, dict) or rep.get("context") in DRAWN:
            continue
        for item in rep.get("items") or []:
            geometry = str(item.get("geometry", ""))
            if "layer" not in geometry:
                continue
            if wall:
                bad.append(f"{where}: {name} puts {geometry} in a wall's 3D")
            elif item.get("role") != "layer_solid":
                bad.append(f"{where}: {name} draws {geometry} in 3D without role layer_solid")


files = glob.glob("objects/*/object.yaml") + glob.glob("templates/**/*.yaml", recursive=True)
for f in sorted(files):
    d = yaml.safe_load(open(f)) or {}
    walk(d, f, d.get("template") == "IfcWall" or d.get("archetype") == "wall")
for line in bad:
    print(line)
sys.exit(1 if bad else 0)
