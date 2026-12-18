# Assignment 3: Adaptive Surface Panelization

Serkan Kerim Bagci (SerkanKB), Advanced Computational Design, SDU

A heightmap-driven NURBS surface is covered with NURBS quads. The quads start as a regular grid. After each pass the code measures how far every panel sits from the reference surface, scores whole U and V strips, and inserts one full grid line through the strip that scores highest. Two starting grids are compared: a single 1 × 1 quad and a 3 × 2 grid.

![Final 1 × 1 layout after 10 passes, 36 panels, all within tolerance](images/grid1x1_pass16.png)

## Run Instructions

[Download my Grasshopper definition](adaptive_panelization.gh)

1. Open Rhino 8, run `Grasshopper` and open `adaptive_panelization.gh`.
2. The left group, **Heightmap to Surface**, is a Python 3 Script component with `surface_generation.py` pasted in. Its sliders are `width` = 10, `depth` = 8, `uv_spacing` = 1.0 and `height_scale` = 2.0. It outputs the reference `surface` and the 99 `lifted_points`. A yellow panel lists the point coordinates, which is where the height-to-Z check below comes from.
3. `surface` is wired into the right group, **Surface to Panels**. This is a second Python 3 Script component with `adaptive_panelization.py` pasted in. Its sliders are `panels_u` → `u_count`, `panels_v` → `v_count`, `pass_limit` and `fit_tolerance` = 0.10. The `out` panel prints the passes completed, the quad count, the number of panels over tolerance and the largest sampled gap.
4. `panel_surfaces` goes to Custom Preview (G). `panel_errors` goes to the Gradient's `t` input, the `color_limit` slider (0.20) goes to the Gradient's `L1` input (`L0` is 0), and the Gradient output goes to Custom Preview (M). Both script components have their preview turned off, so only the coloured panels show.
5. To reproduce the comparison, set the starting grid and step `pass_limit` through 0, 2, 4, 8 and 16:
   - **Start 1 × 1:** `panels_u` = 1, `panels_v` = 1
   - **Start 3 × 2:** `panels_u` = 3, `panels_v` = 2 (the file is saved in this state, with `pass_limit` = 0)
6. All images use the same Perspective camera and the same colour scale. They were saved with Rhino's `-_ViewCaptureToFile` (1264 × 1163 px, grid and axes off) and cropped with the same box. The camera is stored as the named view `A3_comparison` in the Rhino file I captured from, which is not part of this repository.

## Algorithm

```text
build_surface(width, depth, uv_spacing, height_scale)            # surface_generation.py
    nu = max(4, round(width / uv_spacing) + 1)                   # 11 samples along X (U)
    nv = max(4, round(depth / uv_spacing) + 1)                   # 9 samples along Y (V)
    X, Y = meshgrid(linspace(0, width, nu), linspace(0, depth, nv), indexing="ij")
    Z = h * ( sin(pi X / W) sin(pi Y / D) + 0.35 cos(2 pi X / W) sin(pi Y / D) )
    points = [(X[i, j], Y[i, j], Z[i, j]) for i in range(nu) for j in range(nv)]   # U outer, V inner
    lifted_points = rs.AddPoint(p) for every point
    surface = rs.AddSrfPtGrid((nu, nv), points)                  # degree-3 interpolation

build_layout(surface, grid)                                      # adaptive_panelization.py
    map every normalised u and v onto rs.SurfaceDomain (map_domain)
    evaluate each grid node once with rs.EvaluateSurface and cache it
    for every cell (i, j):
        quad  = rs.AddSrfPt([P(i,j), P(i+1,j), P(i+1,j+1), P(i,j+1)])          # cyclic order
        area  = rs.SurfaceArea(quad)
        c     = rs.SurfaceAreaCentroid(quad)
        gap   = distance(c, rs.EvaluateSurface(surface, rs.SurfaceClosestPoint(surface, c)))
    return grid and panel records {i, j, surface_id, area, gap}

score_strip(panels, tol) = sum over the strip of area * max(0, gap - tol)

insert_division(layout, tol)
    U strips = panels grouped by i,  V strips = panels grouped by j
    score every U strip, then every V strip; keep the first strictly higher score
    if the best score is 0: return None
    insert the midpoint of the winning interval; the list stays sorted with 0 and 1 kept

main loop (starter):  layout = build_layout(start grid)
    repeat pass_limit times: stop if every gap <= tol, else rebuild with insert_division(...)
```

