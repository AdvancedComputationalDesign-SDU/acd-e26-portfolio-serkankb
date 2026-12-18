"""Assignment 1: Parametric RGB Composition and 3D Surfaces.

One spiral, three slightly different ring counts. Red, green and blue start
in phase at the center and drift apart outwards, which gives colour bands.
A mathematical function can be written as sequential array calculations;
defining Python functions becomes a focus later in the course.
"""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

# 1. Representation: rows correspond to y; columns correspond to x.
# One size for both axes keeps the image square; equal coordinate spans keep
# the preview, saved pixels, and surface consistent in their x/y proportions.
# Change canvas_size for resolution studies while keeping domain_size fixed.
canvas_size = 201
domain_size = 1.0
x_coords = np.linspace(0, domain_size, canvas_size)
y_coords = np.linspace(0, domain_size, canvas_size)
x, y = np.meshgrid(x_coords, y_coords)

# 2. Seeded parameters can vary a continuous rule reproducibly.
seed = 7
rng = np.random.default_rng(seed)
phase = rng.uniform(0, 2 * np.pi)     # rotates the spiral
arms = int(rng.integers(3, 7))        # number of arms (3 to 6), a whole number
print("Phase:", phase, "Arms:", arms)

# 3. Two continuous components and a spiral, sampled at the x/y coordinates above.
rings = 12.0          # rings per unit distance (green)
delta = 1.0           # red has rings - delta, blue has rings + delta
fade_width = 0.35     # width of the Gaussian fade
calm_radius = 0.075   # size of the calm zone at the center
radius = np.sqrt((x - domain_size / 2)**2 + (y - domain_size / 2)**2)
angle = np.arctan2(y - domain_size / 2, x - domain_size / 2)
# Component 1: Gaussian fade, 1 at the center and smoothly darker outwards.
fade = np.exp(-radius**2 / (2 * fade_width**2))
# Component 2: calm zone, 0 at the center and smoothly towards 1.
# The angle is undefined at the center, so calm = 0 there keeps it continuous.
calm = 1 - np.exp(-(radius / calm_radius)**2)
# The angle jumps by 2*pi left of the center. Because arms is a whole number,
# the sine below does not change across that jump.

# 4. Square RGB has shape (canvas_size, canvas_size, 3).
# Each channel needs a deliberate, continuous spatial rule.
# Same spiral in every channel, but with a slightly different ring count.
field = []
for k in (rings - delta, rings, rings + delta):     # red, green, blue
    spiral = np.sin(2 * np.pi * k * radius + arms * angle + phase)
    field.append(fade * (0.5 + 0.5 * calm * spiral))  # always in [0, 1]
red = field[0]
green = field[1]
blue = field[2]
canvas_rgb = np.stack((red, green, blue), axis=-1)
# Check the representation before display. Choose any remapping deliberately.
if canvas_rgb.shape != (canvas_size, canvas_size, 3):
    raise ValueError("Square RGB must have shape (canvas_size, canvas_size, 3)")
if not np.isfinite(canvas_rgb).all():
    raise ValueError("RGB values must be finite")
rgb_min = canvas_rgb.min()
rgb_max = canvas_rgb.max()
print("RGB range:", rgb_min, rgb_max)
if rgb_min < 0.0 or rgb_max > 1.0:
    raise ValueError(
        "RGB values must be in [0, 1]. Inspect your fields and choose an "
        "explicit remapping, or document deliberate clipping before this check."
    )

# 5. Derive height continuously from this same composition.
# This mapping uses the mean of the three channels.
height_field = canvas_rgb.mean(axis=2)
height_label = "Mean intensity"
# None fits the height data. For comparisons, use one fixed (min, max) tuple
# that contains the heights of every variant, for example (0, 1).
height_limits = (0, 1)
# An average can cancel variation: R=F, G=1-F, B=0.5 has mean 0.5 everywhere.
# Here the mean of the three spirals is sin(theta) * (1 + 2 cos(2 pi delta r)) / 3,
# which is zero at r = 1 / (3 * delta). The surface goes flat in that ring,
# although the colours are strong there: colour is kept, height is lost.
if height_field.shape != x.shape:
    raise ValueError("Height must have the same shape as the coordinate arrays")
if not np.isfinite(height_field).all():
    raise ValueError("Height values must be finite; inspect your height mapping")
