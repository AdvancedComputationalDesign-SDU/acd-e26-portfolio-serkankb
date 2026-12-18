#! python 3
"""Surface to Panels. Paste into a Grasshopper Python 3 Script component.

Inputs: surface, u_count, v_count, pass_limit, fit_tolerance.
Outputs: panel_surfaces and panel_errors. Keep out for the summary.
"""

import rhinoscriptsyntax as rs

def map_domain(t, domain):
    """Map a normalized parameter t in [0, 1] onto a surface's [t0, t1] domain."""
    t0, t1 = float(domain[0]), float(domain[1])
    return t0 + float(t) * (t1 - t0)

def build_layout(surface_id, grid):
    """Sample the reference surface, build the quad panels, and measure fit.

    Inputs: the reference surface ID and a grid with sorted 'u' and 'v' lists.
    Return: {'grid': grid, 'panels': panels}. Each panel record has 'i', 'j',
    'surface_id', 'area', and 'gap'. Here i and j locate the U and V intervals,
    area is the panel surface area, and gap is the sampled fit distance.
    """
    u_vals = sorted(float(u) for u in grid["u"])
    v_vals = sorted(float(v) for v in grid["v"])

    dom_u = rs.SurfaceDomain(surface_id, 0)
    dom_v = rs.SurfaceDomain(surface_id, 1)

    # Cache surface points at every grid node so shared corners are evaluated once.
    node_pts = []
    for u_norm in u_vals:
        u_real = map_domain(u_norm, dom_u)
        row = []
        for v_norm in v_vals:
            v_real = map_domain(v_norm, dom_v)
            row.append(rs.EvaluateSurface(surface_id, u_real, v_real))
        node_pts.append(row)

    panels = []
    for i in range(len(u_vals) - 1):
        for j in range(len(v_vals) - 1):
            # Cyclic corner order around cell (i, j).
            p00 = node_pts[i][j]
            p10 = node_pts[i + 1][j]
            p11 = node_pts[i + 1][j + 1]
            p01 = node_pts[i][j + 1]

            quad_id = rs.AddSrfPt([p00, p10, p11, p01])
            area = float(rs.SurfaceArea(quad_id)[0])
            centroid = rs.SurfaceAreaCentroid(quad_id)[0]

            # Closest point on the reference surface to the panel centroid.
            closest_uv = rs.SurfaceClosestPoint(surface_id, centroid)
            closest_pt = rs.EvaluateSurface(surface_id, closest_uv[0], closest_uv[1])
            gap = float(rs.Distance(centroid, closest_pt))

            panels.append({
                "i": i,
                "j": j,
                "surface_id": quad_id,
                "area": area,
                "gap": gap,
            })

    return {
        "grid": {"u": u_vals, "v": v_vals},
        "panels": panels,
    }


def score_strip(panels, fit_tolerance):
    """Return one score from a strip's panel gaps, areas, and fit tolerance.

    A higher score means the strip should be refined first.
    """
    tol = float(fit_tolerance)
    total_score = 0.0
    for panel in panels:
        excess_gap = max(0.0, float(panel["gap"]) - tol)
        total_score += float(panel["area"]) * excess_gap
    return total_score


def insert_division(layout, fit_tolerance):
    """Group panels by U and V interval and choose one strip using score_strip.

    Return a new grid with one value inserted in U or V, or None if there is
    no strip to refine. Keep existing values and endpoints.
    """
    u_vals = list(layout["grid"]["u"])
    v_vals = list(layout["grid"]["v"])
    panels = layout["panels"]

    num_u_strips = len(u_vals) - 1
    num_v_strips = len(v_vals) - 1

    u_groups = {i: [] for i in range(num_u_strips)}
    v_groups = {j: [] for j in range(num_v_strips)}

    for panel in panels:
        u_groups[panel["i"]].append(panel)
        v_groups[panel["j"]].append(panel)

    # U direction before V direction, then lowest strip index.
    best_score = 0.0
    best_target = None

    for i in range(num_u_strips):
        s = score_strip(u_groups[i], fit_tolerance)
        if s > best_score:
            best_score = s
            best_target = ("u", i)

    for j in range(num_v_strips):
        s = score_strip(v_groups[j], fit_tolerance)
        if s > best_score:
            best_score = s
            best_target = ("v", j)

    if best_target is None or best_score <= 0.0:
        return None

    axis, idx = best_target
    new_u = list(u_vals)
    new_v = list(v_vals)

    if axis == "u":
        mid = 0.5 * (new_u[idx] + new_u[idx + 1])
        new_u.insert(idx + 1, mid)
        new_u = sorted(set([0.0] + new_u + [1.0]))
    else:
        mid = 0.5 * (new_v[idx] + new_v[idx + 1])
        new_v.insert(idx + 1, mid)
        new_v = sorted(set([0.0] + new_v + [1.0]))

    return {"u": new_u, "v": new_v}

panels_u, panels_v = int(u_count), int(v_count)
grid = {
    "u": [i / panels_u for i in range(panels_u + 1)],
    "v": [j / panels_v for j in range(panels_v + 1)],
}

panel_surfaces, panel_errors = [], []
passes_completed = 0

try:
    layout = build_layout(surface, grid)
    for _ in range(int(pass_limit)):
        if all(panel["gap"] <= fit_tolerance for panel in layout["panels"]):
            break
        new_grid = insert_division(layout, fit_tolerance)
        if new_grid is None:
            break
        layout = build_layout(surface, new_grid)
        passes_completed += 1
except NotImplementedError as error:
    print(error)
else:
    panel_surfaces = [panel["surface_id"] for panel in layout["panels"]]
    panel_errors = [panel["gap"] for panel in layout["panels"]]
    over_tolerance = sum(gap > fit_tolerance for gap in panel_errors)
    print(f"Passes completed: {passes_completed}")
    print(f"Quads: {len(panel_surfaces)} | Over tolerance: {over_tolerance}")
    print(f"Largest sampled gap: {max(panel_errors):.4f}")