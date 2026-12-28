#!/usr/bin/env bash
# Which built objects must a pull request be checked on? Prints their ids on one line, or
# nothing when everything must be checked.
#
# Usage: ci/scope.sh BASE_SHA        (empty BASE_SHA, as on main, means everything)
#
# The scope is narrowed only when every changed file is inside objects/<id>/, or is a changelog
# fragment (changelog.d/) or references.yaml, and at least one object changed. Then the scope is
# those objects plus every object that nests one of them (the same
# opo-format.org/library/objects/<id> mentions that `just build` orders by), again and again
# until nothing is added. Hosts (walls, slabs, roofs, ceilings, coverings, floors) are never
# narrowed: windows, doors and stairs are audited and cut in them. Any other changed file (justfile, ci/, templates/, schema, the version
# pins, a deleted object) means everything, so a shared file is never skipped.
set -euo pipefail
base=${1:-}
[ -n "$base" ] || exit 0
# On a pull request the checkout is a merge of the pull request into the base branch as it is
# now (HEAD^1 is the base branch, HEAD^2 the pull request). What the pull request changes is the
# difference to HEAD^1; the base sha in the event can be older and would count other pull
# requests' files. Without a merge commit, use the sha given.
if [ "$(git rev-list --parents -n1 HEAD | wc -w)" = 3 ]; then base=HEAD^1; fi
git cat-file -e "$base^{commit}" 2>/dev/null || exit 0

declare -A in_scope=()
objects_changed=0
while IFS= read -r f; do
    case "$f" in
        objects/*/*)
            id=${f#objects/}; id=${id%%/*}
            [ -f "objects/$id/object.yaml" ] || exit 0
            in_scope[$id]=1; objects_changed=1 ;;
        changelog.d/*|references.yaml) ;;
        *) exit 0 ;;
    esac
done < <(git diff --name-only "$base" HEAD)
[ "$objects_changed" = 1 ] || exit 0
for id in "${!in_scope[@]}"; do
    case "$id" in wall-*|slab-*|roof-*|ceiling-*|covering-*|floor-*) exit 0 ;; esac
done

changed=1
while [ "$changed" = 1 ]; do
    changed=0
    for d in objects/*/; do
        n=$(basename "$d")
        [ -z "${in_scope[$n]:-}" ] || continue
        while read -r dep; do
            if [ -n "${in_scope[$dep]:-}" ]; then in_scope[$n]=1; changed=1; break; fi
        done < <( (grep -rhoE 'opo-format\.org/library/objects/[a-z0-9-]+' "$d" --include='*.yaml' || true) | sed 's|.*/||' | sort -u)
    done
done
printf '%s\n' "${!in_scope[@]}" | sort | tr '\n' ' ' | sed 's/ $//'
echo
