# Lattice interference AI prompts and notes

Look at this picture [redacted link to Arctic Circle picture; filename is `4096x4096(p='circular',scaling_function='log',scaling_factor=10000000.0,select_priority=0.5,connectivity='four',seed=0002)search_grayscale|cmr.arctic.png`]. Its filename encodes its parameterization for its generation as a grid trees algorithm output. It’s a moiré fractal, but I haven’t seen anything like this produced elsewhere before. Its center appears noisy, but the midrange looks beautiful, having both large structures and pixel-scale intricacies.

---

Has there been any work like this before… can you do a deeper search? Is this particular tree growth algorithm the only way to generate something that looks like this, or is there a simpler way? I thought this pattern only came about due to the high frequency of circles pattern? Can you give an example of another scalar field that could cover the entire picture with a good-looking region? And also, the intricate interactions I think are the best looking part of this fractal… but those occur at the pixel grid level, and probably as a result their scale is at at such a small pixel size level that they’re not particularly noticeable at this resolution without zooming in. But higher resolution is usually better… I don’t know how to bring these intricate details to a higher scale.

---

I actually already investigated the first. Some of these works are recorded in my public shaders on Shadertoy under the account mmmbot. It looks interesting but everything looks too smooth, and there are no intricate patterns, only grids that smoothly go down in scale into noise.

---

Can you make a website to render this recursive construction using GPU for me?

---

For now let’s talk about symmetry. I don’t like how everything we have here now is all rotationally symmetric. I want something with less symmetry but still look intricate, like the Mandelbrot set or Julia sets or other conventional fractals.

---

Also what can I do to make the colors more interesting? For the implementations so far the coloring is just 1d.

---

...

Let's extend the recursive interference web app some more. I want a big extension to the existing app using the suggestions you came up with throughout this chat. This should be a sizeable PR that I want you to spend a considerable amount of time on.

I don't want features where I need to spend effort coming up with formulas to get some results. This is a fast-turnover visual-feedback based experiment, so make sure all options are just choices or if there are formula-based parameters make sure they come with presets.

---

For the some of the settings with invert, i.e. the color settings, as I understand, that is just like, taking the plain version of the color mapping, then inverting it right? It would be nice if, for the palette and tone mapping both, if inverting was an extra independent option. I don't know if this usage will cause redundancy between the two settings; it's up to you to make it work nicely. Can you make a PR for this?

---

Some of the discretized dropdowns really have their underlying values make sense in continuous or 1-by-1 integer ranges. Can you make all of them sliders, possibly with numerical input fields with up and down arrow buttons, as you see fit? I'm finding myself wishing for more fine-grained choices in curating some renders. Make a new PR.

---

I am really thinking of showing off these pictures in maximal quality. I want to upscale the resolution. But I am finding for some or possibly all of these renders when I change the resolution the picture content itself changes. Are any of my favorite settings compatible with content-preserving resolution change?

---

...

Ok, make a PR to do integer-multiple exports. You can leave connected-component coloring alone (it usually doesn't look good anyway), stopping the user from changing the export resolution if it's selected.
