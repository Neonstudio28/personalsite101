// The balcony's sky: the real pre-dawn blue-hour sky over Tokyo, plus bounded 3D clouds.
//
// Default: a physically based twilight baked by work/bake_sky.mjs for one real morning
// (see balcony_output/sky/sky.json): single-scattering atmosphere after wwwtyro/glsl-atmosphere
// with the Earth's shadow, ozone and a multiple-scattering fill; the Yale Bright Star
// Catalog stars where they really were; the planets; and the crescent Moon from NASA's LRO
// colour map, lit from the true Sun direction (with earthshine on its dark side).
// ?sky=painted keeps the earlier art-directed gradient for comparison.
import * as THREE from 'three';
import { createCloudNoise, dawnCloudGLSL } from './dawn_clouds.js?v=real-sky-1';

// ── 1. Sky Dome Shader ────────────────────────────────────────────────────────
// Uses .xyww projection so depth is strictly 1.0 (infinity).
// Foreground architecture (pergola, ceiling, walls, railway) ALWAYS occludes the sky.
const SkyVertexShader = /* glsl */`
  precision highp float;
  varying vec3 vWorldDir;

  void main() {
    // Direction from camera (origin of sky sphere) through vertex
    vWorldDir = normalize(position);
    vec4 p = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    gl_Position = p.xyww; // Force z/w = 1.0 (infinite depth)
  }
`;

