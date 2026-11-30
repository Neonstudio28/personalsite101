/**
 * birdSystem.js
 *
 * Instanced billboard bird system for tiny distant silhouettes.
 *
 * Each bird is a very small quad with a shader that draws a minimalist
 * wing-flap animation using a procedural "M" wing silhouette shape.
 * No textures required — pure GLSL.
 */

const BirdVertexShader = /* glsl */`
  precision highp float;

  attribute float aPhase;      // random flap phase offset per instance
  attribute float aSpeed;      // flap speed multiplier
  attribute float aSize;       // scale variation

  uniform float uTime;
  uniform float uFlapSpeed;

  varying vec2 vUv;
  varying float vFlapAngle;   // current wing-up/down state [0..1]

  void main() {
    vUv = uv;

    // Flap angle: sinusoidal [0..1], unique per bird
    float flap = sin(uTime * uFlapSpeed * aSpeed + aPhase * 6.2831) * 0.5 + 0.5;
    vFlapAngle = flap;

    // Scale the billboard quad
    vec3 pos = position * aSize * (1.0 + flap * 0.12);

    // Billboard: always face camera using the model-view matrix rotation
    // We zero out the translation part so the bird stays at its world position.
    vec3 worldPos = (modelMatrix * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
    vec3 camRight = vec3(viewMatrix[0][0], viewMatrix[1][0], viewMatrix[2][0]);
    vec3 camUp    = vec3(viewMatrix[0][1], viewMatrix[1][1], viewMatrix[2][1]);

    vec3 billboardPos = worldPos
                      + camRight * pos.x
                      + camUp    * pos.y;

    gl_Position = projectionMatrix * viewMatrix * vec4(billboardPos, 1.0);
  }
`;

const BirdFragmentShader = /* glsl */`
  precision highp float;

  uniform vec3 uColor;

  varying vec2 vUv;
  varying float vFlapAngle;

  void main() {
    // ── Draw a bird silhouette in UV space ───────────────────────────────────
    // UV: (0,0) bottom-left, (1,1) top-right; bird centered at (0.5, 0.5)
    vec2 uv = vUv - 0.5;   // -0.5..0.5

    // Wing droop: as flap goes 0→1, wings angle down
    // Each wing is an arc drawn with a SDF-like approach

    // Left wing: arc from center-left, drooping with flap
    float wingDroop = mix(-0.18, 0.18, vFlapAngle);

    // Wing shape: simple curved line approximation
    // We parameterize along the wing span (x) and draw a ribbon
    float absX = abs(uv.x);
    float wingSpan = 0.48;
    float inWing = step(0.03, absX) * step(absX, wingSpan);

    // Wing curve: y = wingDroop * (x/span)^1.4
    float t = absX / wingSpan;
    float wY = wingDroop * pow(t, 1.4);

    // Wing ribbon thickness (tapers toward tip)
    float thickness = mix(0.055, 0.015, t);
    float onWing = inWing * smoothstep(thickness, thickness * 0.35, abs(uv.y - wY));

    // Body: small ellipse at center
    float body = smoothstep(0.045, 0.025, length(uv * vec2(1.0, 2.0)));

    float mask = max(onWing, body);
    if (mask < 0.05) discard;

    gl_FragColor = vec4(uColor, mask);
  }
`;

import * as THREE from 'three';
import { CONFIG } from '../config.js';

/**
 * Creates the bird system: a main flock + individual solitary birds.
 * Returns { meshes[], update(time) }.
 */
export function createBirds() {
  const cfg = CONFIG.birds;
  const meshes = [];

  const totalBirds = cfg.flockCount + cfg.soloCount;

  // Shared geometry: a simple unit quad (billboard)
  const geo = new THREE.PlaneGeometry(1, 1);
  const uniforms = {
    uTime:      { value: 0 },
    uFlapSpeed: { value: cfg.flapSpeed },
    uColor:     { value: new THREE.Color(...cfg.color) },
  };

  const material = new THREE.ShaderMaterial({
    vertexShader:   BirdVertexShader,
    fragmentShader: BirdFragmentShader,
    uniforms,
    transparent:    true,
    depthWrite:     false,
    side:           THREE.DoubleSide,
  });

  // Each bird is a separate Mesh at a fixed orbit position.
  // (Using individual meshes keeps the math clean and allows
  //  per-bird curved path animation without InstancedMesh complexity.)

  const birdData = [];

  // Generate positions
  for (let i = 0; i < totalBirds; i++) {
    const isFlockBird = i < cfg.flockCount;

    // Orbit radius: flock birds cluster around a shared point
    const baseAngle = isFlockBird
      ? (i / cfg.flockCount) * Math.PI * 2 * 0.18   // tight arc
      : Math.random() * Math.PI * 2;

    const orbitRadius = cfg.flightRadius + (isFlockBird
      ? (Math.random() - 0.5) * 18    // flock members clustered
      : (Math.random() - 0.5) * 80);  // solo birds scattered

    // Height within the allowed sky band
    const ht = cfg.heightRange;
    const normH = isFlockBird
      ? ht[0] + (ht[1] - ht[0]) * (0.4 + (i / cfg.flockCount) * 0.3)
      : ht[0] + Math.random() * (ht[1] - ht[0]);

    // Convert normalized height to actual Y: birds are in the sky sphere
    const worldY = Math.tan(normH * 0.8) * orbitRadius * 0.5;

    // Unique per-bird orbital speed
    const sp = cfg.speedRange;
    const orbitSpeed = sp[0] + Math.random() * (sp[1] - sp[0]);
    const startAngle = baseAngle + (isFlockBird ? 0 : Math.random() * Math.PI * 2);

    // Flap
    const flapPhase   = Math.random();
    const flapVariance = cfg.flapSpeedVariance;
    const flapSpeed   = 1.0 + (Math.random() - 0.5) * flapVariance;

    // Size
    const size = cfg.size * orbitRadius * (0.88 + Math.random() * 0.24);

    birdData.push({ orbitRadius, orbitSpeed, startAngle, worldY, size, flapPhase, flapSpeed });

    // Create a mesh per bird
    const bGeo = geo.clone();
    // Store per-instance attributes as buffer attributes
    const phaseArr   = new Float32Array([flapPhase]);
    const speedArr   = new Float32Array([flapSpeed]);
    const sizeArr    = new Float32Array([size]);
    bGeo.setAttribute('aPhase', new THREE.BufferAttribute(phaseArr, 1));
    bGeo.setAttribute('aSpeed', new THREE.BufferAttribute(speedArr, 1));
    bGeo.setAttribute('aSize',  new THREE.BufferAttribute(sizeArr,  1));

    const mesh = new THREE.Mesh(bGeo, material.clone());
    mesh.material.uniforms = {
      ...uniforms,
      uTime: { value: 0 },
    };
    mesh.renderOrder = 10;
    meshes.push({ mesh, data: birdData[i] });
  }

  function update(time) {
    for (const { mesh, data } of meshes) {
      const angle = data.startAngle + time * data.orbitSpeed * 0.15;

      // Slightly curved path: add sin offset perpendicular to orbit
      const curveOffset = Math.sin(time * data.orbitSpeed * 0.5 + data.startAngle) * 12;

      mesh.position.set(
        Math.cos(angle) * data.orbitRadius + curveOffset,
        data.worldY + Math.sin(time * 0.12 + data.flapPhase * 6) * 4,
        Math.sin(angle) * data.orbitRadius
      );

      mesh.material.uniforms.uTime.value = time;
    }
  }

  return { meshes: meshes.map(b => b.mesh), update };
}
