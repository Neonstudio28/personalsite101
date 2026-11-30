#!/usr/bin/env node
// Bake the real pre-dawn sky over Tokyo for the balcony scene (balcony_output/living_sky.js).
//
//   node bake_sky.mjs <bsc5-short.json> <lroc_color_poles_1k.jpg> <out dir> [JST date-time] [sun altitude]
//   e.g. node bake_sky.mjs bsc5-short.json lroc_color_poles_1k.jpg ../balcony_output/sky "2027-04-04" -6
//
// For the given morning it finds the moment the Sun rises through the given altitude (default
// -6 degrees: civil blue hour) as seen from Tokyo, and computes, with astronomy-engine:
//   - every Yale Bright Star Catalog star (J2000 -> horizon of date, with refraction)
//   - the Moon (direction, distance, illuminated fraction) and the bright planets
// Directions are mapped into scene space so the Sun's real azimuth lands on the scene's
// existing sun direction (east is roughly -z). Writes:
//   stars.jpg   4096x2048 equirect star map, gamma-encoded (pow 1/2.2) linear flux
//   sky.json    sun / moon / planet directions, north celestial pole, date and site
//   moon.jpg    NASA LRO colour map (copied as-is)
// Needs: astronomy-engine, sharp.
import fs from 'fs';
import path from 'path';
import * as A from 'astronomy-engine';
import sharp from 'sharp';

const [catalogPath, moonPath, outDir, dateArg = '2027-04-04', sunAltArg = '-6'] = process.argv.slice(2);
if (!catalogPath || !moonPath || !outDir) { console.error('usage: bake_sky.mjs <bsc5-short.json> <moon.jpg> <out dir> [YYYY-MM-DD JST] [sun altitude]'); process.exit(1); }
fs.mkdirSync(outDir, { recursive: true });

const SITE = { name: 'Tokyo Station', lat: 35.6812, lon: 139.7671, height: 40 };
const observer = new A.Observer(SITE.lat, SITE.lon, SITE.height);
const sunAltitude = Number(sunAltArg);
const midnightJST = new Date(dateArg + 'T00:00:00+09:00');
const event = A.SearchAltitude(A.Body.Sun, observer, +1, A.MakeTime(midnightJST), 1, sunAltitude);
if (!event) throw new Error('The Sun does not reach that altitude that morning');
const time = event;

// ---- horizon coordinates -> scene directions
const SCENE_SUN_H = (() => { const x = 0.28, z = -0.96, l = Math.hypot(x, z); return [x / l, z / l]; })();   // living_sky's sun, horizontal part
const toHorizon = A.Rotation_EQJ_HOR(time, observer);
function horizonOfJ2000(raHours, decDeg) {
  const v = A.VectorFromSphere(new A.Spherical(decDeg, raHours * 15, 1), time);
  return A.HorizonFromVector(A.RotateVector(toHorizon, v), 'normal');   // lat = altitude, lon = azimuth
}
function bodyHorizon(body) {
  const eq = A.Equator(body, time, observer, true, true);
  const h = A.Horizon(time, observer, eq.ra, eq.dec, 'normal');
  return { alt: h.altitude, az: h.azimuth, dist: eq.dist };
}
const sunH = bodyHorizon(A.Body.Sun);
// Rotate so the real solar azimuth maps onto the scene's sun direction. Facing the Sun, a larger
// azimuth (further south when the Sun is in the east) lies to the right: s x up.
function sceneDir(altDeg, azDeg) {
  const d = (azDeg - sunH.az) * Math.PI / 180, a = altDeg * Math.PI / 180;
  const [sx, sz] = SCENE_SUN_H;
  const hx = Math.cos(d) * sx + Math.sin(d) * -sz, hz = Math.cos(d) * sz + Math.sin(d) * sx;
  return [hx * Math.cos(a), Math.sin(a), hz * Math.cos(a)].map(v => +v.toFixed(6));
}

