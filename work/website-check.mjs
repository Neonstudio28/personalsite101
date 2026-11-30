
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const canvas = document.getElementById('viewer');
const loaderBox = document.getElementById('loader');
const loadBar = document.querySelector('#loadbar > div');
const loadMsg = document.getElementById('loadmsg');
const errBox = document.getElementById('err');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
// Cozy blue-hour sky: luminous indigo, purple mid, warm glow at the horizon.
{
  const c = document.createElement('canvas');
  c.width = 256; c.height = 512;
  const g = c.getContext('2d');
  const grad = g.createLinearGradient(0, 0, 0, 512);
  grad.addColorStop(0.0, '#101238');
  grad.addColorStop(0.42, '#2c2a62');
  grad.addColorStop(0.58, '#65405f');
  grad.addColorStop(0.66, '#b4645c');
  grad.addColorStop(0.74, '#453055');
  grad.addColorStop(1.0, '#181226');
  g.fillStyle = grad;
  g.fillRect(0, 0, 256, 512);
  const skyTex = new THREE.CanvasTexture(c);
  skyTex.colorSpace = THREE.SRGBColorSpace;
  scene.background = skyTex;
}
// No neutral studio environment: mood comes from lanterns + the evening sky only.

// Evening ambience: gentle blue fill; lanterns lead but don't blast.
scene.add(new THREE.HemisphereLight(0x6a70c0, 0x2a1c12, 0.58));
const dusk = new THREE.DirectionalLight(0x8a9bff, 0.55);
dusk.position.set(6, 9, 4);
dusk.castShadow = true;
dusk.shadow.mapSize.set(4096, 4096);
dusk.shadow.camera.left = -6; dusk.shadow.camera.right = 6;
dusk.shadow.camera.top = 6; dusk.shadow.camera.bottom = -6;
dusk.shadow.bias = -0.0004;
dusk.shadow.normalBias = 0.02;
scene.add(dusk);

// Warm practicals at the Blender lantern positions (physical falloff, decay 2).
const lanterns = [];
// NOTE: the GLB exporter converts Blender (x,y,z) -> three.js (x,z,-y).
// Every position below is already converted — do NOT paste raw Blender coords.
function addLantern(x, y, z, color, intensity, distance) {
  const p = new THREE.PointLight(color, intensity, distance, 2);
  p.position.set(x, y, z);
  p.userData.base = intensity;
  p.userData.phase = Math.random() * Math.PI * 2;
  scene.add(p);
  lanterns.push(p);
}
// Evening: lantern practicals on (physical falloff, decay 2).
addLantern(-1.80, 2.78, -1.20, 0xffb45e, 20, 12); // faceted pendant
addLantern(1.88, 0.55, 1.05, 0xff9a3c, 8, 7);    // floor lantern
addLantern(-2.15, 1.45, -1.08, 0xff9a3c, 2.5, 4);   // shelf lantern
addLantern(0.00, 3.05, -2.54, 0xffd9a0, 6.5, 10);   // fairy-light string
addLantern(0.00, 3.15, -0.90, 0xffb45e, 5, 8);    // roof swag glow A
addLantern(0.00, 3.15, 1.20, 0xffb45e, 5, 8);     // roof swag glow B
addLantern(0.00, 0.35, 0.00, 0xff9a3c, 2, 5);     // faint bounce under the table

// The camera starts on the balcony and looks beyond the railing toward the
// compressed railway neighborhood. OrbitControls stays enabled so the whole
// authored scene can still be inspected.
const camera = new THREE.PerspectiveCamera(55, 1, 0.1, 500);
camera.position.set(-1.7, 2.35, 3.5);
camera.lookAt(0.55, 0.7, -1.85);

const controls = new OrbitControls(camera, renderer.domElement);
controls.target.set(0.55, 0.7, -1.85);
controls.enableDamping = true; // free cam: orbit + zoom, gently constrained
controls.dampingFactor = 0.06;
controls.minDistance = 1.2;
controls.maxDistance = 80;
controls.maxPolarAngle = 1.53; // stay above the deck
controls.minPolarAngle = 0.15;
controls.update();

// The neighborhood is loaded from the saved Blender scene below.

function resize() {
  const wrap = document.getElementById('viewer-wrap');
  const w = wrap.clientWidth, h = wrap.clientHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  if (camera.userData.catCloseup) {
    camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(28.5) / 2) / camera.aspect));
  }
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();

const draco = new DRACOLoader();
draco.setDecoderPath('https://www.gstatic.com/draco/versioned/decoders/1.5.7/');
const loader = new GLTFLoader();
loader.setDRACOLoader(draco);
// All neighborhood meshes and animation tracks come from this Blender export.
const clock = new THREE.Clock();
const params = new URLSearchParams(location.search);
const requestedFrame = Number(params.get('frame') || 34);
let loaded = false, playing = params.get('paused') !== '1' && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
let sceneSeconds = THREE.MathUtils.clamp(Number.isFinite(requestedFrame) ? requestedFrame : 34, 1, 4320) / 24, mixer, railwayRoot;
const cableMeshes = [], emissionTracks = [], sourceLights = [];
const timeline = document.getElementById('scene-time');
const dayLabel = document.getElementById('scene-day');
const toggle = document.getElementById('train-toggle');
const loadState = { balcony: 0, railway: 0 };
let debugStats = {}, lastDiagnosticTime = -1;

