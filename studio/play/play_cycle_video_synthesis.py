# ---
# jupyter:
#   jupytext:
#     text_representation:
#       extension: .py
#       format_name: percent
#       format_version: '1.3'
#       jupytext_version: 1.19.6
#   kernelspec:
#     display_name: vir (3.15.x)
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Cycle video synthesis
#
# Replace the demo references with paths or images of the same size. Integers are pixel steps. Fractions of a traversal can be signed. A cycle may be Moore (the default), a grid-tree spec, or a saved all-RGB traversal.

# %%
from vir.studio import *

from vir.systems.grid_trees.cycle_video.notebook import (
    cycle_demo_references,
    report_cycle_progress,
    save_cycle_synthesis,
    view_cycle_references,
    view_cycle_synthesis,
)
from vir.systems.grid_trees.cycle_video import (
    CycleTransition,
    CycleTreeSpec,
    Resolution,
    VideoSettings,
    prepare_multi_cycle,
    prepare_single_cycle,
    synthesize_cycle_image,
)

# %%
size = 1024
handdrawn_squares_params = CycleTreeSpec(
    name="Hand-drawn squares",
    tree_shape=(size, size),
    p=np.inf,
    starts_count=100,
    previous_count=5,
    # cloudy=1.0,
    cloudy0=0.67,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=0,
)

# %%
atrium_image = Path('~/gdrive/archive/art/ai generated/Gemini_Generated_Image_z0dufzz0dufzz0du.jpeg')
forest_image = Path('~/gdrive/archive/art/ai generated/Gemini_Generated_Image_c2rmllc2rmllc2rm.jpeg')

# %%
# references = cycle_demo_references()
references = [atrium_image, forest_image]

# %% [markdown]
# Single-cycle offsets are absolute. Multi-cycle displacements are relative. Set `single_cycle = False` to try the multi-cycle examples.

# %%
single_cycle = True
if single_cycle:
    animation = prepare_single_cycle(references)  # offsets=[0, 0.25, 0.65]
else:
    tree = CycleTreeSpec(seed=2, p='radial')
    transitions = [CycleTransition(None, 0.25), CycleTransition(tree, -0.23)]  # Optional duration and easing_exponent
    animation = prepare_multi_cycle(references, transitions, closure='retrace')  # Or omit closure to end open
    # animation = prepare_multi_cycle(references, transitions, closure='orbits', closing=CycleTransition(tree, 0.23))
    # animation = prepare_multi_cycle(references, transitions, closure='perceptual', closing=CycleTransition(None, 0.25))

view_cycle_references(animation)

# %%
result = synthesize_cycle_image(
    animation,
    strategy='multiscale',  # 'average' uses native resolution, 'single_scale' uses one level
    resolutions=[
        Resolution((256, 256)),
        Resolution((128, 128)),
        Resolution((64, 64)),
        Resolution((32, 32)),
        Resolution(weight=1),
    ],
    # reference_weights=[1, 1, 1],
    # match_histograms=True,
    # closure_weight=0.5,  # Perceptual closure
    # closure_resolutions=[Resolution((32, 32)), Resolution(weight=0.25)],
    max_iterations=60,
    tolerance=0.08,
    progress=report_cycle_progress,
)

# %%
view_cycle_synthesis(animation, result, preview_resolution=(32, 32))

# %%
settings = VideoSettings(
    fps=60,
    frame_count=512,
    codec="hevc",
    pixel_format=None,
    quality=None,
    easing_exponent=6,
)
output = '~/gdrive/archive/art/vir output/cycle video synthesis/atrium | forest > (Moore) B'
if output:
    print(save_cycle_synthesis(animation, result, output, settings, global_easing=False))

# %%
