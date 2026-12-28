# Run `just check` before every pull request. Needs the `opo` command at the version in
# opo-version (`just install`), or set OPO to its path.

opo := env_var_or_default("OPO", "opo")

# IFC is published under CC BY-ND 4.0, so no IFC data is committed here: the UML sources of
# buildingSMART/IFC4.x-development at the commit in ifc-version are fetched into .cache/ and
# read by `opo ifc` at build time.
ifc:
    #!/usr/bin/env bash
    set -euo pipefail
    rev=$(cat ifc-version)
    src=.cache/ifc/$rev
    if [ ! -d "$src/schemas" ]; then
        rm -rf "$src" && mkdir -p "$src"
        git -C "$src" init -q
        git -C "$src" fetch -q --depth 1 https://github.com/buildingSMART/IFC4.x-development "$rev"
        git -C "$src" checkout -q FETCH_HEAD -- schemas
    fi
    {{opo}} ifc "$src/schemas" -o build/ifc

# Generate the class templates and build every object into build/.
build:
    #!/usr/bin/env bash
    set -euo pipefail
    rm -rf build
    just opo={{opo}} ifc
    if [ -f templates/classes.yaml ]; then {{opo}} generate --library . --ifc build/ifc -o build; fi
    # Nested objects must exist in build/ before the objects that use them, and `opo build`
    # builds its sources in the order given. Order them with tsort: an edge from each object id
    # that a source mentions as opo-format.org/library/objects/<id> to the object that mentions
    # it (every object also gets a self edge, so objects without nesting are listed too).
    edges=$(for d in objects/*/; do
        [ -f "$d/object.yaml" ] || continue
        n=$(basename "$d")
        echo "$n $n"
        (grep -rhoE 'opo-format\.org/library/objects/[a-z0-9-]+' "$d" --include='*.yaml' || true) \
            | sed 's|.*/||' | sort -u | while read -r dep; do
            if [ "$dep" != "$n" ] && [ -f "objects/$dep/object.yaml" ]; then echo "$dep $n"; fi
        done
    done)
    order=$(tsort <<<"$edges")
    srcs=()
    for n in $order; do srcs+=("objects/$n"); done
    {{opo}} build "${srcs[@]}" --library . -o build >/dev/null

