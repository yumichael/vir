"""Presets shared by the cycle video play notebooks."""

from math import inf
from pathlib import Path

from vir.systems.grid_trees.cycle_video import (
    CyclePathSpec,
    CycleTreeSpec,
    NamedImageSpec,
)

# Cycle and image presets
_FULL_TREE_SIZE = 2048
_FULL_TREE_SHAPE = (_FULL_TREE_SIZE, _FULL_TREE_SIZE)
_FULL_TREE_CENTER = (_FULL_TREE_SIZE // 2, _FULL_TREE_SIZE // 2)

handdrawn_squares_specs = CycleTreeSpec(
    name="Hand-drawn squares",
    tree_shape=_FULL_TREE_SHAPE,
    p=inf,
    starts_count=100,
    previous_count=5,
    # cloudy=1.0,
    cloudy0=0.67,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=0,
)

handdrawn_squares_1024_specs: CycleTreeSpec = {**handdrawn_squares_specs, 'tree_shape': (1024, 1024)}

og_lollipops_5_specs = CycleTreeSpec(
    name="OG lollipops 5",
    tree_shape=_FULL_TREE_SHAPE,
    p=2.0,
    starts_count=100,
    previous_count=10,
    cloudy=0.2,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=5,
)

og_lollipops_173_specs = CycleTreeSpec(
    name="OG lollipops 173",
    tree_shape=_FULL_TREE_SHAPE,
    p=2.0,
    starts_count=100,
    previous_count=10,
    cloudy=0.2,
    force_grow=0.001,
    # original_start=True,
    # initial_behavior='average',
    seed=173,
)

cyclone_specs = CycleTreeSpec(
    name="Cyclone",
    tree_shape=_FULL_TREE_SHAPE,
    seed=137,
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=2,
    cloudy=1.0,
    force_grow=10.0,
    spiral_factor=10.0,
)

cyclone2_specs = CycleTreeSpec(
    name="Cyclone2",
    tree_shape=_FULL_TREE_SHAPE,
    seed=137,
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=2,
    cloudy=1.0,
    force_grow=0.0,
    spiral_factor=10.0,
)

vortex01_specs = CycleTreeSpec(
    name="Vortex 0.1",
    tree_shape=_FULL_TREE_SHAPE,
    seed=137,
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=20,
    cloudy=0.5,
    force_grow=0.0,
    spiral_factor=0.1,
)

vortex04_specs = CycleTreeSpec(
    name="Vortex 0.4",
    tree_shape=_FULL_TREE_SHAPE,
    seed=137,
    select_priority=-1,
    invert_distance_diffs=False,
    p='radial',
    starts_count=1,
    previous_count=20,
    cloudy=0.5,
    force_grow=0.0,
    spiral_factor=0.4,
)

magic_spiral_specs = CyclePathSpec(
    name="Magic Spiral",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/copies of the best/radial/4096x4096 @cycle_moore(seed=0137,select_priority=-1,invert_distance_diffs=False,p='radial',starts_count=1,previous_count=2,cloudy=1.0,force_grow=10.0,spiral_factor=10.0).png"
    ),
    require_cycle=True,
)

magic_spiral_2_specs = CyclePathSpec(
    name="Magic Spiral 2",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/copies of the best/radial/s0237 @cycle_moore(seed=0237,select_priority=-1,invert_distance_diffs=False,p='radial',starts_count=25,previous_count=10,cloudy=10.0,force_grow=10.0,radial_spiral=10.0,original_start=True,initial_behavior='average').png"
    ),
    require_cycle=True,
)

really_og_lollipops_specs = CyclePathSpec(
    name="Really OG Lollipops",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/copies of the best/og geometric shapes/old moore(seed=0123, p=2.0, starts_count=100, previous_count=10, cloudy=0.2, force_grow=0.001, original_start=True, initial_behavior=average).png"
    ),
    require_cycle=True,
)

square_zoom_specs = CycleTreeSpec(
    name="Square Zoom",
    tree_shape=_FULL_TREE_SHAPE,
    p=inf,
    previous_count=2,
    # original_start=True,
    # initial_behavior='average',
    origins=[_FULL_TREE_CENTER],
    seed=0,
)

circle_zoom_10_specs = CycleTreeSpec(
    name="Circle Zoom 10",
    tree_shape=_FULL_TREE_SHAPE,
    p=2.0,
    previous_count=10,
    # original_start=True,
    # initial_behavior='average',
    origins=[_FULL_TREE_CENTER],
    seed=0,
)

circle_zoom_100_specs = CycleTreeSpec(
    name="Circle Zoom 100",
    tree_shape=_FULL_TREE_SHAPE,
    p=2.0,
    previous_count=100,
    # original_start=True,
    # initial_behavior='average',
    origins=[_FULL_TREE_CENTER],
    seed=0,
)

circle_zoom_1000_specs = CycleTreeSpec(
    name="Circle Zoom 1000",
    tree_shape=_FULL_TREE_SHAPE,
    p=2.0,
    previous_count=1000,
    # original_start=True,
    # initial_behavior='average',
    origins=[_FULL_TREE_CENTER],
    seed=0,
)