height_min = height_field.min()
height_max = height_field.max()
if height_limits is None:
    # Leave visible space around a flat surface as well as a varying one.
    padding = 0.05 * max(height_max - height_min, abs(height_min), abs(height_max), 1.0)
    height_limits = (height_min - padding, height_max + padding)
if (not np.isfinite(height_limits).all()
        or height_limits[0] >= height_limits[1]):
    raise ValueError("Height limits must be finite and ordered from low to high")
if height_min < height_limits[0] or height_max > height_limits[1]:
    raise ValueError("Height limits must contain all heights; widen the limits")
print("Coordinates / height:", x.shape, y.shape, height_field.shape)
print("Shape:", canvas_rgb.shape, "Range:", canvas_rgb.min(), canvas_rgb.max())
print("Height range:", height_min, height_max, "Display limits:", height_limits)
print("Seed:", seed)
# Check of the flat ring: height variation around 0.5 * fade, near the
# predicted radius and in a band further in.
variation = np.abs(height_field - 0.5 * fade)
flat_radius = 1 / (3 * delta)
near_ring = np.abs(radius - flat_radius) < 0.02
inner = (radius > 0.15) & (radius < 0.20)
print("Predicted flat radius:", flat_radius)
print("Height variation near it:", variation[near_ring].max(),
      "between r = 0.15 and 0.20:", variation[inner].max())

# 6. View the RGB samples with row 0 at the bottom, matching increasing y.
image_fig, image_ax = plt.subplots(figsize=(5, 5))
image_ax.imshow(canvas_rgb, origin="lower",
                extent=(0, domain_size, 0, domain_size), aspect="equal")
image_ax.set_title("One spiral, three ring counts")
image_ax.axis("off")
image_fig.tight_layout()

# Story steps for the report: the same composition built up one idea at a time.
story_fig, story_axs = plt.subplots(1, 4, figsize=(12, 3.4))
story_images = [fade * calm, green, canvas_rgb, height_field]
story_titles = ["1. Fade and calm zone", "2. One spiral (green)",
                "3. Three ring counts as RGB",
                "4. Mean height, flat at r = %.2f" % flat_radius]
for ax, image, title in zip(story_axs, story_images, story_titles):
    ax.imshow(image, cmap="gray", vmin=0, vmax=1, origin="lower",
              extent=(0, domain_size, 0, domain_size))
    ax.set_title(title)
    ax.axis("off")
story_fig.tight_layout()

# 7. Start with the full grid. A larger step can alias fine patterns into false
# broad ripples. Compare with the full grid before accepting a reduced view;
# also re-evaluate on a finer grid to check the field's original sampling.
# If reducing the view, select coordinates, heights, and colors identically.
sample_step = 1
plot_x = x[::sample_step, ::sample_step]
plot_y = y[::sample_step, ::sample_step]
plot_z = height_field[::sample_step, ::sample_step]
plot_rgb = canvas_rgb[::sample_step, ::sample_step]

surface_fig = plt.figure(figsize=(7, 5))
surface_ax = surface_fig.add_subplot(projection="3d")
surface_ax.plot_surface(plot_x, plot_y, plot_z, facecolors=plot_rgb,
                        rstride=1, cstride=1, shade=False, linewidth=0,
                        antialiased=False)
surface_ax.set(xlabel="x coordinate", ylabel="y coordinate",
               zlabel=height_label, zlim=height_limits)
# A shallow vertical display changes the appearance, not the stored heights.
# State this aspect ratio in your write-up; these heights have no physical units.
surface_ax.set_box_aspect((domain_size, domain_size, 0.4), zoom=0.85)
surface_fig.subplots_adjust(left=0.02, right=0.86, bottom=0.10, top=0.98)

# Parameter study and finer-grid check: the same rule is evaluated again for
# other delta values and on a finer grid. Seed, phase and arms stay fixed.
# 2 * canvas_size - 1 samples put the original samples at every second location.
variants = [(canvas_size, 0.5), (canvas_size, 1.0), (canvas_size, 2.0),
            (2 * canvas_size - 1, delta)]
