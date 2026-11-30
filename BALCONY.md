# Cozy Tokyo balcony

## Current website: original Blender railway + balcony

The live `index.html` loads both original assets:

- `balcony_output/cozy_tokyo_balcony_rebuilt_cat_web.glb` — the balcony, furniture,
  plants and lights, with the new cat built from scratch and a 240 mm deep rail.
- `balcony_output/railway_neighborhood_animated.glb` — the exact evaluated railway
  collection from `balcony_output/balcony_with_living_railway.blend`, with its
  original placement. Nine apartment buildings, three ten-car train consists,
  tracks, service street, utility infrastructure and skyline are exported meshes.

There is no JavaScript replacement neighborhood. Geometry is batched by material
and animated parent, without remodeling or changing its scale or position. The
railway file contains 300 mesh batches, 1,670,688 triangles and one 180-second
animation clip with 76 tracks baked from the saved Blender F-curves and drivers.
The 25 suspended cable meshes use displacement coefficients derived from their
original curve drivers. The exported street lamp and material-emission drivers
are sampled in the viewer too. Browser lighting approximates the Blender lights;
it is not a Cycles render.

The page opens on the balcony camera. **At the railing** uses the lookout camera
from the combined Blender file. **Pause scene** and the timeline slider control
all motion. The three compressed days retain the Blender timetable. Optional URL
parameters `?frame=900&paused=1` open a specific frame for inspection.

