"""One-off: split exported class-template sources into archetypes/*.yaml + classes.yaml (proposal 0002 §4).
Fails loudly when a class cannot be written as key-by-key overrides of its archetype."""
import json, re, sys, yaml
from pathlib import Path

RAW, LIB = Path("raw"), Path("lib")
ORDER = ["IfcMember", "IfcWall", "IfcSlab", "IfcBeam", "IfcBoiler", "IfcPipeFitting", "IfcOpeningElement", "IfcStair", "IfcElementAssembly"]
GEN_IFC = {"class", "predefinedType", "objectType", "property_sets", "properties", "quantities", "parameter_pset"}
NAMED = ["parameters", "slots", "recipe", "representations"]
ARCH_DESC = {
    "point": "Placed equipment or component: insertion point and orientation, optional host and mounting mode.",
    "linear": "Profile along a path: beams, columns, members, segments.",
    "area": "Boundary with thickness or layers: slabs, roofs, coverings, plates.",
    "wall": "Path, height and layers: walls (and curtain walls with a grid, proposal 0001).",
    "hosted": "Sits in or on a host and changes it: openings, doors, windows, projections.",
    "flight": "Level to level: stairs and ramps.",
    "fitting": "Joins the ends of distribution segments: bends, junctions, transitions.",
    "assembly": "Nests other OPO objects.",
}

def load(p): return yaml.safe_load(open(p))

KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_.:-]*$")
RESERVED = {"null", "Null", "NULL", "true", "True", "TRUE", "false", "False", "FALSE", "y", "n", "yes", "no", "on", "off"}
def k(s): return s if KEY.match(s) and not s.endswith(":") and s not in RESERVED else json.dumps(s, ensure_ascii=False)
def scalar(v):
    if isinstance(v, bool): return "true" if v else "false"
    if v is None: return "null"
    return json.dumps(v, ensure_ascii=False)
def numlist(a): return bool(a) and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in a)
def inline(v):
    if isinstance(v, list) and not v: return "[]"
    if isinstance(v, dict) and not v: return "{}"
    if isinstance(v, list) and numlist(v): return "[" + ", ".join(scalar(x) for x in v) + "]"
    if isinstance(v, list) and all(isinstance(x, list) and numlist(x) for x in v): return "[" + ", ".join(inline(x) for x in v) + "]"
    if isinstance(v, (list, dict)): return None
    return scalar(v)
def block(v, ind, out):
    pad = "  " * ind
    if isinstance(v, dict):
        for kk, x in v.items():
            s = inline(x)
            if s is not None: out.append(f"{pad}{k(kk)}: {s}")
            else: out.append(f"{pad}{k(kk)}:"); block(x, ind + 1, out)
    else:
        for x in v:
            s = inline(x)
            if s is not None: out.append(f"{pad}- {s}")
            else:
                inner = []; block(x, ind + 1, inner)
                inner[0] = pad + "- " + inner[0].lstrip()
                out.extend(inner)
def dump(v, path, header=None):
    out = [] if header is None else [f"# {line}" for line in header]
    block(v, 0, out)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(out) + "\n")

def body_of(src):
    b = {}
    params = {n: p for n, p in src.get("parameters", {}).items() if n not in ("predefined_type", "object_type") and p.get("type") != "property_set"}
    b["parameters"] = params
    for key in ["slots", "rules", "recipe", "representations", "host", "handles", "ports", "materials"]:
        if key in src: b[key] = src[key]
    ifc = src["ifc"]
    ib = {}
    if ifc.get("properties"): ib["properties"] = ifc["properties"]
    q = {}
    for qs in (ifc.get("quantities") or {}).values():
        for name, f in qs.get("values", {}).items():
            if name in q and q[name] != f: sys.exit(f"{src['id']}: quantity {name} has two formulas")
            q[name] = f
    if q: ib["quantities"] = q
    for kk, v in ifc.items():
        if kk not in GEN_IFC: ib[kk] = v
    b["ifc"] = ib
    return b

