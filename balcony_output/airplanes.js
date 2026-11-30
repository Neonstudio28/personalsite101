// Occasional 3D airliners with fading contrails, crossing the dawn sky.
// Procedural low-poly models (no external assets) so the viewer stays offline-safe.
// Contrails are camera-facing ribbon strips that widen and dissipate with age.
import * as THREE from 'three';

const ContrailVertexShader = /* glsl */`
  precision highp float;
  attribute float aAlpha;
  varying float vAlpha;
  void main() {
    vAlpha = aAlpha;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
  }
`;

const ContrailFragmentShader = /* glsl */`
  precision highp float;
  varying float vAlpha;
  uniform vec3 uColor;
  uniform float uOpacity;
  void main() {
    if (vAlpha <= 0.003) discard;
    gl_FragColor = vec4(uColor, vAlpha * uOpacity);
  }
`;

const MAX_TRAIL_POINTS = 130;
const TRAIL_LIFE = 22.0; // seconds before a puff fully dissipates
const SAMPLE_INTERVAL = 0.12; // seconds between emitted puffs

function makeContrailMaterial(color, opacity) {
  return new THREE.ShaderMaterial({
    vertexShader: ContrailVertexShader,
    fragmentShader: ContrailFragmentShader,
    uniforms: {
      uColor: { value: new THREE.Color(color) },
      uOpacity: { value: opacity },
    },
    transparent: true,
    depthWrite: false,
    depthTest: true,
    side: THREE.DoubleSide,
  });
}

class Contrail {
  constructor(scene, color = 0xffe9dc, opacity = 0.55) {
    this.points = []; // { pos: Vector3, age: number }
    this.sampleTimer = 0;
    this.material = makeContrailMaterial(color, opacity);
    const maxVerts = MAX_TRAIL_POINTS * 2;
    this.geometry = new THREE.BufferGeometry();
    this.positions = new Float32Array(maxVerts * 3);
    this.alphas = new Float32Array(maxVerts);
    this.geometry.setAttribute('position', new THREE.BufferAttribute(this.positions, 3));
    this.geometry.setAttribute('aAlpha', new THREE.BufferAttribute(this.alphas, 1));
    const index = [];
    for (let i = 0; i < MAX_TRAIL_POINTS - 1; i++) {
      const a = i * 2, b = i * 2 + 1, c = i * 2 + 2, d = i * 2 + 3;
      index.push(a, b, c, b, d, c);
    }
    this.geometry.setIndex(index);
    this.geometry.setDrawRange(0, 0);
    this.mesh = new THREE.Mesh(this.geometry, this.material);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 5; // above sky dome, below nothing important
    this.mesh.name = 'Airliner contrail';
    // Lit by the same outdoor sun as the railway facades; unlit shader anyway.
    this.mesh.layers.set(1);
    this.mesh.layers.enable(2);
    scene.add(this.mesh);
    this._tmpDir = new THREE.Vector3();
    this._tmpView = new THREE.Vector3();
    this._tmpSide = new THREE.Vector3();
  }

  reset() {
    this.points.length = 0;
    this.sampleTimer = 0;
    this.geometry.setDrawRange(0, 0);
  }

  emit(worldPos, delta) {
    // Age existing puffs.
    for (let i = this.points.length - 1; i >= 0; i--) {
      this.points[i].age += delta;
      if (this.points[i].age >= TRAIL_LIFE) this.points.splice(i, 1);
    }
    // Append fresh puffs at a fixed cadence so the ribbon density is speed-independent.
    this.sampleTimer += delta;
    while (this.sampleTimer >= SAMPLE_INTERVAL) {
      this.sampleTimer -= SAMPLE_INTERVAL;
      this.points.push({ pos: worldPos.clone(), age: 0 });
      if (this.points.length > MAX_TRAIL_POINTS) this.points.shift();
    }
  }

