// Positional, scene-driven ambience for the Tokyo balcony.
//
// Nothing here is a flat "music bed" glued to the listener. Every moving or
// local sound is a Web Audio source that is placed at the object it belongs to
// and driven by what that object is doing in the scene:
//   - each train rumbles from the nearest point of its own ten-car body, so it
//     starts faint and dull, brightens and swells as it approaches, and fades
//     away as it leaves; a paused or parked train falls silent
//   - the crossing bells ring from the two gate pivots only while the gate
//     arms are actually lowered
//   - airliners are followed with a Doppler shift
//   - the cat purrs from the railing, the cup clinks on the table, and the
//     wind chimes ring from under the pergola in proportion to the gusts that
//     also move the leaves
// Only the quiet night/dusk, breeze and rooftop beds are listener-wide; the crickets are three
// separate voices placed around and below the balcony.

import { unlockIOSAudio, releaseIOSAudio, iosAudioStatus } from './ios_audio.js';

const SPEED_OF_SOUND = 343;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));
const smoothstep = (a, b, v) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const rand = (lo, hi) => lo + Math.random() * (hi - lo);

// One shared wind signal. It drives the leaf rustle and the chime strikes so
// the scene's audible wind rises and falls as a single believable gust field.
export function windGust(t) {
  const g = 0.42 + 0.30 * Math.sin(t * 0.23) + 0.20 * Math.sin(t * 0.61 + 1.7) + 0.12 * Math.sin(t * 1.37 + 0.4);
  return Math.pow(clamp(g, 0, 1), 1.6);
}

const FILES = {
  night: 'bed_tokyo_night.mp3',
  street: 'traffic_street.mp3',
  rush: 'traffic_rush.mp3',
  cicada: 'cicada_japan.wav',
  insects: 'insects_kashiwa.mp3',
  breeze: 'breeze.mp3',
  rooftop: 'school-rooftop.mp3',
  rumble: 'train_rumble.wav',
  bell: 'crossing_bell.wav',
  plane: 'plane_engine.wav',
  purr: 'cat_purr.wav',
  chimes: 'wind_chimes_bells.mp3',
  cup1: 'cup_1.mp3',
  cup2: 'cup_2.mp3',
  cup3: 'cup_3.mp3',
};

