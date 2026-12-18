#! python 3
# Generate Panels | Grasshopper Python 3
#
# Suggested inputs from A3
#   surface            — the reference roof to panelize.
#   u_count, v_count   — starting panel counts in the two surface directions.
#   pass_limit, fit_tolerance — controls if you reuse A3 refinement.
# Optional input when support locations guide the layout
#   contact_points     — verified support ends you want the layout to respond to.
# Outputs
#   panel_surfaces     — the panels of the final layout.
#   panel_errors       — optional panel-fit measurements in model units.
#   attachment_targets — optional panel-edge curves or shared vertex points for supports.
#
# TODO Panelize your canopy surface and choose which geometry to share.

import System
import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import scriptcontext as sc

u_count = int(u_count) if "u_count" in globals() and u_count is not None and u_count >= 1 else 6
v_count = int(v_count) if "v_count" in globals() and v_count is not None and v_count >= 1 else 6
fit_tolerance = float(fit_tolerance) if "fit_tolerance" in globals() and fit_tolerance is not None else 0.05
contact_pts = [p for p in (contact_points or []) if p is not None] if "contact_points" in globals() else []

panel_surfaces = []
panel_errors = []
attachment_targets = []


def to_nurbs_surface(obj):
    if obj is None:
        return None
    if isinstance(obj, System.Guid):
        obj = rs.coercegeometry(obj)
        if obj is None and sc.doc is not None:
            rh_obj = sc.doc.Objects.Find(obj)
            obj = rh_obj.Geometry if rh_obj is not None else None
    if isinstance(obj, rg.Brep):
        return obj.Faces[0].ToNurbsSurface() if obj.Faces.Count > 0 else None
    if isinstance(obj, rg.Surface):
        return obj.ToNurbsSurface()
    return None


srf = to_nurbs_surface(surface if "surface" in globals() else None)

if srf is not None:
    u_dom = srf.Domain(0)
    v_dom = srf.Domain(1)

    # Grid of corner points: (u_count + 1) x (v_count + 1)
    node_grid = []
    for j in range(v_count + 1):
        v = v_dom.ParameterAt(j / float(v_count))
        row = []
        for i in range(u_count + 1):
            u = u_dom.ParameterAt(i / float(u_count))
            row.append(srf.PointAt(u, v))
        node_grid.append(row)

    # Build quad panels and measure chord-to-surface midpoint error
    for j in range(v_count):
        for i in range(u_count):
            p00 = node_grid[j][i]
            p10 = node_grid[j][i + 1]
            p11 = node_grid[j + 1][i + 1]
            p01 = node_grid[j + 1][i]

            patch = rg.NurbsSurface.CreateFromCorners(p00, p10, p11, p01)
            if patch is not None:
                panel_surfaces.append(patch)

            mid_chord = rg.Point3d(
                0.25 * (p00.X + p10.X + p11.X + p01.X),
                0.25 * (p00.Y + p10.Y + p11.Y + p01.Y),
                0.25 * (p00.Z + p10.Z + p11.Z + p01.Z),
            )
            ok, u_m, v_m = srf.ClosestPoint(mid_chord)
            err = mid_chord.DistanceTo(srf.PointAt(u_m, v_m)) if ok else 0.0
            panel_errors.append(err)

    # Prefer interior corners so branches avoid perimeter edges
    interior = []
    for j in range(1, v_count):
        for i in range(1, u_count):
            interior.append(node_grid[j][i])

    if interior:
        attachment_targets = interior
    else:
        attachment_targets = [p for row in node_grid for p in row]