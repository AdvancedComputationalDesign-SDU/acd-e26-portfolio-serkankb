#! python 3
# Generate Supports | Grasshopper Python 3
#
# Suggested inputs
#   surface            — the reference roof.
#   roots              — one or more points where supports begin.
#   length, angle, max_depth, seed — example controls for recursive 3D growth.
#   program_volumes    — optional 3D regions such as a clear entrance or passage.
#   attachment_targets — optional panel-edge curves or shared vertex points.
# Outputs
#   support_curves     — the 3D branches that make up the supports.
#   contact_points     — terminal points with verified contact on the chosen geometry.
#
# TODO Design the recursive growth of your 3D supports and decide where each branch stops.
# Consider how attraction or repulsion could serve the space beneath the canopy.

import hashlib
import math
import random
import System
import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import scriptcontext as sc


def get_input(name, default):
    g = globals()
    if name not in g:
        return default
    val = g[name]
    return default if val is None else val


def as_list(val):
    if val is None:
        return []
    if isinstance(val, (list, tuple)):
        return list(val)
    try:
        return list(val)
    except TypeError:
        return [val]


def to_point3d(item):
    if item is None:
        return None
    if isinstance(item, rg.Point3d):
        return rg.Point3d(item)
    if isinstance(item, rg.Point):
        return rg.Point3d(item.Location)
    if isinstance(item, System.Guid):
        p = rs.coerce3dpoint(item)
        return rg.Point3d(p) if p is not None else None
    p = rs.coerce3dpoint(item)
    return rg.Point3d(p) if p is not None else None


def to_brep(item):
    if item is None:
        return None
    if isinstance(item, rg.Brep):
        return item
    if isinstance(item, System.Guid):
        g = rs.coercegeometry(item)
        if g is None and sc.doc is not None:
            obj = sc.doc.Objects.Find(item)
            g = obj.Geometry if obj is not None else None
        return g if isinstance(g, rg.Brep) else None
    g = rs.coercegeometry(item)
    return g if isinstance(g, rg.Brep) else None


def to_nurbs_surface(item):
    if item is None:
        return None
    if isinstance(item, System.Guid):
        g = rs.coercegeometry(item)
        if g is None and sc.doc is not None:
            obj = sc.doc.Objects.Find(item)
            g = obj.Geometry if obj is not None else None
        item = g
    if isinstance(item, rg.Brep):
        return item.Faces[0].ToNurbsSurface() if item.Faces.Count > 0 else None
    if isinstance(item, rg.Surface):
        return item.ToNurbsSurface()
    return None


def make_rng(base_seed, branch_id):
    digest = hashlib.md5(f"{base_seed}:{branch_id}".encode("utf-8")).hexdigest()
    return random.Random(int(digest[:12], 16))


def tilt_and_spin(direction, tilt_deg, spin_deg):
    d = rg.Vector3d(direction)
    if not d.Unitize():
        d = rg.Vector3d(0, 0, 1)

    axis = rg.Vector3d.CrossProduct(d, rg.Vector3d(0, 0, 1))
    if axis.Length < 1e-6:
        axis = rg.Vector3d(1, 0, 0)
    axis.Unitize()

    tilted = rg.Vector3d(d)
    tilted.Rotate(math.radians(tilt_deg), axis)
    tilted.Rotate(math.radians(spin_deg), d)
    tilted.Unitize()
    return tilted


def inside_any_volume(pt, volumes):
    for brep in volumes:
        if brep.IsPointInside(pt, 1e-3, True):
            return True
    return False


length = float(get_input("length", 2.0))
angle = float(get_input("angle", 28.0))
max_depth = int(get_input("max_depth", 4))
seed = int(get_input("seed", 42))

raw_max_per_target = get_input("max_per_target", 1)
max_per_target = None if raw_max_per_target in ("", "none", "None", -1) else int(raw_max_per_target)
prune_unattached = True

roof_srf = to_nurbs_surface(get_input("surface", None))
roots_in = [p for p in (to_point3d(x) for x in as_list(get_input("roots", None))) if p is not None]
targets_in = [p for p in (to_point3d(x) for x in as_list(get_input("attachment_targets", None))) if p is not None]
volumes_in = [b for b in (to_brep(x) for x in as_list(get_input("program_volumes", None))) if b is not None]


class Branch:
    def __init__(self, start, direction, seg_len, depth, branch_id, base_seed):
        self.start = rg.Point3d(start)
        self.direction = rg.Vector3d(direction)
        if not self.direction.Unitize():
            self.direction = rg.Vector3d(0, 0, 1)
        self.length = float(seg_len)
        self.depth = int(depth)
        self.id = str(branch_id)
        self.rng = make_rng(base_seed, self.id)

    def pick_target(self, targets, claims):
        best_idx, best_dist = None, float("inf")
        for i, pt in enumerate(targets):
            if max_per_target is not None and claims.get(i, 0) >= max_per_target:
                continue
            d = self.start.DistanceTo(pt)
            if d < best_dist:
                best_dist, best_idx = d, i
        return best_idx, best_dist

    def grow(self, targets, claims, volumes, srf, out_curves, out_contacts):
        t_idx, t_dist = self.pick_target(targets, claims)

        if t_idx is not None and t_dist <= self.length:
            snap_pt = rg.Point3d(targets[t_idx])
            if not inside_any_volume(snap_pt, volumes):
                claims[t_idx] = claims.get(t_idx, 0) + 1
                out_curves.append(rg.LineCurve(self.start, snap_pt))
                out_contacts.append(snap_pt)
                return True

        if self.depth >= max_depth:
            return False

        steer = rg.Vector3d(self.direction)
        if t_idx is not None:
            to_target = targets[t_idx] - self.start
            if to_target.Unitize():
                w = min(0.85, 0.2 + 0.18 * self.depth)
                steer = steer * (1.0 - w) + to_target * w
                steer.Unitize()

        end_pt = self.start + steer * self.length
        if inside_any_volume(end_pt, volumes):
            return False

        if srf is not None:
            ok, u, v = srf.ClosestPoint(end_pt)
            if ok:
                srf_pt = srf.PointAt(u, v)
                if end_pt.Z > srf_pt.Z:
                    end_pt = srf_pt

        seg_curve = rg.LineCurve(self.start, end_pt)
        child_curves, child_contacts = [], []
        any_attached = False

        spins = [0.0, 180.0] if self.depth == 0 else [0.0, 120.0, 240.0]
        for k, spin in enumerate(spins):
            jitter = self.rng.uniform(-4.0, 4.0)
            child_dir = tilt_and_spin(steer, angle + jitter, spin)
            child = Branch(end_pt, child_dir, self.length * 0.72, self.depth + 1, f"{self.id}-{k}", seed)
            attached = child.grow(targets, claims, volumes, srf, child_curves, child_contacts)
            any_attached = any_attached or attached

        if any_attached or not prune_unattached:
            out_curves.append(seg_curve)
            out_curves.extend(child_curves)
            out_contacts.extend(child_contacts)
            return True
        return False


support_curves = []
contact_points = []
claims = {}
for r_idx, root in enumerate(roots_in):
    Branch(root, rg.Vector3d(0, 0, 1), length, 0, str(r_idx), seed).grow(
        targets_in, claims, volumes_in, roof_srf, support_curves, contact_points
    )