export function createWorldAudio(THREE, camera, options = {}) {
  const base = options.base ?? 'balcony_output/audio/';
  const AC = typeof window !== 'undefined' && (window.AudioContext || window.webkitAudioContext);
  const noop = () => {};
  if (!AC) {
    return { supported: false, unlock: noop, setEnabled: noop, setActive: noop, update: noop, attach: noop,
      status: () => ({ supported: false }), isEnabled: () => false };
  }

  let ctx = null, master = null, comp = null, analyser = null, analyserData = null;
  let wanted = options.enabled ?? true;       // the user's sound on/off choice
  let active = true;                           // viewer on screen and tab visible
  let ready = false, loading = null;
  const buffers = {};
  const voices = [];                           // everything update() has to drive
  const world = {};                            // attached scene anchors
  const listenerPos = new THREE.Vector3();
  const _f = new THREE.Vector3(), _u = new THREE.Vector3(), _q = new THREE.Quaternion(), _p = new THREE.Vector3();
  let clock = 0, acc = 0;

  // ---------- graph helpers ----------
  // Skip automation events that would not be audible: with ~20 voices at 30 Hz the
  // events would otherwise pile up in each AudioParam's timeline.
  const lastSet = new WeakMap();
  function setParam(param, value, now, tc = 0.06) {
    const last = lastSet.get(param);
    if (last !== undefined && Math.abs(value - last) <= Math.max(1e-4, Math.abs(last) * 0.004)) return;
    lastSet.set(param, value);
    param.setTargetAtTime(value, now, tc);
  }

  function makePanner() {
    const p = ctx.createPanner();
    p.panningModel = 'HRTF';
    p.distanceModel = 'inverse';
    p.refDistance = 1;
    p.rolloffFactor = 0;           // distance loudness is shaped per-voice below
    p.coneInnerAngle = 360;
    return p;
  }

  const lastPos = new WeakMap();
  function placePanner(panner, pos, now) {
    const last = lastPos.get(panner);
    if (last && last.distanceToSquared(pos) < 1e-4) return;   // moved less than 1 cm
    if (last) last.copy(pos); else lastPos.set(panner, pos.clone());
    if (panner.positionX) {
      panner.positionX.setTargetAtTime(pos.x, now, 0.03);
      panner.positionY.setTargetAtTime(pos.y, now, 0.03);
      panner.positionZ.setTargetAtTime(pos.z, now, 0.03);
    } else {
      panner.setPosition(pos.x, pos.y, pos.z);
    }
  }

  // Seamless looping for long beds: overlapping, equal-power cross-faded
  // instances, so the loop point never clicks and no encoder padding matters.
  // `phase` only offsets where the very first pass starts, so several voices
  // sharing one recording still play different parts of it.
  function crossfadeLoop(buffer, out, { fade = 3, phase = 0, rate = 1 } = {}) {
    const xf = Math.min(fade, buffer.duration / 3);
    let nextAt = null, first = true;
    const live = [];
    function schedule(now) {
      if (nextAt === null) nextAt = now + 0.05;
      while (nextAt < now + 6) {
        const offset = first ? Math.min(phase, buffer.duration - 4 * xf) : 0;
        first = false;
        const span = buffer.duration - offset;
        const src = ctx.createBufferSource();
        src.buffer = buffer;
        src.playbackRate.value = rate;
        const g = ctx.createGain();
        const dur = span / rate;
        const t0 = nextAt;
        g.gain.setValueAtTime(0, t0);
        g.gain.linearRampToValueAtTime(1, t0 + xf / rate);
        g.gain.setValueAtTime(1, t0 + (dur - xf / rate));
        g.gain.linearRampToValueAtTime(0, t0 + dur);
        src.connect(g).connect(out);
        src.start(t0, offset);
        src.stop(t0 + dur + 0.05);
        live.push(src);
        src.onended = () => { const i = live.indexOf(src); if (i >= 0) live.splice(i, 1); g.disconnect(); };
        nextAt = t0 + dur - xf / rate;
      }
    }
    return { schedule, stop() { live.forEach(s => { try { s.stop(); } catch (e) { /* already ended */ } }); } };
  }

  // Short baked loops (already seamless): native looping so playbackRate can
  // be changed live for Doppler and speed-dependent pitch.
  function nativeLoop(buffer, out, { offset = 0 } = {}) {
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    src.loop = true;
    src.connect(out);
    src.start(0, offset % buffer.duration);
    return src;
  }

  // A positioned voice: envelope -> air absorption -> distance -> panner.
  function spatialVoice() {
    const input = ctx.createGain();
    const lp = ctx.createBiquadFilter();
    lp.type = 'lowpass'; lp.frequency.value = 16000; lp.Q.value = 0.3;
    const dist = ctx.createGain();
    const panner = makePanner();
    input.connect(lp); lp.connect(dist); dist.connect(panner); panner.connect(master);
    return { input, lp, dist, panner, level: 0, dist_m: Infinity };
  }

  // gain = base * (ref/d)^roll, plus a distance low-pass ("air absorption").
  // `gainDist` lets a long source (a train) set loudness from its perpendicular
  // distance while the low-pass still follows the nearest point.
  function applyDistance(v, d, { base, ref, roll, bright = 14000, airScale = 35, floor = 900 }, extra, now, gainDist = d) {
    const g = base * Math.pow(ref / Math.max(gainDist, ref), roll) * extra;
    v.level = g;
    v.dist_m = d;
    setParam(v.dist.gain, g, now, 0.08);
    setParam(v.lp.frequency, clamp(bright / (1 + d / airScale), floor, bright), now, 0.12);
  }

  // ---------- loading ----------
  async function loadBuffer(name) {
    const res = await fetch(base + FILES[name]);
    if (!res.ok) throw new Error('audio ' + name + ' ' + res.status);
    const data = await res.arrayBuffer();
    return await new Promise((resolve, reject) => ctx.decodeAudioData(data, resolve, reject));
  }

  async function loadAll() {
    await Promise.all(Object.keys(FILES).map(async name => {
      try { buffers[name] = await loadBuffer(name); }
      catch (error) { console.warn('World audio: could not load', name, error.message); }
    }));
  }

  // ---------- voices ----------
  function buildBeds() {
    const beds = ctx.createGain();
    beds.gain.value = 1;
    beds.connect(master);
    if (buffers.night) {
      const g = ctx.createGain(); g.gain.value = 0;
      g.connect(beds);
      const loop = crossfadeLoop(buffers.night, g, { fade: 4 });
      voices.push({ kind: 'bed:night', update(now, t) { loop.schedule(now); setParam(g.gain, options.nightLevel ?? 0.34 * (0.92 + 0.08 * Math.sin(t * 0.05)), now, 0.5); } });
    }
    if (buffers.breeze) {
      const g = ctx.createGain(); g.gain.value = 0;
      const lp = ctx.createBiquadFilter(); lp.type = 'lowpass'; lp.frequency.value = 1400;
      g.connect(lp); lp.connect(beds);
      const loop = crossfadeLoop(buffers.breeze, g, { fade: 3, phase: 5 });
      voices.push({ kind: 'bed:breeze', update(now, t, gust) { loop.schedule(now); setParam(g.gain, 0.14 + 0.42 * gust, now, 0.4); setParam(lp.frequency, 900 + 2600 * gust, now, 0.4); } });
    }
    if (buffers.rooftop) {
      const g = ctx.createGain(); g.gain.value = 0;
      g.connect(beds);
      const loop = crossfadeLoop(buffers.rooftop, g, { fade: 4, phase: 11 });
      voices.push({ kind: 'bed:rooftop', update(now) { loop.schedule(now); setParam(g.gain, 0.06, now, 0.5); } });
    }
  }

  // The Japanese-evening crickets: the same recording as three offset,
  // slightly detuned voices that sit around and below the balcony, so the
  // chorus has a position and gently differs ear to ear.
  function buildInsects() {
    if (!buffers.insects) return;
    const spots = [
      { pos: new THREE.Vector3(-9.0, -0.6, -5.5), phase: 4, rate: 0.985, base: 0.34 },
      { pos: new THREE.Vector3(0.5, -1.4, -7.5), phase: 22, rate: 1.0, base: 0.30 },
      { pos: new THREE.Vector3(-4.5, -2.5, -14), phase: 36, rate: 1.02, base: 0.26 },
    ];
    for (const s of spots) {
      const v = spatialVoice();
      v.input.gain.value = 1;
      const loop = crossfadeLoop(buffers.insects, v.input, { fade: 4, phase: s.phase, rate: s.rate });
      voices.push({ kind: 'insects', v, update(now, t) {
        loop.schedule(now);
        placePanner(v.panner, s.pos, now);
        const d = s.pos.distanceTo(listenerPos);
        // The chorus swells and thins slowly, as real insect choruses do.
        const swell = 0.8 + 0.2 * Math.sin(t * 0.09 + s.phase);
        applyDistance(v, d, { base: s.base, ref: 5, roll: 0.55, bright: 12000, airScale: 60, floor: 3500 }, swell, now);
      } });
    }
  }

  // Trains: one voice per train, placed at the point of the train body nearest
  // the listener. Level and brightness follow distance; pitch and level also
  // follow the train's real speed, so a stopped/paused train goes quiet.
  // Train horn (警笛): a two-tone air horn synthesised live, so its pitch can follow
  // a real Doppler shift. It sounds from the leading cab of the train that blows it.
  // Blowing is rare: across all trains, one pass in five gets a horn, sounded as the
  // nose closes in on the listener ("pa - paaan").
  let hornWave = null;
  function hornTimbre() {
    if (hornWave) return hornWave;
    const amps = [0, 1, 0.72, 0.58, 0.47, 0.38, 0.3, 0.24, 0.19, 0.15, 0.12, 0.09, 0.07, 0.05];
    const real = new Float32Array(amps.length), imag = new Float32Array(amps);
    hornWave = ctx.createPeriodicWave(real, imag);
    return hornWave;
  }
  const HORN_TONES = [311.1, 392.0];          // E-flat 4 and G4: the two reeds
  const HORN_BLASTS = [[0, 0.34], [0.5, 1.45]]; // [start, length] in seconds: short, then long
  // Starts a horn voice; returns a handle the train updates every tick with the cab position.
  function startHorn(now) {
    const v = spatialVoice();
    const body = ctx.createBiquadFilter(); body.type = 'peaking'; body.frequency.value = 1150; body.Q.value = 0.9; body.gain.value = 7;
    const env = ctx.createGain(); env.gain.value = 0;
    body.connect(env); env.connect(v.input);
    v.input.gain.value = 1;
    const oscs = HORN_TONES.map((f, i) => {
      const o = ctx.createOscillator();
      o.setPeriodicWave(hornTimbre());
      o.frequency.value = f;
      const g = ctx.createGain(); g.gain.value = 0.11;
      o.connect(g); g.connect(body);
      o.start(now); o.stop(now + 2.4);
      return o;
    });
    for (const [at, len] of HORN_BLASTS) {
      const a = now + at, b = a + len;
      env.gain.setValueAtTime(0, a);
      env.gain.linearRampToValueAtTime(1, a + 0.035);
      env.gain.setValueAtTime(1, b - 0.18);
      env.gain.linearRampToValueAtTime(0, b);
      // valve opening: the reeds come up to pitch, and sag slightly as the air runs out
      for (const o of oscs) {
        o.detune.setValueAtTime(-110, a);
        o.detune.linearRampToValueAtTime(0, a + 0.09);
        o.detune.setValueAtTime(0, b - 0.2);
        o.detune.linearRampToValueAtTime(-45, b);
      }
    }
    const handle = { v, oscs, ends: now + 2.1, lastD: null, vr: 0, doppler: 1 };
    oscs[0].onended = () => v.panner.disconnect();
    return handle;
  }
  function steerHorn(h, cab, now, dt) {
    placePanner(h.v.panner, cab, now);
    const d = cab.distanceTo(listenerPos);
    if (h.lastD !== null && dt > 0) {
      const vr = (d - h.lastD) / dt;               // + receding, - approaching (m/s)
      if (Math.abs(vr) < 80) h.vr += (vr - h.vr) * (1 - Math.exp(-dt * 8));
    }
    h.lastD = d;
    h.doppler = SPEED_OF_SOUND / (SPEED_OF_SOUND + h.vr);
    h.oscs.forEach((o, i) => setParam(o.frequency, HORN_TONES[i] * h.doppler, now, 0.04));
    // A horn carries: louder than the rumble and far less dulled by distance.
    applyDistance(h.v, d, { base: 2.4, ref: 22, roll: 1.2, bright: 12000, airScale: 120, floor: 2600 }, 1, now);
  }
  let trainPasses = 0;
  const hornEvery = 5, hornPhase = Math.floor(Math.random() * hornEvery);
  let hornsBlown = 0;

  function buildTrains() {
    if (!buffers.rumble || !world.trains) return;
    for (const train of world.trains) {
      train.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(train);
      if (box.isEmpty()) continue;
      const basePos = train.getWorldPosition(new THREE.Vector3());
      const nowPos = new THREE.Vector3();
      const v = spatialVoice();
      v.input.gain.value = 1;
      const src = nativeLoop(buffers.rumble, v.input, { offset: rand(0, buffers.rumble.duration) });
      const live = new THREE.Box3();
      const nearest = new THREE.Vector3();
      const last = { pos: basePos.clone(), speed: 0, ready: false, dir: 1 };
      let lastAlong = 0, running = false, hornDue = false, horn = null, forceHorn = false;
      const cab = new THREE.Vector3();
      voices.push({ kind: 'train:' + (train.userData.livery || train.name), v,
        blowHorn() { forceHorn = true; },
        get moving() { return running; },
        info: () => ({ horn: horn ? { doppler: +horn.doppler.toFixed(4), radialSpeed: +horn.vr.toFixed(1), level: +horn.v.level.toFixed(3), distance: +horn.v.dist_m.toFixed(1) } : null, hornsBlown, trainPasses, along: +lastAlong.toFixed(3), speed: +last.speed.toFixed(1), at: nowPos.toArray().map(x => +x.toFixed(1)), box: [...live.min.toArray(), ...live.max.toArray()].map(x => +x.toFixed(1)), nearest: nearest.toArray().map(x => +x.toFixed(1)), listener: listenerPos.toArray().map(x => +x.toFixed(1)) }),
        update(now, t, gust, dt, playing) {
          // speed along the track from the animated node (m/s); jumps are loop resets or scrubbing
          train.getWorldPosition(nowPos);
          let speed = 0;
          if (playing && dt > 0 && last.ready) {
            speed = nowPos.distanceTo(last.pos) / dt;
            if (speed > 60) speed = last.speed;      // teleport (loop reset / scrubbing), not motion
          }
          if (speed > 0.5 && speed <= 60) last.dir = Math.sign(nowPos.x - last.pos.x) || last.dir;
          last.pos.copy(nowPos); last.ready = true;
          last.speed += (speed - last.speed) * (1 - Math.exp(-dt * 4));
          // A "pass" is one run of this train along the track; one pass in five, counted
          // across all three trains, gets a horn.
          if (!running && last.speed > 5) {
            running = true;
            trainPasses++;
            hornDue = trainPasses % hornEvery === hornPhase;
          } else if (running && last.speed < 0.5) running = false;
          live.copy(box).translate(_p.copy(nowPos).sub(basePos));
          live.clampPoint(listenerPos, nearest);
          placePanner(v.panner, nearest, now);
          const d = nearest.distanceTo(listenerPos);
          const motion = smoothstep(0.5, 9, last.speed);
          // A ten-car train is ~200 m of sound source, not a point. Treat it as a line
          // along the track: the share of the body that is close to the listener is
          // the angle it subtends (1 when you face the middle of it, tiny when only
          // its nose is in sight), so it swells in as it arrives and thins out as it leaves.
          const half = (live.max.x - live.min.x) / 2;
          const r = Math.max(Math.hypot(listenerPos.z - (live.min.z + live.max.z) / 2, listenerPos.y - (live.min.y + live.max.y) / 2), 6);
          const subtended = Math.atan((live.max.x - listenerPos.x) / r) - Math.atan((live.min.x - listenerPos.x) / r);
          const along = clamp(subtended / (2 * Math.atan(half / r)), 0, 1.15);
          lastAlong = along;
          applyDistance(v, d, { base: 0.7, ref: 22, roll: 1.5, bright: 14000, airScale: 35, floor: 1100 }, motion * along, now, r);
          setParam(src.playbackRate, 0.82 + 0.34 * clamp(last.speed / 20, 0, 1), now, 0.25);

          // The horn sounds from the leading cab: the end of the body facing the direction of travel.
          cab.set(last.dir > 0 ? live.max.x : live.min.x, live.max.y - 0.6, (live.min.z + live.max.z) / 2);
          const ahead = (listenerPos.x - cab.x) * last.dir;   // metres the nose still has to travel to draw level
          if (playing && running && ((hornDue && ahead < 70 && ahead > 25) || forceHorn) && !horn) {
            hornDue = false; forceHorn = false; hornsBlown++;
            horn = startHorn(now);
          }
          if (horn) {
            steerHorn(horn, cab, now, dt);
            if (now > horn.ends) horn = null;
          }
        } });
    }
  }

  // Level-crossing bells: one at each gate pivot, only while that gate arm is down.
  function buildCrossing() {
    if (!buffers.bell || !world.gates) return;
    world.gates.forEach((gate, i) => {
      const v = spatialVoice();
      v.input.gain.value = 1;
      const src = nativeLoop(buffers.bell, v.input, { offset: i * 0.31 });
      src.playbackRate.value = i === 0 ? 1.0 : 1.017;   // twin bells never phase-lock
      const pos = new THREE.Vector3();
      let amount = 0;
      voices.push({ kind: 'crossing-bell:' + i, v,
        update(now, t, gust, dt, playing) {
          gate.getWorldPosition(pos);
          pos.y += 1.2;
          placePanner(v.panner, pos, now);
          const down = gate.quaternion.w < 0.95;      // rest pose is identity; lowered arm is ~77 degrees
          const target = down && playing ? 1 : 0;
          amount += (target - amount) * (1 - Math.exp(-dt * 8));
          const d = pos.distanceTo(listenerPos);
          applyDistance(v, d, { base: 1.6, ref: 14, roll: 1.25, bright: 9000, airScale: 70, floor: 1400 }, amount, now);
        } });
    });
  }

  // Airliners: one voice per live jet mesh, followed across the sky.
  function buildPlanes() {
    if (!buffers.plane || !world.airplanes) return;
    const tracked = new Map();
    voices.push({ kind: 'airliners',
      info: () => [...tracked.values()].map(s => ({ d: s.d === null ? null : +s.d.toFixed(0), level: +s.v.level.toFixed(3), rate: +s.src.playbackRate.value.toFixed(3) })),
      update(now, t, gust, dt, playing) {
        const meshes = world.airplanes.group.children.filter(c => c.userData && c.userData.engineL);
        for (const mesh of meshes) {
          if (!tracked.has(mesh)) {
            const v = spatialVoice();
            v.input.gain.value = 1;
            const src = nativeLoop(buffers.plane, v.input, { offset: rand(0, buffers.plane.duration) });
            tracked.set(mesh, { v, src, prev: new THREE.Vector3().setFromMatrixPosition(mesh.matrixWorld), vr: 0, d: null });
          }
        }
        for (const [mesh, s] of tracked) {
          const alive = mesh.parent === world.airplanes.group;
          mesh.getWorldPosition(_p);
          placePanner(s.v.panner, _p, now);
          const d = _p.distanceTo(listenerPos);
          let vr = 0;
          if (playing && dt > 0 && s.d !== null) {
            vr = (d - s.d) / dt;
            if (Math.abs(vr) > 150) vr = s.vr;
          }
          s.d = d;
          s.vr += (vr - s.vr) * (1 - Math.exp(-dt * 3));
          setParam(s.src.playbackRate, clamp(SPEED_OF_SOUND / (SPEED_OF_SOUND + s.vr * 2.2), 0.88, 1.12), now, 0.3);
          const motion = alive && playing ? 1 : 0;
          s.amount = (s.amount ?? 0) + (motion - (s.amount ?? 0)) * (1 - Math.exp(-dt * 2));
          applyDistance(s.v, d, { base: 0.7, ref: 90, roll: 1.1, bright: 9000, airScale: 120, floor: 700 }, s.amount, now);
          if (!alive && s.amount < 0.01) {
            try { s.src.stop(); } catch (e) { /* ended */ }
            s.v.panner.disconnect();
            tracked.delete(mesh);
          }
        }
      } });
  }

  function buildCat() {
    if (!buffers.purr || !world.cat) return;
    const v = spatialVoice();
    v.input.gain.value = 1;
    const src = nativeLoop(buffers.purr, v.input);
    const pos = new THREE.Vector3();
    voices.push({ kind: 'cat-purr', v,
      update(now, t) {
        pos.copy(world.cat.position).add(_p.set(0, 0.28, 0));
        placePanner(v.panner, pos, now);
        const d = pos.distanceTo(listenerPos);
        // Slow breathing in the purr; it only carries a couple of metres.
        const breath = 0.8 + 0.2 * Math.sin(t * 1.1);
        applyDistance(v, d, { base: 0.5, ref: 1.0, roll: 1.4, bright: 6500, airScale: 6, floor: 600 }, breath, now);
        setParam(src.playbackRate, 1 + 0.015 * Math.sin(t * 0.35), now, 0.5);
      } });
  }

  // Synthesised noise for wind and leaf flutter (no recording to carry hiss or stray sounds).
  function noiseBuffer(seconds, pink = true) {
    const n = Math.floor(ctx.sampleRate * seconds);
    const buf = ctx.createBuffer(2, n, ctx.sampleRate);
    for (let c = 0; c < 2; c++) {
      const d = buf.getChannelData(c);
      let b0 = 0, b1 = 0, b2 = 0, b3 = 0, b4 = 0, b5 = 0, b6 = 0;
      for (let i = 0; i < n; i++) {
        const w = Math.random() * 2 - 1;
        if (!pink) { d[i] = w * 0.5; continue; }
        b0 = 0.99886 * b0 + w * 0.0555179; b1 = 0.99332 * b1 + w * 0.0750759; b2 = 0.969 * b2 + w * 0.153852;
        b3 = 0.8665 * b3 + w * 0.3104856; b4 = 0.55 * b4 + w * 0.5329522; b5 = -0.7616 * b5 - w * 0.016898;
        d[i] = (b0 + b1 + b2 + b3 + b4 + b5 + b6 + w * 0.5362) * 0.11; b6 = w * 0.115926;
      }
      // fade the ends together so the loop is seamless
      const f = Math.floor(ctx.sampleRate * 0.4);
      for (let i = 0; i < f; i++) { const k = i / f; d[i] = d[i] * k + d[n - f + i] * (1 - k); }
    }
    return buf;
  }

  // Wind: a body of low "whoosh" and a thin whistle that both swell with the gust
  // signal, drifting slowly from one ear to the other as the gusts cross the balcony.
  function buildWind() {
    const buf = noiseBuffer(10);
    const layer = (freq, q, type) => {
      const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true;
      src.start(0, Math.random() * 8);
      const f = ctx.createBiquadFilter(); f.type = type; f.frequency.value = freq; f.Q.value = q;
      const g = ctx.createGain(); g.gain.value = 0;
      src.connect(f); f.connect(g);
      return { f, g };
    };
    const body = layer(380, 0.5, 'bandpass'), whistle = layer(980, 5, 'bandpass');
    const pan = ctx.createStereoPanner();
    body.g.connect(pan); whistle.g.connect(pan); pan.connect(master);
    voices.push({ kind: 'wind',
      update(now, t, gust) {
        setParam(body.g.gain, 0.05 + 1.15 * Math.pow(gust, 1.3), now, 0.35);
        setParam(body.f.frequency, 260 + 520 * gust, now, 0.35);
        setParam(whistle.g.gain, 0.30 * Math.pow(gust, 3), now, 0.35);
        setParam(whistle.f.frequency, 760 + 520 * Math.sin(t * 0.13) * gust + 280 * gust, now, 0.5);
        setParam(pan.pan, 0.65 * Math.sin(t * 0.09), now, 0.6);
      } });
  }

  // Leaves: crackly, flutter-modulated high noise by the plants and ivy that only
  // wakes up in a gust.
  function buildLeaves() {
    const spots = [world.plants, world.ivy].filter(Boolean);
    const buf = noiseBuffer(7, false);
    spots.forEach((anchor, i) => {
      const v = spatialVoice();
      const src = ctx.createBufferSource(); src.buffer = buf; src.loop = true; src.start(0, i * 3.1);
      const bp = ctx.createBiquadFilter(); bp.type = 'bandpass'; bp.frequency.value = 3400 + i * 700; bp.Q.value = 0.7;
      const flutter = ctx.createGain(); flutter.gain.value = 0.6;
      const lfo = ctx.createOscillator(); lfo.frequency.value = 7 + i * 3.3;
      const lfoDepth = ctx.createGain(); lfoDepth.gain.value = 0.4;
      lfo.connect(lfoDepth); lfoDepth.connect(flutter.gain); lfo.start();
      src.connect(bp); bp.connect(flutter); flutter.connect(v.input);
      v.input.gain.value = 1;
      const pos = new THREE.Vector3();
      voices.push({ kind: 'leaves:' + i, v,
        update(now, t, gust) {
          pos.copy(anchor);
          placePanner(v.panner, pos, now);
          const d = pos.distanceTo(listenerPos);
          applyDistance(v, d, { base: 0.5, ref: 2.0, roll: 1.1, bright: 9000, airScale: 20, floor: 1500 }, 0.9 * Math.pow(gust, 2.2), now);
        } });
    });
  }

  // Levels below are calibrated at the default balcony camera. Every file is levelled to
  // -20 dBFS RMS by work/build_audio.py, so a voice's level there is -20 + 20*log10(gain):
  //   street traffic ~-34 per lane, evening-rush junction ~-36 on average (its own
  //   traffic-light surges ride on top), each cicada tree ~-36, chimes -40 calm to -29
  //   in a strong gust; all of it sits under a passing train (~-21).

  // Street traffic: the steady Tokyo street recording on the road directly below the
  // balcony (two lanes), and the evening-rush recording - with its real traffic-light
  // waves of lull and surge - at the busy junction further along the same road.
  function buildTraffic() {
    const spots = [
      buffers.street && { kind: 'traffic:street', buf: buffers.street, pos: new THREE.Vector3(-20, -8.6, -33), phase: 0, rate: 1.0, cfg: { base: 0.31, ref: 25, roll: 0.9, bright: 7000, airScale: 70, floor: 900 } },
      buffers.street && { kind: 'traffic:street', buf: buffers.street, pos: new THREE.Vector3(12, -8.6, -33), phase: 9.5, rate: 0.985, cfg: { base: 0.31, ref: 25, roll: 0.9, bright: 7000, airScale: 70, floor: 900 } },
      buffers.rush && { kind: 'traffic:rush-junction', buf: buffers.rush, pos: new THREE.Vector3(70, -8, -33), phase: 0, rate: 1.0, cfg: { base: 0.48, ref: 25, roll: 0.9, bright: 6000, airScale: 90, floor: 800 } },
    ].filter(Boolean);
    for (const s of spots) {
      const v = spatialVoice();
      v.input.gain.value = 1;
      const loop = crossfadeLoop(s.buf, v.input, { fade: 4, phase: s.phase, rate: s.rate });
      voices.push({ kind: s.kind, v,
        update(now, t) {
          loop.schedule(now);
          placePanner(v.panner, s.pos, now);
          applyDistance(v, s.pos.distanceTo(listenerPos), s.cfg, 1, now);
        } });
    }
  }

  // Cicadas: one voice in the canopy of each of the three street trees nearest the
  // balcony. Each sings in its own cycle - swelling, easing, now and then pausing - and
  // at a slightly different pitch, so the chorus never sounds like one looped clip.
  function buildCicadas() {
    if (!buffers.cicada || !world.trees || !world.trees.length) return;
    const home = new THREE.Vector3(-6.3, 1.5, 3.8);
    const canopies = [];
    for (const p of world.trees.map(p => p.clone().add(new THREE.Vector3(0, 4.5, 0))).sort((a, b) => a.distanceTo(home) - b.distanceTo(home))) {
      if (canopies.length < 3 && canopies.every(c => c.distanceTo(p) > 2)) canopies.push(p);   // one voice per tree
    }
    canopies.forEach((pos, i) => {
      const v = spatialVoice();
      v.input.gain.value = 0;
      const src = nativeLoop(buffers.cicada, v.input, { offset: i * 1.7 });
      src.playbackRate.value = [1.0, 0.965, 1.035][i];
      let target = 0.8, next = rand(1, 4);
      voices.push({ kind: 'cicada:' + i, v,
        update(now, t, gust, dt) {
          next -= dt;
          if (next <= 0) {
            next = rand(5, 14);
            target = Math.random() < 0.12 ? 0 : rand(0.55, 1);
          }
          setParam(v.input.gain, target, now, target === 0 ? 0.8 : 1.6);
          placePanner(v.panner, pos, now);
          applyDistance(v, pos.distanceTo(listenerPos), { base: 0.63, ref: 10, roll: 1.0, bright: 14000, airScale: 60, floor: 5000 }, 1, now);
        } });
    });
  }

  // One-shots: cup clinks and wind-chime strikes.
  function oneShot(buffer, pos, { gain = 1, rate = 1, offset = 0, dur, env }, now, distCfg) {
    const v = spatialVoice();
    v.input.gain.value = 1;
    placePanner(v.panner, pos, now);
    const d = pos.distanceTo(listenerPos);
    const g = distCfg.base * Math.pow(distCfg.ref / Math.max(d, distCfg.ref), distCfg.roll) * gain;
    v.dist.gain.value = g;
    v.lp.frequency.value = clamp(distCfg.bright / (1 + d / distCfg.airScale), distCfg.floor, distCfg.bright);
    const src = ctx.createBufferSource();
    src.buffer = buffer;
    src.playbackRate.value = rate;
    const e = ctx.createGain();
    const len = dur ?? (buffer.duration - offset);
    e.gain.setValueAtTime(0, now);
    e.gain.linearRampToValueAtTime(1, now + 0.01);
    e.gain.setValueAtTime(1, now + Math.max(0.02, len / rate - (env ?? 0.4)));
    e.gain.linearRampToValueAtTime(0, now + len / rate);
    src.connect(e).connect(v.input);
    src.start(now, offset, len);
    src.onended = () => { v.panner.disconnect(); };
    return { gain: g, dist: d };
  }

  function buildCup() {
    const cups = [buffers.cup1, buffers.cup2, buffers.cup3].filter(Boolean);
    if (!cups.length || !world.cup) return;
    let next = rand(9, 16);
    let lastIdx = -1;
    function clink(now) {
      let i; do { i = Math.floor(Math.random() * cups.length); } while (cups.length > 1 && i === lastIdx);
      lastIdx = i;
      return oneShot(cups[i], world.cup, { gain: rand(0.7, 1), rate: rand(0.97, 1.04), env: 0.15 }, now,
        { base: 0.85, ref: 1.0, roll: 1.1, bright: 12000, airScale: 30, floor: 2500 });
    }
    voices.push({ kind: 'coffee-cup', fire: now => clink(now),
      update(now, t, gust, dt, playing) {
        next -= dt;
        if (next > 0) return;
        next = rand(26, 70);
        clink(now);
      } });
  }

  // Wind chimes and bells: a continuous recording hung under the pergola. It never
  // falls completely silent; its level and brightness ride the same gust signal that
  // moves the leaves and the wind, so the chimes swell exactly when the wind does.
  function buildChimes() {
    if (!buffers.chimes || !world.chimes) return;
    const v = spatialVoice();
    v.input.gain.value = 1;
    const loop = crossfadeLoop(buffers.chimes, v.input, { fade: 3, phase: rand(0, 40) });
    voices.push({ kind: 'wind-chimes', v,
      update(now, t, gust) {
        loop.schedule(now);
        placePanner(v.panner, world.chimes, now);
        const d = world.chimes.distanceTo(listenerPos);
        applyDistance(v, d, { base: 0.62, ref: 3.0, roll: 0.9, bright: 9000 + 6000 * gust, airScale: 60, floor: 3500 }, 0.18 + 0.82 * Math.pow(gust, 1.4), now);
      } });
  }

  // Beds and crickets need only the decoded audio; everything else needs the scene
  // objects from attach(). Each half is built exactly once, in whichever order the
  // two inputs (audio decoded, scene attached) arrive.
  let builtBeds = false, builtWorld = false;
  function tryBuild() {
    if (!ready) return;
    if (!builtBeds) { builtBeds = true; buildBeds(); buildInsects(); buildWind(); buildTraffic(); }
    if (!builtWorld && world.attached) {
      builtWorld = true;
      buildTrains(); buildCrossing(); buildPlanes(); buildCat(); buildLeaves(); buildCup(); buildChimes(); buildCicadas();
    }
  }

  // ---------- lifecycle ----------
  // Browsers may refuse to start audio before the visitor has interacted with the
  // page. start() always tries immediately; if the context is left suspended we
  // wait for the first click, tap, key press or touch anywhere on the page and
  // resume then, so the sound begins at the earliest moment the browser allows.
  let armed = false;
  function armGestureResume() {
    if (armed) return;
    armed = true;
    const kinds = ['pointerdown', 'keydown', 'touchend', 'click'];
    const handler = () => {
      if (!ctx) return;
      if (ctx.state !== 'running' && wanted && active) ctx.resume().catch(noop);
      if (ctx.state === 'running' || !wanted) {
        kinds.forEach(k => document.removeEventListener(k, handler, true));
        armed = false;
      }
    };
    kinds.forEach(k => document.addEventListener(k, handler, true));
  }

  function resumeInGesture() {
    unlockIOSAudio();   // iPhone: play through the silent switch (see ios_audio.js)
    if (!ctx) return;
    if (ctx.state !== 'running') ctx.resume().catch(noop);
    try {
      const b = ctx.createBufferSource();
      b.buffer = ctx.createBuffer(1, 1, ctx.sampleRate);
      b.connect(ctx.destination);
      b.start(0);
    } catch (e) { /* nothing to unlock */ }
  }

  async function start() {
    if (loading) return loading;
    loading = (async () => {
      ctx = new AC({ latencyHint: 'playback' });
      master = ctx.createGain();
      master.gain.value = 0;
      comp = ctx.createDynamicsCompressor();
      comp.threshold.value = -16; comp.knee.value = 18; comp.ratio.value = 3.5; comp.attack.value = 0.02; comp.release.value = 0.4;
      analyser = ctx.createAnalyser(); analyser.fftSize = 1024;
      analyserData = new Float32Array(analyser.fftSize);
      master.connect(comp); comp.connect(analyser); comp.connect(ctx.destination);
      ctx.onstatechange = () => { if (ctx.state !== 'running' && wanted && active) armGestureResume(); };
      if (ctx.state === 'suspended') { try { await ctx.resume(); } catch (e) { /* needs gesture */ } }
      if (ctx.state !== 'running') armGestureResume();
      await loadAll();
      ready = true;
      tryBuild();
      applyMaster();
    })();
    return loading;
  }

  function applyMaster() {
    if (!ctx || !master) return;
    const audible = wanted && active;
    master.gain.setTargetAtTime(audible ? (options.master ?? 0.9) : 0, ctx.currentTime, audible ? 0.45 : 0.25);
    // Release the audio hardware only when the visitor muted the site or the tab is hidden.
    // Any other quiet spell (still loading, waiting to board, scrolled away) just mutes and
    // keeps the context running: Safari lets a suspended context resume only from a new tap.
    const release = () => !wanted || (typeof document !== 'undefined' && document.hidden);
    if (release()) {
      setTimeout(() => { if (release() && ctx && ctx.state === 'running') ctx.suspend().catch(noop); }, 900);
    } else if (audible && ctx.state !== 'running') {
      ctx.resume().catch(noop);
    }
  }

  return {
    supported: true,
    isEnabled: () => wanted,
    // Called from a user gesture (browsers refuse audio before one).
    // Call from inside a user gesture (click, tap, key). Safari, and Chrome on a first visit,
    // only let audio start when resume() runs synchronously in the gesture's handler, so
    // that happens here before anything asynchronous; a silent one-sample buffer is
    // started too, which is what unlocks audio on iOS.
    unlock() {
      if (!wanted) return;
      if (ctx) resumeInGesture();
      start().then(() => { resumeInGesture(); applyMaster(); }).catch(e => console.warn('World audio failed to start:', e));
    },
    // Create the context and decode every sound ahead of time, without a gesture. Nothing is
    // heard until unlock() (from a gesture) and setActive(true).
    preload() { if (wanted) start().catch(e => console.warn('World audio failed to load:', e)); },
    setEnabled(value) {
      wanted = !!value;
      if (!wanted) releaseIOSAudio();
      if (wanted) {
        if (ctx) resumeInGesture();
        start().then(() => { resumeInGesture(); applyMaster(); }).catch(e => console.warn('World audio failed to start:', e));
      } else applyMaster();
    },
    setActive(value) { if (active !== !!value) { active = !!value; applyMaster(); } },
    attach(anchors) { Object.assign(world, anchors, { attached: true }); tryBuild(); },
    update(delta, envTime, playing) {
      if (!ready || !ctx || ctx.state !== 'running') return;
      // 30 Hz is plenty for positions and gains; it halves the per-frame audio work.
      acc += delta;
      if (acc < 1 / 30) return;
      delta = acc; acc = 0;
      const now = ctx.currentTime;
      clock = envTime;
      camera.updateMatrixWorld();
      camera.getWorldPosition(listenerPos);
      camera.getWorldDirection(_f);
      _u.set(0, 1, 0).applyQuaternion(camera.getWorldQuaternion(_q));
      const L = ctx.listener;
      if (L.positionX) {
        L.positionX.setValueAtTime(listenerPos.x, now); L.positionY.setValueAtTime(listenerPos.y, now); L.positionZ.setValueAtTime(listenerPos.z, now);
        L.forwardX.setValueAtTime(_f.x, now); L.forwardY.setValueAtTime(_f.y, now); L.forwardZ.setValueAtTime(_f.z, now);
        L.upX.setValueAtTime(_u.x, now); L.upY.setValueAtTime(_u.y, now); L.upZ.setValueAtTime(_u.z, now);
      } else {
        L.setPosition(listenerPos.x, listenerPos.y, listenerPos.z);
        L.setOrientation(_f.x, _f.y, _f.z, _u.x, _u.y, _u.z);
      }
      const gust = windGust(envTime);
      // A fault in one voice must never take the render loop down with it.
      for (const voice of voices) {
        try { voice.update(now, envTime, gust, delta, playing); }
        catch (error) {
          if (!voice.failed) { voice.failed = true; console.warn('World audio voice failed:', voice.kind, error); }
        }
      }
    },
    // Test hook: play a one-shot immediately ('coffee-cup'); returns its gain/distance.
    fire(kind) {
      if (kind === 'train-horn') {
        const t = voices.find(v => v.blowHorn && v.moving) || voices.find(v => v.blowHorn);
        if (t) t.blowHorn();
        return t ? t.kind : null;
      }
      const voice = voices.find(v => v.kind === kind && v.fire);
      return voice && ctx ? voice.fire(ctx.currentTime) : null;
    },
    // Read-only diagnostics (used by ?debug=1 and tests).
    status() {
      let rms = 0;
      if (analyser) { analyser.getFloatTimeDomainData(analyserData); for (const s of analyserData) rms += s * s; rms = Math.sqrt(rms / analyserData.length); }
      return { supported: true, ios: iosAudioStatus(), enabled: wanted, active, state: ctx ? ctx.state : 'not-started', ready, loaded: Object.keys(buffers),
        masterRms: +rms.toFixed(5), gust: +windGust(clock).toFixed(3),
        voices: voices.map(v => ({ kind: v.kind, info: v.info ? v.info() : undefined, level: v.v ? +v.v.level.toFixed(4) : undefined, distance: v.v && Number.isFinite(v.v.dist_m) ? +v.v.dist_m.toFixed(1) : undefined })) };
    },
  };
}
