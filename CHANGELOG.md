# Changelog

Changes that alter existing files or drawings, newest first. Options that are off by default and new objects are not listed here. Dates are 2026.

## 23 December

- **window-casement, round and drawn outlines (0.11.3):** the interior and exterior sill boards, and the notches in the wall for them, are left out when `outline_mode` is `round` or `custom` (both boards were on by default), with a warning that says so. Before: a straight board as wide as the circle lay under it, almost entirely inside the wall (about 7,100 cm³ shared with the wall for a 1.2 m round window). Rectangle and arch windows, and every other window, are unchanged. Set both sill options off to remove the warning.

## 22 December

- **All six stairs, plan:** each stair plan is now cut at its own break line (new plan setting `cut_height`), so the solid part ends where the break line is and nothing past it is solid. Before: the plan was cut at the drawing's height (1.2 m) while the break line was drawn elsewhere, which left black bits of the outer edges, posts and winder marks beyond the break line, and a dashed line through the step before it. The curved stair now has a break line, and the spiral stair now has the UP label (setting `arrow_label`), an arrowhead and step numbers like the others. Stair plans look different; 3D is unchanged.
- **stair-walkline, plan (#621):** one cut line across the last straight step at the cut height; steps up to it are solid and all steps above are dashed. Before: the line could clip the corner of a winder, and step numbers sat on the walking line. Winder plans look different; 3D is unchanged.
- **stair-curved, plan (#620):** treads above the cut height are dashed, like the other stairs. Before: solid. Curved plans look different; 3D is unchanged.
- **stair-curved, 3D (#588):** a thin riser board now stands under each tread by default, so the treads are held up. Set `riser_type` to `open` for the old shape.
- **stair-spiral, 3D (#593):** the stringer now ends at the floor instead of 15 cm below it.
- **Stair railings (#567):** the guard of stair-straight stands outside the stringers, and the rail climb starts one going before the first step at landings. Guards look slightly different at landing corners.
- **stair-walkline, stair-l-shaped, stair-u-shaped, stair-straight, stair-spiral, stair-curved (#622 to #627):** new option `floor_makes_last_riser`, same meaning on every stair. Defaults are as before (U and curved on, the others off), so nothing changes unless you set it.
