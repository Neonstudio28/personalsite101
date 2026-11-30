/**
 * skyShader.js — Rewritten for dramatic amber-orange-violet Tokyo sunset
 * Matches the reference: deep orange near horizon, fiery mid, violet zenith
 */

export const SkyVertexShader = /* glsl */`
  precision highp float;
  varying vec3 vWorldDir;
  varying vec2 vUv;

  void main() {
    vUv = uv;
    vec4 worldPos = modelMatrix * vec4(position, 1.0);
    vWorldDir = normalize(worldPos.xyz);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

export const SkyFragmentShader = /* glsl */`
  precision highp float;

  uniform float uTime;
  uniform vec2  uResolution;
  uniform vec3  uSunDirection;
  uniform float uSunSize;
  uniform float uSunIntensity;
  uniform float uSunGlowSize;

  // 5-stop gradient (horizon → zenith)
  uniform vec3  uHorizonColor;
  uniform vec3  uLowMidColor;
  uniform vec3  uMidColor;
  uniform vec3  uUpperMidColor;
  uniform vec3  uSkyTopColor;

  uniform float uHazeStrength;
  uniform float uScatterStrength;
  uniform float uExposure;
  uniform float uRayleighStrength;
  uniform float uMieStrength;
  uniform float uMieDirectionality;

  varying vec3 vWorldDir;
  varying vec2 vUv;

  // Henyey-Greenstein Mie scattering
  float HGPhase(float cosTheta, float g) {
    float g2 = g * g;
    float denom = 1.0 + g2 - 2.0 * g * cosTheta;
    return (1.0 - g2) / (4.0 * 3.14159265 * pow(max(denom, 0.0001), 1.5));
  }

  // 5-stop smooth gradient
  vec3 skyGradient(float t) {
    // t: 0=horizon, 1=zenith
    if (t < 0.10) {
      float s = t / 0.10;
      return mix(uHorizonColor, uLowMidColor, s * s);
    } else if (t < 0.28) {
      float s = (t - 0.10) / 0.18;
      return mix(uLowMidColor, uMidColor, s);
    } else if (t < 0.55) {
      float s = (t - 0.28) / 0.27;
      return mix(uMidColor, uUpperMidColor, s * s);
    } else {
      float s = (t - 0.55) / 0.45;
      return mix(uUpperMidColor, uSkyTopColor, s);
    }
  }

  void main() {
    vec3 dir = normalize(vWorldDir);
    float elevation = dir.y;           // -1..+1
    float t = clamp(elevation, 0.0, 1.0);

    // Sun metrics
    float cosTheta = dot(dir, normalize(uSunDirection));
    float sunDot   = max(cosTheta, 0.0);

    // ── Sky gradient ──────────────────────────────────────────────────────────
    vec3 skyColor = skyGradient(t);

    // ── Mie forward scatter — wide warm glow around sun ───────────────────────
    float mie = uMieStrength * HGPhase(cosTheta, uMieDirectionality);
    // Saturated orange glow spreading from sun into sky
    vec3 sunGlow = vec3(1.15, 0.58, 0.20) * mie * uScatterStrength;
    // Attenuate glow toward zenith
    skyColor += sunGlow * (1.0 - t * 0.65);

    // ── Wide golden halo near sun (the huge bloom seen in reference) ──────────
    float wideGlow = pow(sunDot, 3.5) * 0.55 * uScatterStrength;
    skyColor += vec3(1.10, 0.60, 0.18) * wideGlow * (1.0 - t * 0.5);

    // ── Horizon haze — luminous, slightly desaturating ────────────────────────
    float hazeFactor = exp(-max(elevation, 0.0) * 3.8) * uHazeStrength;
    vec3 hazeColor   = uHorizonColor * 1.30 + vec3(0.12, 0.05, -0.05);
    skyColor = mix(skyColor, hazeColor, hazeFactor * 0.80);

    // ── Below horizon: dark earth-glow ───────────────────────────────────────
    if (elevation < 0.0) {
      float belowFactor = smoothstep(0.0, -0.25, elevation);
      skyColor = mix(skyColor, vec3(0.08, 0.04, 0.06), belowFactor);
    }

    // ── Analytic sun disk ─────────────────────────────────────────────────────
    float sunAngle = acos(clamp(cosTheta, -1.0, 1.0));
    float diskMask = 1.0 - smoothstep(uSunSize * 0.80, uSunSize * 1.05, sunAngle);
    float glowMask = exp(-max(sunAngle - uSunSize, 0.0) / (uSunGlowSize * 0.30));
    glowMask = pow(glowMask, 1.5) * 0.65;

    // Sun is nearly white-hot at center, warm orange at edge
    vec3 sunCenter = vec3(1.0, 0.95, 0.70);
    vec3 sunEdge   = vec3(1.0, 0.65, 0.20);
    float rimBlend = smoothstep(uSunSize * 0.4, uSunSize, sunAngle);
    vec3 sunColor  = mix(sunCenter, sunEdge, rimBlend) * uSunIntensity;

    skyColor += sunColor * diskMask;
    skyColor += sunEdge  * glowMask * uSunIntensity * 0.45;

    // ── Exposure + dither ────────────────────────────────────────────────────
    skyColor *= uExposure;
    vec2 fc = gl_FragCoord.xy;
    float noise = fract(sin(dot(fc, vec2(127.1, 311.7))) * 43758.5453);
    skyColor += (noise - 0.5) / 255.0 * 2.5;

    gl_FragColor = vec4(max(skyColor, vec3(0.0)), 1.0);
  }
`;

import * as THREE from 'three';
import { CONFIG } from '../config.js';

export function createSky() {
  const cfg = CONFIG.sky;

  const sunEl  = cfg.sunElevation;
  const sunAz  = cfg.sunAzimuth;
  const sunDir = new THREE.Vector3(
    Math.cos(sunEl) * Math.sin(sunAz),
    Math.sin(sunEl),
    Math.cos(sunEl) * Math.cos(sunAz)
  ).normalize();

  const uniforms = {
    uTime:               { value: 0 },
    uResolution:         { value: new THREE.Vector2(window.innerWidth, window.innerHeight) },
    uSunDirection:       { value: sunDir },
    uSunSize:            { value: cfg.sunSize },
    uSunIntensity:       { value: cfg.sunIntensity },
    uSunGlowSize:        { value: cfg.sunGlowSize },

    uHorizonColor:       { value: new THREE.Vector3(...cfg.horizonColor) },
    uLowMidColor:        { value: new THREE.Vector3(...cfg.lowMidColor) },
    uMidColor:           { value: new THREE.Vector3(...cfg.midColor) },
    uUpperMidColor:      { value: new THREE.Vector3(...cfg.upperMidColor) },
    uSkyTopColor:        { value: new THREE.Vector3(...cfg.skyTopColor) },

    uHazeStrength:       { value: cfg.hazeStrength },
    uScatterStrength:    { value: cfg.scatterStrength },
    uExposure:           { value: cfg.exposure },
    uRayleighStrength:   { value: cfg.rayleighStrength },
    uMieStrength:        { value: cfg.mieStrength },
    uMieDirectionality:  { value: cfg.mieDirectionality },
  };

  const material = new THREE.ShaderMaterial({
    vertexShader:   SkyVertexShader,
    fragmentShader: SkyFragmentShader,
    uniforms,
    side: THREE.BackSide,
    depthWrite: false,
    depthTest: false,
  });

  const geometry = new THREE.SphereGeometry(1000, 64, 64);
  const mesh = new THREE.Mesh(geometry, material);
  mesh.renderOrder = -1;

  return { mesh, uniforms, sunDir };
}