// ---- stars
const catalog = JSON.parse(fs.readFileSync(catalogPath, 'utf8'));
const parseRA = s => { const m = s.match(/(\d+)h\s*(\d+)m\s*([\d.]+)s/); return m ? +m[1] + m[2] / 60 + m[3] / 3600 : NaN; };
const parseDec = s => { const m = s.match(/([+-])(\d+)°\s*(\d+)′\s*([\d.]+)″/); return m ? (m[1] === '-' ? -1 : 1) * (+m[2] + m[3] / 60 + m[4] / 3600) : NaN; };
// approximate blackbody colour of a star (Tanner Helland's fit), softened toward white as the eye sees it
function kelvinRGB(k) {
  const t = Math.max(1000, Math.min(40000, k)) / 100;
  let r = t <= 66 ? 255 : 329.698727446 * Math.pow(t - 60, -0.1332047592);
  let g = t <= 66 ? 99.4708025861 * Math.log(t) - 161.1195681661 : 288.1221695283 * Math.pow(t - 60, -0.0755148492);
  let b = t >= 66 ? 255 : t <= 19 ? 0 : 138.5177312231 * Math.log(t - 10) - 305.0447927307;
  const c = [r, g, b].map(v => Math.max(0, Math.min(255, v)) / 255);
  return c.map(v => 0.45 * v + 0.55);
}
const MAG_LIMIT = 5.2;
const stars = [];
for (const s of catalog) {
  const V = parseFloat(s.V), ra = parseRA(s.RA || ''), dec = parseDec(s.Dec || '');
  if (!(V <= MAG_LIMIT) || !Number.isFinite(ra) || !Number.isFinite(dec)) continue;
  const h = horizonOfJ2000(ra, dec);
  if (h.lat < -2) continue;                  // below the horizon (a little margin for the map's blur)
  stars.push({ alt: h.lat, az: h.lon, V, rgb: kelvinRGB(parseFloat(s.K) || 6000) });
}

