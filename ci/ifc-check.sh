#!/usr/bin/env bash
# Write objects as IFC (4.3 and 4) with the pinned opo and check the files with IfcOpenShell.
# An outside checker only: nothing here depends on it. Run after `just build`.
#
# Usage: ci/ifc-check.sh [BASE_SHA]
#   With BASE_SHA: only the objects that changed since BASE_SHA, or every object when a class
#   template, opo-version or ifc-version changed. Without it: every object.
#
# The checker script is the one in opo-rs at the pinned commit (same engine, same rules).
# Skipped with a message while the pinned opo has no `ifc-objects` command.
set -euo pipefail
base=${1:-}
opo=${OPO:-opo}
rev=$(cat opo-version)

if [[ "$("$opo" ifc-objects 2>&1 || true)" != *"needs the built library"* ]]; then
    echo "The pinned opo ($rev) has no 'ifc-objects' command yet: the IFC check is skipped until opo-version moves to a newer engine."
    exit 0
fi

ids=()
if [ -n "$base" ]; then
    if git diff --name-only "$base" HEAD -- opo-version ifc-version templates | grep -q .; then
        echo "The engine, the IFC sources or the class templates changed: checking every object."
    else
        for d in $(git diff --name-only "$base" HEAD -- objects | cut -d/ -f2 | sort -u); do
            [ -f "objects/$d/object.yaml" ] && ids+=("$d")
        done
        if [ ${#ids[@]} -eq 0 ]; then
            echo "No object changed: nothing to write as IFC."
            exit 0
        fi
        echo "Checking: ${ids[*]}"
    fi
fi

mkdir -p ifc-out
curl -fsSL --retry 6 --retry-delay 5 --retry-all-errors "https://raw.githubusercontent.com/opo-format/opo-rs/$rev/ci/validate_library_ifc.py" -o ifc-out/validate_library_ifc.py
python3 -m venv ifc-out/.venv
ifc-out/.venv/bin/pip install -q ifcopenshell pytest

status=0
for schema in ifc4x3 ifc4; do
    echo "== $schema =="
    rm -rf "ifc-out/$schema"
    "$opo" ifc-objects build -o "ifc-out/$schema" --schema "$schema" "${ids[@]}" | tee "ifc-out/$schema.log"
    ifc-out/.venv/bin/python -I ifc-out/validate_library_ifc.py "ifc-out/$schema.log" "ifc-out/$schema" || status=1
done
exit $status
