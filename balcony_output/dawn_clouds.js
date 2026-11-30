import * as THREE from 'three';

// Authored distant cloudbank, in metres above the balcony datum. Real bounded
// volume integration; no cloud mesh sorting, history, or receiver-shadow pass.
export function createCloudNoise() {
  const size = 64, data = new Uint8Array(size ** 3);
  let seed = 0x6a09e667;
  for (let i = 0; i < data.length; i++) {
    seed ^= seed << 13; seed ^= seed >>> 17; seed ^= seed << 5;
    data[i] = (seed >>> 24) & 255;
  }
  const texture = new THREE.Data3DTexture(data, size, size, size);
  texture.format = THREE.RedFormat;
  texture.type = THREE.UnsignedByteType;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.magFilter = THREE.LinearFilter;
  texture.wrapS = texture.wrapT = texture.wrapR = THREE.RepeatWrapping;
  texture.unpackAlignment = 1;
  // Appearance mips only, never used as an empty-space/occupancy bound.
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

export const dawnCloudGLSL = /* glsl */`
  uniform highp sampler3D uCloudNoise;
  uniform float uCloudAmount;
  uniform int uCloudSteps;
  uniform int uCloudLightSteps;
  uniform vec3 uCloudCamera;
  // Cloud lighting: direct sunlight, light from the sky, and warm city light from below.
  // (1, 1, 0) reproduces the original sunlit dawn clouds; before sunrise the clouds sit in
  // the Earth's shadow, so the real blue-hour sky turns direct light off and lets Tokyo's
  // street light catch their undersides.
  uniform float uCloudDirect;
  uniform float uCloudSkyLight;
  uniform vec3 uCloudCityGlow;
  // Raises the weather threshold: 0 keeps the original cover, higher leaves fewer, smaller clouds.
  uniform float uCloudClearing;

  float cloudField(vec3 q, float period, float footprint) {
    float lod = max(0.0, log2(max(1.0, footprint * 64.0 / period)));
    return textureLod(uCloudNoise, q / period, lod).r;
  }

  float cloudDensity(vec3 p, float footprint) {
    float h = (p.y - 180.0) / 320.0;
    if (h <= 0.0 || h >= 1.0) return 0.0;
    // One constant macro wind for all scales: cadence-independent advection.
    vec3 q = p - vec3(uTime * 1.3, 0.0, uTime * 0.35);
    float profile = smoothstep(0.0, 0.22, h) * (1.0 - smoothstep(0.52, 1.0, h));
    float weather = cloudField(vec3(q.x,0.0,q.z) + vec3(7440.0,5280.0,4080.0), 24000.0, footprint);
    float mass = smoothstep(0.32 + uCloudClearing, 0.70 + uCloudClearing * 0.6, weather) * profile;
    if (mass <= 0.0) return 0.0;
    float shape = cloudField(q, 16000.0, footprint);
    float detail = cloudField(q, 6000.0, footprint);
    // Shape/detail can only erode the weather/profile support, never create mass.
    float distanceFade = 1.0 - smoothstep(4500.0,6500.0,length(p.xz));
    return max(0.0, mass - (1.0-shape)*0.48 - detail*0.10) * uCloudAmount * distanceFade;
  }

  vec4 integrateDawnClouds(vec3 ray, vec3 toSun) {
    if (uCloudAmount <= 0.0) return vec4(0.0,0.0,0.0,1.0);
    float nearT = 0.0, farT = 6500.0;
    if (abs(ray.y) < 0.0001) {
      if (uCloudCamera.y <= 180.0 || uCloudCamera.y >= 500.0) return vec4(0.0,0.0,0.0,1.0);
    } else {
      float a = (180.0-uCloudCamera.y)/ray.y, b = (500.0-uCloudCamera.y)/ray.y;
      nearT = max(0.0,min(a,b));
      farT = min(6500.0,max(a,b));
    }
    if (farT <= nearT) return vec4(0.0,0.0,0.0,1.0);
    float ds = (farT-nearT) / float(uCloudSteps);
    vec3 radiance = vec3(0.0);
    float T = 1.0;
    // Normalized Henyey-Greenstein phase, authored collimated dawn irradiance.
    float mu = dot(ray,toSun), g = 0.30;
    float phase = (1.0-g*g) / (12.5663706 * pow(1.0+g*g-2.0*g*mu,1.5));
    // Filter the same resolved density in normal/reference paths; the reference
    // halves the integration step without changing the appearance bandwidth.
    float footprint = max(1.0,(farT-nearT)/24.0);
    // Start each pixel's march at a random point inside the first step: fixed step positions
    // otherwise show as horizontal bands through thin, distant clouds.
    float jitter = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
    for (int i=0; i<96; i++) {
      if (i >= uCloudSteps) break;
      vec3 p = uCloudCamera + ray * (nearT + (float(i)+jitter)*ds);
      float rho = cloudDensity(p, footprint);
      if (rho > 0.0) {
        float stepT = exp(-rho * 0.022 * ds);
        // Local 120m sun march: an authored self-shadow approximation, not a
        // whole-column ground shadow or a full multiple-scattering solve.
        float lightTau = 0.0;
        float lightDs = 120.0/float(uCloudLightSteps);
        for (int j=0; j<8; j++) {
          if (j >= uCloudLightSteps) break;
          lightTau += 0.022 * lightDs * cloudDensity(p+toSun*(float(j)+0.5)*lightDs,footprint);
        }
        vec3 skyBounce = mix(vec3(0.09,0.16,0.32),vec3(0.25,0.35,0.52),clamp((p.y-180.0)/320.0,0.0,1.0));
        float underside = 1.0 - clamp((p.y-180.0)/320.0,0.0,1.0);
        vec3 source = skyBounce * uCloudSkyLight + uCloudCityGlow * underside
          + vec3(1.00,0.84,0.74) * 2.2 * phase * exp(-lightTau) * uCloudDirect;
        radiance += T * source * (1.0-stepT);
        T *= stepT;
        // Maximum source < 1.2; remaining radiance error <= .006 scene-linear.
        if (T < 0.005) break;
      }
    }
    return vec4(radiance,T);
  }
`;
