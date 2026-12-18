# Assignment 2: Fractal Generation Documentation

**Branching column: a recursive tree that grows toward three roof supports and keeps a doorway clear**

A single column grows from the floor and branches recursively, like the tree-shaped columns used to carry roofs (Frei Otto's branching columns, the tree columns at Stuttgart Airport). Two spatial influences act on this recursive growth:

- **Influence A, roof-support attraction** (`growth_rule`): branches turn toward the nearest roof support and land on it.
- **Influence B, doorway clearance** (`accept_segment`): any segment that would enter a doorway zone is rejected, which removes that branch and everything that would grow from it.

All code is in `fractal_generator.py`. Running `python fractal_generator.py` produces the four comparison cases in `images/`.

## Table of Contents

- [Pseudo-Code](#pseudo-code)
- [Technical Explanation](#technical-explanation)
- [Geometric Influences](#geometric-influences)
- [Parameters & Seeds](#parameters--seeds)
- [Appearance Mapping](#appearance-mapping)
- [Experiments](#experiments)
- [Challenges and Solutions](#challenges-and-solutions)
- [Development Record](#development-record)
- [AI Assistance Record](#ai-assistance-record)
- [References](#references)

---

## Pseudo-Code

### Algorithm Specification

- **Intention:** grow one branching column from the floor. With influence A on, its branches should end on the three roof supports; with influence B on, no branch may enter the doorway. Comparing the four cases shows what each influence does alone and what they do together.
- **Inputs and representation:**
  - Coordinates are planar (x, y) in drawing units; the floor is at y = 0 and the roof at y = 100.
  - A heading θ is in degrees, counter-clockwise from +x, so 90° points straight up.
  - Depth n counts up from 0 at the trunk; a segment can be generated while n ≤ `max_depth` (inclusive).
  - The state of one branch is (P, θ, L, n): start point, heading, length and depth.
  - The output is a list of records `{"geometry": LineString, "depth": n}`.
  - The scene holds named Shapely geometries: `roof_supports` (three points) and `doorway_clearance` (a rectangle) are read by the influences; `floor_line` and `roof_line` are only drawn.
  - All settings are listed in [Parameters & Seeds](#parameters--seeds).
- **Rules, in order, for one call:** depth stop → influence A (find the nearest support, turn toward it, cap the length) → length stop → build the candidate segment → influence B (test the doorway, keep or reject) → store the record → generate two children → combine the lists.
- **Constraints:**
  - n never exceeds `max_depth`, and `build_design` only allows `max_depth` from 0 to 10.
  - `growth_rule` always returns finite numbers; it returns early if the distance to the support is zero.
  - Every call returns a new list; there is no shared output list.
  - All random numbers come from the run's own generator `R`.
  - The scene and all settings except the two influence switches are identical in the four cases.
- **Evidence:** the predicted small case below, the spatial queries evaluated at known positions in [Geometric Influences](#geometric-influences), and the seeded repeat and four-case comparison in [Experiments](#experiments).

### Function contracts

| Function | Inputs | Expected return |
| --- | --- | --- |
| `generate_fractal` | start point P, heading θ, length L, depth n, settings, scene, random generator R | a new list of `{"geometry": LineString, "depth": int}` records; `[]` when nothing is produced |
| `growth_rule` | P, θ, L, n, settings, scene | finite `(θ', L')` after influence A |
| `accept_segment` | candidate LineString S, n, settings, scene | `True` to keep S, `False` to reject it (influence B) |
| `build_design` (supplied) | settings, scene | a fresh seeded run of `generate_fractal` |
| `draw_result` (supplied, extended) | axes, records, scene, `max_depth_ref` | draws the scene and the segments |
| `run_case` (added) | settings, scene, output folder, case name, A switch, B switch | saves `images/<case>.png` and `images/<case>.json` |

### `generate_fractal`: one recursive call

```text
generate_fractal(P, θ, L, n, settings, scene, R)

1. BASE CASE (depth): if n > max_depth, return an empty list.

2. INFLUENCE A: (θ', L') ← growth_rule(P, θ, L, n, settings, scene)

3. BASE CASE (length): if L' < min_length, return an empty list.
   (Influence A sets L' = 0 when a branch has reached a support, so this is how a landed branch ends.)

4. CANDIDATE:
   E ← P + L' · (cos θ', sin θ')        using endpoint(): rotate (L', 0) by θ', then translate to P
   S ← straight segment from P to E     (Shapely LineString)

5. INFLUENCE B: if accept_segment(S, n, settings, scene) is false, return an empty list.
   (S and everything that would have grown from it are never generated.)

6. CREATE: records ← [ {geometry: S, depth: n} ]
   One call creates at most one segment.

7. CHILDREN: for side s = +1 (counter-clockwise), then s = −1 (clockwise):
   a. j ← uniform random number in [−J, J] drawn from R, where J = angle_jitter
      (if J = 0, no number is drawn and j = 0)
   b. child state: start point E, heading θ' + s · Δθ + j, length k · L', depth n + 1
   c. append the list returned by generate_fractal(child state, settings, scene, R) to records

8. RETURN records
   Order: this segment first, then the counter-clockwise subtree, then the clockwise subtree.
```

**Progress and termination.** Every call passes depth n + 1 to its children, so step 1 stops every branch after at most `max_depth` + 1 levels. Steps 3 and 5 can only stop a branch earlier. A run therefore produces at most 2^(`max_depth` + 1) − 1 segments, which is 63 for `max_depth` = 5.

**What a child inherits from its parent:**

| State | Parent → child |
| --- | --- |
| start point | P → E, the parent's end point |
| heading | θ' → θ' ± Δθ + j, with Δθ = 25° |
| length | L' → k · L', with k = 0.7 |
| depth | n → n + 1 |
| settings, scene, R | passed on unchanged |

The children start from the parent's *steered* heading θ' and *capped* length L', so every change made by influence A is inherited by the whole subtree.

**Combining results.** Each call joins its own record and the two lists returned by its children into one new list. Nothing is drawn during the recursion; `draw_result` draws the finished list.

### `growth_rule`: influence A, attraction to the roof supports (changes growth)

```text
growth_rule(P, θ, L, n, settings, scene) → (θ', L')

1. If influence A is off, return (θ, L) unchanged.

2. QUERY:
   for each support point s, compute the distance |s − P|      (Shapely distance)
   s* ← the nearest support
   d  ← |s* − P|
   φ  ← direction from P to s* = atan2(s*.y − P.y, s*.x − P.x), in degrees

3. If d = 0, return (θ, 0).

4. RESPONSE, heading:
   turn ← ((φ − θ + 180) mod 360) − 180     shortest signed turn, between −180° and 180°
   w    ← n / max_depth                     0 at the trunk, 1 at the last level
   p    ← max(0, 1 − d / R_A)               1 at the support, 0 at R_A = 120 units or more
   c    ← min(1, 0.75 · w · p · strength)   strength = 1.0, so c is at most 0.75
   θ'   ← θ + c · turn

5. RESPONSE, length:
   if d < min_length:  L' ← 0              the branch has arrived; step 3 of generate_fractal stops it
   otherwise:          L' ← min(L, d)      a branch never steps past the support

6. Return (θ', L').
```

### `accept_segment`: influence B, doorway clearance (keeps or rejects)

```text
accept_segment(S, n, settings, scene) → true or false

1. If influence B is off, return true.

2. QUERY: does S intersect the doorway rectangle D = [25, 55] × [0, 90]?   (Shapely intersects;
   a segment that only touches the edge also counts)

3. RESPONSE: if it does, return false (reject S); otherwise return true (keep S).
```

### `build_design` and the four cases

```text
build_design(settings, scene)                                             (supplied)
1. Check that max_depth is an integer from 0 to 10, that the angle and length are finite,
   that the length is positive and that the start point has two finite coordinates.
2. R ← new random generator seeded with settings.seed (a fresh one for every run).
3. Return generate_fractal(start_point, angle, length, 0, settings, scene, R).

main and run_case
For each case (name, A switch, B switch) in
    (off_off, off, off), (a_only, on, off), (b_only, off, on), (a_and_b, on, on):
1. Copy the settings and change only the two switches.
2. records ← build_design(copied settings, scene)
3. Draw the records with draw_result (see Appearance Mapping).
4. Save images/<name>.png and images/<name>.json (settings, scene as WKT, number of segments).
```

| Case | `influence_a_on` | `influence_b_on` | Output |
| --- | --- | --- | --- |
| Baseline | False | False | `images/off_off.png` |
| A only | True | False | `images/a_only.png` |
| B only | False | True | `images/b_only.png` |
| A + B | True | True | `images/a_and_b.png` |

### Predicted small case

With both influences off and no jitter, each call creates one segment and two children, so `max_depth` = 0, 1 and 2 should give 1, 3 and 7 segments (2^(n+1) − 1):

| `max_depth` | Segments added at the new level | Total |
| ---: | --- | ---: |
| 0 | trunk (0, 0) → (0, 40), heading 90° | 1 |
| 1 | (0, 40) → (−11.83, 65.38) at 115° and (0, 40) → (11.83, 65.38) at 65°, each 40 · 0.7 = 28 long | 3 |
| 2 | four segments, each 28 · 0.7 = 19.6 long, at 140°, 90°, 90° and 40° | 7 |

Running the script with `max_depth` = 0, 1 and 2 gave 1, 3 and 7 segments.

---

## Technical Explanation

**Baseline.** With both influences off, the generator is a symmetric binary tree. The trunk is 40 units long and points straight up. Every segment splits into two children turned +25° and −25° from it, each 0.7 times as long. Depths 0 to 5 give 2^(5+1) − 1 = 63 segments. Each subtree is a copy of its parent tree, scaled by 0.7 and rotated by ±25°, which is what makes the result self-similar. The longest possible path from the base is 40 · (1 − 0.7^6) / (1 − 0.7) ≈ 117.6 units; because of the branch angles, the baseline actually reaches y = 113.1. The roof is at y = 100, so the baseline ignores the building and grows through the roof.

**Geometry.** The supplied `endpoint` helper creates each end point with Shapely: it rotates the point (L, 0) by the heading around the origin and translates it to the start point. Each segment is a Shapely `LineString`. Influence A uses Shapely point-to-point distance to find the nearest support; influence B uses `LineString.intersects` with the doorway polygon.

**How the influences modify the baseline.**

- Influence A changes the growth state before the segment exists. It turns the heading by a fraction `c` of the angle between the current heading and the direction to the nearest support. `c` is zero at the trunk, grows linearly with depth up to 0.75, and is larger when the branch is close to the support. It also caps the length at the distance to the support. A branch aimed at a support therefore ends exactly on it, and the next call gets a length of zero and stops.
- Influence B acts after the segment is proposed. If the segment touches or enters the doorway rectangle, the call returns `[]`, so the segment and its whole subtree are never generated. There is no second attempt.

**Starting approach.** The starter supplied `build_design`, `endpoint`, the record format and a basic `draw_result`. The branching-column concept, the order of operations in `generate_fractal`, the landing rule and the use of Leonardo's rule for line width came from conversations with Claude. I wrote the code myself, with occasional GitHub Copilot autocomplete suggestions, and chose the parameter values (see [AI Assistance Record](#ai-assistance-record)).

---

## Geometric Influences

### Influence A: roof-support attraction (changes growth parameters)

| | |
| --- | --- |
| Query | Which roof support is nearest to the branch's start point, how far away is it, and in which direction? (Shapely distance to each point of the `roof_supports` MultiPoint) |
| Input | start point, heading, length, depth, `influence_a_strength` = 1.0, `influence_a_radius` = 120, `min_length` = 1 |
| Output | new heading and new length |
| Rule | turn by `c · turn`, where `c = 0.75 · (depth / max_depth) · max(0, 1 − d / 120)`; cap the length at `d`; return length 0 when `d < 1` |
| Position | called at the start of every `generate_fractal` call, before the segment is built |

The depth weight is the key design choice. The trunk and first forks are not steered at all, so the column spreads out first; only the thinner branches commit to their nearest support. This is why different branches end on different supports instead of all converging on the middle one (see [Development Record](#development-record)).

Expected results at known positions (computed by calling `growth_rule` directly):

| Start point | Heading | Length | Depth | Result | Why |
| --- | --- | --- | --- | --- | --- |
| (0, 0) | 90° | 40 | 0 | 90.0°, 40.0 | depth weight 0: the trunk is never steered |
| (0, 90) | 90° | 10 | 5 | 90.0°, 10.0 | already aimed at (0, 100); length capped to the distance, so it ends exactly on the support |
| (30, 90) | 90° | 10 | 5 | 60.2°, 10.0 | nearest support (40, 100) lies at 45°; c = 0.75 · 1 · (1 − 14.14/120) = 0.662, so the branch turns 29.8° of the 45° |
| (0, 99.5) | 90° | 5 | 5 | length 0.0 | 0.5 from a support, below `min_length`: the branch stops |

### Influence B: doorway clearance (accepts or rejects a proposed segment)

| | |
| --- | --- |
| Query | Does the candidate segment intersect the `doorway_clearance` rectangle (x 25–55, y 0–90)? (Shapely `intersects`) |
| Input | candidate `LineString` |
| Output | `True` (keep) or `False` (reject) |
| Rule | reject if the segment touches or crosses the rectangle |
| Position | called after the candidate segment is built, before its record is stored |

Rejection means the branch is cut at that point: nothing that would have grown from it is generated.

Expected results at known positions (computed by calling `accept_segment` directly):

| Segment | Result | Why |
| --- | --- | --- |
| (0, 40) → (11.83, 65.38) | kept | the baseline's first right branch stays left of x = 25 |
| (20, 50) → (30, 50) | rejected | crosses the doorway edge at x = 25 |
| (20, 50) → (25, 50) | rejected | only touches the edge; `intersects` counts touching |
| (24, 50) → (24.9, 50) | kept | stays 0.1 outside the doorway |
| (30, 95) → (40, 100) | kept | passes above the doorway (top at y = 90) |

### Distinct roles and combined effect

A is a steering rule: it never removes geometry directly, it changes where branches go and makes them stop when they arrive. B is a filter: it never changes a direction, it only removes branches. They interact because A decides where branches go and B decides which of those paths are allowed. In the combined case, the branches that A sends to the right-hand support pass over the top corner of the doorway, so B cuts them and the right support is never reached (see [Experiments](#experiments)).

---

## Parameters & Seeds

All four figures use the same scene and settings; only the influence switches change.

| Figure | Axiom/Init | Depth | Angle Δ | Length L | Scale s | Active influences | Seed | Notes |
|---|---|---:|---:|---:|---:|---|---|---|
| Baseline | start (0, 0), heading 90° | 5 | ±25° | 40 | 0.7 | None | 26 | jitter 0°, min_length 1; 63 segments; `images/off_off.png` |
| A only | start (0, 0), heading 90° | 5 | ±25° | 40 | 0.7 | A | 26 | A strength 1.0, radius 120; 55 segments; `images/a_only.png` |
| B only | start (0, 0), heading 90° | 5 | ±25° | 40 | 0.7 | B | 26 | 48 segments; `images/b_only.png` |
| A + B | start (0, 0), heading 90° | 5 | ±25° | 40 | 0.7 | A and B | 26 | 41 segments; `images/a_and_b.png` |

Scene (identical in all four runs, also stored as WKT in each JSON file):

| Geometry | Value |
| --- | --- |
| `floor_line` | LineString (−140, 0) → (140, 0) |
| `roof_line` | LineString (−140, 100) → (140, 100) |
| `roof_supports` | MultiPoint (−40, 100), (0, 100), (40, 100) |
| `doorway_clearance` | box x 25–55, y 0–90 |

Each run also writes `images/<case>.json` with the full settings dictionary, the scene as WKT and the segment count, so every figure can be reproduced.

---

## Appearance Mapping

- **Line width follows Leonardo's rule.** Leonardo da Vinci observed that the total cross-section of a tree is conserved at each fork (d² = d₁² + d₂²). For two equal children each child's diameter is d/√2, so the width is `3.0 · (1/√2)^depth` points: 3.0, 2.12, 1.50, 1.06, 0.75 and 0.53 for depths 0–5 (the 0.35 minimum is never reached at depth 5). For a column there is also a structural reading: if the load splits equally at every fork, the force halves and the cross-section area halves, so the axial stress stays the same at every level.
- **Colour follows depth.** Segments blend linearly from dark green `#1b4332` at the trunk to light green `#74c69d` at `max_depth`. The colour is normalised by the `max_depth` setting (`max_depth_ref`), not by the deepest segment in each run, so a colour means the same depth in all four images.
- **Scene for context.** The floor (solid grey), roof (dashed grey), supports (orange dots) and doorway (light red fill with a dotted edge) are drawn faintly, so it is visible why branches bend or are missing.
- **Comparable export.** All four images use the same view limits (x −150 to 150, y −15 to 120), equal aspect, no axes and a tight save with no padding at 180 dpi.

Colour and width currently both show depth. Mapping colour to distance to the nearest support instead would make influence A visible directly; this is listed as a limitation below.

---

## Experiments

![Baseline: both influences off](images/off_off.png)

*Baseline (no influences, seed 26): a symmetric binary tree with 63 segments. It ignores the building: 30 segments reach above the roof (up to y = 113.1) and several right-hand branches pass through the doorway zone.*

![Influence A only: roof-support attraction](images/a_only.png)

*A only (seed 26): the crown gathers into three groups that land on the three supports, 4 branch tips on each. Landed branches stop, so there are 55 segments instead of 63. Some thin branches still rise up to y = 106.5 before turning back to their support.*

![Influence B only: doorway clearance](images/b_only.png)

*B only (seed 26): the depth-2 branch from (11.8, 65.4) to (26.8, 78.0) would cross the doorway edge, so it is rejected and its subtree (15 segments) is never generated. 48 segments remain; the left side is unchanged.*

![Influences A and B together](images/a_and_b.png)

*A + B (seed 26): the left and middle supports are reached (4 tips each), but the right support is not. The two depth-3 branches that A sends from (22.0, 81.9) toward the right support cross the top-left corner of the doorway, so B removes them and their subtrees. 41 segments remain.*

### Results

| Case | Segments | Tips landed on supports (left / middle / right) | Highest point (roof at y = 100) | Segments reaching above y = 100.5 |
| --- | ---: | --- | ---: | ---: |
| Baseline | 63 | 0 / 0 / 0 | 113.1 | 30 |
| A only | 55 | 4 / 4 / 4 | 106.5 | 20 |
| B only | 48 | 0 / 0 / 0 | 113.1 | 27 |
| A + B | 41 | 4 / 4 / 0 | 106.5 | 16 |

### Comparison

- **A only vs baseline:** A turns the open crown into a column that lands on all three supports. The trunk is unchanged (it is not steered), the first forks change very little, and the steering becomes strong in the last two levels. A also reduces how far the structure grows through the roof (30 → 20 segments above it), but does not remove it, because the turn is only partial (c ≤ 0.75) and the roof itself is not an obstacle.
- **B only vs baseline:** B changes nothing on the left and removes one depth-2 branch on the right together with its 15-segment subtree. Because a rejection removes a whole subtree, the earlier a conflict happens in the recursion, the more geometry B removes.
- **A + B, the interaction:** the result is not simply A plus B. On its own, B removes the right-hand branches that the baseline grows into the doorway. With A on, those branches are pulled inward and no longer hit the doorway, but the path A chooses to the right support passes over the doorway's top-left corner, and B cuts it there. The combined design therefore has no load path to the right support. In design terms, the doorway and the right support conflict: the door would have to move, or the support would have to move.

### Randomness and repeatability

The four comparison runs use `angle_jitter = 0`, so no random numbers are drawn and the only differences between the images come from the influences. This matters because the second child's jitter is drawn only after the first child's whole subtree has been generated: if B prunes a branch, fewer numbers are drawn and every later branch would get different random angles, mixing the effect of the influence with random variation.

Repeatability check with `angle_jitter = 3°` and both influences on: seed 26 run twice gives identical geometry (43 segments both times), and seed 27 gives different geometry (also 43 segments). Each run creates its own `random.Random(seed)` in `build_design`, so results do not depend on earlier runs.

### Sensitivity

The development versions (see [Challenges and Solutions](#challenges-and-solutions)) show how sensitive the system is to the influence settings:

| Version | Settings | A only | A + B |
| --- | --- | --- | --- |
| 1 (commit `8f13f17`) | pull `0.25 · proximity` (no depth weight), radius 120; roof at y = 115, supports at x = −65, 0, 65; doorway x 10–40, y 35–75 | 63 segments, no branch lands | 32 segments (B removes the whole right half) |
| 2 (not committed) | pull `(0.25 + 0.75 · depth/max_depth) · proximity`, strength 1.0, radius 130; roof at y = 100, supports at x = −40, 0, 40; doorway x 25–55, y 0–90 | 47 segments, all 24 tips on the middle support | identical to A only (B has no effect) |
| 3 (final) | as version 2, but pull `0.75 · depth/max_depth · proximity` and radius 120 | 55 segments, 4 tips on each support | 41 segments, right support lost |

The 0.25 base pull is what decides between versions 2 and 3. With the final turn factor, the radius makes no difference (120 and 130 both give 4 / 4 / 4 tips); with the 0.25 base, every landed tip goes to the middle support at either radius (22 tips at radius 120, 24 at radius 130). The doorway position is just as sensitive: moving it 15 units outward and down to the floor changed B from removing half the tree to removing a single branch.

---

## Challenges and Solutions

- **Challenge:** version 1 produced no images when run.
  - **Solution:** the `if __name__ == "__main__": main()` line was missing; added it.
- **Challenge:** influence B removed half the tree. The doorway (x 10–40) was so close to the trunk that the first right-hand branch at depth 1 hit it, and 63 segments dropped to 32.
  - **Solution:** moved the doorway outward and down to the floor (x 25–55, y 0–90), so it now trims a single depth-2 branch.
- **Challenge:** influence A never landed a branch on a support. The pull was weak (strength 0.25) and the baseline only reached y = 113, below the roof at 115.
  - **Solution:** lowered the roof to y = 100, moved the supports to x = −40, 0, 40, raised the strength to 1.0 and capped each length at the distance to the support, with `min_length` ending a branch that has arrived.
- **Challenge:** all branches converged on the middle support, and A + B was identical to A only.
  - **Solution:** made the pull start at zero at the trunk and grow with depth (see the revision in the [Development Record](#development-record)).
- **Challenge:** every run overwrote the same output files.
  - **Solution:** `run_case` saves each case under its own name (`off_off`, `a_only`, `b_only`, `a_and_b`) with a matching JSON record.
- **Challenge:** colours had to mean the same depth in all four images.
  - **Solution:** `draw_result` takes `max_depth_ref` and normalises colour by the `max_depth` setting instead of the deepest segment of each run.
- **Challenge:** pruning changes later random draws.
  - **Solution:** jitter is off for the four-case comparison, and a separate seeded check shows reproducible variation.

---

## Development Record

- **Intention and prediction:** I investigated whether recursive branching steered toward attraction points and limited by an obstacle can produce a branching column that carries a roof at given support points while keeping a doorway clear. The concept and the landing rule were suggested by Claude (see the AI record); the baseline rule (binary fork, ±25°, scale 0.7, depth 5) and the parameter values are my choices.
  **Prediction:** before running the combined case, I expected A + B to simply add up: A would land the branches on the supports, B would trim a few branches near the doorway, and the two influences would not get in each other's way.
  **Observation:** the prediction was wrong. In A + B, the branches that A sends to the right support cross the doorway's corner, B removes them, and the right support is not reached at all.

- **Meaningful revision:** the turn factor in `growth_rule`. The committed starting point is version 1 (commit `8f13f17`), which used a constant pull, `proximity * strength` with strength 0.25, and never landed a branch. Version 2 added the depth weight but kept a base pull of 0.25; version 3 removed that base:

  Before (version 2):

  ```python
  turn_factor = max(0.0, min(1.0, (0.25 + 0.75 * depth_weight) * proximity * strength))
  "influence_a_radius": 130.0,
  ```

  After (version 3, final):

  ```python
  turn_factor = max(0.0, min(1.0, (0.0 + 0.75 * depth_weight) * proximity * strength))
  "influence_a_radius": 120.0,
  ```

  With the 0.25 base, the trunk and first forks were already pulled toward the nearest support, which for the whole lower tree is the middle one. A only then had 47 segments with all 24 landed tips on the middle support, no branch came near the doorway, and A + B was identical to A only. Starting the pull at zero lets the tree spread before the thinner branches commit to their own nearest support: A only now lands 4 tips on each of the three supports, and A + B differs from A only (41 vs 55 segments). A later check showed that the radius change alone makes no difference with the new turn factor (radius 130 also gives 4 / 4 / 4); removing the 0.25 base is what changed the result.

- **Checks:**
  - *Recursion trace (my check):* I ran the script with `max_depth` 0, 1 and 2 and got 1, 3 and 7 segments, as predicted in [Predicted small case](#predicted-small-case). Claude's sandbox run confirmed 15, 31 and 63 segments for depths 3 to 5, matching 2^(n+1) − 1.
  - *Spatial queries at known locations (Claude, agent-executed):* Claude called `growth_rule` and `accept_segment` directly at the positions in the two tables in [Geometric Influences](#geometric-influences). Each result matched the expected value, including the boundary case where a segment that only touches the doorway edge is rejected.
  - *Seeded repeat (Claude, agent-executed):* with jitter 3°, seed 26 twice gave identical geometry and seed 27 gave different geometry.
  - *Four cases (my check):* I ran `fractal_generator.py`, looked at the four images and compared the segment counts in the JSON files (63, 55, 48 and 41) with Claude's numbers; they matched.
  - *Conclusion:* the recursion and both queries behave as intended; the only unexpected result was the interaction in A + B.

- **Study conclusion:** the baseline shows the pure recursive rule, which ignores the building. A alone turns it into a column that lands on all three supports. B alone removes one branch and its subtree on the doorway side. Combined, B cuts the path A chooses to the right support, so the doorway position blocks the load path on that side. I selected the version 3 settings in [Parameters & Seeds](#parameters--seeds).

- **Learning and limitations:**
  - **What I understand better:**
    - Why one rejected segment removes everything that would grow from it. In B only, a single rejected depth-2 segment removed 15 segments, so the effect of B depends on how early in the recursion the conflict happens.
    - How a small rule at the trunk spreads through the whole tree. A base pull of only 0.25 at depth 0 was enough to send every landed tip to the middle support; removing it let the branches spread to all three supports.
  - **Limitations:**
    - Some branches still rise above the roof (up to y = 106.5 in A only) before turning back, because the turn is partial and the roof is not an obstacle.
    - Steering is greedy: each branch only looks at the support nearest its own start point and cannot plan a route around the doorway.
    - A rejection is final, so the effect of B depends strongly on how early in the recursion the conflict happens.
    - Nothing balances the supports; the 4 / 4 / 4 split in A only is a result of the symmetric tree, not a rule.
    - Colour and width both encode depth; colour could show distance to the nearest support instead.
    - Leonardo's rule is used as a visual analogy; no loads or stresses are calculated.
  - **Open questions:** how the supports or the steering could be chosen so that each support receives a similar number of branches, and how a branch could route around the doorway instead of being cut.

---

## AI Assistance Record

### Tools and Scope

- **Claude (Anthropic), model Claude Opus 5.5**, used in the Claude app on 17 and 26 November 2026.
  - **Chat:** explaining the brief, proposing design concepts, explaining step by step how to structure the code (no code written by Claude for `fractal_generator.py`), and reviewing my code.
  - **Agent:** Claude ran my `fractal_generator.py` in its own sandbox to test each version and to compute the numbers used in this README. It drafted this README.md, including the reflection parts based on my answers to its questions, and wrote it into the repository through the Claude desktop app. I reviewed it before committing.
  - **Affected parts:** the design concept; the structure of `generate_fractal`; the scene layout, the turn factor and the radius in `growth_rule`, and `max_depth_ref` in `draw_result` (changed by me after review); the text of this README.md.
- **GitHub Copilot, autocomplete in VS Code** (model unknown), used while writing the code, about 20–26 November 2026.
  - **Purpose:** inline code completions while typing.
  - **Affected parts:** a few short completions, probably spread over all functions in `fractal_generator.py`. I did not record which suggestions I accepted, so I cannot point to a specific accepted change. I tested the whole file by running it and checking the four outputs.

### Selected Interactions

**1. Concept and code structure (Claude, 17 Nov 2026, chat)**

- **Request and response:** I asked *"lets keep it 2D then, but i want it to be creative"*. Claude proposed five 2D concepts and recommended a branching column with roof supports as attractors and a doorway as a clearance zone. I then asked *"Explain to me in chat how i should do make the code. Dont do any of the coding just do the explaination."* Claude gave an eight-step order for one recursive call (depth stop, `growth_rule`, length stop, build the candidate, `accept_segment`, save the record, make two children, return the list) and the landing idea: *"also cut the length so the branch can't overshoot the support. Once a branch reaches a support, the next length comes out almost zero and your length stop ends it."*
- **Contribution:** conceptual only. The concept, the order of operations in `generate_fractal`, the landing rule and Leonardo's rule for line width came from this interaction.
- **Decision:** I accepted the concept and the structure, wrote the code myself and chose my own parameter values and colours.
- **Check and learning:** with both influences off, `max_depth` 0, 1 and 2 gave 1, 3 and 7 segments when I ran it, as the explanation predicted. Working through the order of operations made clear to me that returning an empty list at any of the three stops ends that whole branch.

**2. Code review in two rounds (Claude, 26 Nov 2026, chat and agent)**

- **Request and response:** *"I have now made some code. You can give me some feedback if anything wrong."* and later *"Final version"*. In round 1, Claude reported that the file did nothing when run (missing main guard), that the doorway removed half the tree (63 → 32 segments) and that no branch ever landed on a support. It suggested a pull that grows with depth, strength 1.0, a roof at y = 100 with supports at x = −40, 0, 40, and a floor-standing doorway at x 25–55, y 0–90. In round 2, it reported that *"the `0.25 +` in your turn factor means the trunk and first forks are already pulled at a quarter strength"*, which sent every branch to the middle support and made A + B identical to A only, and suggested starting the pull at zero with radius 120.
- **Contribution:** the main guard, the scene layout in `main()`, the turn factor and radius in `growth_rule`, the floor line and `max_depth_ref` in `draw_result`, and removing the unused `influence_b_strength` setting. The before/after of the turn factor is shown in the [Development Record](#development-record).
- **Decision:** I accepted the scene layout and the turn-factor change. I kept colour mapped to depth; colour by distance to the nearest support is listed as a possible improvement.
- **Check and learning:** the numbers for each version were produced by Claude running my code in its sandbox (agent-executed). I ran the final version myself, looked at the four images and compared the JSON segment counts (63, 55, 48 and 41) with Claude's numbers; they matched. A later check showed that the radius part of the round-2 suggestion made no difference; the 0.25 base pull alone explained the problem. This showed me how a small rule at the trunk spreads through the whole tree.

**3. README and pseudo-code (Claude, 26 Nov 2026, agent)**

- **Request and response:** *"now i have made the code, i want you to make me the readme and the pseudocode: Take controll of my pc and write it in my VS Code i have open on my pc. Only write it, and i will check before commit."* and then *"Fill out the TODOs. And make the Pseudocode the right way as he wants it."* Claude read my code, images and Git history from the repository, re-ran the four cases and the checks in its sandbox, and asked me multiple-choice questions about my prediction, the checks I did myself, what I learned and which other AI tools I used. It then wrote this README.md, with the pseudo-code following the template's function contracts and Algorithm Specification.
- **Contribution:** the text of this README.md (all sections), including the Development Record and AI record wording based on my answers.
- **Decision:** I chose the answers to Claude's questions (my prediction, my checks, my learning points and my Copilot use) and reviewed the text before committing.
- **Check and learning:** I compared the segment counts in this README with my own JSON files.

---

## References

- Assignment brief (`BRIEF.md`) and starter `fractal_generator.py` (supplied `build_design`, `endpoint` and the basic `draw_result`).
- Shapely manual: <https://shapely.readthedocs.io/en/stable/manual.html>
- Matplotlib documentation: <https://matplotlib.org/stable/>
- Python `random` module: <https://docs.python.org/3/library/random.html>
- Eloy, C. (2011). Leonardo's rule, self-similarity, and wind-induced stresses in trees. *Physical Review Letters*, 107(25), 258101. <https://doi.org/10.1103/PhysRevLett.107.258101>
- Selçuk, S. A., Gülle, N. B., & Mutlu Avinç, G. (2022). Tree-like structures in architecture: Revisiting Frei Otto's branching columns through parametric tools. *SAGE Open*. <https://doaj.org/article/2f044137ea2f49cd9382384a74fbd283>
- schlaich bergermann partner: Airport Stuttgart Terminal 3 (tree columns). <https://www.sbp.de/en/project/airport-stuttgart-terminal-3/>
- Claude (Anthropic), Claude Opus 5.5, and GitHub Copilot: see [AI Assistance Record](#ai-assistance-record).
