# AI prompts and notes

Copy over the video-making feature for cycling the pixels of an image through a specified space-filling cycle of the pixel-grid graph from `~/gdrive/mac/art/rainbow_smoke/backups/2025-03-18 grid_trees simple save.ipynb`. Prepare a new play notebook as the user-facing interface. Make a new folder under `src/vir/systems/grid_trees` for the implementation. The user should get to be able to do these things:

1. Supply either an image file location or an image loaded in memory already.
2. Supply a grid trees specification to generate the spanning tree that defines a space-filling cycle in the image's pixel-grid graph.
   - Let the user conveniently supply just the grid trees specs that both define the all-RGB image and use the same space-filling cycle for the video.
3. Or let the space-filling cycle be defined by a standard Moore curve on the image's pixel-grid graph.
4. Generate the image.

Additionally:

- Allow the user to adjust video output qualities, like FPS and frame count.
- The video's acceleration/deceleration formula was manually adjusted to look good for the original video image dimensions. I'm not sure if it will look good for arbitrary dimensions. Also add acceleration/deceleration bias, with one end of the setting being equivalent to sampling linearly from the cycle shift states (so for $2^24$ pixels, if we had $2^12$ frames, we should see each frame recording each offset that is exactly $2^12$ moves away from the previous one, including at the wraparound).

---

Port the video-making feature for cyclically shifting the pixels of an image along a specified Hamiltonian cycle of its pixel-grid graph from `~/gdrive/mac/art/rainbow_smoke/backups/2025-03-18 grid_trees simple save.ipynb`.

Prepare a new play notebook as the user-facing interface, following the existing play notebook conventions. Make a new folder under `src/vir/systems/grid_trees` for the implementation. Reuse existing functionality in `vir` wherever applicable.

The user should be able to:

1. Supply either an image file path or an image already loaded in memory.
2. Supply grid-tree specifications to generate the spanning tree that defines a Hamiltonian cycle on the image's pixel-grid graph.
   - Infer the required tree dimensions from the image dimensions when applicable.
   - Conveniently supply just the grid-tree specifications to generate an all-RGB image and use the exact same spatial cycle for the video.
3. Alternatively, use a standard Moore curve as the Hamiltonian cycle on the image's pixel-grid graph.
4. Generate and save the video.

Additionally:

- Allow the user to configure video output settings, including FPS, frame count, and encoding quality.
- Validate image dimensions and grid-tree specifications against the requirements of the selected cycle construction.
- Preserve the native image dimensions when encoding the video.
- Stream frames directly to the video encoder, reusing memory where possible, rather than accumulating all frames in memory. Support full-resolution all-RGB images.
- Preserve the original video's acceleration/deceleration behavior as an available setting. Generalize the formula in terms of normalized video progress and cycle displacement, and expose its exponent as a user-configurable parameter. An exponent of 1 should correspond to linear sampling, and an exponent of 6 should correspond to the original notebook's easing behavior.
- Each video should represent one complete traversal of the cycle, including the transition from the last frame back to the first. For linear sampling, sample offsets `round(N * k / F)` for `k = 0, ..., F - 1`, modulo `N`, where `N` is the cycle length and `F` is the frame count. For example, with $2^{24}$ pixels and $2^{12}$ frames, consecutive frames should be exactly $2^{12}$ cycle steps apart, including at wraparound.
- Consider how the acceleration/deceleration behavior scales with different image dimensions and frame counts, particularly with respect to repeated frames near the beginning and end.
- Add tests for pixel permutations, cycle compatibility, frame offset sampling, and wraparound behavior.

---

Port the video-making feature for cyclically shifting the pixels of an image along a specified Hamiltonian cycle of its pixel-grid graph from `~/gdrive/mac/art/rainbow_smoke/backups/2025-03-18 grid_trees simple save.ipynb`.

Prepare a new play notebook as the user-facing interface, following the existing play notebook conventions. Make a new folder under `src/vir/systems/grid_trees` for the implementation. Reuse existing functionality in `vir` wherever applicable.

The user should be able to:

1. Supply either an image file path or an image already loaded in memory.
2. Supply grid-tree specifications to generate the spanning tree that defines a Hamiltonian cycle on the image's pixel-grid graph.
   - Infer the required tree dimensions from the image dimensions when applicable.
   - Conveniently supply just the grid-tree specifications to generate an all-RGB image and use the exact same spatial cycle for the video.
3. Alternatively, use a standard Moore curve as the Hamiltonian cycle on the image's pixel-grid graph.
4. Generate and save the video.

Additionally:

- Allow the user to configure video output settings, including FPS, frame count, codec, pixel format, and encoding quality. Support HEVC and ProRes 4444 for hardware-accelerated playback on Apple Silicon.
- Validate image dimensions and grid-tree specifications against the requirements of the selected cycle construction.
- Preserve the native image dimensions when encoding the video.
- Optimize video generation for full-resolution all-RGB images. Precompute and reuse the cycle indexing, use efficient NumPy/Numba operations for pixel shifting, and avoid unnecessary per-frame allocations, copies, and computations.
- Stream frames directly to the video encoder, reusing memory where possible, rather than accumulating all frames in memory. Support full-resolution all-RGB images.
- Preserve the original video's acceleration/deceleration behavior as an available setting. Generalize the formula in terms of normalized video progress and cycle displacement, and expose its exponent as a user-configurable parameter. An exponent of 1 should correspond to linear sampling, and an exponent of 6 should correspond to the original notebook's easing behavior.
- Each video should represent one complete traversal of the cycle, including the transition from the last frame back to the first. For linear sampling, sample offsets `round(N * k / F)` for `k = 0, ..., F - 1`, modulo `N`, where `N` is the cycle length and `F` is the frame count. For example, with $2^{24}$ pixels and $2^{12}$ frames, consecutive frames should be exactly $2^{12}$ cycle steps apart, including at wraparound.

---

Look at the play cycle video notebook and what it does. So far I've just been experimenting with running one image through the cycler, and if the image is not all RGB with the same cycle, it would have only one canonical offset where it looks like something understandable. My question is is there a way to, given a Hamiltonian cycle and a bunch of reference images of compatible dimensions, generate a combined image that looks as close as possible to each input image at particular rotations through the cycle?
