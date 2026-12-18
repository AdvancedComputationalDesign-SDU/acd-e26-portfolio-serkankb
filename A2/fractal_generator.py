"""Assignment 2: Recursive Spatial Systems with Shapely.

Recursive spatial branching generator using Shapely geometries and spatial
environment rules in growth_rule() and accept_segment().

Coordinates are planar (x, y), headings are degrees counterclockwise from +x,
and depth counts upward: max_depth=0 includes the root segment.
Each record contains a Shapely LineString and its recursion depth.
"""

from pathlib import Path
import json
import math
import random

import matplotlib.pyplot as plt
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, MultiPoint, box


def growth_rule(start_point, angle, length, depth, params, scene):
    """Return (angle, length) after reading the local environment."""
    if not params.get("influence_a_on", False):
        return angle, length

    supports = scene.get("roof_supports")
    if supports is None or supports.is_empty:
        return angle, length

    origin = Point(start_point)
    nearest_pt = min(supports.geoms, key=lambda pt: origin.distance(pt))

    dx = nearest_pt.x - start_point[0]
    dy = nearest_pt.y - start_point[1]
    dist = math.hypot(dx, dy)

    if dist <= 1e-9:
        return angle, 0.0

    target_angle = math.degrees(math.atan2(dy, dx))
    shortest_turn = (target_angle - angle + 180) % 360 - 180

    influence_radius = params.get("influence_a_radius", 120.0)
    max_depth = max(1, params.get("max_depth", 5))
    depth_weight = depth / max_depth
    proximity = max(0.0, min(1.0, 1.0 - dist / influence_radius))
    strength = params.get("influence_a_strength", 1.0)
    turn_factor = max(0.0, min(1.0, (0.0 + 0.75 * depth_weight) * proximity * strength))

    new_angle = angle + shortest_turn * turn_factor

    # Stop cleanly once within min_length of a support; otherwise cap length so we don't overshoot
    min_len = params.get("min_length", 1.0)
    if dist < min_len:
        return new_angle, 0.0
    new_length = min(length, dist)
    return new_angle, new_length


def accept_segment(candidate, depth, params, scene):
    """Return True if candidate segment does not intersect doorway clearance."""
    if not params.get("influence_b_on", False):
        return True

    clearance = scene.get("doorway_clearance")
    if clearance is None or clearance.is_empty:
        return True

    return not candidate.intersects(clearance)


def endpoint(start_point, angle, length):
    """Return an XY tuple using Shapely rotation and translation (degrees)."""
    step = rotate(Point(length, 0), angle, origin=(0, 0))
    return translate(step, xoff=start_point[0], yoff=start_point[1]).coords[0]


def generate_fractal(start_point, angle, length, depth, params, scene, rng):
    """Return a NEW list of generated segment/depth records."""
    if depth > params["max_depth"]:
        return []

    grown_angle, grown_length = growth_rule(start_point, angle, length, depth, params, scene)

    if grown_length < params["min_length"]:
        return []

    end_point = endpoint(start_point, grown_angle, grown_length)
    candidate_segment = LineString([start_point, end_point])

    if not accept_segment(candidate_segment, depth, params, scene):
        return []

    records = [{"geometry": candidate_segment, "depth": depth}]

    angle_delta = params["angle_change"]
    scale_factor = params["length_scale"]
    jitter_limit = params["angle_jitter"]
    child_length = grown_length * scale_factor
    child_depth = depth + 1

    for branch_sign in (1.0, -1.0):
        jitter = rng.uniform(-jitter_limit, jitter_limit) if jitter_limit > 0 else 0.0
        child_angle = grown_angle  + (branch_sign * angle_delta) + jitter
        records.extend(
            generate_fractal(
                end_point, 
                child_angle, 
                child_length, 
                child_depth, 
                params, 
                scene, 
                rng,
            )
        )

    return records


def build_design(params, scene):
    """Start a fresh reproducible run; importing this file does not run it."""
    if type(params["max_depth"]) is not int or not 0 <= params["max_depth"] <= 10:
        raise ValueError("Use integer max_depth from 0 to 10 (start small).")
    if not all(math.isfinite(params[key]) for key in ("angle", "length")):
        raise ValueError("Initial angle and length must be finite.")
    if len(params["start_point"]) != 2 or not all(
            math.isfinite(value) for value in params["start_point"]):
        raise ValueError("start_point must contain two finite coordinates.")
    if params["length"] <= 0:
        raise ValueError("Use a positive initial length.")
    rng = random.Random(params["seed"])
    return generate_fractal(
        params["start_point"],
        params["angle"],
        params["length"],
        0,
        params,
        scene,
        rng,
    )