**What the score favours.** A panel only counts if its gap is above the tolerance, and then it counts by area times excess gap. Large panels that are far out of tolerance therefore drive the choice, and a strip that is already inside tolerance scores 0 and is never refined. Because the score is a **sum over the whole strip**, it also favours long strips. A strip in the direction with fewer strips holds more panels, so it collects a bigger sum.

**Tie-break.** U strips are checked before V strips, lowest index first, and only a strictly higher score replaces the current best. Ties therefore go to U, then to the lower index.

**One decision, traced (start 3 × 2, pass 0 → 1).** The gaps come from `panel_errors`. The areas came from a temporary Grasshopper Area component on `panel_surfaces`, which I removed afterwards. The scores were recomputed with `score_strip` and `insert_division` from `adaptive_panelization.py`. Fit tolerance is 0.10.

| Panel (i, j) | Area | Gap | Gap − 0.10 | Area × excess |
| --- | --- | --- | --- | --- |
| (0, 0) | 13.8035 | 0.4017 | 0.3017 | 4.1652 |
| (0, 1) | 13.8035 | 0.4017 | 0.3017 | 4.1652 |
| (1, 0) | 14.2708 | 0.2137 | 0.1137 | 1.6225 |
| (1, 1) | 14.2708 | 0.2137 | 0.1137 | 1.6225 |
| (2, 0) | 13.8035 | 0.4017 | 0.3017 | 4.1652 |
| (2, 1) | 13.8035 | 0.4017 | 0.3017 | 4.1652 |

| Strip | U0 | U1 | U2 | **V0** | V1 |
| --- | --- | --- | --- | --- | --- |
| Score | 8.3303 | 3.2451 | 8.3303 | **9.9529** | 9.9529 |

V0 and V1 tie at 9.9529, and V0 wins on the lower index. Its interval is v = 0 to 0.5, so **v = 0.25** is inserted. The new grid is u = [0, 1/3, 2/3, 1], v = [0, 0.25, 0.5, 1], which gives 3 × 3 = 9 quads. The `out` panel at `pass_limit` = 1 shows 9 quads.

The V strips win even though the worst panels sit in the outer U columns. Each V strip sums three panels, while each U strip sums only two.

## Settings

| Setting | Value |
| --- | --- |
| Height field, amplitude and XY footprint | z = h · [sin(πx/W)·sin(πy/D) + 0.35·cos(2πx/W)·sin(πy/D)], h = `height_scale` = 2.0, W × D = 10 × 8 model units. Two humps of z ≈ 1.41 at x ≈ 2.5 and 7.5 sit on the crest y = 4, with a saddle of z = 1.30 at x = 5 and z = 0 along y = 0 and y = 8. |
| Source point spacing and resulting sample counts | `uv_spacing` = 1.0 gives 11 × 9 = 99 lifted points, interpolated by one degree-3 surface |
| Starting U and V quad counts for each run | Run A: 1 × 1. Run B: 3 × 2. Reference only: uniform 8 × 11 at pass 0. |
| Fit tolerance (model units) | 0.10 |
| Grasshopper gradient bounds | L0 = 0.00, L1 = 0.20 (`color_limit`). The tolerance sits mid-scale (yellow-green), and gaps of 0.20 or more show the end colour (dark red). The same for every image. |
| Strip ranking and tie-break | Strip score = Σ area × max(0, gap − 0.10). The highest score wins. Ties go to U before V, then the lower index. Refinement stops when every panel is within tolerance. |

## Comparison

Same Perspective camera and colour scale in every view. X (U) runs from the left corner to the front corner, and Y (V) runs from the left corner to the back corner.

![Colour scale: 0 to 0.20 model units, tolerance 0.10 marked](images/colour_scale.png)