Serve this folder with `python3 -m http.server 4173` and open
`http://localhost:4173/`. To rebuild the railway web assets from the saved scene:

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --python work/export_neighborhood.py
/Applications/Blender.app/Contents/MacOS/Blender --background balcony_output/balcony_with_living_railway.blend --python work/bake_web_motion.py
/Applications/Blender.app/Contents/MacOS/Blender --background --threads 1 balcony_output/balcony_with_living_railway.blend --python work/validate_web_export.py
```

These export commands do not save over the source `.blend`. Reports are in
`balcony_output/railway_web_report.json`, `railway_animation_report.json` and
`railway_web_validation.json`. The animation GLB includes the SHA-256 fingerprint
of its source `.blend`. Blender needs normal local GPU access at startup on this
Mac; launching it within a restrictive sandbox caused a Metal startup failure.

## Ambient sound

Positional, scene-driven audio lives in `balcony_output/world_audio.js` (assets in
`balcony_output/audio/`, sources and licenses in `AUDIO_CREDITS.md`, rebuild with
`work/build_audio.py`). Trains, crossing bells, airliners, the cat, the cup, the wind
chimes, leaves and crickets each sound from the object they belong to and follow what
it is doing. It starts on the first click in the viewer; the **Sound** button toggles it
and `?sound=off` starts muted.

## Original balcony notes

### Current cat revision (17 September) — Animated Sitting Cat

`balcony_output/reference_sitting_cat.blend` is the standalone, editable cat with
five studio cameras (`01_hero`, `02_front`, `03_side`, `04_rear`, `05_top`).
It integrates the animated black cat (`an_animated_cat.glb`) scaled to ~0.58 m domestic
cat height, oriented at 220° to face the balcony camera with front paws resting squarely
on the cedar railing deck, and playing the 144-frame (6-second) grooming loop (`Take 001`).

- Standalone authoring: `balcony_output/reference_sitting_cat.blend`
- Combined authoring: `balcony_output/balcony_with_living_railway_sitting_cat.blend`
- Web asset: `balcony_output/animated_cat_sitting_on_rail.glb` (clean glTF with embedded animation)
- Web viewer: `index.html` loads this asset into `catMixer` and syncs with the timeline.

### Previous cat revision (13 September)

`balcony_output/sleeping_cat_rebuilt.blend` is the standalone, editable cat with
seven studio cameras. `work/rebuild_sleeping_cat.py` builds it from scratch;
it never loads an old cat mesh. The torso uses nine deliberate cross-section
loops, with a broad rib cage, indented waist, fuller pelvis and flat contacts.
The checked dimensions are 0.627 m overall length, 0.196 m head width, 0.266 m
maximum torso width, 0.204 m torso height and 0.360 m tail length. At least 91.6%
of every torso cross-section sits over the 0.24 m rail. Only one foreleg/paw and
the tail descend below rail-top Z=0. The cat export contains 1,042 triangles.

The website loads this cat directly from Blender and adds **Cat close-up**.
`cat-reference-review.html` compares all seven studio views against the two
user-supplied reference sheets. The full combined authoring scene is
`balcony_output/balcony_with_living_railway_rebuilt_cat.blend`; the balcony-only
authoring copy is `cozy_tokyo_balcony_rebuilt_cat.blend`. Prior versions remain
available. The railway GLB retains the original source fingerprint; its sampled
poses at frames 34, 900, 1660 and 2900 were unchanged by cat integration.

Rebuild and export:

```sh
/Applications/Blender.app/Contents/MacOS/Blender --background --threads 4 --python work/rebuild_sleeping_cat.py
/Applications/Blender.app/Contents/MacOS/Blender --background --threads 4 --python work/integrate_rebuilt_cat.py
```

The following notes describe the earlier v3 balcony.

Open `balcony_output/cozy_tokyo_balcony_v3.blend` in Blender. The active hero camera
frames the coffee table, two low-poly beanbags, plants, and sleeping calico cat
against a modeled Japanese city at dusk.

- **Layout workspace:** editable geometry, organized into 12 named collections.
- **Rendering workspace:** packed final still image.
- **Alternate camera:** a wider architectural view that shows the elevated balcony.
- **Floor elevation:** the balcony is 9.6 metres above street level, with three
  lower floors modeled underneath it.
- **Textures:** downloaded CC0 wood, fabric, and concrete images from Poly Haven,
  plus the supplied sunset sky, packed into the `.blend`; source links are in
  `TEXTURE_CREDITS.md`. The v3 pass adds seven procedural hand-painted detail
  maps (leaf veins, terracotta speckle, soil mulch, plaster stucco, ceramic
  glaze, fur streaks, paper fibre) so no hero material is a flat solid color.
- **Style:** flat-shaded meshes, folded ribbed low-poly leaves with real UVs,
  denser canopies, angular upholstery, faceted cat, and low-sided ceramics.
  No photographic backdrop.

Final image: `balcony_output/cozy_tokyo_balcony_v3.png` (1500 × 1200, dusk).
Midday variant: `balcony_output/cozy_tokyo_balcony_noon.png` (1500 × 1200),
rendered from `cozy_tokyo_balcony_noon.blend` via `render_noon.py` — steep sun,
killed lanterns, washed-out emissives, hidden sunset plane. The dusk v3 blend
is the untouched source; the web GLB is identical for both. The live viewer is
back to the dusk lantern mood with a pink-horizon sky, matching the reference
framing (free-cam orbit, opens on the hero angle).

Website asset: `balcony_output/cozy_tokyo_balcony_web.glb` (2.5 MB, Draco
compressed, 38 material-batched meshes, 38,926 triangles, 10 embedded images).
Four roof festoon swags (44 honey bulbs total) span the pergola, each cable
end landed on a slim iron pole with hook arm + finial; the viewer
adds two warm point lights to match.
The coffee table has a deep walnut apron under the top so it reads solid
from the side (`table_and_rebalance.py`, which also rebalanced lantern
hotspots down ~20% and lifted the world floor).
The front-left corner holds a lush broad-leaf plant (`calm_plant.py`) with green
petioles and a stone pot on a dark saucer.

To recreate the scene, run the installed Blender executable with
`--background --factory-startup --python refine_balcony.py`, then
`--background --factory-startup --python enhance_balcony_aaa.py` for the v3
AAA texture/foliage pass. The downloaded textures
must be present in `balcony_output/textures/`. Add `-- --preview` for a smaller test
render (v1 only). The builders run in their own processes and write only their scene outputs.

The Blender session that was open before this scene was loaded was preserved as
`balcony_output/previous_blender_session.blend`.
