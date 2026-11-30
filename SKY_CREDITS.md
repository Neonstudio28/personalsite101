# The sky: sources and how it is made

The balcony's sky is the real sky over Tokyo at **04:58 JST on 4 April 2027**: civil
blue hour, with the Sun 5.4° below the horizon. At that moment a 10% waning crescent
Moon is 13.4° up in the east and Venus (magnitude −3.9) is 10.2° up just below it. The
morning was chosen by projecting every crescent morning from November 2026 to 2029 into
the balcony view and keeping one where the Moon falls on open sky, not behind the
apartment buildings. From the balcony the crescent sits above the rooftops and Venus
peeks out from behind them. Everything is baked by `work/bake_sky.mjs` into
`balcony_output/sky/` and drawn by `balcony_output/living_sky.js`.

| Part | Source | Licence |
| --- | --- | --- |
| Atmosphere (twilight colour) | [wwwtyro/glsl-atmosphere](https://github.com/wwwtyro/glsl-atmosphere): single Rayleigh + Mie scattering, ported to JavaScript and baked once | Unlicense (public domain) |
| Star field | NASA Scientific Visualization Studio, [Deep Star Maps 2020](https://svs.gsfc.nasa.gov/4851) (`starmap_2020_4k.exr`): an all-sky image in J2000 celestial coordinates built from star catalogues, Milky Way included | NASA imagery, public domain |
| Star check / fallback | Yale Bright Star Catalogue, 5th ed., as JSON from [brettonw/YaleBrightStarCatalog](https://github.com/brettonw/YaleBrightStarCatalog) (`bsc5-short.json`). Used to verify the NASA map lines up, and as the star map when no EXR is given | MIT (the JSON); the catalogue itself is public astronomical data |
| Moon surface | NASA Scientific Visualization Studio, [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720) colour map `lroc_color_poles_1k.jpg` (LRO) | NASA imagery, public domain |
| Sun, Moon, planet and star positions | [astronomy-engine](https://github.com/cosinekitty/astronomy) (used only when baking) | MIT |

## What was added to the atmosphere model

The original shader is a daytime sky model. For twilight the bake adds:

- **The Earth's shadow.** Air that the Sun cannot reach gets no direct light. The
  original lights every sample, which is wrong once the Sun is below the horizon.
- **Ozone absorption** (Chappuis band, coefficients from Hillaire 2020). This keeps the
  twilight zenith blue.
- **A multiple-scattering fill**, five times the single-scattered zenith light, so the
  shadowed sky is blue rather than black or ozone-purple.

The result is stored as a 256 × 128 half-float image. Rows are spaced so most of them
sit near the horizon.

## In the shader

- **Stars** come from NASA's photographic star map. Each texel of a 4096 × 2048 scene
  map is turned back into right ascension and declination for this moment over Tokyo,
  then sampled from the NASA map. The positions were checked against the catalogue,
  and every bright star lands on its catalogue position. The map's stretched diffuse
  glow is split off, and the Milky Way is mixed back in at 35%. Stars are dimmed by
  airmass and twinkle more near the horizon. Stored as a 1 MB JPEG (quality 92,
  full-resolution colour).
- **Realism note:** real Tokyo at blue hour shows only a handful of bright stars.
  Twilight and light pollution hide the rest and the Milky Way. They are shown here
  deliberately, in their true positions.
- **Shooting stars**: sporadic meteors every 18–55 s, placed in the sky in front of the
  camera, 6–18° long and under a second in flight. They sit behind clouds and buildings.
  `?meteors=off` disables them, and they are off for visitors who prefer reduced motion.
- **Venus and Mercury** are drawn as points at their real brightness.
- **The Moon** is a sphere textured with the LRO map. It is lit from the true Sun
  direction (Lommel-Seeliger), oriented to the real celestial north, and shows
  earthshine on its dark side. It is drawn **2.4× its true size**, as a telephoto photo
  shows it, because at true size a thin crescent is only a pixel or two wide.
  `?moonScale=1` shows the true size.
- **City glow**: a warm haze low on every horizon.
- **Clouds** keep the existing volumetric model. Before sunrise they sit in the Earth's
  shadow, so they get no direct sun, only sky light and warm street light from below.
  The cover is thinned to scattered clouds.

## Changing it

- `?sky=painted` shows the earlier hand-painted gradient for comparison.
- `?clouds=off` removes the clouds, and `?clearing=0.1` gives more cloud.
- To bake another morning, run:

  ```sh
  node work/bake_sky.mjs bsc5-short.json lroc_color_poles_1k.jpg balcony_output/sky YYYY-MM-DD -6
  ```

  Set `STARMAP_EXR=/path/starmap_2020_4k.exr` to use the NASA star field; without it,
  the catalogue stars are splatted instead. Other real crescent mornings whose Moon lands
  on open sky in the balcony view include 2027-02-03, 2028-02-22 and 2029-03-12.
