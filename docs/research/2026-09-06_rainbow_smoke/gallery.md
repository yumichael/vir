# Full-resolution image gallery

Started September 8, 2026. The user requested full-resolution images for every unique completed research configuration, followed by creative exploration until 8 am Pacific on September 9. The gallery uses 24 random starting pixels in place of the research cohort's 25. Each configuration needs one image, so rendering chooses the fastest measured exact backend where available.

The destination is `/Users/michaelyu/Documents/archive/art/vir output/rainbow smoke research`. Its `highlights.html` presents a small selection of visually reviewed images; `index.html` is the complete searchable visual catalog. `catalog.json` lists completed configurations, and `settings/` records complete inputs, exact starting labels, backend, source hashes, image and paint hashes, and timing. Full images are 4096×4096 RGB PNGs with settings embedded in their metadata. Thumbnails support browsing. Identical input configurations or final image pixels share an existing image while retaining their settings records.

## Completed gallery

Rendering stopped at 7:50am Pacific on September 9, and final verification finished at 7:51am. The gallery contains **432 unique 4096×4096 PNGs covering 435 completed configurations**; three configurations share existing images. The PNGs occupy 10.52 GiB. All 82 researched configurations are present, along with 19 maximum counterparts, 153 custom-palette configurations, all 107 main allrgb explorations, 15 composed-start studies, and 59 extended-order configurations.

The saved collection covers all 26 custom palette families, 74 minimum-representative images, 81 maximum-representative images, and 16 configurations with composed starts across five layouts. `highlights.html` presents 56 visually reviewed selections, `overview.jpg` shows them together, and `preview.jpg` gives a compact introduction. The complete catalog retains every saved image.

Of the 618 planned candidates, 178 were unattempted when time ran out. Four optional cases exhausted their attempted backends: graphite minima with lightness bands, Prussian-linen maxima with a spiral order, vermilion-triangle maxima with hue bands, and poster-primary maxima with corner rankings. One extended Oklab hue-band case reached the overall cutoff. All are listed in the final audit; none belongs to the required researched set.

The final audit decoded and checked the recorded pixel hash of every PNG, checked dimensions, embedded settings, 24 distinct starts, and 38 source versions, and counted every RGB triplet once in one allrgb image per algorithm. The complete catalog's 432 image cards and the 56 selected cards have valid local links, and the catalog script passed its syntax check. A separate file inventory matched all 432 PNGs to the settings records. Both the renderer and finalizer exited. The destination's `audit.json` and `_run/finalization.json` retain the detailed results.

## Queue and selection

The queue contains 618 candidates in the following collections. Rendering starts with the researched configurations and maximum counterparts, then the first twelve custom-palette images and the composed-start examples. After the twelve main palettes have appeared with RGB minimum and maximum representatives, fifteen studies with strongly dominant background colors precede the remaining custom palettes, allrgb explorations, and extended orders. Sixteen late studies add six further palette families. The allrgb queue places the pixel-distance and frontier-choice variations before the lightness and chroma sweeps.

| Collection                | Candidates | Selection                                                                                                                                                                 |
| ------------------------- | ---------: | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Researched configurations |         82 | The 81 configurations in the full-resolution summary plus the earlier full-size descending-chroma sand-circles case. Select the fastest measured exact candidate.         |
| Maximum counterparts      |         19 | Change each researched algorithm-1 coordinate-minimum case to coordinate maximum.                                                                                         |
| Custom palettes           |        157 | Twenty-six palette families: the initial ramp/HSV palettes, weighted mixtures, grayscale, and sixteen late studies of lines, loops, poster colors, and pale colors.       |
| Allrgb explorations       |        107 | Nine algorithm/representative/coordinate combinations for eleven new or previously underrepresented orders, plus four frontier-choice and four pixel-distance variations. |
| Composed starts           |         15 | Five deliberate 24-point layouts, each paired with three chosen algorithm/palette combinations.                                                                           |
| Extended orders           |        238 | The remaining configurations from the earlier full-resolution plan, using expected fast backends.                                                                         |

The queue is larger than a guaranteed overnight workload. Rendering prioritizes the researched images, records every completed or failed attempt, retries eligible alternative backends, and stops by 7:50 am to reserve time for final review. A serial supervisor maintains an exclusive lock, keeps the Mac awake, samples a 16 GiB worker RSS limit, and gives each phase a hard time limit. It updates the catalog after each attempt. The destination's run records establish actual completion; this plan establishes selection intent.

## New palettes

Eight palettes sample a continuous RGB ramp through named color stops, then mix in 12% independent uniform RGB variation. This gives each ramp thickness in color space. Sampling is uniform along equally sized stop intervals; the stops are encoded in each case as hex RGB values.