  updateMesh(camera) {
    const n = this.points.length;
    if (n < 2) {
      this.geometry.setDrawRange(0, 0);
      return;
    }
    const posAttr = this.geometry.attributes.position;
    const alphaAttr = this.geometry.attributes.aAlpha;
    for (let i = 0; i < n; i++) {
      const p = this.points[i];
      const ageT = THREE.MathUtils.clamp(p.age / TRAIL_LIFE, 0, 1);
      const q = this.points[Math.min(i + 1, n - 1)];
      this._tmpDir.subVectors(q.pos, p.pos);
      if (this._tmpDir.lengthSq() < 1e-8) this._tmpDir.set(1, 0, 0);
      this._tmpDir.normalize();
      this._tmpView.subVectors(camera.position, p.pos).normalize();
      this._tmpSide.crossVectors(this._tmpDir, this._tmpView).normalize();
      // Diffuse: narrow bright core at birth, wide faint veil before vanishing.
      const width = THREE.MathUtils.lerp(0.28, 2.6, Math.pow(ageT, 0.65));
      // Fade in over the first ~1.5s, then ease out to nothing.
      const fadeIn = THREE.MathUtils.clamp(p.age / 1.5, 0, 1);
      const fadeOut = Math.pow(1 - ageT, 1.4);
      const alpha = fadeIn * fadeOut * 0.85;
      const ax = p.pos.x + this._tmpSide.x * width;
      const ay = p.pos.y + this._tmpSide.y * width;
      const az = p.pos.z + this._tmpSide.z * width;
      const bx = p.pos.x - this._tmpSide.x * width;
      const by = p.pos.y - this._tmpSide.y * width;
      const bz = p.pos.z - this._tmpSide.z * width;
      posAttr.setXYZ(i * 2, ax, ay, az);
      posAttr.setXYZ(i * 2 + 1, bx, by, bz);
      alphaAttr.setX(i * 2, alpha);
      alphaAttr.setX(i * 2 + 1, alpha);
    }
    posAttr.needsUpdate = true;
    alphaAttr.needsUpdate = true;
    this.geometry.setDrawRange(0, (n - 1) * 6);
    this.geometry.computeBoundingSphere();
  }

  dispose(scene) {
    scene.remove(this.mesh);
    this.geometry.dispose();
    this.material.dispose();
  }
}

let sharedGeometries = null;
let sharedMaterials = null;

function getSharedAssets() {
  if (sharedGeometries) return { sharedGeometries, sharedMaterials };
  // Nose points along +X; yaw = atan2(-vz, vx) faces the velocity vector.
  sharedGeometries = {
    fuselage: new THREE.CapsuleGeometry(0.38, 3.4, 4, 10),
    nose: new THREE.SphereGeometry(0.38, 12, 10),
    wing: new THREE.BoxGeometry(1.15, 0.10, 7.6),
    wingletL: new THREE.BoxGeometry(0.9, 0.55, 0.08),
    wingletR: new THREE.BoxGeometry(0.9, 0.55, 0.08),
    tailH: new THREE.BoxGeometry(0.8, 0.08, 2.9),
    tailV: new THREE.BoxGeometry(0.8, 1.25, 0.10),
    engine: new THREE.CylinderGeometry(0.22, 0.22, 0.9, 10),
    beacon: new THREE.SphereGeometry(0.11, 8, 8),
  };
  sharedMaterials = {
    // Pale dawn fuselage: standard material so balcony dusk + outdoor sun shade it.
    fuselage: new THREE.MeshStandardMaterial({
      color: 0xcfd8e6, roughness: 0.5, metalness: 0.3,
      emissive: 0x2a1a0e, emissiveIntensity: 0.35,
    }),
    wing: new THREE.MeshStandardMaterial({
      color: 0xb9c3d4, roughness: 0.6, metalness: 0.3,
      emissive: 0x201209, emissiveIntensity: 0.3,
    }),
    engine: new THREE.MeshStandardMaterial({ color: 0x8f99ab, roughness: 0.45, metalness: 0.5 }),
    windowStrip: new THREE.MeshBasicMaterial({ color: 0x1c2733 }),
    navRed: new THREE.MeshBasicMaterial({ color: 0xff2a1e }),
    navGreen: new THREE.MeshBasicMaterial({ color: 0x2aff5a }),
    strobe: new THREE.MeshBasicMaterial({ color: 0xffffff }),
  };
  return { sharedGeometries, sharedMaterials };
}