function loadAsset(url, label) {
  return new Promise((resolve, reject) => loader.load(url, resolve, event => {
    if (event.total) loadState[label] = event.loaded / event.total;
    const progress = Math.round((loadState.balcony + loadState.railway) * 50);
    loadBar.style.width = progress + '%';
    loadMsg.textContent = progress === 100
      ? 'Preparing the original Blender scene…'
      : 'Loading balcony and Blender neighborhood… ' + progress + '%';
  }, reject));
}

function setPlaying(value) {
  playing = value;
  toggle.textContent = playing ? 'Pause scene' : 'Play scene';
  toggle.classList.toggle('active', playing);
  toggle.setAttribute('aria-pressed', String(playing));
}
setPlaying(playing);
toggle.addEventListener('click', () => setPlaying(!playing));
timeline.addEventListener('input', () => {
  sceneSeconds = Number(timeline.value) / 24;
  if (mixer) mixer.setTime(sceneSeconds);
});

function cameraPreset(position, target, lens = 55, catCloseup = false) {
  controls.enableDamping = false;
  controls.reset();
  camera.position.set(...position);
  camera.fov = lens;
  camera.userData.catCloseup = catCloseup;
  if (catCloseup) camera.fov = THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(THREE.MathUtils.degToRad(28.5) / 2) / camera.aspect));
  camera.updateProjectionMatrix();
  controls.target.set(...target);
  controls.update();
  controls.enableDamping = true;
}
document.getElementById('balcony-focus').addEventListener('click', () =>
  cameraPreset([-1.7, 2.35, 3.5], [.55, .7, -1.85]));
document.getElementById('railway-focus').addEventListener('click', () =>
  // The lookout camera saved in the Blender file, converted to glTF axes.
  cameraPreset([.1, 2.3, -.4], [0, -1.5, -36], 46));
document.getElementById('cat-focus').addEventListener('click', () =>
  cameraPreset([-.2, 2.075, -.75], [.905, 1.599, -2.7], 22, true));
controls.saveState();
if (params.get('view') === 'cat') document.getElementById('cat-focus').click();

// Broad soft light on the outdoor scene. This layer keeps balcony practicals
// independent from the much larger neighborhood's shadow map.
camera.layers.enable(1);
const outdoorFill = new THREE.HemisphereLight(0xb5c9ed, 0x6b6054, 1.35);
outdoorFill.layers.set(1);
scene.add(outdoorFill);
const outdoorSun = new THREE.DirectionalLight(0xffd0a0, 2.1);
outdoorSun.position.set(-30, 30, -2);
outdoorSun.target.position.set(0, 0, -36);
outdoorSun.layers.set(1);
outdoorSun.castShadow = true;
outdoorSun.shadow.mapSize.set(2048, 2048);
Object.assign(outdoorSun.shadow.camera, {left:-50,right:50,top:28,bottom:-28,near:1,far:150});
outdoorSun.shadow.bias = -.0003;
outdoorSun.shadow.normalBias = .035;
scene.add(outdoorSun, outdoorSun.target);

function prepareCable(pivot) {
  const wave = pivot.userData.blender_cable_wave;
  if (!wave) return;
  pivot.traverse(mesh => {
    if (!mesh.isMesh) return;
    const attr = mesh.geometry.attributes.position;
    const base = attr.array.slice();
    const coefficients = new Float32Array(attr.count * 2);
    // Interpolate the source spline-point driver coefficients across the tube.
    for (let i = 0; i < attr.count; i++) {
      const x = attr.getX(i);
      const points = wave.points;
      let j = 0;
      while (j < points.length - 2 && points[j + 1][0] < x) j++;
      const p = points[j], q = points[j + 1];
      const t = THREE.MathUtils.clamp((x - p[0]) / (q[0] - p[0]), 0, 1);
      coefficients[i*2] = THREE.MathUtils.lerp(p[1], q[1], t);
      coefficients[i*2+1] = THREE.MathUtils.lerp(p[2], q[2], t);
    }
    attr.setUsage(THREE.DynamicDrawUsage);
    cableMeshes.push({mesh, attr, base, coefficients, wave});
  });
}

