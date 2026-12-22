# Changelog

Changes that alter existing files or drawings, newest first. Options that are off by default and new objects are not listed here. Dates are 2026.

## 22 December

- **stair-walkline, plan (#621):** one cut line across the last straight step at the cut height; steps up to it are solid and all steps above are dashed. Before: the line could clip the corner of a winder, and step numbers sat on the walking line. Winder plans look different; 3D is unchanged.
- **stair-curved, plan (#620):** treads above the cut height are dashed, like the other stairs. Before: solid. Curved plans look different; 3D is unchanged.
- **stair-curved, 3D (#588):** a thin riser board now stands under each tread by default, so the treads are held up. Set `riser_type` to `open` for the old shape.
- **stair-spiral, 3D (#593):** the stringer now ends at the floor instead of 15 cm below it.
- **Stair railings (#567):** the guard of stair-straight stands outside the stringers, and the rail climb starts one going before the first step at landings. Guards look slightly different at landing corners.
- **stair-walkline, stair-l-shaped, stair-u-shaped, stair-straight, stair-spiral, stair-curved (#622 to #627):** new option `floor_makes_last_riser`, same meaning on every stair. Defaults are as before (U and curved on, the others off), so nothing changes unless you set it.