def delta_map(a, b, where):
    """Entries of b that differ from a, as key-by-key overrides; b must keep every key of a."""
    out = {}
    for kk in a:
        if kk not in b: sys.exit(f"{where}: {kk} is in the archetype but not in the class")
    for kk, v in b.items():
        if kk not in a: out[kk] = v
        elif a[kk] != v:
            if isinstance(a[kk], dict) and isinstance(v, dict):
                for kkk in a[kk]:
                    if kkk not in v: sys.exit(f"{where}.{kk}: {kkk} cannot be removed by an override")
                out[kk] = {kkk: vv for kkk, vv in v.items() if a[kk].get(kkk) != vv}
            else: out[kk] = v
    return out

archetypes, classes = {}, {}
for cls in ORDER:
    src = load(RAW / cls / "object.yaml")
    arch = src["archetype"]
    b = body_of(src)
    entry = {"archetype": arch, "name": src["name"], "description": src["description"],
             "default_type": src["parameters"]["predefined_type"]["default"]}
    refs = [r for r in src.get("references", []) if r["role"] not in ("IFC parameters", "generator")]
    if refs: entry["references"] = refs
    if arch not in archetypes:
        archetypes[arch] = {"archetype": arch, "description": ARCH_DESC[arch], **b}
    else:
        a = archetypes[arch]
        for key in NAMED:
            d = delta_map(a.get(key, {}), b.get(key, {}), f"{cls}.{key}")
            if d: entry[key] = d
        ra, rb = a.get("rules", {}), b.get("rules", {})
        rd = {kk: delta_map(ra.get(kk, {}), rb.get(kk, {}), f"{cls}.rules.{kk}") for kk in set(ra) | set(rb)}
        rd = {kk: v for kk, v in rd.items() if v}
        if rd: entry["rules"] = rd
        if a.get("host") != b.get("host"):
            entry["host"] = delta_map(a.get("host", {}), b.get("host", {}), f"{cls}.host")
        if a.get("handles") != b.get("handles"): entry["handles"] = b.get("handles")
        for key in ["materials", "ports"]:
            la, lb = a.get(key, []), b.get(key, [])
            if any(x not in lb for x in la): sys.exit(f"{cls}.{key}: archetype entries missing in the class")
            extra = [x for x in lb if x not in la]
            if extra: entry[key] = extra
        ia, ibb = a["ifc"], b["ifc"]
        di = {}
        for key in ["properties", "quantities"]:
            d = {kk: v for kk, v in ibb.get(key, {}).items() if ia.get(key, {}).get(kk) != v}
            if d: di[key] = d
        for kk, v in ibb.items():
            if kk not in ("properties", "quantities") and ia.get(kk) != v: di[kk] = v
        if di: entry["ifc"] = di
    ldir = RAW / cls / "layers"
    if ldir.is_dir():
        entry["layers"] = {p.stem: load(p) for p in sorted(ldir.glob("*.yaml"))}
    classes[cls] = entry

HDR = ["Class template sources (proposal 0002 §4). `opo generate` builds the templates from these files,",
       "the per-class table (classes.yaml) and the IFC data in ifc/. Licence: CC0-1.0."]
for arch, a in archetypes.items():
    dump(a, LIB / "templates/archetypes" / f"{arch}.yaml", [f"Archetype `{arch}` (spec/objects/archetypes.md).", *HDR])
dump(classes, LIB / "templates/classes.yaml", ["Per-class table: one entry per IFC class, refining its archetype.", *HDR])
# The generator writes its own IFC and generator references; drop the exported copies.
refs = load(LIB / "references.yaml")
used = set()
for p in list((LIB / "objects").rglob("object.yaml")):
    used |= {r["ref"] for r in load(p).get("references", [])}
for e in classes.values():
    used |= {r["ref"] for r in e.get("references", [])}
for a in archetypes.values():
    used |= {r["ref"] for r in a.get("references", [])}
dump({kk: v for kk, v in sorted(refs.items()) if kk in used}, LIB / "references.yaml")
print("archetypes:", list(archetypes), "classes:", list(classes), "references kept:", len(used))
