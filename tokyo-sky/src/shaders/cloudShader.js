/**
 * cloudShader.js — Complete rewrite for dramatic volumetric Tokyo sunset clouds
 *
 * KEY CHANGE from v1:
 * ──────────────────
 * Previous: projected rays onto a flat horizontal plane → clouds only near horizon
 * New:      samples noise directly on SPHERICAL UVs → clouds fill the ENTIRE sky
 *
 * Technique: Semi-volumetric layered cloud rendering
 * - 3 transparent skydome shells at slightly different radii
 * - Each uses domain-warped FBM on spherical UV for cumulus/altocumulus shapes
 * - Lighting driven by sun direction: warm orange undersides, violet shadow tops
 * - Multiple noise octaves for believable cloud mass with fine detail
 * - Clouds visible from 5° to 90° elevation (just like reference image)
 */

// ─────────────────────────────────────────────────────────────────────────────
// Shared GLSL: hash, noise, FBM, Worley
// ─────────────────────────────────────────────────────────────────────────────
const NOISE_LIB = /* glsl */`

  // ── Hash functions ──────────────────────────────────────────────────────────
  vec2 hash2(vec2 p) {
    return fract(sin(vec2(dot(p, vec2(127.1, 311.7)),
                          dot(p, vec2(269.5, 183.3)))) * 43758.5453);
  }

  float hash1(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
  }

  // ── Smooth value noise ──────────────────────────────────────────────────────
  float valueNoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(
      mix(hash1(i),              hash1(i + vec2(1.0,0.0)), u.x),
      mix(hash1(i + vec2(0.0,1.0)), hash1(i + vec2(1.0,1.0)), u.x),
      u.y);
  }

  // ── Gradient (Perlin) noise ─────────────────────────────────────────────────
  float gradNoise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    vec2 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
    vec2 g00 = hash2(i)              * 2.0 - 1.0;
    vec2 g10 = hash2(i + vec2(1.0,0.0)) * 2.0 - 1.0;
    vec2 g01 = hash2(i + vec2(0.0,1.0)) * 2.0 - 1.0;
    vec2 g11 = hash2(i + vec2(1.0,1.0)) * 2.0 - 1.0;
    float n00 = dot(g00, f);
    float n10 = dot(g10, f - vec2(1.0,0.0));
    float n01 = dot(g01, f - vec2(0.0,1.0));
    float n11 = dot(g11, f - vec2(1.0,1.0));
    return mix(mix(n00,n10,u.x), mix(n01,n11,u.x), u.y) * 0.5 + 0.5;
  }

  // ── Worley (cellular) — erosion / breakup ───────────────────────────────────
  float worley(vec2 p) {
    vec2 i = floor(p);
    vec2 f = fract(p);
    float d = 1e5;
    for (int x = -1; x <= 1; x++)
      for (int y = -1; y <= 1; y++) {
        vec2 nb = vec2(float(x), float(y));
        // Use deterministic offset from cell ID (no sin for speed)
        vec2 pt = hash2(i + nb);
        pt = 0.5 + 0.5 * sin(6.283185 * pt);
        d = min(d, length(nb + pt - f));
      }
    return 1.0 - clamp(d * 1.05, 0.0, 1.0);
  }

  // ── FBM stacks ──────────────────────────────────────────────────────────────
  float fbm(vec2 p, int oct) {
    float v = 0.0, a = 0.55, freq = 1.0;
    for (int i = 0; i < 8; i++) {
      if (i >= oct) break;
      v += a * gradNoise(p * freq);
      freq *= 2.07; a *= 0.49;
    }
    return v;
  }

  // Billow FBM — ridge-like cumulus tops
  float fbmBillow(vec2 p, int oct) {
    float v = 0.0, a = 0.55, freq = 1.0;
    for (int i = 0; i < 8; i++) {
      if (i >= oct) break;
      float n = gradNoise(p * freq);
      // Billow: invert valleys into peaks
      v += a * (1.0 - abs(n * 2.0 - 1.0));
      freq *= 2.07; a *= 0.49;
    }
    return v;
  }

  // ── Domain-warped cloud field ────────────────────────────────────────────────
  // Produces naturalistic cumulus/altocumulus shapes.
  // uvOrig: spherical UV coordinates
  // scale, detailScale: noise frequencies
  // coverage, density, sharpness: cloud mask parameters
  float cloudField(vec2 uvOrig, float scale, float detailScale,
                   float coverage, float density, float sharpness) {

    vec2 uv = uvOrig * scale;

    // ── Stage 1: Domain warp ─────────────────────────────────────────────────
    // Displace UVs by two FBM fields → natural irregular cloud outlines
    vec2 warp = vec2(
      fbm(uv * 0.62 + vec2(3.7, 9.2), 4),
      fbm(uv * 0.62 + vec2(8.3, 2.8), 4)
    ) * 0.55;

    vec2 uv2 = uv + warp;

    // Second warp pass for extra irregularity (domain warp × 2)
    vec2 warp2 = vec2(
      fbm(uv2 * 0.5 + vec2(1.2, 5.6), 3),
      fbm(uv2 * 0.5 + vec2(7.1, 3.4), 3)
    ) * 0.22;

    vec2 warpedUV = uv2 + warp2;

    // ── Stage 2: Cloud mass (billow = puffy cumulus shape) ───────────────────
    float base = fbmBillow(warpedUV * 0.8, 6) * 0.68
               + fbm(warpedUV * 0.55, 4) * 0.32;

    // ── Stage 3: Detail breakup ───────────────────────────────────────────────
    float detail = fbm(uvOrig * scale * detailScale * 0.18, 4) * 0.35;

    // ── Stage 4: Worley erosion for ragged cloud edges ────────────────────────
    float erosion = worley(uvOrig * scale * detailScale * 0.40) * 0.20;

    float raw = clamp(base + detail * 0.5 - erosion, 0.0, 1.0);

    // ── Coverage threshold → soft-edged mask ─────────────────────────────────
    // smoothstep creates soft transitions instead of hard cutouts
    float thresh    = 1.0 - coverage;
    float softRange = 0.5 / sharpness;
    float mask = smoothstep(thresh - softRange, thresh + softRange, raw);

    return clamp(mask * density, 0.0, 1.0);
  }
`;

