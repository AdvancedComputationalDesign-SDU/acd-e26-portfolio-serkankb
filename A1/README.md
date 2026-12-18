# Assignment 1: One Spiral, Three Ring Counts

## Contents

- [Algorithm and Parameters](#algorithm-and-parameters)
- [Technical Explanation](#technical-explanation)
- [Results](#results)
- [Development Record](#development-record)
- [AI Assistance Record](#ai-assistance-record)
- [References](#references)

## Algorithm and Parameters

**Visual question:** What happens when red, green and blue draw the same spiral but count its rings at slightly different rates, and what is left of the pattern when the colour is collapsed into a height?

1. **Domain and sampling.** The square domain is x, y ∈ [0, 1]. `np.linspace` and `np.meshgrid` give N × N samples with N = 201. Rows correspond to y and columns to x, so the RGB array has shape `(201, 201, 3)`.
2. **Components, in calculation order.** All fields use polar coordinates around the centre (0.5, 0.5):
   - r = √((x − 0.5)² + (y − 0.5)²) and θ = atan2(y − 0.5, x − 0.5)
   - Gaussian fade: F(r) = exp(−r² / (2 · 0.35²)). It is 1 at the centre and darkens smoothly outwards.
   - Calm zone: C(r) = 1 − exp(−(r / 0.075)²). It is 0 at the centre and rises smoothly towards 1.
   - Spiral with k rings per unit distance and m arms: S_k(r, θ) = sin(2πkr + mθ + φ)
3. **Randomness and channel rules.** `np.random.default_rng(7)` gives the phase φ = uniform(0, 2π) = 3.9276 and the arm count m = integers(3, 7) = 5. Each channel uses its own ring count:
   - R = F · (0.5 + 0.5 · C · S₁₂₋Δ)
   - G = F · (0.5 + 0.5 · C · S₁₂)
   - B = F · (0.5 + 0.5 · C · S₁₂₊Δ), with Δ = 1

   F lies in (0, 1], C in [0, 1) and S in [−1, 1], so every channel lies in [0, 1] by construction. No remapping or clipping is used.
4. **Height.** h = (R + G + B) / 3. The identity sin(a − b) + sin a + sin(a + b) = sin a · (1 + 2 cos b) gives h = F · (0.5 + 0.5 · C · sin(2π · 12r + mθ + φ) · (1 + 2 cos(2πΔr)) / 3).
5. **Continuity, boundaries, checks and exports.**
   - Every function is evaluated directly on the full square, with no cropping, shifting or wrapping.
   - The only critical term is θ. It jumps by 2π across the line y = 0.5, x < 0.5. Because m is an integer, sin(… + mθ …) does not change there. At r = 0, θ is undefined, but C · S → 0 as r → 0, so every channel tends continuously to 0.5 · F(0).
   - The script checks shape, finite values and ranges, then runs the flat-ring check, the Δ study and the finer-grid check. It saves all figures to `images/`.

| Setting | Recorded value or rule |
| --- | --- |
| Environment and execution | Course `acd` conda environment from ACD-Tutorials `environment.yml` (Python 3.9.10, NumPy and Matplotlib from conda-forge). Only NumPy, Matplotlib and `pathlib` are imported. Run `conda activate acd`, then `python pattern_generator.py` from the repository folder. One run writes every figure in `images/`. The committed outputs were generated with NumPy 2.2.6 and Matplotlib 3.10.9. |
| Domain and sampling | x, y ∈ [0, 1] (equal spans of 1.0); N = 201 (`canvas_size`); RGB shape `(201, 201, 3)`; finer check with N = 401 |
| Design parameters | `rings` = 12: green ring count per unit distance. `delta` = 1: red has 11 rings, blue 13. `fade_width` = 0.35: width of the Gaussian fade. `calm_radius` = 0.075: size of the calm zone. |
| Randomness | Seed 7 gives phase φ = 3.927590651355011 (rotates the spiral) and `arms` m = 5. |
| Channels and value treatment | R, G, B = F · (0.5 + 0.5 · C · sin(2πkr + mθ + φ)) with k = 11, 12, 13. Measured range 1.5 · 10⁻⁹ to 0.910, inside [0, 1] without remapping or clipping. |
| Height and display | h = mean of R, G and B; measured range 0.055 to 0.832. The z-limits are fixed at (0, 1) for every variant. `set_box_aspect((1, 1, 0.4))` draws the vertical axis at 0.4 of the horizontal span. Heights have no units. |
| Sampling, boundaries and orientation | The surface uses the full grid (`sample_step` = 1) and the same `x`, `y` arrays as the image. There is no crop, shift or wrap. `imshow` and `imsave` both use `origin="lower"`, so row 0 is y = 0. |

## Technical Explanation

All three channels draw the same five-armed spiral, sin(2πkr + mθ + φ), but count rings at slightly different rates: red 11, green 12 and blue 13 per unit distance. Near the centre the three spirals are almost in phase, so they combine into white, grey and black tones. Further out, red falls behind and blue runs ahead by 2πΔr. The channels separate and the bands turn into a rainbow sequence. This is the same beat effect as two tones of nearly equal pitch: Δ sets how fast the channels drift apart.

Two smooth envelopes shape the composition. The Gaussian fade darkens the outer square, so the pattern reads as one disc. The calm zone multiplies the spiral by a factor that is zero at the centre, where the angle is undefined. Without it, the spiral would take every value in an arbitrarily small neighbourhood of r = 0.

The height is the mean of R, G and B. Summing the three phase-shifted sines gives sin(2π · 12r + mθ + φ) · (1 + 2 cos(2πΔr)) / 3, so the spiral's amplitude in the height itself varies with radius. It vanishes where cos(2πΔr) = −1/2, first at r = 1/(3Δ) ≈ 0.33. There the surface becomes almost flat (variation 0.024, against 0.324 further in), although the image shows strong colour. The surface keeps the spiral where the channels agree and loses it exactly where their disagreement creates the colour. There, the colour survives only as face colour.

I kept Δ = 1 because one flat ring then falls inside the bright disc while the colour bands stay broad. With Δ = 0.5 the first flat ring moves into the dim corners. With Δ = 2 the colours cycle twice as fast and a second flat ring appears.

## Results

### Selected Square RGB Image

![Selected RGB composition](images/my_pattern.png)

*Figure 1. The selected composition (N = 201, seed 7, φ = 3.928, m = 5, Δ = 1). Near the centre the tones are grey, white and black because the channels agree. Further out there are rainbow bands, where red (11 rings) and blue (13 rings) drift out of phase.*

![Intermediate fields](images/story_steps.png)

*Figure 2. The composition built up one idea at a time:*
1. *fade × calm zone*
2. *the green channel alone*
3. *the three ring counts as RGB*
4. *the mean height on the same 0–1 grey scale*

*The uniform grey ring near r ≈ 0.33 in panel 4 is where the height becomes flat, while panel 3 is strongly coloured there.*

### Matching Colored Surface

![Surface derived from the same composition](images/my_surface.png)

*Figure 3. The height h = (R + G + B) / 3 at all 201 × 201 samples, coloured with the same RGB values (shading off). The z-limits are 0 to 1, and the vertical box aspect is 0.4 of the horizontal span, so the relief is visually compressed. Heights have no units.*

The surface shows that the spiral ridges keep their full height near the centre and flatten in a ring around r ≈ 0.33, the most colourful part of the image. The height cannot tell the colours apart: the mean of three channels hides which channel is ahead. The perspective view can also hide parts of the far side behind the central ridges.

### Three-Value Parameter Study

![Delta study](images/delta_study.png)

*Figure 4. Δ = 0.5, 1 and 2. Fixed for all three: N = 201, seed 7, φ = 3.928, m = 5, `rings` = 12, `fade_width` = 0.35 and `calm_radius` = 0.075. The top row shows RGB. The bottom row shows the mean height with the same grey limits (0, 1).*

| Δ | Ring counts R / G / B | Predicted flat rings, r < 0.71 | Measured height variation at the first ring (±0.02) | Observation |
| --- | --- | --- | --- | --- |
| 0.5 | 11.5 / 12 / 12.5 | 0.67 | 0.003 | The colours separate slowly. The height keeps the spiral across the whole bright disc, only weaker towards the edge. The first flat ring lies in the dim corners. |
| 1 (selected) | 11 / 12 / 13 | 0.33, 0.67 | 0.024 | One grey, almost flat ring inside the disc, with broad colour bands. |
| 2 | 10 / 12 / 14 | 0.17, 0.33, 0.67 | 0.067 | The colours cycle twice as fast. There are two flat rings inside the disc, and the full spiral returns near r = 0.5, where the channels are back in phase. |

**Prediction:** The flat rings were predicted before running the study, from cos(2πΔr) = −1/2. This gives r = (n + 1/3)/Δ and r = (n + 2/3)/Δ.

**Result:** All three variants match the prediction. The measured variation grows with Δ because the flat band gets narrower compared with the fixed ±0.02 measuring band. For Δ = 0.5 it is also small because the fade is weak in the corners.

## Development Record

**Intention and prediction.** I wanted a colour effect that comes from how the channels relate to each other, not from colours assigned by hand. The spiral built on polar coordinates and a seeded arm count comes from an AI example (see the [AI Assistance Record](#ai-assistance-record)). Before the flat-ring check and the Δ study, I expected the following from the identity sin(a − b) + sin a + sin(a + b) = sin a · (1 + 2 cos b):

- The mean height loses the spiral at r = 1/(3Δ).
- Larger Δ moves that ring inwards and adds more rings.

The derivation was worked out with Claude in chat.

**Meaningful revision.** The first version used one grey spiral, identical in all channels, with a clipped fade:

```python
# Before: the same value in every channel, so no channel relationship
spiral = 0.5 + 0.5 * np.sin(2 * np.pi * 6 * radius + arms * angle + phase)
fade = np.clip(1 - radius / 0.5, 0, 1)
pattern = spiral * fade
```

In my revision each channel gets its own ring count, the fade is Gaussian, and a calm zone protects the centre:

```python
# After: red, green and blue count rings at rings - delta, rings, rings + delta
for k in (rings - delta, rings, rings + delta):     # red, green, blue
    spiral = np.sin(2 * np.pi * k * radius + arms * angle + phase)
    field.append(fade * (0.5 + 0.5 * calm * spiral))  # always in [0, 1]
```

Reasons for each change:
- **Separate ring counts:** colour now appears only where the channels disagree, and the amount of disagreement grows with radius.
- **Gaussian fade:** the clipped fade was continuous but had a kink at r = 0.5. The Gaussian is smooth everywhere.
- **Calm zone:** the angle is undefined at the centre, so the spiral term needs to go to 0 there.

My version from before a later clean-up is not in the Git history, because only the final version was committed (`245178c`). The earlier version defined `compose` twice and first called it with swapped axes, `compose(y, x, delta)`, which would have mirrored the spiral. Its result was overwritten, so the image was not affected. The clean-up removed it and moved the calculations into the starter's sections without `def`.

**Study conclusion.** Figure 4 and the table show that Δ controls the radial distance over which the channels drift apart (the beat length 1/Δ). In the height, that becomes the spacing of the flat rings. I selected Δ = 1: it is the only value with exactly one flat ring inside the bright disc and still broad, readable colour bands.

**Numerical and sampling checks.**

| Check | Expectation | Observation | Conclusion |
| --- | --- | --- | --- |
| Range and finite values | All RGB values finite and in [0, 1] without clipping | RGB 1.5 · 10⁻⁹ to 0.910; height 0.055 to 0.832 | The channel rule stays in range by construction. |
| Flat ring (height variation around 0.5 · F) | Near 0 for \|r − 1/3\| < 0.02, large further in | 0.024 near the ring, 0.324 for 0.15 < r < 0.20 | The cancellation is confirmed. The 0.024 that remains comes from the width of the measuring band. |
| Study consistency | The Δ = 1 study variant equals the main composition | `np.allclose` → True | The study evaluates the same rule. |
| Finer grid, N = 401 = 2 · 201 − 1, same domain, seed, phase and arms | Identical values on the shared samples; new samples close to the average of their neighbours if N = 201 resolves the pattern | Shared samples: maximum difference 0.0. New samples between rows: at most 0.0116 from the row average (0–1 scale), largest just outside the calm zone (r ≈ 0.1), where the arms are tightest. Flat-ring variation 0.025 (vs 0.024). | No new or changed features appear (Figure 5). N = 201 resolves the composition, and the surface uses the full grid, so no reduced surface is needed. |

![Finer-grid check](images/resolution_check.png)

*Figure 5. The same rule at N = 201 and N = 401. Top row: the full domain. Bottom row: the centre (0.4 to 0.6), where the pattern changes fastest. The finer grid only smooths the pixel steps.*

**Learning and limitations.**
- **What I learned:** averaging the channels is not a neutral choice for the height. A strongly coloured region can disappear from the surface exactly because its colour comes from the channels disagreeing. Writing the mean as one sine times an envelope made this predictable before looking at the surface.
- **Limitations:**
  - The flat-ring measure uses a ±0.02 band, so it never reaches zero, and it depends on Δ.
  - The arm count has to be an integer to keep the angle term continuous, so it cannot be varied smoothly.
- **Open question:** a luminance-weighted height (e.g. `rgb2gray`) would not cancel completely, and I have not tested how much of the flat ring would remain.

## AI Assistance Record

### Tools and Scope

**Claude (Anthropic)**, 2–6 November 2026, model Claude Opus 5.5 (some turns Claude Sonnet 5.5).
- **How the work was split:** Claude gave me the spiral idea, and i wrote the spiral script myself in PyCharm. The main collaboration began when i shared my script and Claude gave feedback on what was missing for the assignment.
- **Chat mode:** the spiral idea, line-by-line explanations, a review, feedback and clean-up of my code, two alternative designs that I rejected, the flat-ring derivation and the check that tests it.
- **Agent mode** on my PC through the Claude desktop app, 4-6 November 2026. Claude:
  - cloned the repository with GitHub Desktop
  - wrote cleaned up version of `pattern_generator.py` into it
  - assistance for the Δ study and the finer-grid check
  - ran the script to regenerate `images/`
  - drafted this README

  Commits were made in GitHub Desktop only after I approved them.
- **Affected parts:** `pattern_generator.py` (layout, checks, story figure, study and finer-grid block), all figures in `images/`, and `README.md`.

### Selected Interactions

**1. The starting point (2 November, chat).**
- **Request:** I asked for ideas for the assignment, and i gave Claude the assigment so that it could later tell me what was missing in my own work.
My message was:"I have to make an assignment similar to this one. Make me another pattern here." I attached a screenshot of a course wave example.
- **Response:** the idea of a spiral: a wave that depends on both the distance and the angle to the centre, using polar coordinates with `np.arctan2` and a seeded number of arms.
- **Contribution:** the spiral idea, credited in the Development Record.
- **Decision:** I wrote the spiral script myself in PyCharm (`spiral_pattern.py`: on grey spiral with random arm count and a clipped radial fade), and later developed it into my own composition. Where my skills were not enough, I asked Claude for feedback (see interaction 2). I gave each channel its own ring count, replaced the fade with Gaussian, added the calm zone, and used the mean of the channels as the height (see *Meaningful revision*).
- **Check and learning:** Before changing it, I asked: "now i want you to explain me every single line and what they do". The explanation covered `meshgrid`, the radius, `arctan2` and the `0.5 + 0.5 * sin` rescaling to [0, 1].

**2. Review of my version (4 November, chat).** This is where the main collaboration started: I asked for feedback on the parts where my own skills were not enough.
- **Request:** "Jeg havde faktisk haft arbejdet på den her. Er det noget der ville kunne bruges, og fortælle en historie ud fra" ("I had actually been working on this. Can it be used, and can it tell a story?"), followed by "hvordan" ("how") and "Følg de tidligere uploaded dokumenter mht. opsætning" ("follow the uploaded documents for the setup").
- **Response excerpt (translated from Danish):** "The mean of the three channels can be written as sin(θ) · (1 + 2·cos(2π·Δ·r)) / 3 … zero at r = 1/(3Δ) ≈ 0.33. Your 3D surface should therefore become flat exactly where the colours are strongest."
- **Contribution:** Claude first gave feedback on what my script was missing for the brief. In `pattern_generator.py`, Claude:
  - removed the duplicated `compose` and its swapped call `compose(y, x, delta)`
  - moved the calculations into the starter's sections 1–8 without `def`
  - printed the realized phase and arm count
  - added the flat-ring check (end of section 5) and the story figure (Figure 2)

  Only the version after these changes was committed (`245178c`).
- **Decision:** I accepted the restructuring and kept my own fields, parameter values and height mapping.
- **Check:** I expected much less variation near r = 1/3 than further in. The check printed 0.024 against 0.324, and panel 4 of Figure 2 shows the grey ring.

**3. Finishing the submission (4 November, agent).**
- **Request:** "Take controll of my pc. I want you to help commenting the code i did i PyCharm and make the README.md and Python Code more visualy nice. DO NOT change anything in the code, if there is any bugs or things that doesnt make sense, tell me so i can change it and get the understanding.
- **Contribution:** Claude:
  - helped with the block *Parameter study and finer-grid check* (Δ = 0.5, 1, 2 and N = 401)
  - ran the script, which produced Figures 4 and 5 and the numbers in the tables above
  - drafted this README

  The checks were written and executed by the agent.
- **Decision:** Earlier the same day, Claude had also proposed two other compositions, a chromatic lens and an aurora scene. I rejected both and kept the spiral I made, because its colour effect comes from the interaction of the channels and can be predicted and checked. I also kept Δ = 1 as the selected value.

## References

- ACD E26 lecture L05, *Manipulate data structures with NumPy*: radial wave fields, two wave centres, RGB checks, `plot_surface` with face colours, saving figures.
- ACD E26 lecture L03, *Iteration and debugging in Python*: loops, `zip` and `enumerate`.
- `BRIEF.md`, partial NumPy examples: Gaussian influence, distance field, coordinate setup, corner check.
- NumPy documentation, [`numpy.arctan2`](https://numpy.org/doc/stable/reference/generated/numpy.arctan2.html).
- Matplotlib documentation, [`Axes3D.plot_surface`](https://matplotlib.org/stable/api/_as_gen/mpl_toolkits.mplot3d.axes3d.Axes3D.plot_surface.html).
- Wikipedia, [Beat (acoustics)](https://en.wikipedia.org/wiki/Beat_(acoustics)): the beat analogy for slightly different frequencies.
- Wikipedia, [List of trigonometric identities](https://en.wikipedia.org/wiki/List_of_trigonometric_identities): sum-to-product identity used for the height.
- Claude (Anthropic): AI assistance as described in the [AI Assistance Record](#ai-assistance-record).