const SkyFragmentShader = /* glsl */`
  precision highp float;

  uniform float uTime;
  uniform vec3  uSunDirection;
  uniform float uSunSize;
  uniform float uSunIntensity;
  uniform float uSunGlowSize;

  // 5-stop dawn gradient (horizon -> zenith)
  uniform vec3  uHorizonColor;
  uniform vec3  uLowMidColor;
  uniform vec3  uMidColor;
  uniform vec3  uUpperMidColor;
  uniform vec3  uSkyTopColor;

  uniform float uHazeStrength;
  uniform float uScatterStrength;
  uniform float uExposure;
  uniform float uMieStrength;
  uniform float uMieDirectionality;

  // Real blue-hour sky (uMode = 1 once its data has loaded)
  uniform float uMode;
  uniform sampler2D uAtmosphere;   // baked twilight radiance, elevation-warped equirect
  uniform sampler2D uStars;        // star map, pow(flux, 1/2.2)
  uniform sampler2D uMoonTex;      // NASA LRO colour map
  uniform vec3  uTrueSun;          // the Sun below the horizon
  uniform vec3  uMoonDir;
  uniform vec3  uCelestialNorth;
  uniform float uMoonRadius;       // radians, as drawn
  uniform float uMoonGain;
  uniform float uEarthshine;
  uniform float uStarGain;
  uniform float uCityGlow;
  uniform vec3  uPlanetDir[3];
  uniform float uPlanetFlux[3];
  // shooting stars: tail/head directions, progress 0..1 (negative = none), brightness
  uniform vec3  uMeteorFrom[2];
  uniform vec3  uMeteorTo[2];
  uniform float uMeteorPhase[2];
  uniform float uMeteorBright[2];

  varying vec3 vWorldDir;

  // Henyey-Greenstein Mie scattering for realistic solar halo
  ${dawnCloudGLSL}
  float HGPhase(float cosTheta, float g) {
    float g2 = g * g;
    float denom = 1.0 + g2 - 2.0 * g * cosTheta;
    return (1.0 - g2) / (4.0 * 3.14159265 * pow(max(denom, 0.0001), 1.5));
  }

  vec3 skyGradient(float t) {
    if (t < 0.08) {
      float s = t / 0.08;
      return mix(uHorizonColor, uLowMidColor, s * s);
    } else if (t < 0.25) {
      float s = (t - 0.08) / 0.17;
      return mix(uLowMidColor, uMidColor, s);
    } else if (t < 0.52) {
      float s = (t - 0.25) / 0.27;
      return mix(uMidColor, uUpperMidColor, s * s);
    } else {
      float s = (t - 0.52) / 0.48;
      return mix(uUpperMidColor, uSkyTopColor, s);
    }
  }

  vec3 paintedSky(vec3 dir) {
    float elevation = dir.y;
    float t = clamp(elevation, 0.0, 1.0);

    float cosTheta = dot(dir, normalize(uSunDirection));
    float sunDot   = max(cosTheta, 0.0);

    // 1. Sky base gradient
    vec3 skyColor = skyGradient(t);

    // 2. Restrained dawn solar halo
    float mie = uMieStrength * HGPhase(cosTheta, uMieDirectionality);
    vec3 sunGlow = vec3(1.15, 0.65, 0.25) * mie * uScatterStrength;
    skyColor += sunGlow * (1.0 - t * 0.70);

    // 3. Broad, low-intensity horizon glow
    float wideGlow = pow(sunDot, 4.0) * 0.45 * uScatterStrength;
    skyColor += vec3(1.10, 0.60, 0.20) * wideGlow * (1.0 - t * 0.6);

    // 4. Horizon haze
    float hazeFactor = exp(-max(elevation, 0.0) * 4.5) * uHazeStrength;
    vec3 hazeColor   = uHorizonColor * 1.15 + vec3(0.08, 0.03, -0.02);
    skyColor = mix(skyColor, hazeColor, hazeFactor * 0.75);

    // 5. Below horizon earth tint
    if (elevation < 0.0) {
      float below = smoothstep(0.0, 0.20, -elevation);
      skyColor = mix(skyColor, vec3(0.055, 0.085, 0.16), below);
    }

    // 6. Analytic low dawn disk
    float sunAngle = acos(clamp(cosTheta, -1.0, 1.0));
    float diskMask = 1.0 - smoothstep(uSunSize * 0.85, uSunSize * 1.05, sunAngle);
    float glowMask = exp(-max(sunAngle - uSunSize, 0.0) / (uSunGlowSize * 0.35));
    glowMask = pow(glowMask, 1.8) * 0.60;

    vec3 sunCenter = vec3(1.0, 0.96, 0.78);
    vec3 sunEdge   = vec3(1.0, 0.68, 0.22);
    float rimBlend = smoothstep(uSunSize * 0.3, uSunSize, sunAngle);
    vec3 sunColor  = mix(sunCenter, sunEdge, rimBlend) * uSunIntensity;

    skyColor += sunColor * diskMask;
    skyColor += sunEdge  * glowMask * uSunIntensity * 0.40;
    return skyColor;
  }

  // ---- real blue-hour sky ----
  const float SKY_PI = 3.14159265;
  float hash12(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

  vec3 realSky(vec3 dir) {
    float e = asin(clamp(dir.y, -1.0, 1.0));
    float u = atan(dir.x, -dir.z) / (2.0 * SKY_PI) + 0.5;
    // the bake stores rows top-down; a DataTexture's first row is v = 0
    // below the horizon the bake holds dark ground; use the horizon's own light instead
    float eh = max(e, 0.002);
    float tw = sqrt(eh / (0.5 * SKY_PI));
    vec3 sky = texture2D(uAtmosphere, vec2(u, 1.0 - (tw + 1.0) * 0.5)).rgb;

    // Tokyo's light pollution: a warm, low glow on every horizon
    float low = max(dir.y, 0.0);
    sky += uCityGlow * exp(-low * 8.0) * vec3(0.95, 0.62, 0.42);

    // below the horizon (glimpsed between buildings): city haze, not black ground
    if (dir.y < 0.0) sky = mix(sky, vec3(0.05, 0.065, 0.11), smoothstep(0.0, 0.12, -dir.y));

    // Light from objects beyond the atmosphere is dimmed by the air in front (airmass).
    float airmass = 1.0 / max(dir.y + 0.03 * exp(-dir.y * 12.0), 0.035);
    float extinction = exp(-0.12 * airmass);

    // stars, twinkling more as they near the horizon
    if (dir.y > -0.01) {
      vec2 suv = vec2(u, asin(clamp(dir.y, -1.0, 1.0)) / SKY_PI + 0.5);
      vec3 star = pow(texture2D(uStars, suv).rgb, vec3(2.2));
      float id = hash12(floor(suv * vec2(4096.0, 2048.0) / 3.0));
      float scint = 1.0 + (0.10 + 0.35 * exp(-dir.y * 5.0)) * sin(uTime * (2.5 + id * 7.0) + id * 50.0);
      sky += star * uStarGain * extinction * scint;
    }

    // planets: steadier, brighter points with a little glow
    for (int i = 0; i < 3; i++) {
      if (uPlanetFlux[i] <= 0.0) continue;
      float a = acos(clamp(dot(dir, uPlanetDir[i]), -1.0, 1.0));
      float s = 0.0016;
      sky += vec3(1.0, 0.96, 0.88) * uPlanetFlux[i] * extinction * (exp(-0.5 * a * a / (s * s)) + 0.012 * exp(-a / 0.012));
    }

    // shooting stars: a thin streak brightest at its head, fading in and out over its flight
    for (int i = 0; i < 2; i++) {
      float ph = uMeteorPhase[i];
      if (ph < 0.0) continue;
      vec3 head = normalize(mix(uMeteorFrom[i], uMeteorTo[i], ph));
      vec3 tail = normalize(mix(uMeteorFrom[i], uMeteorTo[i], max(ph - 0.38, 0.0)));
      vec3 seg = head - tail;
      float len2 = max(dot(seg, seg), 1e-10);
      float k = clamp(dot(dir - tail, seg) / len2, 0.0, 1.0);
      float dist = length(dir - (tail + seg * k));
      float life = sin(3.14159265 * ph);                     // in, peak, out
      float streak = exp(-0.5 * dist * dist / (0.0007 * 0.0007)) * k * k;
      float headGlow = exp(-length(dir - head) / 0.0016);
      sky += vec3(0.86, 1.0, 0.93) * uMeteorBright[i] * life * (streak + 0.6 * headGlow) * extinction;
    }

    // the Moon: a sphere textured with the LRO map, lit by the true Sun. The sky (the air
    // in front of it) is added on top, which is why its dark side shows sky, not black.
    float cm = dot(dir, uMoonDir);
    if (cm > cos(uMoonRadius * 6.0)) {
      vec3 f = uMoonDir;
      vec3 north = normalize(uCelestialNorth - f * dot(uCelestialNorth, f));
      vec3 right = cross(f, north);                 // lunar east limb appears on the right
      vec2 p = vec2(dot(dir, right), dot(dir, north)) / sin(uMoonRadius);
      float r = length(p);
      float lit = 0.0;
      if (r < 1.0) {
        float z = sqrt(1.0 - r * r);
        vec3 n = right * p.x + north * p.y - f * z;  // surface normal facing us
        float lon = atan(dot(n, right), dot(n, -f)), lat = asin(clamp(dot(n, north), -1.0, 1.0));
        vec3 albedo = pow(texture2D(uMoonTex, vec2(lon / (2.0 * SKY_PI) + 0.5, lat / SKY_PI + 0.5)).rgb, vec3(2.2));
        float mu0 = max(dot(n, uTrueSun), 0.0), mu = max(z, 0.001);
        lit = 2.0 * mu0 / (mu0 + mu);                 // Lommel-Seeliger: the Moon's flat-looking disc
        float limb = 1.0 - smoothstep(0.93, 1.0, r);
        // low on the horizon the Moon looks warmer: the same reddening as the dawn glow
        vec3 tint = mix(vec3(1.0, 0.72, 0.52), vec3(1.0, 0.93, 0.85), clamp(dir.y * 4.0, 0.0, 1.0));
        sky += albedo * (lit * uMoonGain * tint + uEarthshine) * extinction * limb;
      }
      // a soft aureole of moonlight scattered close to the disc
      float ang = acos(clamp(cm, -1.0, 1.0));
      sky += vec3(1.0, 0.86, 0.72) * uMoonGain * 0.004 * exp(-max(ang - uMoonRadius, 0.0) / (uMoonRadius * 1.2)) * extinction;
    }
    return sky;
  }

  void main() {
    vec3 dir = normalize(vWorldDir);
    vec3 skyColor = uMode > 0.5 ? realSky(dir) : paintedSky(dir);

    // Integrate cloud radiance/transmittance into the linear sky BEFORE the
    // single tone-map/output transform. Opaque depth rejects foreground pixels.
    vec4 cloud = integrateDawnClouds(dir, normalize(uSunDirection));
    skyColor = cloud.rgb + cloud.a * skyColor;

    // Dither to eliminate color banding
    skyColor *= uExposure;
    vec2 fc = gl_FragCoord.xy;
    float noise = fract(sin(dot(fc, vec2(127.1, 311.7))) * 43758.5453);
    skyColor += (noise - 0.5) / 255.0 * 2.0;

    gl_FragColor = vec4(max(skyColor, vec3(0.0)), 1.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

// Load the baked real sky (sky.json, atmosphere.bin, stars.jpg, moon.jpg) and switch the
// shader over once everything has arrived; until then the painted sky shows.
async function loadRealSky(base, uniforms, onReady) {
  const meta = await (await fetch(base + 'sky.json')).json();
  const bin = await (await fetch(base + meta.atmosphere.file)).arrayBuffer();
  const atm = new THREE.DataTexture(new Uint16Array(bin), meta.atmosphere.width, meta.atmosphere.height, THREE.RGBAFormat, THREE.HalfFloatType);
  atm.wrapS = THREE.RepeatWrapping; atm.wrapT = THREE.ClampToEdgeWrapping;
  atm.magFilter = THREE.LinearFilter; atm.minFilter = THREE.LinearFilter; atm.generateMipmaps = false;
  atm.needsUpdate = true;
  const loader = new THREE.TextureLoader();
  const [stars, moon] = await Promise.all([loader.loadAsync(base + meta.starMap.file), loader.loadAsync(base + 'moon.jpg')]);
  stars.colorSpace = THREE.NoColorSpace;   // encoded data, decoded in the shader
  stars.wrapS = THREE.RepeatWrapping; stars.wrapT = THREE.ClampToEdgeWrapping;
  stars.minFilter = THREE.LinearFilter; stars.generateMipmaps = false;   // no mip seam at the wrap
  moon.colorSpace = THREE.NoColorSpace;
  moon.wrapS = THREE.RepeatWrapping; moon.minFilter = THREE.LinearFilter; moon.generateMipmaps = false;

  const params = new URLSearchParams(location.search);
  // The Moon is drawn 2.4x its true 0.5 deg, as a telephoto photo shows it; at true size a thin
  // crescent is only a pixel or two wide on screen. ?moonScale=1 shows it at true size.
  const moonScale = Number(params.get('moonScale')) || 2.4;
  uniforms.uAtmosphere.value = atm;
  uniforms.uStars.value = stars;
  uniforms.uMoonTex.value = moon;
  uniforms.uTrueSun.value.fromArray(meta.sun.dir).normalize();
  uniforms.uMoonDir.value.fromArray(meta.moon.dir).normalize();
  uniforms.uCelestialNorth.value.fromArray(meta.northCelestialPole).normalize();
  uniforms.uMoonRadius.value = THREE.MathUtils.degToRad(meta.moon.angularRadiusDeg) * moonScale;
  meta.planets.slice(0, 3).forEach((p, i) => {
    uniforms.uPlanetDir.value[i].fromArray(p.dir).normalize();
    // same scale as the star map: Sirius (V = -1.46) peaks near 2 after the star gain
    uniforms.uPlanetFlux.value[i] = 2.1 * Math.pow(10, -0.4 * (p.mag + 1.46));
  });
  // Clouds before sunrise sit in the Earth's shadow: no direct sun, lit by the sky and the city.
  uniforms.uCloudDirect.value = 0;
  uniforms.uCloudSkyLight.value = 0.55;
  uniforms.uCloudCityGlow.value.set(0.11, 0.06, 0.035);
  // A clear pre-dawn sky: a few scattered clouds, not the painted sky's deck.
  if (!params.has('clouds')) { uniforms.uCloudAmount.value = 0.85; uniforms.uCloudClearing.value = Number(params.get('clearing') ?? 0.18); }
  uniforms.uMode.value = 1;
  onReady(meta);
}

export function createLivingSky(scene, sunDirection, optimizeOverdraw = true) {
  const skyGroup = new THREE.Group();
  skyGroup.name = 'Procedural Living Sky & Volumetric Clouds';

  // 1. Sky Dome Mesh
  // Shared art-directed dawn light direction
  const lowSunDir = sunDirection.clone().normalize();
  const cloudNoise = createCloudNoise();
  const cloudParams = new URLSearchParams(location.search);
  // Repeatable cloud-on/off/reference QA without pausing any other animation.
  const fixedCloudTime = cloudParams.has('cloudTime') ? Number(cloudParams.get('cloudTime'))
    : (window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : NaN);

  const skyUniforms = {
    uTime:              { value: 0 },
    uCloudNoise:        { value: cloudNoise },
    uCloudAmount:       { value: cloudParams.get('clouds') === 'off' ? 0 : 1.25 },
    uCloudSteps:        { value: cloudParams.get('clouds') === 'reference' ? 96 : 32 },
    uCloudLightSteps:   { value: cloudParams.get('clouds') === 'reference' ? 8 : 2 },
    uCloudCamera:       { value: new THREE.Vector3() },
    uCloudDirect:       { value: 1 },
    uCloudSkyLight:     { value: 1 },
    uCloudCityGlow:     { value: new THREE.Vector3(0, 0, 0) },
    uCloudClearing:     { value: 0 },
    uSunDirection:      { value: lowSunDir },
    uSunSize:           { value: 0.012 },
    uSunIntensity:      { value: 0.65 },
    uSunGlowSize:       { value: 0.085 },

    // Scene-linear cool dawn; a small pale peach solar glow, not an orange wash.
    // Tone mapping and output conversion are applied once in the shader.
    uHorizonColor:      { value: new THREE.Vector3(0.09, 0.17, 0.35) },
    uLowMidColor:       { value: new THREE.Vector3(0.060, 0.14, 0.34) },
    uMidColor:          { value: new THREE.Vector3(0.035, 0.10, 0.30) },
    uUpperMidColor:     { value: new THREE.Vector3(0.021, 0.07, 0.23) },
    uSkyTopColor:       { value: new THREE.Vector3(0.014, 0.043, 0.16) },

    uHazeStrength:      { value: 0.35 },
    uScatterStrength:   { value: 0.16 },
    uExposure:          { value: 0.85 },
    uMieStrength:       { value: 0.15 },
    uMieDirectionality: { value: 0.72 },

    uMode:              { value: 0 },
    uAtmosphere:        { value: null },
    uStars:             { value: null },
    uMoonTex:           { value: null },
    uTrueSun:           { value: new THREE.Vector3(0, -1, 0) },
    uMoonDir:           { value: new THREE.Vector3(0, -1, 0) },
    uCelestialNorth:    { value: new THREE.Vector3(0, 1, 0) },
    uMoonRadius:        { value: 0.0045 },
    uMoonGain:          { value: 40 },
    uEarthshine:        { value: 0.09 },
    uStarGain:          { value: 9 },
    uCityGlow:          { value: 0.05 },
    uPlanetDir:         { value: [new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, -1, 0), new THREE.Vector3(0, -1, 0)] },
    uPlanetFlux:        { value: [0, 0, 0] },
    uMeteorFrom:        { value: [new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 1, 0)] },
    uMeteorTo:          { value: [new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 1, 0)] },
    uMeteorPhase:       { value: [-1, -1] },
    uMeteorBright:      { value: [0, 0] },
  };

  const skyMat = new THREE.ShaderMaterial({
    vertexShader: SkyVertexShader,
    fragmentShader: SkyFragmentShader,
    uniforms: skyUniforms,
    side: THREE.BackSide,
    depthWrite: false,
    depthTest: true,
    depthFunc: THREE.LessEqualDepth,
  });

  // Sphere centered on camera
  const skyGeo = new THREE.SphereGeometry(1000, 64, 48);
  const skyMesh = new THREE.Mesh(skyGeo, skyMat);
  // Opaque architecture fills depth first. The infinite-depth sky then shades
  // only uncovered pixels. The volume is integrated inside this sky draw.
  skyMesh.renderOrder = optimizeOverdraw ? 10000 : -50;
  skyGroup.add(skyMesh);


  scene.add(skyGroup);

  let realSkyInfo = null;
  if (cloudParams.get('sky') !== 'painted') {
    loadRealSky('balcony_output/sky/', skyUniforms, meta => {
      realSkyInfo = { timeJST: meta.timeJST, site: meta.site.name, sunAltitude: meta.sun.altitude, moonAltitude: meta.moon.altitude,
        moonIlluminated: meta.moon.illuminatedFraction, planets: meta.planets.map(p => p.name), stars: meta.starMap.starsAboveHorizon };
    }).catch(error => console.warn('Real sky could not load; keeping the painted sky.', error));
  }

  // Shooting stars: sporadic meteors now and then, placed in the sky in front of the camera
  // (10-35 deg up), so a visitor actually gets to see one. Off with ?meteors=off or reduced motion.
  const meteorsOn = cloudParams.get('meteors') !== 'off' && !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const meteorEvery = [Number(cloudParams.get('meteorMin')) || 18, Number(cloudParams.get('meteorMax')) || 55];
  const meteors = [null, null];
  let nextMeteor = 6 + Math.random() * 8, lastTime = null;
  const _f = new THREE.Vector3();
  const fromAltAz = (alt, az) => new THREE.Vector3(Math.sin(az) * Math.cos(alt), Math.sin(alt), -Math.cos(az) * Math.cos(alt));
  function launchMeteor(camera) {
    const slot = meteors.findIndex(m => !m);
    if (slot < 0) return;
    camera.getWorldDirection(_f);
    const facing = Math.atan2(_f.x, -_f.z);
    const r = THREE.MathUtils.randFloat;
    const alt = THREE.MathUtils.degToRad(r(14, 35)), az = facing + THREE.MathUtils.degToRad(r(-30, 30));
    const angle = r(-Math.PI * 0.85, -Math.PI * 0.15);   // heading downward, to the left or right
    const length = THREE.MathUtils.degToRad(r(6, 18));
    const from = fromAltAz(alt, az);
    const to = fromAltAz(alt + Math.sin(angle) * length, az + Math.cos(angle) * length / Math.max(Math.cos(alt), 0.3));
    meteors[slot] = { from, to, age: 0, life: r(0.45, 1.1), bright: r(2.5, 9) };
  }
  function updateMeteors(time, camera) {
    const dt = lastTime === null ? 0 : Math.min(Math.max(time - lastTime, 0), 0.25);
    lastTime = time;
    if (!meteorsOn || skyUniforms.uMode.value < 0.5 || !camera) return;
    nextMeteor -= dt;
    if (nextMeteor <= 0) { launchMeteor(camera); nextMeteor = THREE.MathUtils.randFloat(meteorEvery[0], meteorEvery[1]); }
    meteors.forEach((m, i) => {
      if (!m) { skyUniforms.uMeteorPhase.value[i] = -1; return; }
      m.age += dt;
      const ph = m.age / m.life;
      if (ph >= 1) { meteors[i] = null; skyUniforms.uMeteorPhase.value[i] = -1; return; }
      skyUniforms.uMeteorFrom.value[i].copy(m.from);
      skyUniforms.uMeteorTo.value[i].copy(m.to);
      skyUniforms.uMeteorPhase.value[i] = ph;
      skyUniforms.uMeteorBright.value[i] = m.bright;
    });
  }

  function update(time, camera) {
    updateMeteors(time, camera);
    if (camera) {
      // Keep skydome centered on camera
      skyMesh.position.copy(camera.position);
      skyUniforms.uCloudCamera.value.copy(camera.position);
    }

    skyUniforms.uTime.value = Number.isFinite(fixedCloudTime) ? Math.max(0,fixedCloudTime) : time;
  }

  function dispose() {
    scene.remove(skyGroup);
    skyGroup.traverse(o => { if (o.geometry) o.geometry.dispose(); });
    skyMat.dispose(); cloudNoise.dispose();
    for (const t of [skyUniforms.uAtmosphere.value, skyUniforms.uStars.value, skyUniforms.uMoonTex.value]) t?.dispose();
  }
  return { skyGroup, update, dispose, get realSky() { return realSkyInfo; },
    // test hook: show a shooting star now
    launchMeteor: camera => launchMeteor(camera),
    cloudInfo:{kind:'bounded 3D raymarch',steps:skyUniforms.uCloudSteps.value,lightSteps:skyUniforms.uCloudLightSteps.value,enabled:skyUniforms.uCloudAmount.value>0,altitudeMetres:[180,500],maxDistanceMetres:6500,noiseBytes:299593,cloudShadowPasses:0,temporalHistory:false} };
}