// ─────────────────────────────────────────────────────────────────────────────
// Vertex shader — shared for all cloud layers
// ─────────────────────────────────────────────────────────────────────────────
export const CloudVertexShader = /* glsl */`
  precision highp float;
  varying vec3 vWorldDir;
  varying vec3 vWorldPos;

  void main() {
    vec4 wp = modelMatrix * vec4(position, 1.0);
    vWorldPos = wp.xyz;
    vWorldDir = normalize(wp.xyz);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

// ─────────────────────────────────────────────────────────────────────────────
// Fragment shader — the heart of the new cloud system
// ─────────────────────────────────────────────────────────────────────────────
export const CloudFragmentShader = /* glsl */`
  precision highp float;

  uniform float uTime;
  uniform vec3  uSunDirection;

  // Noise / shape
  uniform float uScale;
  uniform float uDetailScale;
  uniform float uCoverage;
  uniform float uDensity;
  uniform float uSharpness;
  uniform vec2  uSpeed;       // drift [u,v] per second

  // Elevation band
  uniform float uElevMin;     // sin(angle) minimum — 0..1
  uniform float uElevMax;
  uniform float uHeightBias;  // shifts cloud concentration lower

  // Lighting
  uniform float uLightAbsorption;
  uniform float uShadowStrength;
  uniform float uSilverLining;

  // Colors (4 entries for height-dependent tinting)
  uniform vec3  uLitLow;      // warm gold near horizon
  uniform vec3  uLitHigh;     // coral-pink higher up
  uniform vec3  uShadLow;     // orange-brown shadow
  uniform vec3  uShadHigh;    // violet-purple shadow

  varying vec3 vWorldDir;

  ${NOISE_LIB}

  // Convert a 3D direction to spherical UV [0..1]^2
  // Uses equirectangular projection — avoids polar pinching
  vec2 dirToSpherical(vec3 d) {
    float phi   = atan(d.z, d.x);           // longitude: -pi..pi
    float theta = asin(clamp(d.y, -1.0, 1.0)); // latitude: -pi/2..pi/2
    return vec2(
      phi   / (2.0 * 3.14159265) + 0.5,     // 0..1
      theta / 3.14159265 + 0.5              // 0..1
    );
  }

  void main() {
    vec3 dir = normalize(vWorldDir);
    float elev = dir.y;   // -1..+1 (0 = horizon, 1 = zenith)

    // ── Elevation band mask ───────────────────────────────────────────────────
    // Clouds fill sky from uElevMin to uElevMax
    // Soft fade-in at bottom, soft fade-out at top
    float fadeIn  = smoothstep(uElevMin - 0.04, uElevMin + 0.10, elev);
    float fadeOut = 1.0 - smoothstep(uElevMax - 0.08, uElevMax + 0.02, elev);
    float elevMask = fadeIn * fadeOut;

    if (elevMask < 0.003) discard;

    // ── Spherical UV + animated drift ────────────────────────────────────────
    vec2 sphUV = dirToSpherical(dir);

    // Height-bias: optionally compress the V axis so clouds bunch lower
    // (gives more cloud mass near the horizon like in real sunsets)
    sphUV.y = mix(sphUV.y, sphUV.y * sphUV.y, uHeightBias);

    vec2 driftedUV = sphUV + uTime * uSpeed;

    // ── Primary cloud density ─────────────────────────────────────────────────
    float d = cloudField(driftedUV, uScale, uDetailScale,
                         uCoverage, uDensity, uSharpness);
    d *= elevMask;

    if (d < 0.010) discard;

    // ── Self-shadow approximation ─────────────────────────────────────────────
    // Sample cloud density at a UV offset in the sun direction projected onto
    // the sphere.  Gives fake volumetric self-shadowing.
    vec3 sunDir = normalize(uSunDirection);
    // Project sun XZ into spherical UV tangent space
    vec2 sunUVOffset = vec2(sunDir.x, sunDir.z) * 0.022;
    float dShadow = cloudField(driftedUV - sunUVOffset, uScale, uDetailScale,
                               uCoverage * 0.85, uDensity, uSharpness);

    float transmit    = exp(-dShadow * uLightAbsorption * 3.0);
    float lightFactor = mix(1.0 - uShadowStrength, 1.0, transmit);

    // ── Height-dependent color selection ─────────────────────────────────────
    // Elevation normalized to cloud band
    float cloudH = clamp((elev - uElevMin) / max(uElevMax - uElevMin, 0.01), 0.0, 1.0);

    vec3 litColor  = mix(uLitLow,  uLitHigh,  cloudH);
    vec3 shadColor = mix(uShadLow, uShadHigh, cloudH);

    // Sun incidence on cloud top (approximated as global up-facing)
    float sunUp = max(dot(sunDir, vec3(0.0, 1.0, 0.0)), 0.0);

    // ── Silver lining ─────────────────────────────────────────────────────────
    // Bright rim on cloud edges directly facing the sun
    float sunView   = max(dot(dir, sunDir), 0.0);
    float silverMask = 1.0 - smoothstep(0.35, 0.80, d);  // only on edges
    float silver    = pow(sunView, 7.0) * uSilverLining * silverMask;

    // ── Compose cloud color ───────────────────────────────────────────────────
    vec3 cloudColor = mix(shadColor, litColor, lightFactor * 0.85 + 0.12);
    // Boost lit face based on sun elevation
    cloudColor *= (sunUp * 0.5 + 0.65);
    // Add silver lining highlight
    cloudColor += vec3(1.0, 0.88, 0.62) * silver * 0.60;

    // ── Alpha ─────────────────────────────────────────────────────────────────
    // Soft edges via smoothstep, volume falls off at elevation band boundaries
    float alpha = smoothstep(0.0, 0.35, d) * pow(d, 0.7);
    alpha *= elevMask;
    // Slight transparency fade above (top of cloud layer looks thinner)
    alpha *= mix(1.0, 0.65, cloudH * cloudH);

    if (alpha < 0.006) discard;

    gl_FragColor = vec4(cloudColor, clamp(alpha, 0.0, 0.95));
  }