// ---- star map: 4096x2048 equirect in scene space. u = atan2(x, -z)/2pi + 0.5, v = asin(y)/pi + 0.5 (top = up)
const W = 4096, H = 2048;
const img = new Float32Array(W * H * 3);
const FLUX_REF = Math.pow(10, -0.4 * -1.46);                     // Sirius = 1.0 in the map (brightest catalog star)
for (const s of stars) {
  const [x, y, z] = sceneDir(s.alt, s.az);
  const u = Math.atan2(x, -z) / (2 * Math.PI) + 0.5, v = Math.asin(y) / Math.PI + 0.5;
  const px = u * W, py = (1 - v) * H;
  const flux = Math.pow(10, -0.4 * s.V) / FLUX_REF;
  const sigma = 0.62 + Math.max(0, 2.5 - s.V) * 0.16;            // brighter stars bloom slightly
  const sx = sigma / Math.max(0.15, Math.cos(Math.asin(y)));       // equirect stretches toward the poles
  const rx = Math.ceil(sx * 3.2), ry = Math.ceil(sigma * 3.2);
  let norm = 0;
  for (let j = -ry; j <= ry; j++) for (let i = -rx; i <= rx; i++) norm += Math.exp(-0.5 * ((i / sx) ** 2 + (j / sigma) ** 2));
  for (let j = -ry; j <= ry; j++) for (let i = -rx; i <= rx; i++) {
    const X = ((Math.floor(px) + i) % W + W) % W, Y = Math.floor(py) + j;
    if (Y < 0 || Y >= H) continue;
    const w = Math.exp(-0.5 * (((Math.floor(px) + i + 0.5 - px) / sx) ** 2 + ((Y + 0.5 - py) / sigma) ** 2)) / norm;
    // store energy per texel, scaled so a lone texel of a mag-0 star is about 1
    for (let c = 0; c < 3; c++) img[(Y * W + X) * 3 + c] += flux * w * s.rgb[c] * 2.2;
  }
}
// Optional: a real photographic star field instead of catalogue splats. NASA SVS "Deep Star Maps
// 2020" (svs.gsfc.nasa.gov/4851, public domain) is an all-sky map in J2000 celestial coordinates;
// each texel of our scene map is turned back into right ascension / declination for this
// moment over Tokyo and sampled from it. Its stretched diffuse glow (unresolved stars and the
// Milky Way) is split off and mixed back in faintly, so it does not brighten the twilight.
// Set STARMAP_EXR=/path/starmap_2020_4k.exr to use it (needs 'three' for its EXR loader).
let starSource = 'Yale Bright Star Catalog splats';
if (process.env.STARMAP_EXR) {
  const THREE = await import('three');
  const { EXRLoader } = await import('three/examples/jsm/loaders/EXRLoader.js');
  const raw = fs.readFileSync(process.env.STARMAP_EXR);
  const exr = new EXRLoader().setDataType(THREE.FloatType).parse(raw.buffer.slice(raw.byteOffset, raw.byteOffset + raw.byteLength));
  const SW = exr.width, SH = exr.height, SC = exr.data.length / (SW * SH);
  // separate point stars from the diffuse glow: diffuse = box blur (radius 10, applied twice)
  const lumSrc = new Float32Array(SW * SH * 3);
  for (let i = 0; i < SW * SH; i++) for (let c = 0; c < 3; c++) lumSrc[i * 3 + c] = exr.data[i * SC + c];
  function boxBlur(src, r) {
    const tmp = new Float32Array(src.length), dst = new Float32Array(src.length);
    for (let y = 0; y < SH; y++) for (let c = 0; c < 3; c++) {        // horizontal, wrapping in RA
      let acc = 0;
      for (let i = -r; i <= r; i++) acc += src[(y * SW + ((i + SW) % SW)) * 3 + c];
      for (let x = 0; x < SW; x++) {
        tmp[(y * SW + x) * 3 + c] = acc / (2 * r + 1);
        acc += src[(y * SW + (x + r + 1) % SW) * 3 + c] - src[(y * SW + (x - r + SW) % SW) * 3 + c];
      }
    }
    for (let x = 0; x < SW; x++) for (let c = 0; c < 3; c++) {        // vertical, clamped at the poles
      for (let y = 0; y < SH; y++) {
        let acc = 0, n = 0;
        for (let j = Math.max(0, y - r); j <= Math.min(SH - 1, y + r); j++) { acc += tmp[(j * SW + x) * 3 + c]; n++; }
        dst[(y * SW + x) * 3 + c] = acc / n;
      }
    }
    return dst;
  }
  const diffuse = boxBlur(boxBlur(lumSrc, 10), 10);
  const sortedDiffuse = Array.from({ length: 4096 }, (_, k) => diffuse[Math.floor(k * (SW * SH) / 4096) * 3 + 1]).sort((a, b) => a - b);
  const floor = sortedDiffuse[Math.floor(0.05 * sortedDiffuse.length)];
  const MILKY_WAY = Number(process.env.MILKY_WAY || 0.35);
  const comp = new Float32Array(SW * SH * 3);
  for (let i = 0; i < comp.length; i++) comp[i] = Math.max(0, lumSrc[i] - diffuse[i]) + MILKY_WAY * Math.max(0, diffuse[i] - floor);
  // scale so Sirius' peak matches the catalogue map's scale (its peak texel ~0.43)
  const SIRIUS_PEAK = 0.43;
  const sample = (ra, dec) => {          // bilinear; rows run south -> north, RA increases to the left from the centre
    const u = ((0.5 - ra / 360) % 1 + 1) % 1 * SW - 0.5, v = (dec + 90) / 180 * SH - 0.5;
    const x0 = Math.floor(u), y0 = Math.max(0, Math.min(SH - 2, Math.floor(v))), fx = u - x0, fy = Math.max(0, Math.min(1, v - y0));
    const o = [0, 0, 0];
    for (const [dx, dy, w] of [[0, 0, (1 - fx) * (1 - fy)], [1, 0, fx * (1 - fy)], [0, 1, (1 - fx) * fy], [1, 1, fx * fy]]) {
      const X = ((x0 + dx) % SW + SW) % SW, Y = y0 + dy;
      for (let c = 0; c < 3; c++) o[c] += w * comp[(Y * SW + X) * 3 + c];
    }
    return o;
  };
  const toEqj = A.Rotation_HOR_EQJ(time, observer);
  const [sx, sz] = SCENE_SUN_H;
  img.fill(0);
  for (let y = 0; y < H; y++) {
    const v = 1 - (y + 0.5) / H, e = (v - 0.5) * Math.PI;
    if (e < -0.04) continue;                                            // below the horizon
    for (let x = 0; x < W; x++) {
      const phi = ((x + 0.5) / W - 0.5) * 2 * Math.PI;
      const dx = Math.sin(phi), dz = -Math.cos(phi);                    // horizontal scene direction
      // back to azimuth: undo sceneDir's rotation about the Sun's azimuth
      const d = Math.atan2(dx * -sz + dz * sx, dx * sx + dz * sz);
      const az = (sunH.az + d * 180 / Math.PI + 360) % 360, alt = e * 180 / Math.PI;
      const hv = A.VectorFromHorizon(new A.Spherical(alt, az, 1), time, 'normal');
      const eq = A.EquatorFromVector(A.RotateVector(toEqj, hv));
      const c = sample(eq.ra * 15, eq.dec);
      const o = (y * W + x) * 3;
      img[o] = c[0] * SIRIUS_PEAK; img[o + 1] = c[1] * SIRIUS_PEAK; img[o + 2] = c[2] * SIRIUS_PEAK;
    }
  }
  starSource = `NASA SVS Deep Star Maps 2020 (${SW}x${SH}), Milky Way mixed at ${MILKY_WAY}`;
}
const out = Buffer.alloc(W * H * 3);
for (let i = 0; i < img.length; i++) out[i] = Math.round(255 * Math.pow(Math.min(1, img[i]), 1 / 2.2));
// JPEG at quality 92 with full-resolution colour: ~1 MB instead of ~5 MB as PNG, ~45 dB PSNR
await sharp(out, { raw: { width: W, height: H, channels: 3 } }).jpeg({ quality: 92, chromaSubsampling: '4:4:4' }).toFile(path.join(outDir, 'stars.jpg'));