tile_walk_specs = CyclePathSpec(
    name="Tile Walk",
    moore_seed=0,
    path=Path(
        "~/gdrive/archive/art/vir output/(mosaic_shape=(32,32),detailed_shape=(128,128),tiles='squares',order='walk',p=inf,force_grow=0.1,cloudy=0.1,starts_count=1000,previous_count=1,select_priority=0,seed=0002)/(mosaic_shape=(32,32),detailed_shape=(128,128),tiles='squares',order='walk',p=inf,force_grow=0.1,cloudy=0.1,starts_count=1000,previous_count=1,select_priority=0,seed=0002)cycle_moore.png"
    ),
)

hairy_stone_blocks_specs = CyclePathSpec(
    name='Hairy Stone Blocks',
    path="~/gdrive/archive/art/grid_trees output/moore_systematic1/third iteration, publish/full sized search corner and further explorations/starts_count=25/[textured stone blocks] with cycle/publish copies/[textured stone blocks] 0019-i0013-s0121 @cycle_moore(seed=0121, p=0.5, starts_count=25, previous_count=5, cloudy=0.2, force_grow=0.0, original_start=True, initial_behavior='average').png",
)

nebula_specs = NamedImageSpec(
    name="Nebula",
    path=Path(
        "~/gdrive/archive/art/vir output/old rainbow smoke mainly... before fixing growth order bug (set go=-1 to repro)/choice copies/(z=(4096,4096),a=0,o='ok_`B',q=0,cd=2,g='f',ss=[(2048,2048)],cj=1e-09,x=0)0m37.6s.png"
    ),
)

bismuth_specs = NamedImageSpec(
    name="Bismuth",
    path=Path("~/gdrive/archive/art/ai generated/Gemini_Generated_Image_4r4qbq4r4qbq4r4q.2.png"),
)

dabest_specs = NamedImageSpec(
    name="Dabest",
    path=Path("~/gdrive/mac/art/raytrace/demo/dabest.bmp"),
)

atrium_specs = NamedImageSpec(
    name="Atrium",
    path=Path("~/gdrive/archive/art/ai generated/Gemini_Generated_Image_z0dufzz0dufzz0du.2.png"),
)

handdrawn_squares_image_specs = NamedImageSpec(
    name="Handdrawn Squares Image",
    path=Path(
        "~/gdrive/archive/art/vir output/old rainbow smoke mainly... before fixing growth order bug (set go=-1 to repro)/2026-04-18 new repo migration/2048x2048(p=inf,starts_count=100,previous_count=5,cloudy0=0.67,force_grow=0.001,seed=0000)cycle_moore.png"
    ),
)

otherworldly_leaf_specs = NamedImageSpec(
    name="Otherworldly Leaf",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/classic growth/great copies/linear dimension growths/(z=(4096,4096),a=0,o='ok_a',q=1,g='f',fcp=inf,ss=[(2048,2048)],x=0)3m2.6s.png"
    ),
)

chroma_star_0_specs = NamedImageSpec(
    name="Chroma Star 0",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/classic growth/great copies/saturation stars/(z=(4096,4096),a=0,o='_c~',q=1,g='f',fcp=inf,ss=[(2048,2048)],cj=1e-07,x=1)2m11.2s.png"
    ),
)

chroma_star_1_specs = NamedImageSpec(
    name="Chroma Star 1",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/classic growth/great copies/saturation stars/(z=(4096,4096),a=0,o='_`C~',q=1,g='f',fcp=inf,ss=[(2048,2048)],cj=1e-07,x=0)2m39.3s.png"
    ),
)

ok_lightness_0_specs = NamedImageSpec(
    name="OK Lightness 0",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/classic growth/2026-01-04 still manual naming/4096x4096(algorithm='minimum_neighbor_ordered_colors',color_order='ok_l~',colorspace='oklab',connectivity='eight',frontier_choice_power=inf,starts=[(2048,2048)],color_jitter=1e-7,seed=0).png"
    ),
)

blurry_patches_specs = NamedImageSpec(
    name="Blurry Patches",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/classic growth/2026-01-04 still manual naming/4096x4096(algorithm='minimum_neighbor_ordered_colors',color_order='~',colorspace='oklab',connectivity='knight_5_2',frontier_choice_power=inf,starts_count=25,color_jitter=1e-7,seed=0).png"
    ),
)

otherworldly_flower_specs = NamedImageSpec(
    name="Otherworldly Flower",
    path=Path(
        "~/gdrive/archive/art/grid_trees output/classic growth/2026-01-04 still manual naming/4096x4096(algorithm='minimum_neighbor_ordered_colors',color_order='ok_a~',colorspace='oklab',connectivity='knight',frontier_choice_power=inf,starts=[(2048,2048)],color_jitter=1e-7,seed=0).png"
    ),
)

atrium_image = Path('~/gdrive/archive/art/ai generated/Gemini_Generated_Image_z0dufzz0dufzz0du.jpeg')
forest_image = Path('~/gdrive/archive/art/ai generated/Gemini_Generated_Image_c2rmllc2rmllc2rm.jpeg')