<table>
  <tr>
    <th>Pass limit</th>
    <th>Start 1 × 1</th>
    <th>Start 3 × 2</th>
  </tr>
  <tr>
    <td>0</td>
    <td><img src="images/grid1x1_pass00.png" width="380"><br>0 passes · 1 quad · largest gap 1.3000</td>
    <td><img src="images/grid3x2_pass00.png" width="380"><br>0 passes · 6 quads · largest gap 0.4017</td>
  </tr>
  <tr>
    <td>2</td>
    <td><img src="images/grid1x1_pass02.png" width="380"><br>2 passes · 4 quads · largest gap 0.4631</td>
    <td><img src="images/grid3x2_pass02.png" width="380"><br>2 passes · 12 quads · largest gap 0.3465</td>
  </tr>
  <tr>
    <td>4</td>
    <td><img src="images/grid1x1_pass04.png" width="380"><br>4 passes · 8 quads · largest gap 0.4435</td>
    <td><img src="images/grid3x2_pass04.png" width="380"><br>4 passes · 20 quads · largest gap 0.1535</td>
  </tr>
  <tr>
    <td>8</td>
    <td><img src="images/grid1x1_pass08.png" width="380"><br>8 passes · 24 quads · largest gap 0.2071</td>
    <td><img src="images/grid3x2_pass08.png" width="380"><br>8 passes · 40 quads · largest gap 0.0946 (done)</td>
  </tr>
  <tr>
    <td>16</td>
    <td><img src="images/grid1x1_pass16.png" width="380"><br>stopped after 10 passes · 36 quads · largest gap 0.0692</td>
    <td><img src="images/grid3x2_pass16.png" width="380"><br>stopped after 8 passes · 40 quads · same layout as pass 8</td>
  </tr>
</table>

**Start 1 × 1**

| Pass limit | Passes completed | Quad count | Panels over tolerance | Largest sampled gap |
| --- | --- | --- | --- | --- |
| 0 | 0 | 1 | 1 | 1.3000 |
| 2 | 2 | 4 | 4 | 0.4631 |
| 4 | 4 | 8 | 8 | 0.4435 |
| 8 | 8 | 24 | 8 | 0.2071 |
| 16 | 10 | 36 | 0 | 0.0692 |

**Start 3 × 2**

| Pass limit | Passes completed | Quad count | Panels over tolerance | Largest sampled gap |
| --- | --- | --- | --- | --- |
| 0 | 0 | 6 | 6 | 0.4017 |
| 2 | 2 | 12 | 8 | 0.3465 |
| 4 | 4 | 20 | 8 | 0.1535 |
| 8 | 8 | 40 | 0 | 0.0946 |
| 16 | 8 | 40 | 0 | 0.0946 |

**Reference:** a uniform 8 × 11 grid at pass 0 has 88 quads, 0 over tolerance and a largest gap of 0.0621.

Both runs stop before `pass_limit` = 16 for the same reason. The main loop checks every panel before each pass, and after 10 passes (1 × 1) or 8 passes (3 × 2) all gaps are at or below 0.10. The 16 views therefore show the last layouts.

![Largest sampled gap against panel count](images/convergence.png)

<details markdown="1">
<summary>Every pass, read from the <code>out</code> panel</summary>

| Pass | 1 × 1: quads | over tol. | largest gap | 3 × 2: quads | over tol. | largest gap |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 1 | 1 | 1.3000 | 6 | 6 | 0.4017 |
| 1 | 2 | 2 | 1.4145 | 9 | 7 | 0.4017 |
| 2 | 4 | 4 | 0.4631 | 12 | 8 | 0.3465 |
| 3 | 6 | 6 | 0.4631 | 16 | 8 | 0.3465 |
| 4 | 8 | 8 | 0.4435 | 20 | 8 | 0.1535 |
| 5 | 12 | 6 | 0.4435 | 25 | 6 | 0.1535 |
| 6 | 16 | 4 | 0.2485 | 30 | 4 | 0.1077 |
| 7 | 20 | 6 | 0.2485 | 35 | 2 | 0.1077 |
| 8 | 24 | 8 | 0.2071 | 40 | 0 | 0.0946 |
| 9 | 30 | 4 | 0.2071 | (stopped) | | |
| 10 | 36 | 0 | 0.0692 | | | |

</details>

### Where the lines went

The order below is read from the quad counts and the checkpoint images. Every new value is the midpoint of an existing interval.

- **Start 1 × 1.** The single panel ties with itself in both directions (96.0 = 80 × 1.20), so the tie-break picks U and the first line is **u = 0.5**. All of that line's nodes lie on the edges y = 0 and y = 8, where z = 0. Both new panels are still flat, and the largest gap *rises* from 1.30 to 1.41. In pass 2 the single V strip now holds both panels (score 105.16 against 52.58 per U strip), so **v = 0.5** is inserted. This puts nodes on the crest, and the largest gap drops to 0.46.
  - Passes 3–4 add v = 0.25 and 0.75.
  - Passes 5–6 add u = 0.25 and 0.75, near the two humps.
  - Passes 7–8 add v = 0.375 and 0.625 next to the crest.
  - Passes 9–10 split the outer columns at u = 0.125 and 0.875.
  - The final grid is 6 × 6.
