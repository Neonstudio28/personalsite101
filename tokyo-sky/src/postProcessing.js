/**
 * postProcessing.js
 *
 * EffectComposer setup:
 *   1. RenderPass — standard scene render
 *   2. UnrealBloomPass — soft sun glow + luminous horizon
 *   3. Custom ShaderPass — vignette + film grain + color grade
 */

import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass }     from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass }     from 'three/addons/postprocessing/ShaderPass.js';
import { CONFIG }         from './config.js';

// ── Custom color-grade + vignette + grain shader ──────────────────────────────
const FinalPassShader = {
  uniforms: {
    tDiffuse:       { value: null },
    uTime:          { value: 0 },
    uVignette:      { value: CONFIG.postprocess.vignetteStrength },
    uVignetteOffset:{ value: CONFIG.postprocess.vignetteOffset },
    uGrain:         { value: CONFIG.postprocess.grainStrength },
    uSaturation:    { value: CONFIG.postprocess.saturation },
    uContrast:      { value: CONFIG.postprocess.contrast },
    uBrightness:    { value: CONFIG.postprocess.brightness },
  },

  vertexShader: /* glsl */`
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,

  fragmentShader: /* glsl */`
    precision highp float;
    uniform sampler2D tDiffuse;
    uniform float uTime;
    uniform float uVignette;
    uniform float uVignetteOffset;
    uniform float uGrain;
    uniform float uSaturation;
    uniform float uContrast;
    uniform float uBrightness;
    varying vec2 vUv;

    float hash(vec2 p) {
      return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
    }

    vec3 adjustSaturation(vec3 col, float sat) {
      float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
      return mix(vec3(lum), col, sat);
    }

    void main() {
      vec4 tex = texture2D(tDiffuse, vUv);
      vec3 col = tex.rgb;

      // ── Color grade ─────────────────────────────────────────────────────────
      // Brightness
      col *= uBrightness;
      // Contrast (around 0.5)
      col = (col - 0.5) * uContrast + 0.5;
      // Saturation
      col = adjustSaturation(col, uSaturation);
      // Subtle warm shadow tint (classic Kodak feel)
      float lum = dot(col, vec3(0.2126, 0.7152, 0.0722));
      col = mix(col + vec3(0.015, 0.008, -0.005), col, smoothstep(0.0, 0.3, lum));

      // ── Vignette ────────────────────────────────────────────────────────────
      vec2 vigUv = vUv * (1.0 - vUv.yx);
      float vig  = vigUv.x * vigUv.y * 15.0;
      vig = pow(vig, uVignette) * uVignetteOffset;
      vig = clamp(vig, 0.0, 1.0);
      col *= mix(1.0 - uVignette * 0.45, 1.0, vig);

      // ── Film grain ──────────────────────────────────────────────────────────
      float noise = hash(vUv + fract(uTime * 0.017)) - 0.5;
      col += noise * uGrain;

      col = clamp(col, 0.0, 1.0);
      gl_FragColor = vec4(col, 1.0);
    }
  `,
};

/**
 * Build and return the EffectComposer.
 * Call composer.render() instead of renderer.render() in the loop.
 */
export function createPostProcessing(renderer, scene, camera) {
  const cfg = CONFIG.postprocess;
  const { width, height } = renderer.domElement;

  const composer = new EffectComposer(renderer);

  // 1. Scene render
  composer.addPass(new RenderPass(scene, camera));

  // 2. Bloom — soft and subtle, not TikTok-style
  const bloom = new UnrealBloomPass(
    new THREE.Vector2(width, height),
    cfg.bloomStrength,
    cfg.bloomRadius,
    cfg.bloomThreshold
  );
  composer.addPass(bloom);

  // 3. Final grade + vignette + grain
  const finalPass = new ShaderPass(FinalPassShader);
  finalPass.renderToScreen = true;
  composer.addPass(finalPass);

  function update(time) {
    finalPass.uniforms.uTime.value = time;
  }

  function resize(w, h) {
    composer.setSize(w, h);
    bloom.resolution.set(w, h);
  }

  return { composer, bloom, finalPass, update, resize };
}
