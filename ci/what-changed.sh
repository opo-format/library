#!/usr/bin/env bash
# Which existing objects does this change alter? Builds the library before (BASE_SHA, with the
# opo version pinned there) and after (the working tree, with its pinned opo version), measures
# every object at its defaults and at each option alone, in 3D and in plan, and writes the
# list of changed objects to what-changed.md. Always exits 0 when it could run; the last line of
# the file is "CHANGED n" (existing objects changed or removed).
#
# Usage: ci/what-changed.sh BASE_SHA
set -euo pipefail
base_sha=${1:?usage: ci/what-changed.sh BASE_SHA}
root=$(pwd)
out=$root/what-changed.md

# The opo command at a revision, installed once under ~/.opo-bin/<rev>.
opo_at() {
    local d=$HOME/.opo-bin/$1
    if [ ! -x "$d/bin/opo" ]; then
        cargo install --git https://github.com/opo-format/opo-rs --rev "$1" opo-cli --locked --root "$d" >&2
    fi
    echo "$d/bin/opo"
}

head_rev=$(cat opo-version)
base_rev=$(git show "$base_sha:opo-version")
head_opo=$(opo_at "$head_rev")
base_opo=$(opo_at "$base_rev")

can_measure() { local t; t=$("$1" fingerprint 2>&1 || true); [[ "$t" == *"needs the built library"* ]]; }

if ! can_measure "$head_opo"; then
    echo "The pinned opo ($head_rev) has no 'fingerprint' command yet: the change check is skipped until opo-version moves to a newer engine." | tee "$out"
    echo "CHANGED 0" >> "$out"
    exit 0
fi

# After: this tree.
OPO=$head_opo just build >&2
"$head_opo" fingerprint build -o "$root/fp-after.json"

# Before: the base commit in its own folder, built and measured by its own engine when that
# can measure (otherwise by the new one, so only library changes show).
work=$(mktemp -d)
git worktree add -q "$work/base" "$base_sha"
mkdir -p "$work/base/.cache" && [ -d .cache/ifc ] && cp -r .cache/ifc "$work/base/.cache/ifc" || true
(
    cd "$work/base"
    OPO=$base_opo just build >&2
    if can_measure "$base_opo"; then
        "$base_opo" fingerprint build -o "$root/fp-before.json"
    else
        echo "(the engine pinned before this change cannot measure; objects before are measured by the new engine)" >&2
        "$head_opo" fingerprint build -o "$root/fp-before.json"
    fi
)
git worktree remove --force "$work/base"
"$head_opo" changes "$root/fp-before.json" "$root/fp-after.json" -o "$out"
cat "$out"