Promise.all([
  loadAsset('balcony_output/cozy_tokyo_balcony_rebuilt_cat_web.glb?v=6', 'balcony'),
  loadAsset('balcony_output/railway_neighborhood_animated.glb?v=blender-original-1', 'railway')
]).then(([balcony, railway]) => {
  balcony.scene.name = 'Original Blender balcony';
  balcony.scene.traverse(o => {
    if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; }
  });
  scene.add(balcony.scene);
  railwayRoot = railway.scene;
  railwayRoot.name = 'Original Blender railway neighborhood';
  // Placement is baked from the merged .blend: (0, 28, -9.6) in Blender.
  // Do not normalize, rescale, re-center or reconstruct it in JavaScript.
  const materialMap = new Map();
  railwayRoot.traverse(o => {
    o.layers.set(1);
    if (o.isMesh) {
      o.castShadow = true; o.receiveShadow = true;
      const materials = Array.isArray(o.material) ? o.material : [o.material];
      materials.forEach(material => {
        const association = railway.parser.associations.get(material);
        if (association?.materials !== undefined) materialMap.set(association.materials, material);
      });
    }
  });
  scene.add(railwayRoot);
  railwayRoot.traverse(prepareCable);
  if (!railway.animations.length) throw new Error('The Blender animation clip is missing.');
  mixer = new THREE.AnimationMixer(railwayRoot);
  railway.animations.forEach(clip => mixer.clipAction(clip).play());
  mixer.setTime(sceneSeconds);
  for (const entry of railwayRoot.userData.blender_emissions || []) {
    const material = materialMap.get(entry.material_index);
    if (material) emissionTracks.push({ material, samples:entry.samples });
  }
  for (const entry of railwayRoot.userData.blender_lights || []) {
    const light = new THREE.PointLight(new THREE.Color(...entry.color), entry.energy / (4 * Math.PI), 9, 2);
    light.position.fromArray(entry.position);
    light.layers.set(1);
    scene.add(light);
    sourceLights.push({ light, samples:entry.samples, base:entry.energy });
  }
  let meshes=0, triangles=0;
  railwayRoot.traverse(o => {
    if (o.isMesh) { meshes++; triangles += (o.geometry.index?.count || o.geometry.attributes.position.count)/3; }
  });
  const trains=[];
  railwayRoot.traverse(o => { if(o.userData.motion_kind==='train') trains.push(o); });
  debugStats={ asset:'railway_neighborhood_animated.glb', source:railway.asset.extras,
    balconyAsset:'cozy_tokyo_balcony_rebuilt_cat_web.glb', cat:balcony.asset.extras,
    meshes, triangles, animationClips:railway.animations.length,
    animationTracks:railway.animations.reduce((n,clip)=>n+clip.tracks.length,0),
    trains:trains.map(o=>({livery:o.userData.livery,node:o.name})), cables:cableMeshes.length };
  // A read-only diagnostic for confirming export identity and live playback.
  window.balconySceneStatus = () => ({...debugStats,frame:Math.round(sceneSeconds*24),playing,
    trainPositions:trains.map(o=>({livery:o.userData.livery,x:o.position.x})),
    renderCalls:renderer.info.render.calls,renderTriangles:renderer.info.render.triangles});
  loaded = true;
  loaderBox.classList.add('hidden');
  console.info('Original Blender scene loaded: ' + JSON.stringify(debugStats));
}).catch(error => {
  console.error(error);
  loadMsg.textContent = 'The Blender scene could not be loaded.';
  errBox.style.display = 'block';
  errBox.textContent = error.message || String(error);
});

function sampledValue(samples, frame) {
  const f = THREE.MathUtils.clamp(frame, 0, samples.length - 1);
  const i = Math.floor(f), j = Math.min(i + 1, samples.length - 1);
  return THREE.MathUtils.lerp(samples[i], samples[j], f - i);
}

renderer.setAnimationLoop(() => {
  const delta = Math.min(clock.getDelta(), .1);
  if (loaded && playing) {
    sceneSeconds = (sceneSeconds + delta) % 180;
    mixer.update(delta);
  }
  const frame = sceneSeconds * 24;
  for (const {attr,base,coefficients,wave} of cableMeshes) {
    const ds=Math.sin(frame*wave.frequency)-Math.sin(wave.base_frame*wave.frequency);
    const dc=Math.cos(frame*wave.frequency)-Math.cos(wave.base_frame*wave.frequency);
    for(let i=0;i<attr.count;i++) attr.setZ(i,base[i*3+2]-coefficients[i*2]*ds-coefficients[i*2+1]*dc);
    attr.needsUpdate=true;
  }
  for(const {material,samples} of emissionTracks) material.emissiveIntensity=sampledValue(samples,frame);
  for(const {light,samples,base} of sourceLights) light.intensity=(samples.length?sampledValue(samples,frame):base)/(4*Math.PI);
  for(const light of lanterns) {
    light.intensity=light.userData.base*(1+.03*Math.sin(sceneSeconds*11+light.userData.phase));
  }
  if(document.activeElement!==timeline) timeline.value=String(Math.max(1,Math.round(frame)));
  dayLabel.textContent='Day '+(Math.min(2,Math.floor(frame/1440))+1)+' · '+(playing?'playing':'paused');
  controls.update();
  renderer.render(scene,camera);
  if (loaded && Math.abs(sceneSeconds-lastDiagnosticTime)>.4) {
    canvas.dataset.sceneStatus=JSON.stringify(window.balconySceneStatus());
    lastDiagnosticTime=sceneSeconds;
  }
});