// ---- moon and planets
const moonH = bodyHorizon(A.Body.Moon);
const moonIllum = A.Illumination(A.Body.Moon, time);
const moonRadiusDeg = Math.atan(1737.4 / (moonH.dist * A.KM_PER_AU)) * 180 / Math.PI;
const planets = [];
for (const body of [A.Body.Venus, A.Body.Jupiter, A.Body.Mars, A.Body.Saturn, A.Body.Mercury]) {
  const h = bodyHorizon(body), m = A.Illumination(body, time).mag;
  if (h.alt > 0 && m < 1.6) planets.push({ name: body, dir: sceneDir(h.alt, h.az), mag: +m.toFixed(2), altitude: +h.alt.toFixed(2) });
}
const ncp = sceneDir(SITE.lat, 0);    // north celestial pole: altitude = latitude, due north

// ---- atmosphere: single scattering after wwwtyro/glsl-atmosphere (public domain), ported to JS
// and extended for twilight: (1) the Earth's shadow (no direct sunlight where the planet blocks the
// Sun - the original lights every sample), (2) ozone absorption (Chappuis band; it is what keeps the
// twilight zenith blue), (3) a small multiple-scattering fill so shadowed air is not black.
// Output: 256x128 equirect, RGBA half floats, elevation warped (v = (sign(e) sqrt(|e|/(pi/2)) + 1)/2)
// so the horizon gets most of the texels.
const ATM = {
  rPlanet: 6371e3, rAtmos: 6471e3, kRlh: [5.5e-6, 13.0e-6, 22.4e-6], kMie: 21e-6, shRlh: 8e3, shMie: 1.2e3, g: 0.758,
  kOzo: [0.650e-6, 1.881e-6, 0.085e-6], iSun: 22, msFill: 0.0, iSteps: 48, jSteps: 12,
};
const sunVec = meta_sunDir();
function meta_sunDir() { return sceneDir(sunH.alt, sunH.az); }
function rsi(r0, rd, sr) {
  const a = rd[0] * rd[0] + rd[1] * rd[1] + rd[2] * rd[2];
  const b = 2 * (rd[0] * r0[0] + rd[1] * r0[1] + rd[2] * r0[2]);
  const c = r0[0] * r0[0] + r0[1] * r0[1] + r0[2] * r0[2] - sr * sr;
  const d = b * b - 4 * a * c;
  if (d < 0) return [1e5, -1e5];
  const q = Math.sqrt(d);
  return [(-b - q) / (2 * a), (-b + q) / (2 * a)];
}
const ozone = h => Math.max(0, 1 - Math.abs(h - 25e3) / 15e3);
function atmosphere(r, msFill) {
  const { rPlanet, rAtmos, kRlh, kMie, shRlh, shMie, g, kOzo, iSun, iSteps, jSteps } = ATM;
  const r0 = [0, rPlanet + 50, 0];
  const p = rsi(r0, r, rAtmos);
  if (p[0] > p[1]) return [0, 0, 0];
  const ground = rsi(r0, r, rPlanet);
  if (ground[0] < ground[1] && ground[0] > 0) p[1] = Math.min(p[1], ground[0]);
  const iStep = (p[1] - Math.max(p[0], 0)) / iSteps;
  const mu = r[0] * sunVec[0] + r[1] * sunVec[1] + r[2] * sunVec[2], mumu = mu * mu, gg = g * g;
  const pRlh = 3 / (16 * Math.PI) * (1 + mumu);
  const pMie = 3 / (8 * Math.PI) * ((1 - gg) * (mumu + 1)) / (Math.pow(1 + gg - 2 * mu * g, 1.5) * (2 + gg));
  let iOdR = 0, iOdM = 0, iOdO = 0;
  const totR = [0, 0, 0], totM = [0, 0, 0], ms = [0, 0, 0];
  for (let i = 0; i < iSteps; i++) {
    const t = Math.max(p[0], 0) + iStep * (i + 0.5);
    const pos = [r0[0] + r[0] * t, r0[1] + r[1] * t, r0[2] + r[2] * t];
    const h = Math.hypot(pos[0], pos[1], pos[2]) - rPlanet;
    const odR = Math.exp(-h / shRlh) * iStep, odM = Math.exp(-h / shMie) * iStep, odO = ozone(h) * iStep;
    iOdR += odR; iOdM += odM; iOdO += odO;
    const view = c => Math.exp(-(kMie * iOdM + kRlh[c] * iOdR + kOzo[c] * iOdO));
    for (let c = 0; c < 3; c++) ms[c] += odR * view(c);
    const ps = rsi(pos, sunVec, rPlanet);
    if (ps[0] < ps[1] && ps[1] > 0) continue;            // in the Earth's shadow: no direct sunlight here
    const jStep = rsi(pos, sunVec, rAtmos)[1] / jSteps;
    let jOdR = 0, jOdM = 0, jOdO = 0;
    for (let j = 0; j < jSteps; j++) {
      const s = jStep * (j + 0.5);
      const q = [pos[0] + sunVec[0] * s, pos[1] + sunVec[1] * s, pos[2] + sunVec[2] * s];
      const hj = Math.hypot(q[0], q[1], q[2]) - rPlanet;
      jOdR += Math.exp(-hj / shRlh) * jStep; jOdM += Math.exp(-hj / shMie) * jStep; jOdO += ozone(hj) * jStep;
    }
    for (let c = 0; c < 3; c++) {
      const attn = Math.exp(-(kMie * (iOdM + jOdM) + kRlh[c] * (iOdR + jOdR) + kOzo[c] * (iOdO + jOdO)));
      totR[c] += odR * attn; totM[c] += odM * attn;
    }
  }
  return [0, 1, 2].map(c => iSun * (pRlh * kRlh[c] * totR[c] + pMie * kMie * totM[c]) + iSun * msFill * kRlh[c] * ms[c] / (4 * Math.PI));
}
const AW = 256, AH = 128;
function dirOfTexel(x, y) {
  const u = (x + 0.5) / AW, v = 1 - (y + 0.5) / AH;      // row 0 = top
  const tt = 2 * v - 1, e = Math.sign(tt) * tt * tt * Math.PI / 2, phi = (u - 0.5) * 2 * Math.PI;
  return [Math.sin(phi) * Math.cos(e), Math.sin(e), -Math.cos(phi) * Math.cos(e)];
}
// Calibrate the fill and the overall gain against fixed targets (scene-linear, before the sky's
// exposure): zenith luminance ~0.05, and the multiple-scattering fill gives FILL_RATIO times the
// single-scattered zenith light (in the real twilight sky, multiply scattered light dominates the
// zenith and keeps it blue rather than ozone-purple).
const FILL_RATIO = Number(process.env.SKY_FILL_RATIO || 5);
const lum = c => 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
const zenithSingle = lum(atmosphere([0, 1, 0], 0));
const zenithFillUnit = lum(atmosphere([0, 1, 0], 1)) - zenithSingle;
ATM.msFill = FILL_RATIO * zenithSingle / Math.max(zenithFillUnit, 1e-12);
const atmGain = 0.05 / lum(atmosphere([0, 1, 0], ATM.msFill));
const atm = new Float32Array(AW * AH * 4);
for (let y = 0; y < AH; y++) for (let x = 0; x < AW; x++) {
  const c = atmosphere(dirOfTexel(x, y), ATM.msFill);
  const o = (y * AW + x) * 4;
  atm[o] = c[0] * atmGain; atm[o + 1] = c[1] * atmGain; atm[o + 2] = c[2] * atmGain; atm[o + 3] = 1;
}
function toHalf(f) {
  const b = new DataView(new ArrayBuffer(4)); b.setFloat32(0, f); const x = b.getUint32(0);
  const sign = (x >>> 16) & 0x8000, exp = ((x >>> 23) & 0xff) - 127 + 15, man = x & 0x7fffff;
  if (exp <= 0) return sign | (exp < -10 ? 0 : ((man | 0x800000) >> (1 - exp + 13)));
  if (exp >= 31) return sign | 0x7c00;
  return sign | (exp << 10) | (man >> 13);
}
const half = new Uint16Array(atm.length);
for (let i = 0; i < atm.length; i++) half[i] = toHalf(atm[i]);
fs.writeFileSync(path.join(outDir, 'atmosphere.bin'), Buffer.from(half.buffer));
// A tone-mapped preview for checking the bake by eye (not shipped).
if (process.env.SKY_PREVIEW) {
  const pv = Buffer.alloc(AW * AH * 3);
  // the scene's tone curve: three.js ACES filmic at the renderer exposure x the sky exposure
  const ex = Number(process.env.SKY_PREVIEW_EXPOSURE || 0.9 * 0.85);
  const aces = x => { x *= ex / 0.6; return Math.max(0, Math.min(1, (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14))); };
  const srgb = x => x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055;
  for (let i = 0; i < AW * AH; i++) for (let c = 0; c < 3; c++) pv[i * 3 + c] = Math.round(255 * srgb(aces(atm[i * 4 + c])));
  await sharp(pv, { raw: { width: AW, height: AH, channels: 3 } }).resize(1024, 512, { kernel: 'nearest' }).png().toFile(process.env.SKY_PREVIEW);
}
const sample = (alt, azOff) => { const c = atmosphere(sceneDir(alt, sunH.az + azOff), ATM.msFill).map(v => +(v * atmGain).toFixed(4)); return c; };
const atmosphereReport = { file: 'atmosphere.bin', width: AW, height: AH, format: 'RGBA half float, little endian', mapping: 'u = atan2(x,-z)/2pi + 0.5; v = (sign(e) sqrt(|e|/(pi/2)) + 1)/2', gain: +atmGain.toExponential(4), multipleScatteringFill: +ATM.msFill.toFixed(4),
  samples: { zenith: sample(90, 0), towardSun_alt2: sample(2, 0), towardSun_alt15: sample(15, 0), awayFromSun_alt3: sample(3, 180), awayFromSun_alt12: sample(12, 180), side_alt20: sample(20, 90) } };

