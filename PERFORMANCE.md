# Lighting-preserving performance pass

> Historical benchmark of the first optimization pass. The later user-requested
> lighting grade changes exposure, light powers/colors and shadow filtering.
> See `LIGHTING.md` for the current configuration; the tables below predate it.

No models, triangles, textures, lights, light intensities, shadow maps, or pixel
resolution settings were removed/reduced. Original Blender/GLB files are unchanged.

## Changes

- Specialize standard/physical material shaders to skip point-light evaluation
  only beyond each light's existing finite cutoff, where attenuation is exactly
  zero. Unlimited lights and all in-range contributions retain the original code.
  Existing wind shader hooks and cache keys are preserved.
- Render the infinite-depth opaque sky after opaque buildings, allowing depth
  rejection behind architecture. Transparent cloud/bird ordering is unchanged.
- Cache 501 static local transforms; preserve dynamic cat/railway hierarchies,
  lantern/vine pivots, bone/skinned mesh updates, and parent-child transforms.
- Skip unchanged cable buffer uploads while the railway is paused.
- Precompile materials before revealing the scene; suspend rendering/animation
  when hidden or more than 100px outside the viewport; avoid repeated label writes.
- Include Skytree in loading progress. Add bounded frame/CPU timing diagnostics.

## Verification

`node work/test_render_performance.mjs` tests shader guards, preserved wind hooks,
cache keys, unsupported-version handling, animation exclusions, and diagnostics.
Inline module and sky module syntax checks and `git diff --check` pass.

For a same-camera A/B comparison:

- Original shading: `/?perf=baseline&paused=1&frame=34`
- Optimized shading: `/?paused=1&frame=34`

`paused=1` fixes the railway frame; the original ambient/cat motion continues.
The baseline switch bypasses cutoff guards, sky ordering, transform caching,
cable-upload skipping, and offscreen suspension. Both paths include diagnostics
and shader warm-up, so this is steady-state rendering, not a loading benchmark.

Read `document.querySelector('canvas').dataset.performance` in the console.
Compare identical viewport sizes and reported pixel ratios. Allow at least 240
frames after loading/resizing; run one scene tab at a time. Frame intervals include
browser scheduling/GPU backpressure and are not isolated GPU timer measurements.

Initial narrow preview A/B (pixel ratio 1.5, fixed railway frame 34):

| Metric | Baseline | Optimized |
| --- | ---: | ---: |
| Median frame interval | 46.0 ms | 16.7 ms |
| 95th percentile frame interval | 52.2 ms | 16.8 ms |
| Draw calls | 410 | 410 |
| Rendered triangles | 1,576,714 | 1,576,714 |

Desktop A/B (1440 x 1000 viewport, pixel ratio 1, fixed railway frame 34):

| Metric | Baseline | Optimized |
| --- | ---: | ---: |
| Median frame interval | 99.1 ms | 22.3 ms |
| 95th percentile frame interval | 139.4 ms | 26.2 ms |
| Draw calls | 640 | 640 |
| Rendered triangles | 1,997,107 | 1,997,107 |

The approximate median rates are 10 to 45 FPS on desktop and 22 to 60 FPS
in the narrow preview. CPU submission itself was not improved in these samples
(desktop median 3.6 to 7.5 ms); the gain is in total frame cadence, consistent
with avoiding redundant fragment-shader work, not reducing draw calls.

Visual checks preserved the balcony lighting and verified animated cat, coffee
steam, and moving-train playback. No browser shader/runtime errors were reported.
These are local-preview observations, not an FPS guarantee for every device.
Asset downloads are still approximately 63.4 MB; this pass targets frame lag,
not model compression or first-load transfer size.

Implementation references: [Three.js r160 lighting chunk](https://github.com/mrdoob/three.js/blob/r160/src/renderers/shaders/ShaderChunk/lights_fragment_begin.glsl.js),
[static local matrices](https://threejs.org/docs/pages/Object3D.html),
[shader warm-up](https://threejs.org/docs/pages/WebGLRenderer.html).

## Load-size pass (no visual change)

Goal: fewer bytes and earlier downloads, with the picture unchanged.

| Asset | Before | After |
| --- | ---: | ---: |
| `plants/balcony_plants.glb` | 32.1 MB | 18.1 MB |
| `animated_cat_sitting_on_rail.glb` | 5.2 MB | 3.1 MB |
| Total of the six GLBs the page loads | ~63 MB | ~47 MB |

- `plants/balcony_plants.glb` was the only large asset still carrying uncompressed
  geometry. It is now Draco-compressed with `sequential` encoding at 16-bit positions,
  14-bit normals and 14-bit UVs. Measured against the original: all 482,440 vertices
  matched, identical triangle count, largest position error 0.13 mm, largest normal
  error 0.04 degrees, largest UV error 1.6e-4; all 26 textures pixel-identical; node
  names, transforms and material values identical.
- The cat GLB stored the same 2048x2048 texture twice; it is stored once now
  (pixel-identical). Materials and slots are unchanged (both are base-colour/sRGB).
- Files that were already Draco-compressed (balcony, railway, Skytree) are untouched:
  re-encoding would add a second round of quantisation.
- `work/optimize_glb.mjs` reproduces this. The asset URLs carry new `?v=` values.
- `index.html`: `preconnect` to unpkg/gstatic, `modulepreload` for the Three.js
  modules, and `preload` for the six GLBs so downloads start before the module graph
  is parsed (checked: every GLB is still requested exactly once). The below-the-fold
  hero image is `loading="lazy"` so it no longer competes with the scene.
- `vercel.json`: week-long caching with stale-while-revalidate for audio and textures.
- Audio engine: updates at 30 Hz and skips inaudible parameter changes, so automation
  timelines no longer grow every frame.

Scene content is unchanged: 300 meshes, 1,670,688 triangles, same 19 audio voices.
Not re-measured: frame rate (software GL in the sandbox is not representative).