| Palette          | Color direction                                                       |
| ---------------- | --------------------------------------------------------------------- |
| Copper verdigris | Dark blue-green, verdigris, pale green, parchment, copper, dark plum. |
| Aurora           | Midnight blue, indigo, violet, teal, green, pale yellow.              |
| Porcelain        | Ink blue, cobalt, blue-gray, pale ceramic, cream, coral.              |
| Ember ice        | Navy, blue, cyan, pale ivory, gold, red.                              |
| Orchid           | Deep violet, purple, magenta, lilac, blush, pale gold.                |
| Lichen           | Charcoal, muted green, olive, ochre, cream, terracotta.               |
| Ink gold         | Blue-black, slate, blue-gray, muted brass, gold, ivory.               |
| Rose quartz      | Plum, mauve, rose, blush, pale green-gray, muted teal.                |

Three further palettes sample continuous HSV volumes: electric islands combines cyan/blue-green hues with violet/magenta; tangerine lagoon combines orange/yellow with green-blue; ultraviolet uses a broad blue-to-purple hue interval. Each retains a substantial saturation and value range. Spectrum ribbon covers the hue circle while value oscillates three times around it, with independent variation in saturation and value. Conversion to RGB happens before the standard growth-coordinate conversion and jitter. Exact ranges and stop lists are in [make_gallery_cases.py](experiments/make_gallery_cases.py); generation uses [gallery_inputs.py](experiments/gallery_inputs.py).

Four weighted mixtures emphasize broad pale or dark regions. Indigo paper places 67% of its colors near warm paper, with navy, blue-gray, and copper accents; carbon signals places 66% near charcoal, with teal, pink, and gold; cinnabar paper places 68% near paper, with red, charcoal, and ochre; moonstone places 60% near pale gray, with blue, teal, and pink. Each component samples a continuous RGB cube by mixing its center with 5.5–7.5% uniform RGB variation. Selected indigo-paper and allrgb cases also use `a=0` with `fcp=0` or `fcp=-inf`: these choose uniformly among neighboring frontier pixels or prefer those with the fewest painted neighbors, respectively.

One full-size indigo-paper RGB/spiral algorithm-0 attempt reached Grid128's 360-second growth limit. The balanced-tree retry completed growth in 41.69 seconds. This single observation informed the choice of the balanced tree for the remaining indigo-paper `fcp=-inf` renders; those backend choices preserve the image parameters. The attempt ledger and `_run/plan_revisions.jsonl` retain the timeout and subsequent selection changes.

Three further mixtures explore a much stronger background-to-accent ratio. Cobalt paper uses 94% warm paper, 5% cobalt, and 1% red; night filaments uses 94% charcoal, 4.5% teal, and 1.5% pink; vermilion lacquer uses 93% red, 6% charcoal, and 1% ivory. Their RGB variation is 1.5–2%, keeping each color cloud compact. Each starts with three cases: shuffled Oklab algorithm 0, lightness-band RGB minima, and spiral-ordered Oklab maxima. Two further cases use algorithm 0 and maximum representatives in Oklab with twelve HSV angle bands, shuffled within each band and visited round-robin. These aim to spread the accent colors across more starting pixels. All fifteen cases start with the tight tree because the narrow, separated clouds can crowd grid buckets; each attempt has a four-minute growth limit and an alternative exact backend.

In the full-size algorithm-0 comparison, shuffle assigns 23 starts to the background color cloud and one to the first accent in all three palettes. The hue-band orders change those background/first-accent/second-accent counts to 8/8/8 for cobalt paper, 10/5/9 for night filaments, and 8/12/4 for vermilion lacquer. The 24 pixel locations remain identical within each pair, and the banded images show scattered accent shapes. The gallery's `_run/sparse_accent_start_colors.json` records the counts from actual saved PNG pixels at the starting labels.

Graphite samples continuous grayscale values from 0.025 to 0.98 through an HSV palette with zero saturation. Six cases use lightness bands, a spiral order, shuffle, or RGB waves across the three algorithms, including both minimum and maximum representatives. These use tree backends for the narrow color distribution.

The grayscale maximum/spiral and sand-circles/waves images produced diagonal striated fields, motivating sixteen late studies of narrower color sets. These use existing palette generators and three-minute growth limits. Most use a balanced or tight tree; the Prussian-linen maximum case starts with Octree128 because it completed the corresponding grayscale study.

| Late palette       | Construction                                                                                                      |
| ------------------ | ----------------------------------------------------------------------------------------------------------------- |
| Prussian linen     | A straight RGB line from dark blue to warm linen, with zero ramp width.                                           |
| Vermilion triangle | A closed RGB path from near-black through vermilion and ivory back to near-black, with zero ramp width.           |
| Spectral wire      | A closed path through red, yellow, green, cyan, blue, and magenta along six RGB-cube edges, with zero ramp width. |
| Poster primary     | Compact blue, red, yellow, and ivory clouds with weights 32/27/24/17% and 1% RGB variation.                       |
| Opal               | All HSV hues with saturation 0.02–0.24 and value 0.82–0.995.                                                      |
| Ultraviolet citrus | A narrow ramp through violet, orange, yellow, lime, and blue-gray, with 1.5% RGB variation.                       |

