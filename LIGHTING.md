# 06:00 blue-hour balcony lighting and volumetric clouds

Lighting/atmosphere revision of the existing web scene. Original balcony and
neighborhood models, geometry detail and source image textures are preserved.
The previous flat cloud shells are replaced with a bounded 3D cloud volume in
the sky shader. The Blender and GLB source assets remain unchanged. Subsequent
requested additions are runtime-only: seven palm-side apartments, train interiors,
commuters and distributed carriage lighting (see below).

## Current art direction

- Cool early-morning directional key/fill, with exposure 0.90.
- Blue/lavender hemisphere irradiance with soft ground bounce restores
  foreground foliage, cloth, laptop, table and railing shadow detail.
- Every practical/neighborhood point light is retained. Their power and color
  are balanced; overlapping apartment spill is reduced substantially.
- Window and lamp emissive response is capped. Animated Blender emission tracks
  use the same grade, preventing playback from undoing the lighting correction.
- Practical flicker is slower and reduced to approximately 1.5 percent maximum.
- Richer blue sky with a restrained peach dawn halo. Sky/clouds are composed
  scene-linearly, then use the renderer's tone mapping and output conversion once.
  This is art-directed 06:00 blue hour, not a date-specific solar simulation.
- Keep the existing 2048px balcony shadow map with a four-comparison bilinear
  soft filter. The distant outdoor fill stays lit but no longer renders another
  full-scene shadow map. Nearby cast shadows still update each rendered frame.
- Subtle authored contact approximation under the table and at the wall/floor
  affects indirect diffuse/specular only, at no more than 20% attenuation.
  This is not full geometric or screen-space AO. No AO texture was present in
  the inspected balcony/plants/neighborhood assets; no extra AO render pass,
  framebuffer, or decorative contact-shadow mesh is created.

`balcony_output/cinematic_lighting.js` centralizes the grade. Existing wind and
finite-light optimization shader hooks are chained and preserved. GPU cable
deformation uses the same original Blender wave coefficients without per-frame
CPU position-buffer uploads; the model vertex count and animation timing remain
unchanged. Wind bounds are padded to preserve conservative frustum culling.

## Volumetric cloud implementation

`balcony_output/dawn_clouds.js` supplies deterministic, three-dimensional density
and Beer-Lambert integration. It uses Three.js r160/WebGL2 in the existing
renderer; no renderer migration or second full-scene render is required.

- Authored weather/vertical profile establishes mass; broad shape and detail
  only erode it. A single 1.3/0.35 m/s X/Z wind advects every frequency together.
- Bounded 180–500 m altitude slab, 6.5 km maximum ray length; spatial fade from
  4.5–6.5 km avoids a hard distant cloud edge. Slab intersection handles upward,
  downward and horizontal rays. Opaque foreground depth masks sky/clouds.
- Full-current-grid march only in exposed sky: 32 primary steps, two local sun
  samples per occupied step. No temporal reconstruction/history, precipitation,
  ground cloud-shadow product, extra framebuffer, or receiver shadow pass.
- 64³ R8 periodic noise, appearance-only average mips and explicit footprint
  filtering: 299,593 bytes including mips. Average mips are not occupancy bounds.
- Dimensionless density, extinction 0.022/m, normalized HG phase g=0.30.
  A 120 m local sun march approximates self-shadowing. The sky-bounce fit and
  pre-attenuated RGB dawn irradiance 2.2 are authored scene-linear units, not
  calibrated real-world photometry or a full multiple-scattering solve.
- The sky module owns the static light recipe/direction (revision dawn-v1),
  sampled every update in the shared metre-scale world frame. There is no
  separately applied atmosphere attenuation or stale cached light product.
- Early exit at transmittance below .005 bounds remaining cloud-source radiance
  below .006. No occupied cells are skipped via an unproven density majorant.
- Noise, materials and geometry have an explicit disposal path.

Repeatable QA controls:

- Normal: `/?paused=1&frame=34&cloudTime=0`
- Higher-quality reference: `/?paused=1&frame=34&cloudTime=0&clouds=reference`
  (96 primary / 8 local sun steps; the same resolved density bandwidth).
- Negative control: `/?paused=1&frame=34&cloudTime=0&clouds=off`
  (zero cloud radiance, unit transmittance, identical sky/output lighting path).

`paused=1` fixes the railway only; cat, wind and steam still animate. `cloudTime`
is a fixed cloud timestamp for comparisons; omit it for normal cloud drift.
Cloud drift also respects the browser's reduced-motion preference.

## Checks

