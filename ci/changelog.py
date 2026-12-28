#!/usr/bin/env python3
"""Gather changelog fragments (changelog.d/*.md) into CHANGELOG.md, or check their shape.

  python3 ci/changelog.py check    every fragment has `date: YYYY-MM-DD` and one bullet
  python3 ci/changelog.py gather   move the fragments into CHANGELOG.md and delete them

A fragment is `date: YYYY-MM-DD` on line 1, then a bullet starting `- **`. CHANGELOG.md keeps
its headings as `## 27 December` (all entries are in one year, written in the file's intro).
"""
import datetime
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FRAG = ROOT / "changelog.d"
LOG = ROOT / "CHANGELOG.md"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def fragments():
    return sorted(p for p in FRAG.glob("*.md") if p.name != "README.md")


def parse(path):
    """Return (date, bullet) or raise ValueError with a plain message."""
    lines = path.read_text(encoding="utf-8").rstrip("\n").split("\n")
    m = re.fullmatch(r"date: (\d{4})-(\d{2})-(\d{2})", lines[0].strip())
    if not m:
        raise ValueError("line 1 must be `date: YYYY-MM-DD`")
    try:
        d = datetime.date(int(m[1]), int(m[2]), int(m[3]))
    except ValueError:
        raise ValueError("line 1 has a date that does not exist")
    bullet = "\n".join(lines[1:]).strip()
    if not bullet.startswith("- **"):
        raise ValueError("the entry must start with `- **object version, what changes:**`")
    if "\n" in bullet:
        raise ValueError("the entry must be one paragraph on one line")
    return d, bullet


def heading(d):
    return f"## {d.day} {MONTHS[d.month - 1]}"


def check():
    bad = 0
    for p in fragments():
        try:
            parse(p)
        except ValueError as e:
            print(f"{p.relative_to(ROOT)}: {e}")
            bad += 1
    print(f"changelog fragments: {len(fragments())} checked, {bad} wrong")
    return 1 if bad else 0


def order_key(p):
    # newest date first; inside a date the file added last first (git log order), else by name
    return p.name


def gather():
    files = fragments()
    if not files:
        print("changelog: no fragments")
        return 0
    entries = {}
    for p in files:
        try:
            d, b = parse(p)
        except ValueError as e:
            print(f"{p.relative_to(ROOT)}: {e}")
            return 1
        entries.setdefault(d, []).append((p, b))
    text = LOG.read_text(encoding="utf-8")
    for d in sorted(entries, reverse=True):
        # inside a date: newest commit first
        items = entries[d]
        def added(p):
            r = subprocess.run(["git", "log", "-1", "--format=%ct", "--", str(p)],
                               cwd=ROOT, capture_output=True, text=True)
            return int(r.stdout.strip() or 0)
        items.sort(key=lambda pb: (-added(pb[0]), pb[0].name))
        block = "\n".join(b for _, b in items) + "\n"
        h = heading(d)
        if re.search(rf"^{re.escape(h)}$", text, re.M):
            text = re.sub(rf"(^{re.escape(h)}\n\n)", lambda m: m[1] + block, text, count=1, flags=re.M)
        else:
            # before the first older heading, else at the end
            older = None
            for m in re.finditer(r"^## (\d+) (\w+)$", text, re.M):
                hd = datetime.date(d.year, MONTHS.index(m[2]) + 1, int(m[1]))
                if hd < d:
                    older = m.start()
                    break
            new = f"{h}\n\n{block}\n"
            text = text[:older] + new + text[older:] if older is not None else text.rstrip("\n") + "\n\n" + new.rstrip("\n") + "\n"
    LOG.write_text(text, encoding="utf-8")
    for d in entries:
        for p, _ in entries[d]:
            p.unlink()
    print(f"changelog: gathered {len(files)} fragments")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    sys.exit({"check": check, "gather": gather}.get(cmd, lambda: (print(__doc__), 2)[1])())
