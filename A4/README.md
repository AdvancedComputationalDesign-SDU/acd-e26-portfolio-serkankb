# Assignment 4: Parametric Structural Canopy

Serkan Kerim Bagci (SerkanKB), Advanced Computational Design, SDU

A wave-shaped roof stands on four branching supports. The roof is divided into quad panels, and the branches grow in 3D until they end exactly on shared panel corners. Each branch is an object that decides which corner to aim for. A corner that is already taken is skipped, so the supports spread out under the roof.

![Complete canopy](images/canopy_A_one_per_corner.png)

*The complete canopy. This is also variation A in the comparison.*

## Table of Contents

- [Run Instructions](#run-instructions)
- [Pseudo-Code](#pseudo-code)
- [Technical Explanation](#technical-explanation)
- [Design Variations](#design-variations)
- [Challenges and Solutions](#challenges-and-solutions)
- [Development Record](#development-record)
- [References and AI Acknowledgments](#references-and-ai-acknowledgments)
- [AI Assistance Record](#ai-assistance-record)

## Run Instructions

[Download my Grasshopper definition](parametric_canopy.gh)

1. Open Rhino 8, run Grasshopper and open `parametric_canopy.gh`. It is saved with the settings of variation A.
2. For variation B, set the slider `max_per_target` to −1, which means no limit. The value 0 blocks every corner, so no branch can attach.
3. Hover over `support_curves` and `contact_points` to read how many there are.

All lengths are in model units. The Rhino file used here was set to millimetres, with a tolerance of 0.01.

| View | Camera | Target | Lens |
|---|---|---|---|
| Both comparison images | (38, −12, 10) | (5, 10, 2.9) | 45 mm |
| Contact detail | (8.3, 0.6, 7.2) | (6.95, 3.5, 5.1) | 45 mm |

## Pseudo-Code

### Overview of the definition

The definition has three Python 3 components. Each one has a matching `.py` file.

```mermaid
flowchart LR
    S[Generate Surface] -- surface --> P[Generate Panels]
    S -- surface --> B[Generate Supports]
    P -- attachment_targets --> B
    R[Root points] -- roots --> B
    P -- panel_surfaces --> V[Preview]
    B -- support_curves --> T[Pipe and preview]
```

The panels are made before the supports, because the branches land on panel corners. A panel touches the roof surface exactly at its four corners. A branch that ends on a corner therefore meets both the panel and the surface.

The definition also has three small checks made with standard Grasshopper components: one lifted point, the range of the panel errors, and the gap at every contact.

### Generate Surface

| File | `surface_generation.py` |
|---|---|
| Description | Lifts a flat grid of points into a wave and builds the roof from it |
| Inputs | `width`, `depth`, `uv_spacing`, `height_scale`, `base_height` |
| Outputs | `surface`, `lifted_points` |
| Assumptions | The footprint starts at the origin. An input that is not connected gets a default value, for example 1 for `uv_spacing` |

```text
nx, ny = number of samples along width and depth
height_field(x, y) = wave(x, y) * edge_mask(y)

for every row j along the depth:
    for every sample i along the width:
        z = base_height + height_scale * height_field(x, y)
        store the point (x, y, z)

surface = degree-3 NURBS surface with the points as control points
```

### Generate Panels

| File | `adaptive_panelization.py` |
|---|---|
| Description | Divides the roof into quads and shares the interior corners |
| Inputs | `surface`, `u_count`, `v_count` |
| Outputs | `panel_surfaces`, `panel_errors`, `attachment_targets` |
| Assumptions | The roof is one untrimmed surface. The grid is uniform. The ports `pass_limit`, `fit_tolerance` and `contact_points` come from the starter and have no effect |

```text
evaluate the surface at (u_count + 1) x (v_count + 1) nodes,
evenly spaced in U and V

for every cell of the grid:
    panel = surface through the four corner nodes
    error = distance from the average of the four corners to the roof

attachment_targets = all interior nodes, without the roof edge
```

### Generate Supports

| File | `branching_supports.py` |
|---|---|
| Description | Grows one recursive 3D tree from each root and lands the tips on panel corners |
| Inputs | `surface`, `roots`, `length`, `angle`, `max_depth`, `seed`, `attachment_targets`, `max_per_target`, and the optional `program_volumes` |
| Outputs | `support_curves`, `contact_points` |
| Assumptions | The roots are below the roof. The trees grow one at a time, so the first tree has the first choice of corners |

**The class `Branch` is used here.**

```text
claims = how many branches have landed on each corner (shared by all trees)

for every root:
    Branch(root, straight up, length, depth 0).grow()

Branch.grow():
    target = nearest corner with fewer than max_per_target claims

    1. ATTACH  if the target is within this branch's length
               and not inside a program volume:
                   claim it, draw a line that ends exactly on it, return True
    2. STOP    if depth = max_depth: return False
    3. STEER   blend the direction with the direction to the target,
               with weight w = min(0.85, 0.2 + 0.18 * depth)
    4. PLACE   end = start + direction * length
               if the end is inside a program volume: return False
               if the end is above the roof: move it onto the roof
    5. SPLIT   create 2 children at depth 0, otherwise 3
               child length = 0.72 * length
               child direction = tilted by angle, then turned around the parent
    6. PRUNE   keep this segment only if at least one child attached
```

## Technical Explanation

### Heightmap generation

The height field is the sum of two waves, multiplied by a mask that is zero along the two short edges (y = 0 and y = D):

`h(x, y) = [0.65 sin(0.6x) cos(0.5y) + 0.35 sin(0.35(x − y))] · sin(πy / D)`

It is calculated with NumPy functions, one grid sample at a time. `height_scale` controls the amplitude and `base_height` the level. The wavelengths are fixed in the formula, so a larger footprint shows more waves instead of stretching them.

### Point grid creation

The footprint is 10 × 20 and the spacing is 1. This gives 11 × 21 = 231 samples.

### Point grid manipulation

A field value becomes an elevation with `z = base_height + height_scale · h(x, y)`.

| Sample (5, 10) | Z |
|---|---|
| Expected: 5 + 2 · [0.65 sin(3) cos(5) + 0.35 sin(−1.75)] · sin(π/2) | 4.363249 |
| Observed: lifted point 115 in Grasshopper | 4.363249 |

### Surface construction

The points are control points of a degree-3 NURBS surface (`NurbsSurface.CreateFromPoints`). The surface is pulled towards them and smooths them, but it does not pass through all of them. The largest distance from a lifted point to the surface is about 0.17.

### Tessellation

`u_count` and `v_count` decide the layout. The roof has 16 × 10 = 160 quads, where U runs along the depth and V along the width. The panel errors are between 0.0004 and 0.117. The 15 × 9 = 135 interior corners are passed on to the supports.

### Support structure generation

There are four roots, at x = 3 and 7, y = 4 and 16. A branch has a start point, a direction vector, a length and a depth.

- **Splitting in 3D.** A child direction is the parent direction, tilted by `angle` and then rotated around the parent. The tilt needs an axis at a right angle to the branch. This is the cross product with world Z. For a vertical branch that product is zero, so world X is used instead.
- **Steering.** With the direction d and the unit vector t towards the target, the new direction is (1 − w) · d + w · t, scaled to length 1. The weight w grows with depth. The trunks stay almost vertical, and the thin branches turn strongly towards their target.
- **Size of a tree.** The lengths are 2.25, 1.62, 1.17, 0.84 and 0.60. The longest possible path is 2.25 · (1 − 0.72⁵) / (1 − 0.72) ≈ 6.5. A tree can have at most 1 + 2 + 6 + 18 + 54 = 81 branches. Most stop earlier, because they attach or are pruned.
- **Stopping.** A branch stops when it lands on a corner or reaches `max_depth`. If it misses, it returns False. A parent that gets no True from its children is also removed, so no loose branches are left.
- **Repeatability.** Each branch has its own random generator, made from the seed and the branch ID. If one branch is pruned, the random angles of the others do not change.

### Object example: branch 1-0-0-1

The ID is the path through the tree: root 1 at (7, 4), then child 0, child 0 and child 1.

| What it remembers | Value |
|---|---|
| Start | (7.133, 3.656, 4.926) |
| Direction | (−0.474, −0.399, 0.785) |
| Length | 0.840 |
| Depth | 3 |

| Corner | Distance | Already taken | Decision |
|---|---|---|---|
| 106 | 0.667 | yes, by its sibling 1-0-0-0 | skipped |
| 91 | 0.787 | no | chosen |

Corner 91 is closer than the branch is long, so the branch claims it and ends there. Without the limit, it goes to corner 106 together with its sibling. Both contacts are marked below. The corner numbers are positions in the list `attachment_targets`, counted from 0.

### Attachment check

![Contact detail](images/contact_detail.png)

*The labels are added afterwards, and the panel edges are drawn thicker than in Rhino so that the corners are easy to see.*

| Target | Panel corner 91, at (6.600, 3.250, 5.339) |
|---|---|
| Measured gap between branch end and target | 0 |
| Tolerance of the Rhino model | 0.01 |

The gap is measured in Grasshopper, as the distance from each contact point to the nearest branch end. It is 0 because an attaching branch is drawn directly to the corner, not just close to it.

## Design Variations

Only `max_per_target` changes. It is the number of branches that may land on the same corner.

### Parameter tables

| Parameter | A: reference | B: comparison |
|---|---|---|
| **`max_per_target`** | **1** | **−1 (no limit)** |
| Width × depth, spacing | 10 × 20, 1 | same |
| Height scale, base height | 2, 5.0 | same |
| Grid divisions (U × V) | 16 × 10 | same |
| Roots | (3, 4), (7, 4), (3, 16), (7, 16) | same |
| Branch length, length factor | 2.25, 0.72 | same |
| Branch angle, random change | 35°, ±4° | same |
| Depth | 4 | same |
| Seed | 42 | same |
| Pipe radius | 0.05 | same |

| Result | A | B |
|---|---|---|
| Support curves | 95 | 72 |
| Different lines among them | 95 | 40 |
| Contacts | 45 | 48 |
| Different corners used | 45 | 9 |
| Most contacts on one corner | 1 | 9 |

### Variation A: one branch per corner

![Variation A](images/canopy_A_one_per_corner.png)

### Variation B: no limit

![Variation B](images/canopy_B_no_limit.png)

Both images use the same camera and the same crop.

The number of contacts is almost the same, but this is misleading. In B, the three children of a branch start at the same point and choose the same nearest corner. They draw the same line on top of each other, so the 48 contacts come from only 16 different lines. Branches from different parents also bend towards the same corner, which gives the closed loops in the image.

In A, a taken corner sends the next branch to a new one. The tree opens into a crown, with 45 different lines on 45 corners. The saved definition uses A, because the roof is held at five times as many points.

## Challenges and Solutions

### Heightmap to surface

**The roof was too low.** The wave can be negative, and `base_height` was not connected, so it always had its default value 3. The lowest point of the roof was then only about 1.3 above the floor. A slider now sets `base_height` to 5, and the lowest point is about 3.3.

### Branches and targets

**One tree did not carry the roof.** With one root at (6, 6), a base height of 3 and 6 × 6 panels, the branches reached only two corners of a 20-long roof. There are now four roots, and the panels are smaller, which also gives more corners to land on.

**Siblings chose the same corner.** In commit `4ca4f7c`, every branch went to the nearest corner, even if it was taken. Commit `cb6d065` added the shared record `claims` and the input `max_per_target`.

### Geometry thickness

The supports are drawn as pipes with round caps. The radius was reduced from 0.10 to 0.05, because thick pipes came up through the roof where a branch runs along it. The panels have no thickness.

### Remaining limitations

- If a branch ends above the roof, it is moved onto the roof and continues from there. In variation A, 14 segments end on the roof like this without being a contact.
- There are no contacts between about y = 5.5 and y = 13.4, so the middle of the roof spans freely. The space below is open.
- `program_volumes` tests only the end points of a segment, not the whole segment. It is not used in the two variations.
- No loads or forces have been calculated. The canopy is a geometric study.

## Development Record

### Intention and prediction

The intention was that a panel corner should carry at most one branch, so that the supports spread out under the roof. The comparison tests this rule by removing it.

The prediction, made in the chat before the run in Rhino, was that the branches would bunch up on a few corners without the limit. The expected numbers were calculated by Claude with my scripts: 45 contacts on 45 corners with the limit, and 48 contacts on 9 corners without it.

### Meaningful revision

Commit `cb6d065` changed how a branch finds its target:

```python
# before (4ca4f7c)
def nearest_target(self, targets):
    for i, pt in enumerate(targets):
        d = self.start.DistanceTo(pt)

# after (cb6d065)
def pick_target(self, targets, claims):
    for i, pt in enumerate(targets):
        if max_per_target is not None and claims.get(i, 0) >= max_per_target:
            continue
        d = self.start.DistanceTo(pt)
```

A taken corner is now skipped. With `max_per_target` at −1 the new code chooses its target like the old one, so variation B shows the effect of the old rule. The same commit turned pruning on.

### Checks

| Check | Expected | Observed in Rhino |
|---|---|---|
| Height of sample (5, 10) | 4.363249, from the formula | 4.363249 |
| Attachment targets | 15 × 9 = 135 | 135 |
| Curves and contacts in A | 95 and 45 | 95 and 45 |
| Curves and contacts in B | 72 and 48 | 72 and 48 |
| Contact gap | at most 0.01 | 0 |
| Saved definition closed and opened again | 95 and 45 | 95 and 45 |

Claude made these checks in Rhino as an agent. The expected numbers for A and B were calculated with my scripts outside Rhino.

**My own check.** I set `max_per_target` to 2 in Grasshopper. The expected result, calculated by Claude with my scripts, was 109 curves and 65 contacts. I saw the same numbers. Two branches may then share a corner, so there are more contacts than with the limit 1. The saved definition still uses 1.

### Study conclusion

The limit does not give more contacts. It decides whether they are spread out. With the limit there are 45 different branch ends on 45 corners. Without it there are 16 different branch ends on 9 corners. Variation A was selected.

### Learning and limitations

**What I learned.** I learned how to use Python inside a Grasshopper file: how to put a script into a component, how to connect the components, and which standard components to use around the scripts, for example sliders, Pipe and Custom Preview.

I also learned that a recursive method needs a clear stop. In my script, a branch stops when it lands on a corner or reaches `max_depth`.

The project also shows:

- **Class.** A branch needs only its own start, direction, length, depth and ID. The interesting decision comes from what the branches share. `claims` is one record for all trees, so the choice of one branch changes what the next one can do.
- **Recursion.** A branch only knows if it is useful when its children have answered. That is why a segment is added after the recursive calls, and why pruning works from the tips and back to the root.
- **Mapping.** A lifted point can have the correct height while the surface does not pass through it, because the points are control points.
- **Integration.** The branches meet the panels and the surface at the same time only because the panel corners lie on the surface.
- **Uncertain.** The result depends on the order of the trees, since the first tree chooses first. It is also not tested how the canopy would carry load.

## References and AI Acknowledgments

- RhinoCommon API: <https://developer.rhino3d.com/api/rhinocommon/>
- RhinoScriptSyntax reference: <https://developer.rhino3d.com/api/RhinoScriptSyntax/>
- NumPy documentation: <https://numpy.org/doc/stable/>
- Python tutorial on classes: <https://docs.python.org/3/tutorial/classes.html>
- My Assignment 2 (recursive branching and attraction) and Assignment 3 (heightmap and panels)
- Assignment brief: [BRIEF.md](BRIEF.md)
- Claude (Anthropic), used for the approach, review, settings, images and writing. See the record below

## AI Assistance Record

### Tools and scope

Claude (Anthropic), model Claude Opus 5.5, in the Claude app on 18 December 2026. It was used as chat, and as an agent that controlled GitHub Desktop, Rhino and Grasshopper.

| Part | Who made it |
|---|---|
| The three Python scripts | Written by me, from the approach below. After Claude's review I changed `math` to `numpy` in `surface_generation.py` (`f57c4e1`) |
| Approach | Suggested by Claude before I started: the raised roof, panels before supports, interior corners as targets, direction vectors in 3D, the `Branch` class with its state and the order of its steps, the exact landing, the record of taken corners, pruning, one random generator per branch, and the parameter to compare |
| Revised versions of the scripts | Written by Claude and later reverted. Not used |
| Grasshopper definition | I built the first version from the starter, with the first sliders, the pipe and the previews. Claude inserted my scripts, added more sliders, the four roots and the three checks, and changed the pipe radius and preview colours |
| Slider values and root positions | Found by Claude, by testing combinations with my unchanged scripts |
| Images | Made by Claude in Rhino, then cropped and labelled |
| This README and the last commit message | Written by Claude on my request, including the Development Record and this record. My own check and what I learned come from me, worded by Claude. I reviewed everything before committing |

### Selected interactions

**1. Approach (concept only)**

- **Prompt:** "After, explain to me in chat how i should do make the code. Dont do any of the coding just do the explaination."
- **Response excerpt:** "share a record of which corners are already taken, so each branch steers to the nearest *free* one."
- **Contribution and decision:** I used the approach and wrote the code for it. The idea in the excerpt became `claims` and `pick_target` (commit `cb6d065`).
- **Check:** With the limit, 45 contacts land on 45 different corners.

**2. Review and a rejected revision**

- **Prompts:** "debug my script" and "now Panels and supports"
- **Response excerpt:** "**Roof:** free ends stop 0.4 below it, and no branch passes through it."
- **Contribution:** Claude rewrote all three scripts (commits `e6ada77`, `f99ef0a` and `b4bb9fa`).
- **Decision:** I kept my own versions, because most of the panels script and about half of the supports script had become Claude's code. On my request, Claude reverted the three commits (`3c30d9b`, `2fa1248` and `4b37892`). I accepted the advice about more roots, a higher roof and smaller panels, which needs no new code. The rejected revision also solved two of the limitations listed above: the branches that end on the roof, and the test of whole segments.
- **Check:** Claude compared the code inside the Grasshopper components with my `.py` files. They are identical.

**3. Settings, images and report (agent)**

- **Prompts:** "insert my own scripts in gh, and adjust the components. Lets keep my scripts and you help me with the visual stuff and reporting." and "Do all the writing etc. urself including the writning in github. Let me know when it is ready, then i will check it before the commit and push to see if i understand everything and have controll."
- **Contribution:** The final slider values, the images, the object example and the text.
- **Calculated outside Rhino:** The object example, the number of different lines and corners, the 14 segments, the result with one tree, and the surface heights and distances were calculated by Claude with my scripts and a substitute for Rhino's geometry. The same calculation gave the same numbers of curves and contacts as Rhino.
- **My check:** I set `max_per_target` to 2 and saw the 109 curves and 65 contacts that Claude had calculated in advance.
- **Correction:** Claude's first draft compared only the number of contacts, 45 and 48. A second calculation showed that many of the contacts in B are the same line drawn three times, and the text was corrected.