function buildAirliner() {
  const { sharedGeometries: G, sharedMaterials: M } = getSharedAssets();
  const plane = new THREE.Group();
  plane.name = 'Procedural airliner';

  const fuselage = new THREE.Mesh(G.fuselage, M.fuselage);
  fuselage.rotation.z = Math.PI / 2; // capsule axis -> X
  plane.add(fuselage);

  const windows = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.12, 0.78), M.windowStrip);
  windows.position.set(0.6, 0.12, 0);
  plane.add(windows);
  plane.userData.windowStrip = windows;

  const wing = new THREE.Mesh(G.wing, M.wing);
  wing.position.set(-0.1, -0.18, 0);
  plane.add(wing);

  const wingletL = new THREE.Mesh(G.wingletL, M.wing);
  wingletL.position.set(-0.35, 0.08, 3.75);
  const wingletR = new THREE.Mesh(G.wingletR, M.wing);
  wingletR.position.set(-0.35, 0.08, -3.75);
  plane.add(wingletL, wingletR);

  const tailH = new THREE.Mesh(G.tailH, M.wing);
  tailH.position.set(-2.0, 0.18, 0);
  const tailV = new THREE.Mesh(G.tailV, M.wing);
  tailV.position.set(-2.0, 0.7, 0);
  plane.add(tailH, tailV);

  const engineL = new THREE.Mesh(G.engine, M.engine);
  engineL.rotation.z = Math.PI / 2;
  engineL.position.set(0.25, -0.5, 1.7);
  const engineR = new THREE.Mesh(G.engine, M.engine);
  engineR.rotation.z = Math.PI / 2;
  engineR.position.set(0.25, -0.5, -1.7);
  plane.add(engineL, engineR);

  // Navigation lights: red = port (left, +Z side here), green = starboard, white tail strobe.
  const navL = new THREE.Mesh(G.beacon, M.navRed);
  navL.position.set(-0.1, -0.15, 3.85);
  const navR = new THREE.Mesh(G.beacon, M.navGreen);
  navR.position.set(-0.1, -0.15, -3.85);
  const strobe = new THREE.Mesh(G.beacon, M.strobe);
  strobe.position.set(-2.45, 0.2, 0);
  strobe.scale.setScalar(1.25);
  plane.add(navL, navR, strobe);
  plane.userData.strobe = strobe;

  plane.traverse(o => {
    if (o.isMesh) {
      o.castShadow = false;
      o.receiveShadow = false;
    }
    // Same layers as the railway facades so the outdoor sun illuminates the jet
    // and the (0+1+2)-enabled camera always sees it.
    o.layers.set(1);
    o.layers.enable(2);
  });
  // Engine exhaust world anchors for the two contrails.
  plane.userData.engineL = new THREE.Object3D();
  plane.userData.engineL.position.set(-0.35, -0.5, 1.7);
  plane.userData.engineR = new THREE.Object3D();
  plane.userData.engineR.position.set(-0.35, -0.5, -1.7);
  plane.add(plane.userData.engineL, plane.userData.engineR);
  return plane;
}

function randomFlight(id) {
  const roll = Math.random();
  const altitude = THREE.MathUtils.randFloat(34, 74);
  const speed = THREE.MathUtils.randFloat(17, 27);
  const halfLength = THREE.MathUtils.randFloat(230, 280);

  // Crossing centre inside the visible sky window; every flight rolls its own
  // heading so jets no longer all slide along the same lateral lane.
  const center = new THREE.Vector3(
    THREE.MathUtils.randFloat(-45, 45),
    altitude,
    THREE.MathUtils.randFloat(-260, -135));
  let dir;
  if (roll < 0.60) {
    // Lateral crossing (eastbound or westbound) with a slight diagonal tilt.
    const tilt = THREE.MathUtils.degToRad(THREE.MathUtils.randFloat(-25, 25));
    dir = new THREE.Vector3(Math.cos(tilt), 0, Math.sin(tilt));
    if (Math.random() < 0.5) dir.negate();
  } else if (roll < 0.85) {
    // Diagonal crossing, all four corner-to-corner directions.
    const base = THREE.MathUtils.degToRad(THREE.MathUtils.randFloat(35, 60));
    dir = new THREE.Vector3(
      Math.cos(base) * (Math.random() < 0.5 ? 1 : -1),
      0,
      Math.sin(base) * (Math.random() < 0.5 ? 1 : -1));
  } else {
    // Along-view flight: inbound toward the balcony or outbound away from it.
    const tilt = THREE.MathUtils.degToRad(THREE.MathUtils.randFloat(-15, 15));
    dir = new THREE.Vector3(Math.sin(tilt), 0, Math.cos(tilt));
    if (Math.random() < 0.5) dir.negate();
  }

  const clampRoute = v => new THREE.Vector3(
    THREE.MathUtils.clamp(v.x, -320, 320),
    v.y,
    THREE.MathUtils.clamp(v.z, -340, 60));
  const start = clampRoute(new THREE.Vector3(
    center.x - dir.x * halfLength,
    altitude + THREE.MathUtils.randFloat(-4, 4),
    center.z - dir.z * halfLength));
  const end = clampRoute(new THREE.Vector3(
    center.x + dir.x * halfLength,
    altitude + THREE.MathUtils.randFloat(-5, 5),
    center.z + dir.z * halfLength));
  return {
    id,
    start,
    end,
    speed,
    scale: THREE.MathUtils.randFloat(1.4, 2.2),
    bank: (Math.random() < 0.5 ? -1 : 1) * THREE.MathUtils.randFloat(0.03, 0.09),
    bobPhase: Math.random() * Math.PI * 2,
  };
}