- **Start 3 × 2.** As traced above, the first two lines are V lines (v = 0.25, then 0.75). U lines follow at u = 1/6 and 5/6, which split the outer columns where the surface climbs from z = 0.7 at the X edges to the humps. These two lines take the largest gap from 0.3465 to 0.1535. The last four passes are all V lines, placed between v = 0.25 and 0.75 around the crest. The middle column (u = 1/3 to 2/3) is never split, because it lies over the saddle, which is almost flat in X.

### Where the gaps remain

- **Start 1 × 1, at pass 8.** The 8 panels over tolerance are exactly the outer columns (x 0 to 2.5 and 7.5 to 10) in the four crest rows. They are orange and red in the image.
- **Start 1 × 1, final layout.** The largest gaps (green to cyan, at most 0.069) are still in those outer columns. The two central columns over the saddle (x 2.5 to 7.5) stay coarse, with panels of about 2.5 × 1 or 2.5 × 2 units, and fit well (blue).
- **Start 3 × 2, final layout.** The last panels near tolerance are the green ones in the outer columns along the crest.

### Fit against panel count

- **Middle of the run.** Between 20 and 35 panels the 3 × 2 run is ahead: 0.1535 against 0.2485 at 20 panels, and 0.1077 against 0.2071 at 30. Its starting lines at u = 1/3 and 2/3 already sit near the humps. The 1 × 1 run wastes its first pass and reaches the humps only at pass 6.
- **End of the run.** The 1 × 1 run is the first to meet the tolerance, with **36 panels** against 40. Near the end, the 3 × 2 run fixes the crest rows with V lines that cross all five columns. Each line costs 5 panels and also splits the well-fitting middle column.
- **Cost of the last passes.** The last four passes of the 3 × 2 run add 20 panels to bring the largest gap from 0.1535 to 0.0946. The last two passes of the 1 × 1 run add 12 panels and bring it from 0.2071 to 0.0692.
- **Against the uniform grid.** Both adaptive results need fewer than half the panels of the uniform 8 × 11 grid, which has 88 panels for a largest gap of 0.062.

**Layout I would keep:** the 1 × 1 result after 10 passes. It meets the 0.10 tolerance with the fewest panels (36), and its largest gap (0.069) has more margin than the 3 × 2 result (0.095, 40 panels).

## Development Record

- **Prediction.** From the height field, the coarse layouts should fit worst along the crest y = 4 and over the two humps near x = 2.5 and 7.5. They should fit best along the edges y = 0 and y = 8, where z = 0. What this prediction missed is that a refinement pass can make the fit worse, which the first 1 × 1 pass did.
- **Revision.** My first `build_surface` had the `lifted_points`, `rs.AddSrfPtGrid` and `return` lines indented inside the outer `for i` loop. It returned after the first column with 9 points but asked for an 11 × 9 grid, so the call could not build the surface. It also contained a pasted copy of the main `try` block. I moved the three lines to function level and deleted the copy (commit `c73aa54`). Now all 99 points are lifted and `rs.AddSrfPtGrid((11, 9), points)` returns the surface.
- **Checks.**
  - *Height to Z, at lifted point (1, 4).* The panel lists it as (1, 4, 1.184346). By hand, z = 2 · [sin(π/10) + 0.35 · cos(π/5)] = 2 · (0.309017 + 0.283156) = 1.184346. Point (0, 4) is listed as 0.7, which matches 2 · 0.35. At the centre (5, 4), z = 2 · (1 − 0.35) = 1.30. This matches the 1 × 1 gap of 1.3000, because that flat panel sits at z = 0 directly under the centre.
  - *Coarse quad count.* 3 × 2 with `pass_limit` = 0 gives "Quads: 6", from 4 U samples × 3 V samples.
  - *One strip decision.* The 3 × 2 trace above goes from the six panel gaps and areas to v = 0.25. The new v list [0, 0.25, 0.5, 1] is sorted, keeps both endpoints and adds one row of quads (6 → 9). The brief's example goes 6 → 8 → 12 with U first. This rule goes **6 → 9 → 12** (V, then V again), because summing over a strip favours the three-panel V strips. Re-scoring after the insert leaves the largest gap at 0.4017, because the v = 0.5 to 1 row was not touched. That row is split next (v = 0.75, 12 quads, largest gap 0.3465).
