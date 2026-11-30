/**
 * main.js — Entry point for the Tokyo Summer Sunset Sky scene
 *
 * Orchestrates:
 *   - Renderer & scene setup
 *   - Sky shader dome
 *   - Animated cloud layer system
 *   - Bird silhouette system
 *   - Post-processing (EffectComposer)
 *   - Cinematic camera with micro idle drift
 *   - Animation loop
 *   - Resize handling
 */

import * as THREE from 'three';
import { CONFIG }            from './config.js';
import { createSky }         from './shaders/skyShader.js';
import { createClouds }      from './shaders/cloudShader.js';
import { createBirds }       from './systems/birdSystem.js';
import { createPostProcessing } from './postProcessing.js';

// ─── Renderer ──────────────────────────────────────────────────────────────────
const canvas = document.getElementById('canvas');
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias:      CONFIG.renderer.antialias,
  powerPreference: CONFIG.renderer.powerPreference,
});
renderer.setPixelRatio(CONFIG.renderer.pixelRatio);
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = CONFIG.renderer.toneMappingExposure;
renderer.outputColorSpace = THREE.SRGBColorSpace;

// ─── Scene ─────────────────────────────────────────────────────────────────────
const scene = new THREE.Scene();

// ─── Camera ────────────────────────────────────────────────────────────────────
const camCfg = CONFIG.camera;
const camera = new THREE.PerspectiveCamera(
  camCfg.fov,
  window.innerWidth / window.innerHeight,
  camCfg.near,
  camCfg.far
);
camera.position.set(...camCfg.position);
// Tilt up slightly — looking at the late-evening sky
camera.lookAt(new THREE.Vector3(0, 0.35, -1));

// ─── Sky ───────────────────────────────────────────────────────────────────────
const { mesh: skyMesh, uniforms: skyUniforms, sunDir } = createSky();
scene.add(skyMesh);

// ─── Clouds ────────────────────────────────────────────────────────────────────
const { layers: cloudLayers, update: updateClouds } = createClouds(sunDir);
for (const { mesh } of cloudLayers) {
  scene.add(mesh);
}

// ─── Birds ─────────────────────────────────────────────────────────────────────
const { meshes: birdMeshes, update: updateBirds } = createBirds();
for (const mesh of birdMeshes) {
  scene.add(mesh);
}

// ─── Post-processing ───────────────────────────────────────────────────────────
const postProcess = createPostProcessing(renderer, scene, camera);

// ─── Debug GUI (only when ?debug=1) ───────────────────────────────────────────
if (new URLSearchParams(window.location.search).get('debug') === '1') {
  import('./debugGui.js').then(({ createDebugGui }) => {
    createDebugGui({ skyUniforms, cloudLayers, postProcess, cfg: CONFIG });
  });
}

// ─── Animation loop ────────────────────────────────────────────────────────────
const clock = new THREE.Clock();

function animate() {
  requestAnimationFrame(animate);

  const elapsed = clock.getElapsedTime();

  // ── Camera idle drift (imperceptible sub-degree oscillation) ──────────────
  const driftAmp  = camCfg.idleDriftAmplitude;
  const driftFreq = camCfg.idleDriftFrequency;
  const driftX = Math.sin(elapsed * driftFreq * 0.7) * driftAmp;
  const driftY = Math.cos(elapsed * driftFreq * 1.1) * driftAmp * 0.6;
  camera.rotation.order = 'YXZ';
  camera.rotation.y = driftX;
  camera.rotation.x = driftY + 0.06; // base upward tilt

  // ── Update sky uniforms ────────────────────────────────────────────────────
  skyUniforms.uTime.value = elapsed;
  skyUniforms.uResolution.value.set(window.innerWidth, window.innerHeight);

  // ── Update cloud layers ───────────────────────────────────────────────────
  updateClouds(elapsed);

  // ── Update birds ─────────────────────────────────────────────────────────
  updateBirds(elapsed);

  // ── Post-process update ───────────────────────────────────────────────────
  postProcess.update(elapsed);

  // ── Render ────────────────────────────────────────────────────────────────
  postProcess.composer.render();
}

animate();

// ─── Resize handler ────────────────────────────────────────────────────────────
window.addEventListener('resize', () => {
  const w = window.innerWidth;
  const h = window.innerHeight;
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
  postProcess.resize(w, h);
  skyUniforms.uResolution.value.set(w, h);
});
