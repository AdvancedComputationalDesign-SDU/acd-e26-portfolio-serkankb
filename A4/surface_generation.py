#! python 3
# Generate Surface | Grasshopper Python 3
#
# Suggested inputs from A3
#   width, depth  — canopy footprint in model units.
#   uv_spacing    — spacing of the source XY grid in model units.
#   height_scale  — vertical scale for your heightmap values.
# Outputs
#   surface       — one NURBS reference surface for the canopy.
#   lifted_points — optional points for checking elevations.
#
# TODO Generate a heightmap and use it to shape your canopy surface.
# Choose how field values map to elevations and check one known point.

import numpy as np
import Rhino.Geometry as rg
import scriptcontext as sc

# Inputs
width = float(width) if "width" in globals() and width is not None else 8.0
depth = float(depth) if "depth" in globals() and depth is not None else 8.0
uv_spacing = float(uv_spacing) if "uv_spacing" in globals() and uv_spacing is not None and uv_spacing > 0 else 1.0
height_scale = float(height_scale) if "height_scale" in globals() and height_scale is not None else 0.7
base_height = float(base_height) if "base_height" in globals() and base_height is not None else 3.0

nx = max(2, int(round(width / uv_spacing)) + 1)
ny = max(2, int(round(depth / uv_spacing)) + 1)

# Wave field
def height_field(x, y):
    edge_mask = np.sin(np.pi * (y / max(depth, 1e-6)))
    wave = 0.65 * np.sin(0.6 * x) * np.cos(0.5 * y) + 0.35 * np.sin(0.35 * (x - y))
    return wave * edge_mask

pts_grid = []
lifted_points = []

for j in range(ny):
    y = (depth * j) / (ny - 1)
    row = []
    for i in range(nx):
        x = (width * i) / (nx - 1)
        z = base_height + height_scale * height_field(x, y)
        pt = rg.Point3d(x, y, z)
        row.append(pt)
        lifted_points.append(pt)
    pts_grid.append(row)

# NURBS surface from point grid
doc_tol = sc.doc.ModelAbsoluteTolerance if sc.doc else 0.01
surface = rg.NurbsSurface.CreateFromPoints(
    [p for row in pts_grid for p in row],
    ny,
    nx,
    3,
    3
)
if surface is None:
    # Fallback: Loft rows if degree-3 surface creation fails
    row_crvs = [rg.Polyline(row).ToNurbsCurve() for row in pts_grid]
    breps = rg.Brep.CreateFromLoft(row_crvs, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Normal, False)
    surface = breps[0].Surfaces[0].NurbsSurface() if breps else None