# Build, then check every built template and object, the catalogue entries and the
# per-class table (catalogue and coverage tables in build/, not committed).
check: build
    #!/usr/bin/env bash
    set -euo pipefail
    shopt -s nullglob
    {{opo}} catalogue --library . -o build/catalogue.md
    {{opo}} coverage --library . --ifc build/ifc -o build/coverage.md
    # On a pull request that changes only objects, only those objects (and the ones that nest
    # them) are checked, audited and cut (ci/scope.sh); main and any other change check all.
    scope=$(ci/scope.sh "${CHECK_BASE:-}")
    if [ -n "$scope" ]; then
        echo "scope: $scope"
        dirs=(build/library/templates/*/)
        for n in $scope; do dirs+=("build/library/objects/$n/"); done
    else
        echo "scope: every object"
        dirs=(build/library/templates/*/ build/library/objects/*/)
    fi
    if [ ${#dirs[@]} -gt 0 ]; then {{opo}} check --root build --ifc build/ifc/psets.json "${dirs[@]}"; fi
    {{opo}} audit --known audit/known-overlaps.txt build $scope
    {{opo}} audit --sizes --known audit/known-overlaps.txt build $scope
    {{opo}} audit --ports build $scope
    just opo={{opo}} golden
    just layered-one-solid
    just opo={{opo}} spiral-waist
    just opo={{opo}} rail-height
    just opo={{opo}} desk-modesty
    just opo={{opo}} sections "$scope"
    just changelog-check

# Hosted objects (windows, doors, openings) in walls of several kinds, with every head shape,
# and a house storey under a pitched roof on a slab. Slow: the objects run side by side.
# window-roof and window-bay are left out: the bay stands on a straight wall face only.
# window-corner is left out too: it stands in two walls, which these one-wall scenes do not have.
scenes: build
    #!/usr/bin/env bash
    set -euo pipefail
    ids=$(ls build/library/objects | grep -E '^(window|door|opening)-' | grep -v '^window-roof$' | grep -v '^window-bay$' | grep -v '^window-corner$')
    mkdir -p build/scenes
    echo "$ids" | xargs -P 4 -I{} sh -c '{{opo}} audit --scenes build {} > build/scenes/{}.txt 2>&1 || { grep -v "^warning" build/scenes/{}.txt | head -30; exit 255; }'
    {{opo}} audit --scenes build wall-brick-cavity roof-pitched

# Every object cut along x and y at five places, hosted objects in three wall types, free objects
# in a scene: a section that cannot be drawn, or a part left out of it, fails. About 2 minutes.
sections scope="":
    python3 -I ci/section_check.py {{opo}} build {{scope}}

# Changelog fragments (changelog.d/*.md): `just changelog` gathers them into CHANGELOG.md.
changelog:
    python3 -I ci/changelog.py gather

changelog-check:
    python3 -I ci/changelog.py check

# Every layered element is one solid in 3D; layer solids only with role layer_solid (decisions 0028, 0031).
layered-one-solid:
    python3 ci/layered_one_solid.py

# The concrete spiral stair with a smooth underside keeps its waist_thickness at the far edge of each step.
spiral-waist:
    OPO={{opo}} python3 ci/check_spiral_waist.py build

# The automatic cut of a stair in the floor above (proposal 0068): no shared space with the slab, headroom kept.
# All six stairs are checked.
slab-cut:
    OPO={{opo}} python3 ci/check_slab_cut.py build stair-straight stair-l-shaped stair-u-shaped stair-walkline stair-curved stair-spiral ramp

# The plan of the floor above draws a stair or ramp as long as its own plan does, at other storey heights.
plan-above:
    OPO={{opo}} python3 ci/check_plan_above.py build

# Every object that places a railing-guard stands the rail at the height set (not twice).
rail-height:
    OPO={{opo}} python3 ci/check_rail_height.py build

# The desk's modesty panel ends at a fixed pedestal (no shared space when both are on).
desk-modesty:
    OPO={{opo}} python3 ci/check_desk_modesty.py

# Regression guard: the generated templates equal the frozen fixtures of the conformance suite
# in the standard repository (checked out at the commit in opo-spec-version into ./opo-spec).
# Templates that changed on purpose are listed in golden_changed and no longer compared.
golden_changed := "IfcBeam IfcBoiler IfcMember IfcSlab IfcStair IfcWall"

golden:
    #!/usr/bin/env bash
    set -euo pipefail
    shopt -s nullglob
    if [ ! -d opo-spec ]; then echo "golden: ./opo-spec not present, skipped"; exit 0; fi
    for d in build/library/templates/*/; do
        t=$(basename "$d")
        if [[ " {{golden_changed}} " == *" $t "* ]]; then echo "$t: changed on purpose, not compared"; continue; fi
        f=opo-spec/conformance/fixtures/library/templates/$t
        if [ -d "$f" ]; then {{opo}} compare "$d" "$f" --ignore-generator; fi
    done

# Install opo at the pinned version.
install:
    cargo install --git https://github.com/opo-format/opo-rs --rev "$(cat opo-version)" opo-cli --locked

# Write objects as IFC 4.3 and IFC 4 and check the files (outside checker: IfcOpenShell).
# `just ifc-check` does every object; `just ifc-check BASE_SHA` only those changed since then.
ifc-check base="":
    OPO={{opo}} ci/ifc-check.sh {{base}}

# Draw a plan and a 3D view of every built object into build/previews/ (not committed).
previews: build
    #!/usr/bin/env bash
    set -euo pipefail
    shopt -s nullglob
    mkdir -p build/previews
    scope=$(ci/scope.sh "${CHECK_BASE:-}")
    dirs=(build/library/templates/*/ build/library/objects/*/)
    if [ -n "$scope" ]; then dirs=(build/library/templates/*/); for n in $scope; do dirs+=("build/library/objects/$n/"); done; fi
    for d in "${dirs[@]}"; do
        n=$(basename "$d")
        {{opo}} render "$d" --root build -o "build/previews/$n-plan.svg"
        {{opo}} render "$d" --root build --view model -o "build/previews/$n-model.svg"
    done

# Write a .opo package of every built template and object into build/packages/.
packages: build
    #!/usr/bin/env bash
    set -euo pipefail
    shopt -s nullglob
    mkdir -p build/packages
    for d in build/library/templates/*/ build/library/objects/*/; do
        {{opo}} pack "$d" -o "build/packages/$(basename "$d").opo"
    done

# A stable object must have no to_verify values (decision 0017). Run before a release.
release-check: build
    #!/usr/bin/env bash
    set -euo pipefail
    shopt -s nullglob
    bad=0
    for f in objects/*/object.yaml; do
        grep -q '^status: "stable"' "$f" || continue
        n=$(basename "$(dirname "$f")")
        out=$({{opo}} check --root build --ifc build/ifc/psets.json "build/library/objects/$n")
        echo "$out"
        if grep -q "values to verify" <<<"$out"; then echo "$n is stable but has values to verify"; bad=1; fi
    done
    exit $bad
