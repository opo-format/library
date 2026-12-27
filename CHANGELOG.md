# Changelog

Changes that alter existing files or drawings, newest first. Options that are off by default and new objects are not listed here. Dates are 2026.

## 27 December

- **air-terminal 0.1.1, 3D and section at medium detail:** the plenum box now also draws at medium detail (it was high only), so a duct that meets the neck has geometry to meet and does not end in the air above the ceiling. Sections drawn at the usual medium detail show the plenum; the plan and the reflected ceiling plan symbol are unchanged. Volume at medium grows by the plenum box.

## 23 December

- **stair-spiral, 3D (new option):** `structure: blocks` makes the spiral stair in concrete: each step is a solid block of its whole tread, from the tread top down to `waist_thickness` (0.15 m, to verify) below the step under it, so the underside is stepped, as on the curved stair. The first block stands on the floor; the central column can be left out with `central_column` (on by default). The blocks are reinforced concrete (`block_material`); the default, `treads`, is unchanged: no existing file changes shape. A smooth helical underside is not possible yet: the engine refuses to cut a helical solid (a `revolve` with `rise`) flat at the tread tops.
- **stair-curved, plan (#642):** the thin double line at the break step is gone: the riser board of the step above the break line is left out of the medium and detailed plan (it lies under the treads and only showed there as a second line). Curved plans look different at that one line; 3D is unchanged.
- **stair-walkline, 3D:** a winder step whose outer corner falls inside it is now one solid with that corner; before, the corner was a separate block next to the step, which left a seam line across the flat tread in drawings. The tread top and the outer edges are unchanged. The corner's underside now follows the step's sloping underside instead of hanging flat one riser below it: up to about 9 cm higher at the corner point, 0.6 % less volume in total (4 litres per corner) with the corner steps at 7 and 13. No shared space, no gap. The IFC export still reads back (volume 1.3336 m3 in IFC against 1.3335 m3 in the engine).
- **kitchen-tall-unit, 3D and section:** the plinth is now a front board (18 mm thick, same front position and height) instead of a solid block under the carcase. Volume 135 L to 101 L; weight falls with it.
- **kitchen-base-unit, 3D and section:** the plinth is now a front board (18 mm thick, same front position and height) instead of a solid block under the carcase. Volume 75 L to 43 L; weight falls with it.
- **furniture-storage, 3D and section:** the cabinet is now a hollow carcase with 18 mm panels (new value carcass_panel, to_verify), not a solid block. Volume 490 L to 75 L.
- **kitchen-tall-unit, 3D and section:** the compartments above and below the appliance niche are now hollow, not solid blocks. Volume 745 L to 135 L.
- **window-casement, round outline (0.11.3):** the interior and exterior sill boards, and the notches in the wall for them, are no longer made when `outline_mode` is `round` (both boards were on by default). Before: a straight board as wide as the circle lay under it, almost entirely inside the wall (about 7,100 cm³ shared with the wall for a 1.2 m round window). Rectangle, arch and drawn outlines, and every other window, are unchanged; the sill options describe what they do with each outline.
- **kitchen-wall-unit, 3D and section:** closed units are now hollow carcases like open ones, not solid blocks. Volume 155 L to 30 L.
- **kitchen-base-unit, 3D and section:** the carcase is now hollow (18 mm panels, open at the front and closed by the fronts), not a solid block. Volume 290 L to 75 L. Kitchen runs change with it (3 m run: 2149 L to 621 L).
- **sanitary-bidet, 3D and section:** the bidet now has a hollow basin and a rim ring, so a section shows china walls and not a solid block. Volume 75 L to 52 L. New sizes are to_verify.
- **sanitary-wc, 3D and section:** the WC now has a bowl open under the seat, an outlet through the back, a seat ring and a hollow cistern with a lid, so a section shows china walls and not solid blocks; a close-coupled cistern now sits on the pan (it floated 3 cm above it). Volume 104 L to 68 L. New sizes are to_verify.
- **All six stairs, plan:** the handrail is now drawn as a thin outline (two lines) along the steps up to the break line, also where the rail itself is above the 1.2 m cut, and in the detailed plan (1:50) as one dashed line past the break line. The medium plan shows nothing past the break line. Before: the handrail was missing above the cut on the spiral, curved and winder stairs, and on straight, L and U it showed only in the low-detail plan. Stair plans look different; 3D is unchanged.

## 22 December

- **All six stairs, plan:** each stair plan is now cut at its own break line (new plan setting `cut_height`), so the solid part ends where the break line is and nothing past it is solid. Before: the plan was cut at the drawing's height (1.2 m) while the break line was drawn elsewhere, which left black bits of the outer edges, posts and winder marks beyond the break line, and a dashed line through the step before it. The curved stair now has a break line, and the spiral stair now has the UP label (setting `arrow_label`), an arrowhead and step numbers like the others. Stair plans look different; 3D is unchanged.
- **stair-walkline, plan (#621):** one cut line across the last straight step at the cut height; steps up to it are solid and all steps above are dashed. Before: the line could clip the corner of a winder, and step numbers sat on the walking line. Winder plans look different; 3D is unchanged.
- **stair-curved, plan (#620):** treads above the cut height are dashed, like the other stairs. Before: solid. Curved plans look different; 3D is unchanged.
- **stair-curved, 3D (#588):** a thin riser board now stands under each tread by default, so the treads are held up. Set `riser_type` to `open` for the old shape.
- **stair-spiral, 3D (#593):** the stringer now ends at the floor instead of 15 cm below it.
- **Stair railings (#567):** the guard of stair-straight stands outside the stringers, and the rail climb starts one going before the first step at landings. Guards look slightly different at landing corners.
- **stair-walkline, stair-l-shaped, stair-u-shaped, stair-straight, stair-spiral, stair-curved (#622 to #627):** new option `floor_makes_last_riser`, same meaning on every stair. Defaults are as before (U and curved on, the others off), so nothing changes unless you set it.