`;

// ─────────────────────────────────────────────────────────────────────────────
// JS: Build the 3-layer cloud system
// ─────────────────────────────────────────────────────────────────────────────
import * as THREE from 'three';
import { CONFIG } from '../config.js';

/**
 * Creates three cloud dome layers.
 * Returns { layers, update(time) }
 */
export function createClouds(sunDirection) {
  const cfg = CONFIG.clouds;
  const layers = [];

  // Three shells — slightly different radii for parallax depth
  const shellDefs = [
    { key: 'layerA', radius: 820, renderOrder: 1 },
    { key: 'layerB', radius: 855, renderOrder: 2 },
    { key: 'layerC', radius: 890, renderOrder: 3 },
  ];

  for (const { key, radius, renderOrder } of shellDefs) {
    const lc = cfg[key];

    const uniforms = {
      uTime:            { value: 0 },
      uSunDirection:    { value: sunDirection.clone() },

      uScale:           { value: lc.scale },
      uDetailScale:     { value: lc.detailScale },
      uCoverage:        { value: lc.coverage },
      uDensity:         { value: lc.density },
      uSharpness:       { value: lc.sharpness },
      uSpeed:           { value: new THREE.Vector2(...lc.speed) },

      uElevMin:         { value: lc.elevationMin },
      uElevMax:         { value: lc.elevationMax },
      uHeightBias:      { value: lc.heightBias },

      uLightAbsorption: { value: cfg.lightAbsorption },
      uShadowStrength:  { value: cfg.shadowStrength },
      uSilverLining:    { value: cfg.silverLiningStrength },

      uLitLow:          { value: new THREE.Vector3(...cfg.litColorLow)   },
      uLitHigh:         { value: new THREE.Vector3(...cfg.litColorHigh)  },
      uShadLow:         { value: new THREE.Vector3(...cfg.shadowColorLow) },
      uShadHigh:        { value: new THREE.Vector3(...cfg.shadowColorHigh)},
    };

    const material = new THREE.ShaderMaterial({
      vertexShader:   CloudVertexShader,
      fragmentShader: CloudFragmentShader,
      uniforms,
      transparent: true,
      depthWrite:  false,
      depthTest:   false,
      side: THREE.BackSide,
      blending: THREE.NormalBlending,
    });

    // Higher-res sphere for smooth spherical UV interpolation
    const geometry = new THREE.SphereGeometry(radius, 128, 64);
    const mesh = new THREE.Mesh(geometry, material);
    mesh.renderOrder = renderOrder;

    layers.push({ mesh, uniforms });
  }

  function update(time) {
    for (const layer of layers) {
      layer.uniforms.uTime.value = time;
    }
  }

  return { layers, update };
}
