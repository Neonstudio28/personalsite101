/**
 * config.js — Updated for dramatic Tokyo sunset matching reference image
 * Deep amber-orange sky, dense volumetric clouds across the entire dome
 */

export const CONFIG = {

  // ─── Renderer ───────────────────────────────────────────────────────────────
  renderer: {
    pixelRatio: Math.min(window.devicePixelRatio, 2),
    antialias: true,
    powerPreference: 'high-performance',
    toneMappingExposure: 1.12,
  },

  // ─── Camera ──────────────────────────────────────────────────────────────────
  camera: {
    fov: 60,
    near: 0.1,
    far: 2000,
    position: [0, 0.5, 1],
    idleDriftAmplitude: 0.0012,
    idleDriftFrequency: 0.06,
  },

  // ─── Sky Shader ──────────────────────────────────────────────────────────────
  sky: {
    // Sun very low — classic golden hour
    sunElevation: 0.06,
    sunAzimuth: -0.28,

    sunSize: 0.032,
    sunIntensity: 5.5,
    sunGlowSize: 0.30,

    // Reference image gradient:
    // Horizon: blazing amber/gold
    // Low mid:  orange-coral
    // Upper:    magenta-pink
    // Zenith:   deep violet-purple
    horizonColor:  [1.00, 0.62, 0.14],   // blazing amber-gold
    lowMidColor:   [1.00, 0.40, 0.15],   // deep orange
    midColor:      [0.95, 0.32, 0.38],   // orange-magenta
    upperMidColor: [0.72, 0.28, 0.55],   // magenta-purple
    skyTopColor:   [0.28, 0.18, 0.42],   // deep violet

    hazeStrength: 0.88,
    scatterStrength: 1.45,
    exposure: 1.0,
    rayleighStrength: 0.40,
    mieStrength: 1.20,
    mieDirectionality: 0.85,
  },

  // ─── Cloud System ────────────────────────────────────────────────────────────
  // Three full-dome cloud layers with high coverage
  clouds: {
    // Main cumulus layer — fills most of the sky (like reference)
    layerA: {
      // Spherical UV scale
      scale: 4.2,
      detailScale: 2.8,
      coverage: 0.62,           // dense!
      density: 2.2,
      sharpness: 3.5,
      speed: [0.0048, 0.0012],  // [u, v] drift per second
      elevationMin: 0.05,       // visible from near-horizon
      elevationMax: 0.90,       // up to near-zenith
      heightBias: 0.5,          // how much clouds concentrate lower
    },
    // Mid wispy/altocumulus scattered layer
    layerB: {
      scale: 6.5,
      detailScale: 4.0,
      coverage: 0.50,
      density: 1.5,
      sharpness: 4.5,
      speed: [0.0028, 0.0008],
      elevationMin: 0.12,
      elevationMax: 0.92,
      heightBias: 0.3,
    },
    // High thin wisps / cirrus streaks
    layerC: {
      scale: 9.0,
      detailScale: 6.0,
      coverage: 0.32,
      density: 0.80,
      sharpness: 6.0,
      speed: [0.0015, 0.0004],
      elevationMin: 0.35,
      elevationMax: 1.0,
      heightBias: 0.0,
    },

    // Sun-direction lighting
    lightAbsorption: 0.55,
    shadowStrength: 0.55,
    silverLiningStrength: 2.20,

    // Cloud color palette — key to the reference look
    // Sun-lit undersides (warm amber-gold)
    litColorLow:   [1.00, 0.68, 0.22],   // golden orange (horizon clouds)
    litColorHigh:  [1.00, 0.55, 0.50],   // coral-pink (higher clouds)
    // Shadow tops (deep violet)
    shadowColorLow: [0.70, 0.28, 0.22],  // deep orange-brown shadow
    shadowColorHigh:[0.38, 0.22, 0.52],  // deep violet-purple shadow
  },

  // ─── Birds ───────────────────────────────────────────────────────────────────
  birds: {
    flockCount: 8,
    soloCount: 3,
    size: 0.005,
    flapSpeed: 2.4,
    flapSpeedVariance: 0.5,
    flightRadius: 280,
    heightRange: [0.10, 0.30],
    speedRange: [0.18, 0.28],
    color: [0.06, 0.04, 0.08],
  },

  // ─── Post-processing ─────────────────────────────────────────────────────────
  postprocess: {
    bloomStrength: 0.80,
    bloomThreshold: 0.60,
    bloomRadius: 0.55,
    vignetteStrength: 0.30,
    vignetteOffset: 0.75,
    grainStrength: 0.016,
    saturation: 1.12,
    contrast: 1.06,
    brightness: 1.03,
  },

};
