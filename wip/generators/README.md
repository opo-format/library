# Generator scripts (work in progress, not for main)

Python scripts that produced most P1 objects (window, railing, stairs, curtain wall) during the testing phase. Decision 0023: objects are plain YAML; these scripts stay off `main` and are retired once wall and door work in Curva and the objects are rewritten with shared building blocks. Kept on this branch only so they are not lost.

- `emit.py`: shared YAML emitter (`derive_plans`, `_plan_method`, `_exclude_plan_by_lod`; the latter is superseded by part categories, proposal 0005).
- `window.py`, `railing.py`, `stair_straight.py`, `stair_turn.py`, `stair_walkline.py` (reads `/tmp/ss_main.yaml`), `stair_rails.py`, `curtain_wall.py`: one per object family.
- `review.py`, `prev.py`, `review.css`: the review page (three plan levels, fit_scale).
- `decompose.py`, `rulesets.py`, `stubs.py`: earlier helpers (sheet stubs in `/tmp/*-stub.yaml`).