- `node work/test_cinematic_lighting.mjs`
- `node work/test_render_performance.mjs`
- `node work/test_dawn_clouds.mjs`: deterministic noise/mips, homogeneous-slab
  step invariance, zero-extinction limit, phase normalization/forward direction,
  bounded support, density erosion, advection cadence and composition ownership.
- CPU production/reference comparison across 144 rays, six elevations, twelve
  azimuths and two wind times: maximum transmittance error 0.0162 and maximum
  scene-linear RGB radiance error 0.00982 (gates 0.05 and 0.04 respectively).
  This is a numerical implementation check, not a GPU transport measurement.
- Inline module and edited JS module syntax checks; `git diff --check`.
- Browser checks of the balcony, coffee and cat views, runtime errors and frame
  diagnostics. A strict 60 FPS minimum on arbitrary hardware is not guaranteed.

Previous pre-cloud high-DPI animated balcony check (pixel ratio 1.5, 240-frame rolling
window): median 32.8ms, p95 42.7ms, p99 46.8ms. This does **not** meet the
earlier strict 60 FPS minimum. No shader/runtime errors were reported, and
the cat, steam and train animation were verified visually. Do not substitute
the earlier paused-railway 60 FPS result for this full-animation measurement.

`PERFORMANCE.md` contains historical pre-grade benchmarks; those measurements
must not be treated as benchmarks of this newer lighting/shadow configuration.

### Dawn cloud comparison (2026-09-20)

Historical measurement before the apartment/interior/passenger additions below.

Codex in-app browser, 1030 × 643 CSS-pixel canvas, pixel ratio 1.5, fixed railway
frame 34 with cat/wind/steam still moving. One scene tab, 240-frame rolling samples:

| Cloud path | Median | p95 | p99 | Draw calls | Triangles |
| --- | ---: | ---: | ---: | ---: | ---: |
| Off control | 16.7 ms | 18.6 ms | 18.7 ms | 634 | 1,861,207 |
| Normal 32 / 2 | 16.7 ms | 18.6 ms | 18.8 ms | 634 | 1,861,207 |
| Reference 96 / 8 | 22.0 ms | 25.2 ms | 26.5 ms | 634 | 1,861,207 |

Normal/reference screenshots were visually consistent; the off control removed
clouds while retaining the same scene lighting and blue sky. All three rendered
without reported shader/runtime errors. These are wall-clock frame intervals,
not isolated GPU timers; equal medians at the refresh cap do not prove zero cloud
cost. Normal rendering is near 60 FPS median here, but the p95 does not satisfy
a strict 60 FPS minimum, and this is not an arbitrary-device guarantee.