const jst = new Date(time.date.getTime() + 9 * 3600e3).toISOString().replace('T', ' ').slice(0, 19) + ' JST';
const meta = {
  generatedBy: 'work/bake_sky.mjs', site: SITE, timeJST: jst, timeUTC: time.date.toISOString(),
  sun: { dir: sceneDir(sunH.alt, sunH.az), altitude: +sunH.alt.toFixed(3), azimuth: +sunH.az.toFixed(2) },
  moon: { dir: sceneDir(moonH.alt, moonH.az), altitude: +moonH.alt.toFixed(2), azimuth: +moonH.az.toFixed(2), illuminatedFraction: +moonIllum.phase_fraction.toFixed(4), phaseAngle: +moonIllum.phase_angle.toFixed(2), angularRadiusDeg: +moonRadiusDeg.toFixed(4) },
  planets, northCelestialPole: ncp, atmosphere: atmosphereReport,
  starMap: { file: 'stars.jpg', source: starSource, width: W, height: H, magnitudeLimit: MAG_LIMIT, starsAboveHorizon: stars.length, encoding: 'pow(linear flux, 1/2.2); 1.0 = Sirius-normalised flux x 2.2 per texel', mapping: 'u = atan2(x, -z)/2pi + 0.5, v = asin(y)/pi + 0.5' },
};
fs.writeFileSync(path.join(outDir, 'sky.json'), JSON.stringify(meta, null, 2) + '\n');
fs.copyFileSync(moonPath, path.join(outDir, 'moon.jpg'));
console.log(JSON.stringify({ timeJST: jst, sunAlt: meta.sun.altitude, moonAlt: meta.moon.altitude, planets: planets.map(p => p.name), stars: stars.length, atmosphere: atmosphereReport }, null, 1));
