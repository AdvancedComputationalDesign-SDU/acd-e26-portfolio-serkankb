#! python 3
#r: numpy
"""Heightmap to Surface. Paste into a Grasshopper Python 3 Script component.

Inputs: width, depth, uv_spacing, height_scale.
Outputs: surface and lifted_points. Keep out for messages.
"""

import numpy as np
import rhinoscriptsyntax as rs


def build_surface(width, depth, uv_spacing, height_scale):
    """Generate the height field, lift the XY grid, and interpolate a surface.

    Inputs: footprint dimensions, source point spacing in model units, and
    height scale. Return one dictionary with 'surface' (the NURBS surface ID)
    and 'lifted_points' (the Rhino point IDs for the lifted grid).
    """
    w = float(width)
    d = float(depth)
    spacing = float(uv_spacing)
    scale = float(height_scale)

    # Degree-3 NURBS interpolation requires at least 4 points in each direction.
    count_u = max(4, int(round(w / spacing)) + 1)
    count_v = max(4, int(round(d / spacing)) + 1)

    xs = np.linspace(0.0, w, count_u)
    ys = np.linspace(0.0, d, count_v)

    # indexing="ij" puts U (X) on axis 0 and V (Y) on axis 1.
    X, Y = np.meshgrid(xs, ys, indexing="ij")

    # Smooth two-wave height field: easy to evaluate by hand at grid nodes.
    Z = scale * (
        np.sin(np.pi * X / w) * np.sin(np.pi * Y / d)
        + 0.35 * np.cos(2.0 * np.pi * X / w) * np.sin(np.pi * Y / d)
    )

    # Outer loop i (U) and inner loop j (V) must match (count_u, count_v).
    points = []
    for i in range(count_u):
        for j in range(count_v):
            points.append((
                float(X[i, j]),
                float(Y[i, j]),
                float(Z[i, j]),
            ))

    lifted_points = [rs.AddPoint(pt) for pt in points]
    surface = rs.AddSrfPtGrid((count_u, count_v), points)

    return {
        "surface": surface,
        "lifted_points": lifted_points,
    }


surface, lifted_points = None, []

try:
    result = build_surface(width, depth, uv_spacing, height_scale)
except NotImplementedError as error:
    print(error)
else:
    surface = result["surface"]
    lifted_points = result["lifted_points"]