export function createAirplaneTraffic(scene, options = {}) {
  const params = new URLSearchParams(typeof location !== 'undefined' ? location.search : '');
  const enabled = options.enabled ?? params.get('planes') !== 'off';
  const group = new THREE.Group();
  group.name = 'Occasional airliner traffic';
  scene.add(group);

  const maxConcurrent = options.maxConcurrent ?? 2;
  // Rare flybys: a quiet sky with a jet every ~2 min at best, ~3.5 min at most.
  const minInterval = options.minInterval ?? 120;
  const maxInterval = options.maxInterval ?? 210;

  const jets = [];
  // First flyby arrives soon after load so the new headings are easy to
  // verify; every gap after that stretches to minutes.
  let nextSpawnIn = enabled ? (options.initialDelay ?? 10.0) : Infinity;
  let nextId = 1;
  let totalSpawned = 0;
  const _v = new THREE.Vector3();
  const _eL = new THREE.Vector3();
  const _eR = new THREE.Vector3();

  function spawn() {
    if (!enabled || jets.length >= maxConcurrent) return null;
    const flight = randomFlight(nextId++);
    const mesh = buildAirliner();
    mesh.scale.setScalar(flight.scale);
    mesh.position.copy(flight.start);
    group.add(mesh);
    const jet = {
      flight,
      mesh,
      t: 0,
      duration: flight.start.distanceTo(flight.end) / flight.speed,
      trails: [new Contrail(scene), new Contrail(scene)],
    };
    jets.push(jet);
    totalSpawned++;
    return jet;
  }

  function despawn(index) {
    const jet = jets[index];
    group.remove(jet.mesh);
    jet.trails.forEach(t => t.dispose(scene));
    jets.splice(index, 1);
  }

  function update(delta, elapsed, camera) {
    if (!enabled) return;
    // Scheduler: occasional flybys, never a crowded sky.
    nextSpawnIn -= delta;
    if (nextSpawnIn <= 0) {
      if (jets.length < maxConcurrent && Math.random() < 0.85) spawn();
      nextSpawnIn = THREE.MathUtils.randFloat(minInterval, maxInterval);
    }
    for (let i = jets.length - 1; i >= 0; i--) {
      const jet = jets[i];
      jet.t += delta;
      const k = jet.t / jet.duration;
      if (k >= 1) {
        despawn(i);
        continue;
      }
      // Linear cruise with a barely-there vertical breathing so contrails stay smooth.
      jet.mesh.position.lerpVectors(jet.flight.start, jet.flight.end, k);
      jet.mesh.position.y += Math.sin(elapsed * 0.5 + jet.flight.bobPhase) * 0.35;
      _v.subVectors(jet.flight.end, jet.flight.start).normalize();
      jet.mesh.rotation.set(0, Math.atan2(-_v.z, _v.x), jet.flight.bank);

      // Twin engine contrails.
      jet.mesh.userData.engineL.getWorldPosition(_eL);
      jet.mesh.userData.engineR.getWorldPosition(_eR);
      jet.trails[0].emit(_eL, delta);
      jet.trails[1].emit(_eR, delta);
      if (camera) {
        jet.trails[0].updateMesh(camera);
        jet.trails[1].updateMesh(camera);
      }

      // Rhythmic double-strobe on the tail beacon, steady wingtip nav lights.
      const cycle = (elapsed * 0.9 + jet.flight.bobPhase) % 2.0;
      const flash = (cycle < 0.1) || (cycle > 0.2 && cycle < 0.3);
      const s = jet.mesh.userData.strobe;
      if (s) {
        s.visible = flash;
        s.scale.setScalar(flash ? 1.6 : 1.25);
      }
    }
  }

  function status() {
    return {
      enabled,
      active: jets.length,
      totalSpawned,
      nextSpawnIn: Math.round(nextSpawnIn * 10) / 10,
    };
  }

  function dispose() {
    for (let i = jets.length - 1; i >= 0; i--) despawn(i);
    scene.remove(group);
  }

  return { group, update, status, dispose, spawnNow: spawn };
}