variant_rgb = []
variant_height = []
for n, d in variants:
    v_coords = np.linspace(0, domain_size, n)
    vx, vy = np.meshgrid(v_coords, v_coords)
    v_radius = np.sqrt((vx - domain_size / 2)**2 + (vy - domain_size / 2)**2)
    v_angle = np.arctan2(vy - domain_size / 2, vx - domain_size / 2)
    v_fade = np.exp(-v_radius**2 / (2 * fade_width**2))
    v_calm = 1 - np.exp(-(v_radius / calm_radius)**2)
    v_field = []
    for k in (rings - d, rings, rings + d):
        v_spiral = np.sin(2 * np.pi * k * v_radius + arms * v_angle + phase)
        v_field.append(v_fade * (0.5 + 0.5 * v_calm * v_spiral))
    v_rgb = np.stack(v_field, axis=-1)
    v_height = v_rgb.mean(axis=2)
    variant_rgb.append(v_rgb)
    variant_height.append(v_height)
    # Height variation near the first predicted flat ring, r = 1 / (3 * d).
    v_near = np.abs(v_radius - 1 / (3 * d)) < 0.02
    v_variation = np.abs(v_height - 0.5 * v_fade)
    print(f"N = {n}, delta = {d}: flat ring at r = {1 / (3 * d):.3f},",
          f"height variation there {v_variation[v_near].max():.3f}")
# The delta = 1 variant must equal the main composition, and every second
# sample of the fine grid must equal the original samples.
print("Study variant equals main composition:", np.allclose(variant_rgb[1], canvas_rgb))
print("Fine grid vs original samples, max difference:",
      np.abs(variant_rgb[3][::2, ::2] - canvas_rgb).max())
# New fine samples halfway between two original rows, compared with the
# average of those two rows: a small value means the coarse grid misses little.
between_rows = variant_rgb[3][1::2, ::2]
row_average = 0.5 * (canvas_rgb[:-1] + canvas_rgb[1:])
print("New samples between original rows vs their average, max difference:",
      np.abs(between_rows - row_average).max())

# Three-value study: RGB on top, mean height below with the same limits (0, 1).
study_fig, study_axs = plt.subplots(2, 3, figsize=(10, 7))
for i in range(3):
    d = variants[i][1]
    study_axs[0, i].imshow(variant_rgb[i], origin="lower",
                           extent=(0, domain_size, 0, domain_size))
    study_axs[0, i].set_title(f"delta = {d}")
    study_axs[1, i].imshow(variant_height[i], cmap="gray", vmin=0, vmax=1,
                           origin="lower", extent=(0, domain_size, 0, domain_size))
    study_axs[1, i].set_title(f"Mean height, first flat ring r = {1 / (3 * d):.2f}",
                              fontsize=9)
for ax in study_axs.ravel():
    ax.axis("off")
study_fig.tight_layout()

# Finer-grid check: full view on top, the center (finest detail) below.
resolution_fig, resolution_axs = plt.subplots(2, 2, figsize=(7, 7.4))
resolution_images = [canvas_rgb, variant_rgb[3]]
for col in range(2):
    n = len(resolution_images[col])
    for row in range(2):
        resolution_axs[row, col].imshow(resolution_images[col], origin="lower",
                                        interpolation="nearest",
                                        extent=(0, domain_size, 0, domain_size))
        resolution_axs[row, col].axis("off")
    resolution_axs[0, col].set_title(f"N = {n}")
    resolution_axs[1, col].set_xlim(0.4, 0.6)
    resolution_axs[1, col].set_ylim(0.4, 0.6)
    resolution_axs[1, col].set_title(f"N = {n}, center 0.4 to 0.6")
resolution_fig.tight_layout()

# 8. Save both views beside this script. Later runs replace these two files.
# imsave saves RGB pixels; savefig saves the surface with its axes.
output_dir = Path(__file__).resolve().parent / "images"
output_dir.mkdir(exist_ok=True)
plt.imsave(output_dir / "my_pattern.png", canvas_rgb, origin="lower")
surface_fig.savefig(output_dir / "my_surface.png", dpi=180)
story_fig.savefig(output_dir / "story_steps.png", dpi=150)
study_fig.savefig(output_dir / "delta_study.png", dpi=150)
resolution_fig.savefig(output_dir / "resolution_check.png", dpi=150)
# Open both saved files and check that orientation and colors correspond.
plt.show()
plt.close(image_fig)
plt.close(surface_fig)
plt.close(story_fig)
plt.close(study_fig)
plt.close(resolution_fig)