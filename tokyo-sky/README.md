# 🌅 Tokyo Summer Sky — 2010

A production-quality Three.js scene rendering a nostalgic Tokyo summer sunset sky,
evoking the warm, melancholic feeling of a 2008–2012 summer evening.

No buildings, no skyline. Only sky, clouds, haze, sun, and a few distant birds.

---

## 🚀 Quick Start

```bash
# Serve from this folder (no build step required)
python3 -m http.server 4174 --bind 0.0.0.0
# Then open:
#   http://localhost:4174
```

**Requirements:** A modern browser with WebGL2 support (Chrome, Firefox, Safari 15+).  
No npm install, no bundler. Uses CDN import maps for Three.js.

---

## 🗂 File Structure

```
tokyo-sky/
├── index.html                   # Entry point — fullscreen canvas + loading overlay
└── src/
    ├── config.js                # 🔧 All tuning constants live here
    ├── main.js                  # 🎬 Scene orchestration & animation loop
    ├── postProcessing.js        # ✨ EffectComposer setup (Bloom + Grade + Vignette)
    ├── debugGui.js              # 🛠 Optional lil-gui debug panel (?debug=1)
    ├── shaders/
    │   ├── skyShader.js         # ☀️ Atmospheric sky + sun disk (Rayleigh/Mie)
    │   └── cloudShader.js       # ☁️ Layered FBM procedural cloud system
    └── systems/
        └── birdSystem.js        # 🐦 Billboard bird silhouettes with flap shader
```

---

## 🎨 What's in the Scene

### Sky Shader (`skyShader.js`)
Custom GLSL atmospheric sunset sky — **no textures, no cubemaps**:
- Smooth 4-zone gradient: amber horizon → peach mid → dusty rose → lavender zenith
- Rayleigh + Henyey-Greenstein Mie scattering approximation
- Analytic sun disk with soft edges + large bloom-friendly halo
- Exponential horizon haze with forward-scatter luminous glow
- Anti-banding dithering

### Cloud System (`cloudShader.js`)
Three layered semi-volumetric cloud shells at different altitudes:

| Layer | Altitude | Character |
|-------|----------|-----------|
| A (low) | ~12% sky | Large summer cumulus masses |
| B (mid) | ~26% sky | Scattered & wispy broken fields |
| C (high) | ~52% sky | Thin elongated cirrus streaks |

Each layer uses:
- **Domain-warped FBM** (billow + gradient octaves) for natural cloud shapes
- **Worley noise** for edge erosion and breakup
- **Sun-direction lighting**: warm orange lit edges, mauve-lavender shadow interiors
- **Silver lining** boost on cloud edges facing the sun
- **Parallax depth** differences between layers
- **Slow independent drift** — no obvious looping

### Birds (`birdSystem.js`)
- 9 flock birds + 3 solo wanderers
- **Procedural wing-flap GLSL** — draws a sinusoidal "M" silhouette shape per frame
- Curved flight paths with subtle height variation
- Each bird has unique: flap phase, speed, size, orbit radius

### Post-Processing (`postProcessing.js`)
- **UnrealBloomPass** — soft sun glow + luminous horizon edges
- **Custom ShaderPass** — vignette + film grain + ACESFilmic color grade + warm shadow tint

---

## 🎛 Debug Mode

Open with `?debug=1` to get a live GUI panel:

```
http://localhost:4174/?debug=1
```

Tune everything in real time:
- Sun intensity, size, haze, scatter
- Per-layer cloud coverage, density, speed, silver lining
- Bloom strength & radius
- Vignette, grain, saturation, contrast

---

## 🔧 Quick Tuning Guide (`config.js`)

| What to change | Parameter |
|----------------|-----------|
| Sun position   | `sky.sunElevation` (0=horizon, 1=zenith), `sky.sunAzimuth` |
| Sky mood       | `sky.horizonColor`, `sky.midColor`, `sky.upperMidColor`, `sky.skyTopColor` |
| More/less cloud| `clouds.layerA.coverage`, `.layerB.coverage`, `.layerC.coverage` |
| Cloud motion   | `clouds.layerA.speed`, `.layerB.speed`, `.layerC.speed` |
| Bloom          | `postprocess.bloomStrength`, `.bloomRadius` |
| Birds          | `birds.flockCount`, `birds.soloCount`, `birds.flapSpeed` |

---

## 🎭 Emotional Target

> Late summer vacation. Warm evening air. Quiet reflection.  
> Looking up at the Tokyo sky. The sun is almost setting.  
> Clouds drift slowly. A few birds cross the air.  
> The warmth of the day is still present.  
> Nothing dramatic happens. The beauty is in the ordinariness.

---

*Built with Three.js r164 · Custom GLSL shaders · No build tools required*