The first three sample continuous one-dimensional paths before the ordinary growth jitter. PNG quantization maps many samples on these paths to the same RGB triplet. These studies mostly use 24 random starts; spectral-wire sand circles pairs 24 HSV angle bands with a ring of 24 starts.

## New orders and starts

The custom cases reuse shuffle, eight interleaved Oklab population bands, and interleaved full corner rankings, alongside these new orders:

| Order                        | Definition                                                                                                             |
| ---------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| Spiral                       | Sort by `(OKLCH hue + turns × Oklab lightness) mod 1`; the initial cases use 2, 3, or 5 turns.                         |
| Lightness bands              | Sort by Oklab lightness, split into 24 nearly equal population bands, and round-robin their entries.                   |
| RGB waves                    | Sort by the sum over channels of `sin(2π × (frequency × channel + phase))`, with frequencies 2/3/5 and phases 0/⅓/⅔.   |
| Radial ripples               | Sort by Euclidean RGB distance from the cube center modulo 0.12.                                                       |
| Twelve/twenty-four hue bands | Extend the earlier angle/population band constructions to counts that divide 24, with ordered or shuffled band visits. |

Most images use 24 uniformly sampled distinct starting pixels. The selected arrangements also have 24 points: one ring, two concentric rings, a diagonal, a sunflower-like constellation, and four six-point islands. Placement order is preserved in each sidecar. The implementation uses normalized image coordinates so the same arrangement can be previewed at a smaller size.

Four sand-circles cases pair spiral or radial-ripple color order with Manhattan (`pd=1`) or Chebyshev (`pd=inf`) pixel distance. This changes which frontier pixel is closest to the chosen painted pixel; nearest-color matching remains Euclidean in RGB and uses the exact lattice backend.

## Reproduction

The scripts reuse the measured growth functions and nearest-neighbor implementations. Palette preparation captures the exact RGB bytes used by the production rendering path, while growth retains its selected RGB/Oklab floating-point coordinates and jitter. Small reference comparisons check paint and growth-generator state across algorithm 0, means, maxima, and sand circles; pilot PNGs check the complete preparation-to-save path.

Generate a fresh plan and run it against a fresh destination with a future deadline:

```sh
uv run python docs/research/2026-09-06_rainbow_smoke/experiments/make_gallery_cases.py /private/tmp/rainbow_gallery_cases.json
uv run python docs/research/2026-09-06_rainbow_smoke/experiments/run_gallery.py /private/tmp/rainbow_gallery_cases.json /path/to/gallery --deadline 'YYYY-MM-DDTHH:MM:SS+00:00'
```

[render_gallery.py](experiments/render_gallery.py) also renders a single manifest case and accepts `--size 512` for a pilot. Its image size must support the allrgb warmup and any requested lattice. [run_gallery.py](experiments/run_gallery.py) resumes from completed settings and its attempt ledger; `--catalog-only` rebuilds the catalog without rendering. The output's `sources/` preserves the gallery scripts alongside the explicit manifest, and `sources/by_hash/` preserves the exact source versions referenced by image settings.

The destination's `environment.json` records Python, platform, installed package versions, and configured worker thread limits. `sources/uv.lock` preserves the project dependency lockfile. Image settings retain hashes of the actual pixels and paint labels for checking a reproduction.

[audit_gallery.py](experiments/audit_gallery.py) checks saved PNG dimensions, embedded settings, decoded pixel hashes, source versions, start labels, and coverage against the completed full-resolution research summary. It also counts every RGB triplet in one allrgb image per algorithm and inspects the supervisor and most recent worker processes. Its `audit.json` lists missing researched images, unrendered planned variations, attempt outcomes, and creative coverage. Use `--partial --metadata-only` for a lightweight check during rendering; run it without those flags after rendering stops. Final review also inspects representative thumbnails and contact sheets across palettes, orders, and algorithms.

[finish_gallery.py](experiments/finish_gallery.py) waits on the verified supervisor process, keeps the Mac awake through final verification, and starts the full image audit after the renderer reaches its deadline or exhausts its queue. It rebuilds the catalog and selected-images page, checks their local link targets and image counts, and uses Node to check the catalog script's syntax. The destination's `_run/finalization.json` records the result. An unexpected supervisor exit requires investigation; successful verification leaves the artistic selection and overall completion decision for final review.

[curate_gallery.py](experiments/curate_gallery.py) builds `highlights.html` from the reviewed candidates in the destination's `_run/curation.json`. Its optional `selected_ids` list chooses and orders the final selection. Every selected card links to the original PNG and its settings; the complete catalog remains available from the same page.