- **Conclusion.** I would keep the 1 × 1 result (36 panels, largest gap 0.069). The starting grid decides which u and v values can ever appear (quarters and eighths from 1 × 1, thirds and sixths from 3 × 2). The sum-over-strip score decides how many panels each correction costs. One thing I still question is the tie-break. Preferring U wasted the first 1 × 1 pass. A rule that scores a strip by its worst panel, or divides by the number of panels in the strip, would remove the bias towards long strips. I have not tested either.

## AI Assistance Record

### Tools and Scope

- **Tool:** Claude (Anthropic), model Claude Opus 5.5, in the Claude app. Chat on 27 Nov and 3 Dec 2026, plus agent mode with computer use (control of GitHub Desktop, VS Code, Rhino and Grasshopper) and access to this repository folder.
- **27 Nov 2026:**
  - Cloned the repository with GitHub Desktop and opened it in VS Code.
  - Explained the brief and an approach in chat, without writing code.
  - Reviewed my `surface_generation.py`.
- **3 Dec 2026:**
  - Checked the repository state and reviewed my `insert_division`.
  - On my request, took over the visual work and this README. The agent ran the definition at every pass for both starting grids and read the numbers from the `out` panel.
  - Saved my definition as `adaptive_panelization.gh`, changing `color_limit` from 0.060 to 0.20 and leaving the sliders at 3 × 2 with `pass_limit` = 0.
  - Captured and cropped the comparison images. Measured panel areas with a temporary Area component, then deleted it.
  - Made `images/convergence.png` and `images/colour_scale.png` with matplotlib, and drafted this README.
- **Not affected:** `surface_generation.py` and `adaptive_panelization.py` are my code. The agent did not edit them. It compared them with the code stored in `adaptive_panelization.gh` and found them identical.

### Selected Interactions

1. **Explanation (conceptual only).**
   - *Prompt:* "I now have my assignment 3 … After, explain to me in chat how i should do make the code. Dont do any of the coding just do the explaination."
   - *Response excerpt:* "The grid stores U and V values from 0 to 1, but the surface's own domain may not be 0 to 1. Get it with `rs.SurfaceDomain` …, then map: real u = u0 + t·(u1 − u0)."
   - *Contribution and decision:* Conceptual only. I wrote `map_domain`, `build_layout`, `score_strip` and `insert_division` myself (commits `0a792e3`, `5adbb3a`, `6683488`).
   - *Check:* 3 × 2 at pass 0 gives 6 quads.
2. **Review of `surface_generation.py`.**
   - *Prompt:* my pasted `build_surface` draft.
   - *Response excerpt:* "The lines `lifted_points = ...`, `surface = rs.AddSrfPtGrid(...)` and `return {...}` are indented 8 spaces, so they run inside the outer `for i` loop."
   - *Contribution and decision:* I dedented the three lines and removed the duplicated `try` block inside the function. This is the change described under Revision (commit `c73aa54`).
   - *Check:* 99 lifted points, and point (1, 4) has z = 1.184346 as computed by hand.
3. **Visual work and README (agent).**
   - *Prompt:* "I now want you to do README.md. I did the coding myself, and i need your assistance the visual stuff now. So take over."
   - *Contribution:* the checkpoint numbers, the traced decision table, `images/grid*.png`, `images/colour_scale.png`, `images/convergence.png`, the saved `adaptive_panelization.gh` and the text of this README.
   - *Decision:* I read the README and kept the text, tables and images as drafted by the agent, without changes.
   - *Check:* I re-ran two passes myself in Grasshopper. For Start 3 × 2 with `pass_limit` = 1, I expected a V line at v = 0.25 from the traced decision, giving 9 quads instead of the 8 a U line would give. The `out` panel showed 1 pass, 9 quads, 7 over tolerance and a largest gap of 0.4017, matching the per-pass table, and in the viewport only the front row was split. For Start 1 × 1 with `pass_limit` = 1 the `out` panel showed 2 quads, and the viewport showed two flat panels split at u = 0.5. This confirms that the first U line keeps both panels at z = 0, so the fit does not improve until a V line lifts them onto the crest. 
   - *Learned:* Summing the score over a strip makes the long V strips win early, and the tie-break can waste a pass.

## References

- RhinoScriptSyntax reference: <https://developer.rhino3d.com/api/RhinoScriptSyntax/>
- Grasshopper Python scripting guide: <https://developer.rhino3d.com/guides/scripting/scripting-gh-python/>
- NumPy documentation (`linspace`, `meshgrid`): <https://numpy.org/doc/stable/>
- Assignment brief: [BRIEF.md](BRIEF.md)