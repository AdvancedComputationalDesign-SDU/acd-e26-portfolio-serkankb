# Serkan Kerim Bagci — ACD-E26 Portfolio

[Open my portfolio website][portfolio-site]

[portfolio-site]: https://advancedcomputationaldesign-sdu.github.io/acd-e26-portfolio-serkankb/

## Overview

This portfolio documents my four assignments in Advanced Computational Design at SDU, autumn 2026. They all follow the same pattern: a small geometric rule written in Python, a prediction, and a controlled comparison of the results.

A1 and A2 are plain Python scripts. A3 and A4 are Grasshopper definitions for Rhino 8 with Python 3 components. The last assignment builds on the two before it: the branching from A2 and the panelized surface from A3 come together in one canopy.

## Assignments

### [A1: Parametric RGB Composition and 3D Surfaces](A1/)

<img src="A1/images/story_steps.png" alt="Four steps of the A1 spiral: fade and calm zone, one spiral, three ring counts as RGB, and the mean height" width="720">

Red, green and blue draw the same spiral, but count its rings at slightly different rates: 11, 12 and 13. Near the centre they agree, and the image is white, grey and black. Further out they drift apart and the colours appear. When the three channels are averaged into a height, the spiral almost disappears in a ring at r ≈ 0.33, exactly where the colours are strongest.

### [A2: Exploring Fractals through Recursive Geometric Patterns](A2/)

<img src="A2/images/a_and_b.png" alt="The A2 column with both influences on. Orange dots are the roof supports, the red zone is the doorway" width="600">

A column grows from the floor and branches recursively. One influence pulls the branches toward three roof supports. The other rejects every branch that enters a doorway. I expected the two effects to simply add up, but they got in each other's way: the path to the right support crosses the corner of the doorway, so that support is never reached.

### [A3: Adaptive Surface Panelization](A3/)

<img src="A3/images/grid1x1_pass16.png" alt="The final A3 layout with 36 panels, coloured by the gap between panel and surface" width="460">

A curved NURBS surface is covered with quad panels. After each pass, the code measures how far every panel sits from the surface and adds one grid line through the strip with the highest misfit score. Starting from a single quad gave the better result: 36 panels with a largest gap of 0.069, against 40 panels and 0.095 when starting from a 3 × 2 grid.

### [A4: Parametric Structural Canopy](A4/)

<img src="A4/images/canopy_A_one_per_corner.png" alt="The A4 canopy: a wave-shaped roof on four branching supports" width="720">

A wave-shaped roof stands on four branching supports that end exactly on panel corners. Each branch is an object that aims for the nearest free corner. With at most one branch per corner, the supports reach 45 different corners. Without that limit, they bunch up on only 9.

## About the Reports

Each assignment has two pages: the course brief, and my project documentation with the method, results, Development Record, sources and AI Assistance Record. Commit IDs in the reports refer to my separate repository for each assignment, `acd-e26-a1-serkankb` to `acd-e26-a4-serkankb`.

## Use of AI

I used Claude (Anthropic) in all four assignments and GitHub Copilot autocomplete in A2. The AI Assistance Record in each report describes what it was used for.

Claude (model Claude Opus 5.5) also assembled this portfolio on 19 December 2026, as an agent on my PC. It copied my reports, code and figures from the four assignment repositories, set up the site, and wrote the text on this page from my reports. It made these changes to the reports:

- **A1:** corrected two sentences about the commit history.
- **A3:** added a download link for the Grasshopper file, made the table of every pass show on the website, and fixed the reference links.
- **A4:** added a download link for the Grasshopper file, and fixed the reference links.
