#!/usr/bin/env bash
# Report (never fail) how the drawings of the changed objects compare with their 3D:
# `opo audit --drawings --lines --sections --plan-cuts` on the objects a pull request changes.
# It tells the author what to look at; it is not a check, so a finding never stops a merge.
#
# Usage: ci/drawings-report.sh OPO BASE_SHA   (empty BASE_SHA, as on main: nothing to report)
# Needs `just build` to have run. Writes to $GITHUB_STEP_SUMMARY when it is set.
set -uo pipefail
opo=${1:?path of opo}
scope=$(ci/scope.sh "${2:-}")
if [ -z "$scope" ]; then
    echo "drawings report: no pull request that changes only objects, nothing to report"
    exit 0
fi
out=$("$opo" audit --drawings --lines --sections --plan-cuts build $scope 2>&1) || true
findings=$(printf '%s\n' "$out" | grep -E '^(warning|error) ' | grep -vE '"kind":"(set-in-overlap|floating|overlap-within-measure-error|variant-refused)"' || true)
total=$(printf '%s' "$findings" | grep -c . || true)
{
    echo "## Drawings against the 3D (report only, never blocks)"
    echo
    echo "Objects: $scope"
    echo
    if [ "${total:-0}" = 0 ]; then
        echo "No finding."
    else
        echo "$total findings, by kind:"
        echo
        printf '%s\n' "$findings" | sed -E 's/^(warning|error) //' \
            | grep -oE '"kind":"[^"]+"' | sort | uniq -c | sort -rn | sed -E 's/^ *([0-9]+) "kind":"([^"]+)"/- \2: \1/'
        echo
        echo "One line for each object and kind (the variant and the numbers are in the line):"
        echo
        echo '```'
        printf '%s\n' "$findings" | awk '{ match($0, /"id":"[^"]+"/); i=substr($0,RSTART,RLENGTH); match($0, /"kind":"[^"]+"/); k=substr($0,RSTART,RLENGTH); if (!seen[i k]++) print }' | head -40 | cut -c1-400
        echo '```'
    fi
} | tee -a "${GITHUB_STEP_SUMMARY:-/dev/null}"
exit 0
