#!/usr/bin/env python3
# SPDX-FileCopyrightText: OPO format contributors
# SPDX-License-Identifier: CC0-1.0
"""A wall is one solid; its layers are drawn, not modelled (decision 0028).

Fails if a wall type or the wall archetype puts a layer geometry (`layer_solids`,
`layer_bands`, anything starting with `layer`) into a 3D representation (any context but
`plan`/`section`). Layer bands belong in the plan. Run: python3 ci/walls_one_solid.py
"""
import glob
import sys

import yaml

DRAWN = {"plan", "section", "elevation"}
bad = []
files = glob.glob("objects/*/object.yaml") + ["templates/archetypes/wall.yaml"]
for f in sorted(files):
    d = yaml.safe_load(open(f)) or {}
    is_wall = d.get("template") == "IfcWall" or d.get("archetype") == "wall"
    if not is_wall:
        continue
    for name, rep in (d.get("representations") or {}).items():
        if not isinstance(rep, dict) or rep.get("context") in DRAWN:
            continue
        for item in rep.get("items") or []:
            if str(item.get("geometry", "")).startswith("layer"):
                bad.append(f"{f}: {name} puts {item['geometry']} in 3D")
for line in bad:
    print(line)
sys.exit(1 if bad else 0)