References: [Three.js r160 shadow sampling](https://github.com/mrdoob/three.js/blob/r160/src/renderers/shaders/ShaderChunk/shadowmap_pars_fragment.glsl.js),
[hemisphere lighting](https://threejs.org/docs/pages/HemisphereLight.html),
[3D noise texture](https://threejs.org/docs/pages/Data3DTexture.html),
[r160 WebGL texture upload/mips](https://github.com/mrdoob/three.js/blob/r160/src/renderers/webgl/WebGLTextures.js).

## Palm-side apartments and populated trains

- Seven reference-led narrow apartments extend the original row on the palm
  side (world X 31.2–74.28 m). Sixty owned modules compile to 16 material batches
  and 45,450 triangles. Existing nine buildings remain intact.
- Recessed balconies, sills, AC units, pipes, plants, shopfront signs, roof tanks
  and antennas are actual geometry. Reused concrete imagery has reflectance
  normalization and metre-scaled UVs; masonry is not emissive.
- Every one of the 30 train carriages has a floor, ceiling, benches, poles,
  hand straps and two continuous luminous ceiling diffusers. Read-only topology
  inspection locates authored shells/windows. Private material shaders open
  the solid backing beneath the original glazing; source mesh buffers and GLBs
  are not rewritten. Original non-glass emissive animation is mirrored to clones.
- Five steady inverse-square ceiling lights span **each** carriage, including
  its ends: 150 physical source lights, intensity 10, 9 m finite support, warm
  neutral color. No flicker or railway-time gating. Light distributions overlap;
  this is even practical illumination, not mathematically constant irradiance.
- Six low-poly commuters per carriage: four seated, two standing, 180 total.
  Fixed closed faceted clothing/head/limb pieces are compiled once per train,
  supported by the authored floor/seats, and inherit the original train motion.
  No walking, individual skeletal animation or continuous-skin claim is made.
  This follows the procedural-character skill's stable pose/identity and batch
  ownership guidance within the existing WebGL pipeline; no renderer migration.
- Per train, interior plus passenger geometry totals 96,332 triangles in seven
  draw batches. Passengers add only one material batch per train, with no
  per-frame geometry uploads. Train-owned cleanup restores source materials and
  releases new meshes, clones, lights and aperture textures.
- A 24-slot direct-light pool excludes only sources whose entire finite sphere
  lies outside the camera frustum. All 150 source objects remain in their
  carriages. The pool copies physical power/color/world position without
  approximation; overflow uses all sources, never a nearest-N truncation.
  Both shader variants prewarm before playback. Shadowing sources bypass this
  direct-only optimization. No new point-light shadow passes are introduced.
- Grain is a pointer-transparent monochrome compositor overlay, not another
  full-scene render. Its slider is 0–40%, default 15%, with a visible percentage
  and accessible value text. Zero means off; reduced motion disables jitter.
  The absent-URL-parameter bug that previously forced the default to zero is fixed.

QA controls: `?view=apartments&architecture=flat`, `?view=train&paused=1&frame=34`,
`&trainLights=off`, `&trainLightPool=off`, `&grain=0`. The QA views do not change
normal portfolio camera presets. `frame=54` shifts the green service 10 m from
frame 34; the cabin lights and people inherit that same motion.

Additional tests: `node work/test_neighborhood_train.mjs` and
`node work/test_grain.mjs`. These validate owned footprints/modules, read-only
topology, exact aperture lookup edges, supported passenger placements, full-length
constant-output light spacing, conservative pool policy/fallback/disposal, grain
defaults/input and accessibility readouts. Browser inspection additionally checks
actual shader compilation, readable interiors/commuters and moving light spill.

### Current feature-complete runtime checks (2026-09-20)

In-app browser, 1030 × 643 CSS-pixel canvas, DPR 1.5, 240-frame rolling samples:

| View | Grain | Median | p95 | p99 | Draw calls | Triangles |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Train close-up, frame 34 | Off | 16.7 ms | 17.4 ms | 17.6 ms | 152 | 1,174,243 |
| Full balcony, frame 34 | 15% | 34.1 ms | 38.5 ms | 39.4 ms | 663 | 2,101,715 |
| Same balcony | Off | 33.8 ms | 37.0 ms | 37.8 ms | 663 | 2,101,715 |

These are whole-frame wall-clock measurements, not isolated GPU timings. The
full balcony still does **not** meet the requested 60 FPS minimum. Grain is not
the main bottleneck in this comparison. No model, texture, visible light or
resolution reduction was used to inflate these results. Browser diagnostics
confirmed 150 source lights, 180 commuters, all 30 furnished carriages and no
reported shader/runtime errors. The grain slider was exercised at Off and 40%,
including keyboard Home; default 15% was confirmed on a URL with no grain option.

## Connected palm-side street revision

`balcony_output/palm_street_life.js` extends the authored asphalt from X=46 m to
120 m without changing its height (-9.495 m) or width (Z=-34.46 to -31.32 m).
Continuous paving fills the gap to the new façades and continues beyond them,
with raised curbs, edge paint, paving joints and five supported street lamps.
The additional static street/fixture geometry is 1,800 triangles in five batches.

Seven entrance lights, ten occupied-floor sources and five street lamps add 22
warm, finite-range inverse-square point sources. Three moving car spotlights
produce actual forward headlight illumination. These do not cast new shadow
maps; the existing blue-hour fill, balcony shadows and source textures remain.
The emitted window/lamp surfaces are distinct from the physical light sources.

Three additional kei cars and eight additional walkers reuse original geometry
and materials. Cars follow the existing two lanes; people stay on the extended
sidewalk. Root positions are sampled analytically from `sceneSeconds`, after the
source animation mixer. Walker child poses copy the original animated limbs;
the original actors and their clips are untouched. The 36-second vehicle period
divides the existing 180-second timeline, and walkers repeat every 180 seconds.
Route wrapping happens at the district margins; this is authored ambient traffic,
not a collision-aware traffic simulator. No extra animation loop or clock exists.

The train/street point-light pool covers all 172 point sources with a fixed
48-slot pool and a full-source overflow fallback. This skips only finite
light support outside the current view, never a visible light contribution.
Car headlight spots remain independent. Earlier performance tables above are
historical and do not include this extension; no new 60 FPS claim is made.

`node work/test_palm_street.mjs` checks the road against the GLB accessor bounds,
sidewalk height, route bounds, 30/60/120/240 Hz sampling parity, finite inputs
and loop closure. Light-pool tests cover stable slot counts and full-source overflow.
QA view: `?view=street&paused=1&frame=34&grain=0`; append `&streetLights=off`
for the matched lighting negative control. Source GLB/Blender files are unchanged.

### September 21 continuation

The tier measurements below describe the earlier implementation, superseded by
the intermittent-freeze correction below.

Shared light ancestors now refresh once per pool update instead of recursively
refreshing the same train and scene for every cabin lamp. The visited set is
rebuilt each frame, preserving moving/reparented light transforms. Tests cover
one refresh per shared ancestor per frame and prewarming every shader tier.
No geometry, textures, lights, resolution or shadow quality were reduced.

Live IAB verification at frame 34, grain off, DPR 1.5: the street view with the
32-slot tier measured a 16.7 ms median / 17.2 ms p95 across 240 samples, with
134 draw calls and 1,139,823 triangles. The full balcony measured 18.9 ms median /
20.4 ms p95, 742 calls and 2,107,827 triangles. These are view-specific samples,
not a minimum-60-FPS guarantee. A 40-slot experiment was rejected after a slower
sample; the full-view 48-slot tier is retained. Source actors also passed a live
timeline seek from frame 34 to 154, with the first car advancing 22.5 metres.
The final 24-slot street tier subsequently measured 16.7 ms median / 17.4 ms p95,
with identical draw/triangle counts and no console errors. Normal playback was
restored with all lighting enabled and the default 15% grain.

### Intermittent-freeze correction

The earlier 16/24/32/48-slot scheme switched shader variants as moving lights
crossed view boundaries. This was a plausible hitch source, not a conclusively
captured cause of the user's freeze. Normal playback now keeps 48 slots active;
unused slots retain the exact-zero shading guard. Overflow still restores every
source rather than dropping a visible light. Both modes are compiled and drawn
under the loading cover, with mesh culling temporarily disabled to exercise
off-camera variants. Culling is restored in a finally block, including failures.

The two changed module URLs are versioned to invalidate stale browser imports.
Metrics now retain lifetime visible-frame maximum, count of gaps over 100 ms,
last ten stalls with CPU times, and program count; hidden/offscreen gaps are
excluded. This prevents a short rolling sample from hiding an earlier freeze.
No source assets, lighting contributions, texture sizes or model detail changed.

Fresh-module IAB test: normal playback, seeks to frames 1800 and 3600, and
railing/balcony camera transitions retained 86 shader programs and recorded zero
visible-frame gaps over 100 ms (session maximum 78.3 ms), with no console errors.
The last rolling sample was 29.5 ms median / 42.4 ms p95, so this addresses
intermittent shader hitches, not a claim of locked 60 FPS. Long-session stability
and the overflow path still require broader device testing. All six regression
scripts, inline module syntax and git diff whitespace checks passed.

### Matching the extended street

The extension now contains seven cloned original street trees, seven parked
bicycles and four vending machines. GLTFLoader sanitizes Blender node names;
the tree lookup accepts the imported underscores. Tree meshes share their
original geometry/materials and inherit the original wind-pivot rotation.
A faceted fallback keeps the scene loadable if a future asset renames them.
Bicycle frames, wheels/spokes, handlebars, seats, pedals and stands, plus
vending cabinets, product rows, controls and collection trays, share eight
street material batches. The static street batch totals 20,732 triangles;
original tree geometry is separate and shared rather than duplicated in memory.

Existing entrance and room sources now reach 14/16 metres, with room spill
offset forward to broaden its footprint across the balcony fronts. Street lamps
reach 23 metres with a warmer neutral tint. There are still 22 extension point
lights and three car headlights. Exposure, source textures and source assets
are unchanged. Lighting layers organize camera visibility in this renderer;
the earlier explanation of per-object lighting exclusion was incorrect. The
visual mismatch was primarily source placement, range, density and reflectance.

The live browser confirmed all seven authored tree clones, seven bicycles and
four vending machines with no startup errors. The street close-up before the
final warm-balance adjustment measured 16.7 ms median / 17.6 ms p95 at DPR 1.5,
161 draw calls, with zero recorded gaps over 100 ms. This is view-specific, not
a full-scene 60 FPS guarantee. The wide QA view is `?view=district`; the server
for this continuation is `http://127.0.0.1:4176/`.

Final district overview with playback and 15% grain: 25.7 ms median / 29.6 ms
p95, 384 draw calls, 1,373,409 triangles, no console errors and zero recorded
gaps over 100 ms (maximum 63.2 ms in this sample session). This broader view
is about 39 FPS and remains below the requested 60 FPS target.