def draw_result(ax, records, scene, max_depth_ref=5):
    """Draw segments with Leonardo width taper, depth colour gradient, and scene context."""
    denom = max(1, max_depth_ref)
    base_width = 3.0
    leonardo_ratio = 1.0 / math.sqrt(2.0)

    c_start = (0.106, 0.263, 0.196)   # #1b4332
    c_end = (0.455, 0.776, 0.616)     # #74c69d

    floor_line = scene.get("floor_line")
    if floor_line is not None and not floor_line.is_empty:
        fx, fy = floor_line.xy
        ax.plot(fx, fy, color="#6c757d", linestyle="-", linewidth=1.0, alpha=0.55)

    roof_line = scene.get("roof_line")
    if roof_line is not None and not roof_line.is_empty:
        rx, ry = roof_line.xy
        ax.plot(rx, ry, color="#6c757d", linestyle="--", linewidth=1.0, alpha=0.55)

    roof_supports = scene.get("roof_supports")
    if roof_supports is not None and not roof_supports.is_empty:
        sx = [pt.x for pt in roof_supports.geoms]
        sy = [pt.y for pt in roof_supports.geoms]
        ax.scatter(sx, sy, color="#d97706", s=28, alpha=0.8, zorder=4)

    doorway = scene.get("doorway_clearance")
    if doorway is not None and not doorway.is_empty:
        dx, dy = doorway.exterior.xy
        ax.fill(
            dx,
            dy,
            color="#dc2626",
            alpha=0.12,
            edgecolor="#dc2626",
            linewidth=0.9,
            linestyle=":",
        )

    for rec in records:
        depth = rec["depth"]
        x, y = rec["geometry"].xy
        lw = max(0.35, base_width * (leonardo_ratio ** depth))
        t = max(0.0, min(1.0, depth / denom))
        color = tuple(c_start[i] + t * (c_end[i] - c_start[i]) for i in range(3))
        ax.plot(x, y, color=color, linewidth=lw, solid_capstyle="round", zorder=3)

    ax.set_xlim(-150.0, 150.0)
    ax.set_ylim(-15.0, 120.0)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")


def run_case(base_params, scene, output_dir, case_name, a_on, b_on):
    params = dict(base_params)
    params["influence_a_on"] = a_on
    params["influence_b_on"] = b_on

    records = build_design(params, scene)

    fig, ax = plt.subplots(figsize=(6, 6))
    draw_result(ax, records, scene, max_depth_ref=params["max_depth"])

    png_path = output_dir / f"{case_name}.png"
    json_path = output_dir / f"{case_name}.json"

    fig.savefig(png_path, dpi=180, bbox_inches="tight", pad_inches=0.0)

    metadata = {
        "case": case_name,
        "parameters": params,
        "scene_wkt": {name: geometry.wkt for name, geometry in scene.items()},
        "segments": len(records),
        "status": f"Completed case '{case_name}' (A={a_on}, B={b_on}).",
    }
    json_path.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(metadata)
    plt.close(fig)


def main():
    params = {
        "start_point": (0.0, 0.0),
        "angle": 90.0,
        "length": 40.0,
        "max_depth": 5,         # =0 -> 1 segment (root only), =1 -> 3 segments (1+2), =2 -> 7 segments (1+2+4)
        "seed": 26,
        "influence_a_on": False,
        "influence_b_on": False,
        "angle_change": 25.0,
        "length_scale": 0.7,
        "angle_jitter": 0.0,
        "min_length": 1.0,
        "influence_a_strength": 1.0,
        "influence_a_radius": 120.0,
    }

    floor_line = LineString([(-140.0, 0.0), (140.0, 0.0)])
    roof_line = LineString([(-140.0, 100.0), (140.0, 100.0)])
    roof_supports = MultiPoint([(-40.0, 100.0), (0.0, 100.0), (40.0, 100.0)])
    doorway_clearance = box(25.0, 0.0, 55.0, 90.0)

    scene = {
        "floor_line": floor_line,
        "roof_line": roof_line,
        "roof_supports": roof_supports,
        "doorway_clearance": doorway_clearance,
    }

    output_dir = Path(__file__).resolve().parent / "images"
    output_dir.mkdir(exist_ok=True)

    for case_name, a_on, b_on in [
        ("off_off", False, False),
        ("a_only", True, False),
        ("b_only", False, True),
        ("a_and_b", True, True),
    ]:
        run_case(params, scene, output_dir, case_name, a_on, b_on)


if __name__ == "__main__":
    main()