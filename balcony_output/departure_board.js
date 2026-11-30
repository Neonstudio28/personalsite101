// The loading screen: a Japanese station departure board (発車案内) rendered in 3D.
//
// One "train" per asset being loaded. Each row shows 定刻 (on time) until its download
// starts, a progress bar while it loads, and 到着 (arrived) when it is ready. The LED
// face is drawn on a low-resolution canvas in a dot-matrix font, masked into round
// LEDs and mapped onto a hanging board with a metal housing, so it reads as hardware.
//
//   const board = createDepartureBoard(THREE, hostElement, { rows, ticker });
//   board.setProgress(id, 0..1); board.setBytes(loaded, total);
//   await board.finish();   // shows "all arrived" and waits for a press, then fades out
//   board.dispose();

import { unlockIOSAudio } from './ios_audio.js';

const LW = 512, LH = 198, S = 3;               // LED grid and its upscale to the texture
const AMBER = '#ffb23a', GREEN = '#5ff08f', RED = '#ff5a4a', DIM = '#5a4a2c', MUTED = '#8a7a5a';
const FONT = '"DotGothic16", "MS Gothic", monospace';

export function createDepartureBoard(THREE, host, { rows, ticker = '', reducedMotion = false, sound = true } = {}) {
  const state = new Map(rows.map(r => [r.id, { p: 0, flipAt: -1 }]));
  let bytes = null, clockText = '', allArrivedAt = 0, disposed = false, boarding = false, powerDownAt = 0, departing = false, boardFn = null;

  // ---------- the sign's electrical hum ----------
  // A lit LED sign hums: Tokyo's mains run at 50 Hz, the rectified supply buzzes at
  // 100 Hz with a ladder of harmonics, and the driver crackles faintly. Browsers only
  // allow sound after the visitor has interacted with the page, so the hum is heard
  // from the first click, tap or key press (straight away for visitors the browser
  // already trusts with sound), and it powers down with the board when they board.
  let actx = null, hum = null;
  if (sound) {
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (AC) actx = new AC({ latencyHint: 'interactive' });
    } catch (e) { actx = null; }
  }
  if (actx) {
    const out = actx.createGain(); out.gain.value = 0; out.connect(actx.destination);
    const mains = actx.createOscillator(); mains.frequency.value = 50;
    const mainsG = actx.createGain(); mainsG.gain.value = 0.10;
    mains.connect(mainsG); mainsG.connect(out);
    const buzz = actx.createOscillator(); buzz.type = 'sawtooth'; buzz.frequency.value = 100;
    const buzzLp = actx.createBiquadFilter(); buzzLp.type = 'lowpass'; buzzLp.frequency.value = 1100; buzzLp.Q.value = 0.8;
    const buzzG = actx.createGain(); buzzG.gain.value = 0.075;
    buzz.connect(buzzLp); buzzLp.connect(buzzG); buzzG.connect(out);
    // the hum breathes a little, as a loaded transformer does
    const lfo = actx.createOscillator(); lfo.frequency.value = 0.6;
    const lfoG = actx.createGain(); lfoG.gain.value = 0.012;
    lfo.connect(lfoG); lfoG.connect(buzzG.gain);
    // faint driver crackle: sparse clicks in a band of noise
    const n = actx.sampleRate * 3, nb = actx.createBuffer(1, n, actx.sampleRate), d = nb.getChannelData(0);
    for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * (Math.random() < 0.0006 ? 0.9 : 0.025);
    const crackle = actx.createBufferSource(); crackle.buffer = nb; crackle.loop = true;
    const crackleBp = actx.createBiquadFilter(); crackleBp.type = 'bandpass'; crackleBp.frequency.value = 3200; crackleBp.Q.value = 0.7;
    const crackleG = actx.createGain(); crackleG.gain.value = 0.22;
    crackle.connect(crackleBp); crackleBp.connect(crackleG); crackleG.connect(out);
    for (const node of [mains, buzz, lfo, crackle]) node.start();
    out.gain.setTargetAtTime(0.9, actx.currentTime, 0.4);
    hum = { out, buzzG };
  }
  function resumeHum() {
    if (!actx || actx.state === 'closed') return;
    unlockIOSAudio();   // iPhone: play through the silent switch (see ios_audio.js)
    if (actx.state === 'running') return;
    actx.resume().catch(() => {});
  }
  const gestureKinds = ['pointerdown', 'keydown', 'touchend', 'click'];
  if (actx) { resumeHum(); for (const k of gestureKinds) document.addEventListener(k, resumeHum, true); }
  // On boarding: a surge, the relay clunks, and the hum dies away with the lights.
  function powerDownHum(over) {
    if (!actx || !hum) return;
    resumeHum();
    const now = actx.currentTime;
    hum.buzzG.gain.cancelScheduledValues(now);
    hum.buzzG.gain.setValueAtTime(0.075, now);
    hum.buzzG.gain.linearRampToValueAtTime(0.13, now + 0.08);
    hum.out.gain.cancelScheduledValues(now);
    hum.out.gain.setValueAtTime(hum.out.gain.value || 0.9, now);
    hum.out.gain.setTargetAtTime(0, now + 0.12, over / 4);
    const len = Math.floor(actx.sampleRate * 0.03), cb = actx.createBuffer(1, len, actx.sampleRate), c = cb.getChannelData(0);
    for (let i = 0; i < len; i++) c[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3);
    const clunk = actx.createBufferSource(); clunk.buffer = cb;
    const clunkLp = actx.createBiquadFilter(); clunkLp.type = 'lowpass'; clunkLp.frequency.value = 1400;
    const clunkG = actx.createGain(); clunkG.gain.value = 0.55;
    clunk.connect(clunkLp); clunkLp.connect(clunkG); clunkG.connect(actx.destination);
    clunk.start(now + 0.12);
  }

  // ---------- LED face ----------
  const lo = document.createElement('canvas'); lo.width = LW; lo.height = LH;
  const lc = lo.getContext('2d');
  const hi = document.createElement('canvas'); hi.width = LW * S; hi.height = LH * S;
  const hc = hi.getContext('2d');
  const tmp = document.createElement('canvas'); tmp.width = hi.width; tmp.height = hi.height;
  const tc = tmp.getContext('2d');
  // Round LED mask and the grid of unlit LEDs behind the lit ones.
  const mask = document.createElement('canvas'); mask.width = hi.width; mask.height = hi.height;
  const unlit = document.createElement('canvas'); unlit.width = hi.width; unlit.height = hi.height;
  {
    // one LED cell drawn once and tiled, rather than ~95,000 separate arcs
    const cell = (radius, color) => {
      const c = document.createElement('canvas'); c.width = c.height = S;
      const g = c.getContext('2d'); g.fillStyle = color;
      g.beginPath(); g.arc(S / 2, S / 2, radius, 0, Math.PI * 2); g.fill();
      return c;
    };
    const m = mask.getContext('2d'), u = unlit.getContext('2d');
    m.fillStyle = m.createPattern(cell(S * 0.46, '#fff'), 'repeat'); m.fillRect(0, 0, mask.width, mask.height);
    u.fillStyle = '#050405'; u.fillRect(0, 0, unlit.width, unlit.height);
    u.fillStyle = u.createPattern(cell(S * 0.38, '#17130d'), 'repeat'); u.fillRect(0, 0, unlit.width, unlit.height);
  }
  const texture = new THREE.CanvasTexture(hi);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;

  function text(str, x, y, color, align = 'left') {
    lc.fillStyle = color; lc.textAlign = align; lc.fillText(str, x, y);
  }
  function drawFace(t) {
    lc.clearRect(0, 0, LW, LH);
    // powering down after the press: the LEDs stutter, then go dark
    if (powerDownAt) {
      const e = t - powerDownAt;
      if (e > 0.32 || (!reducedMotion && Math.floor(e * 26) % 2)) { composeFace(); return; }
    }
    lc.font = `16px ${FONT}`; lc.textBaseline = 'top';
    // header
    text('発車案内', 4, 2, AMBER);
    text('DEPARTURES', 76, 2, MUTED);
    text(clockText, LW - 4, 2, GREEN, 'right');
    lc.fillStyle = '#3a2f1c'; lc.fillRect(4, 20, LW - 8, 1);
    text('種別', 4, 24, MUTED); text('行先', 44, 24, MUTED); text('番線', 296, 24, MUTED); text('状態', LW - 4, 24, MUTED, 'right');
    rows.forEach((r, i) => {
      const y = 44 + i * 18, s = state.get(r.id);
      // a just-changed row flickers like LED modules refreshing
      if (s.flipAt > 0 && !reducedMotion && t - s.flipAt < 0.32 && Math.floor((t - s.flipAt) * 22) % 2) return;
      text(r.kind, 4, y, r.express ? RED : GREEN);
      text(r.jp, 44, y, AMBER);
      text(r.en, 52 + r.jp.length * 16, y, MUTED);
      text(String(r.track), 312, y, AMBER, 'center');
      if (s.p >= 1) text('到着 ARRIVED', LW - 4, y, GREEN, 'right');
      else if (s.p > 0) {
        const pct = Math.round(s.p * 100);
        lc.fillStyle = '#3b2c12'; lc.fillRect(372, y + 5, 80, 6);
        lc.fillStyle = AMBER; lc.fillRect(372, y + 5, Math.round(80 * s.p), 6);
        text(pct + '%', LW - 4, y, AMBER, 'right');
      } else text('定刻 ON TIME', LW - 4, y, DIM, 'right');
    });
    // ticker (or the arrival message once everything is in)
    lc.fillStyle = '#3a2f1c'; lc.fillRect(4, LH - 22, LW - 8, 1);
    lc.save(); lc.beginPath(); lc.rect(4, LH - 19, LW - 8, 18); lc.clip();
    if (allArrivedAt) {
      // every train is in: the bottom line becomes the call to board, blinking like a platform sign
      const on = reducedMotion || boarding || Math.floor(t * 1.6) % 2 === 0;
      text('全列車到着 ALL ARRIVED', 6, LH - 18, GREEN);
      if (departing) text('▶ まもなく発車します  DEPARTING', LW - 6, LH - 18, AMBER, 'right');
      else if (on) text('▶ ご乗車ください  PRESS TO BOARD', LW - 6, LH - 18, AMBER, 'right');
    }
    else {
      const w = lc.measureText(ticker).width + 120;
      const x = reducedMotion ? 4 : LW - ((t * 46) % (w + LW));
      text(ticker, x, LH - 18, AMBER);
      if (bytes) { lc.fillStyle = '#050405'; lc.fillRect(LW - 132, LH - 19, 128, 18); text(bytes, LW - 4, LH - 18, MUTED, 'right'); }
    }
    lc.restore();

    composeFace();
  }
  // upscale with hard pixels, cut into round LEDs, add a soft bloom, lay over the unlit grid
  function composeFace() {
    tc.globalCompositeOperation = 'source-over';
    tc.clearRect(0, 0, tmp.width, tmp.height);
    tc.imageSmoothingEnabled = false;
    tc.drawImage(lo, 0, 0, tmp.width, tmp.height);
    tc.globalCompositeOperation = 'destination-in';
    tc.drawImage(mask, 0, 0);
    hc.globalCompositeOperation = 'source-over';
    hc.filter = 'none'; hc.globalAlpha = 1;
    hc.drawImage(unlit, 0, 0);
    hc.globalCompositeOperation = 'lighter';
    hc.filter = 'blur(5px)'; hc.globalAlpha = 0.55; hc.drawImage(tmp, 0, 0);
    hc.filter = 'none'; hc.globalAlpha = 1; hc.drawImage(tmp, 0, 0);
    texture.needsUpdate = true;
  }

  // ---------- 3D scene ----------
  const canvas = document.createElement('canvas');
  canvas.className = 'departure-board-canvas';
  canvas.setAttribute('aria-hidden', 'true');
  host.appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'low-power' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#07070b');
  scene.fog = new THREE.Fog('#07070b', 6, 16);
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 50);

  const BW = 3.3, faceH = BW * (LH / LW), BH = faceH + 0.26, BD = 0.24;
  const board = new THREE.Group();
  scene.add(board);
  // housing: rounded, extruded aluminium box
  const shape = new THREE.Shape();
  const hw = BW / 2 + 0.12, hh = BH / 2, rr = 0.07;
  shape.moveTo(-hw + rr, -hh); shape.lineTo(hw - rr, -hh); shape.quadraticCurveTo(hw, -hh, hw, -hh + rr);
  shape.lineTo(hw, hh - rr); shape.quadraticCurveTo(hw, hh, hw - rr, hh); shape.lineTo(-hw + rr, hh);
  shape.quadraticCurveTo(-hw, hh, -hw, hh - rr); shape.lineTo(-hw, -hh + rr); shape.quadraticCurveTo(-hw, -hh, -hw + rr, -hh);
  const housingGeo = new THREE.ExtrudeGeometry(shape, { depth: BD, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 3, curveSegments: 6 });
  housingGeo.translate(0, 0, -BD);
  const housingMat = new THREE.MeshStandardMaterial({ color: '#23232b', metalness: 0.75, roughness: 0.38 });
  board.add(new THREE.Mesh(housingGeo, housingMat));
  // recessed black bezel, then the LED face
  const bezel = new THREE.Mesh(new THREE.PlaneGeometry(BW + 0.04, faceH + 0.04), new THREE.MeshStandardMaterial({ color: '#030304', roughness: 0.9 }));
  bezel.position.z = 0.021; board.add(bezel);
  const face = new THREE.Mesh(new THREE.PlaneGeometry(BW, faceH), new THREE.MeshBasicMaterial({ map: texture, toneMapped: false }));
  face.position.z = 0.023; board.add(face);
  // cover glass: a faint moving sheen catches the light as the board sways
  const sheenTex = (() => {
    const c = document.createElement('canvas'); c.width = 256; c.height = 64;
    const g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 256, 64);
    gr.addColorStop(0, 'rgba(255,255,255,0)'); gr.addColorStop(0.45, 'rgba(255,255,255,0)');
    gr.addColorStop(0.5, 'rgba(255,255,255,0.10)'); gr.addColorStop(0.56, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(255,255,255,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 256, 64);
    const tx = new THREE.CanvasTexture(c); tx.wrapS = THREE.RepeatWrapping; return tx;
  })();
  const glass = new THREE.Mesh(new THREE.PlaneGeometry(BW, faceH), new THREE.MeshBasicMaterial({ map: sheenTex, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }));
  glass.position.z = 0.03; board.add(glass);
  // amber spill from the LEDs onto the housing lip and the air in front
  const glowTex = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const g = c.getContext('2d'), gr = g.createRadialGradient(64, 64, 4, 64, 64, 64);
    gr.addColorStop(0, 'rgba(255,170,60,0.55)'); gr.addColorStop(1, 'rgba(255,170,60,0)');
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(c);
  })();
  const glow = new THREE.Mesh(new THREE.PlaneGeometry(BW * 1.5, faceH * 2.2), new THREE.MeshBasicMaterial({ map: glowTex, transparent: true, opacity: 0.32, blending: THREE.AdditiveBlending, depthWrite: false }));
  glow.position.z = 0.04; board.add(glow);
  // hangers up to a platform-roof beam
  const steel = new THREE.MeshStandardMaterial({ color: '#3a3a44', metalness: 0.85, roughness: 0.35 });
  for (const x of [-BW * 0.36, BW * 0.36]) {
    const rod = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 1.6, 10), steel);
    rod.position.set(x, BH / 2 + 0.8, -BD / 2); board.add(rod);
  }
  const beam = new THREE.Mesh(new THREE.BoxGeometry(9, 0.22, 0.5), new THREE.MeshStandardMaterial({ color: '#15151a', metalness: 0.4, roughness: 0.7 }));
  beam.position.set(0, BH / 2 + 1.65, -BD / 2); scene.add(beam);
  // a platform number plate beside the board
  const plateTex = (() => {
    const c = document.createElement('canvas'); c.width = 128; c.height = 128;
    const g = c.getContext('2d'); g.fillStyle = '#e8e6df'; g.fillRect(0, 0, 128, 128);
    g.fillStyle = '#1d6b3c'; g.beginPath(); g.arc(64, 54, 38, 0, Math.PI * 2); g.fill();
    g.fillStyle = '#fff'; g.font = '700 50px "Zen Kaku Gothic New", sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('4', 64, 56);
    g.fillStyle = '#222'; g.font = '700 20px "Zen Kaku Gothic New", sans-serif'; g.fillText('番線', 64, 110);
    const tx = new THREE.CanvasTexture(c); tx.colorSpace = THREE.SRGBColorSpace; return tx;
  })();
  const plate = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.42, 0.03), [steel, steel, steel, steel, new THREE.MeshStandardMaterial({ map: plateTex, roughness: 0.6 }), steel]);
  plate.position.set(-BW / 2 - 0.5, 0.05, -0.05); board.add(plate);

  scene.add(new THREE.HemisphereLight('#4b5070', '#0b0b10', 0.55));
  const key = new THREE.SpotLight('#cfd6ff', 18, 14, 0.5, 0.6, 1.4);
  key.position.set(-2.5, 4, 4); key.target = board; scene.add(key);
  const fill = new THREE.PointLight('#ffb23a', 2.2, 4, 2);   // the LEDs light the housing lip
  fill.position.set(0, 0, 0.6); board.add(fill);

  // ---------- frame & motion ----------
  const pointer = { x: 0, y: 0 }, aim = { x: 0, y: 0 };
  function onPointer(e) {
    const r = canvas.getBoundingClientRect();
    pointer.x = ((e.clientX - r.left) / r.width) * 2 - 1;
    pointer.y = ((e.clientY - r.top) / r.height) * 2 - 1;
  }
  window.addEventListener('pointermove', onPointer, { passive: true });
  function resize() {
    const w = host.clientWidth || 1, h = host.clientHeight || 1;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // fit the board (plus the plate) to 88% of the narrower dimension
    const vFov = THREE.MathUtils.degToRad(camera.fov);
    // on narrow screens drop the platform plate and let the board fill the width
    const narrow = camera.aspect < 1;
    plate.visible = !narrow;
    const needW = (narrow ? BW + 0.35 : BW + 1.3) / (narrow ? 0.96 : 0.88), needH = (BH + 0.9) / 0.80;
    const dW = needW / 2 / Math.tan(vFov / 2) / camera.aspect, dH = needH / 2 / Math.tan(vFov / 2);
    camera.userData.dist = Math.max(dW, dH);
    scene.fog.near = camera.userData.dist + 1.5;   // fog only ever swallows what is behind the board
    scene.fog.far = camera.userData.dist + 12;
    camera.updateProjectionMatrix();
  }
  const ro = new ResizeObserver(resize); ro.observe(host); resize();

  const t0 = performance.now();
  let lastFace = -1, raf = 0;
  function frame() {
    if (disposed) return;
    raf = requestAnimationFrame(frame);
    const t = (performance.now() - t0) / 1000;
    const now = new Date();
    const tokyo = new Date(now.getTime() + (now.getTimezoneOffset() + 540) * 60000);
    clockText = tokyo.toTimeString().slice(0, 8);
    if (t - lastFace > (powerDownAt ? 1 / 40 : 1 / 20)) { drawFace(t); lastFace = t; }   // the LED face refreshes at 20 Hz
    const k = reducedMotion ? 0 : 1;
    aim.x += (pointer.x - aim.x) * 0.05; aim.y += (pointer.y - aim.y) * 0.05;
    board.rotation.z = k * Math.sin(t * 0.7) * 0.006;
    board.rotation.x = k * Math.sin(t * 0.53) * 0.012;
    const d = camera.userData.dist;
    camera.position.set(k * (0.55 * aim.x + Math.sin(t * 0.2) * 0.12), k * (-0.25 * aim.y) + 0.08, d);
    camera.lookAt(0, 0.05, 0);
    sheenTex.offset.x = -0.35 + aim.x * 0.25 + Math.sin(t * 0.3) * 0.05;
    renderer.render(scene, camera);
  }
  frame();

  return {
    setProgress(id, p) {
      const s = state.get(id); if (!s) return;
      const next = Math.max(s.p, Math.min(1, p));
      if ((s.p === 0 && next > 0) || (s.p < 1 && next >= 1)) s.flipAt = (performance.now() - t0) / 1000;
      s.p = next;
    },
    setBytes(loaded, total) {
      bytes = `${(loaded / 1048576).toFixed(1)} / ${(total / 1048576).toFixed(1)} MB`;
    },
    // Show "all trains arrived" and stay up until the visitor presses the board (click,
    // tap, Enter or Space); then fade away. The press is a user gesture, so the caller
    // can start audio from it.
    // Start the hum. Call it inside a tap, click or key press (browsers allow sound only then).
    wake() { resumeHum(); },
    // Board now without a press (after the visitor has already tapped to enter): the LEDs
    // power down and the board fades, exactly as if it had been pressed.
    boardNow() { departing = true; boardFn?.(null); },
    // While "all arrived" is showing, say the train is about to leave instead of asking for a press.
    setDeparting(value) { departing = !!value; },
    finish({ fade = 600, onPress } = {}) {
      for (const r of rows) this.setProgress(r.id, 1);
      allArrivedAt = performance.now();
      host.tabIndex = 0;
      host.setAttribute('role', 'button');
      host.setAttribute('aria-label', 'All trains have arrived. Press to board and enter the balcony scene.');
      host.style.cursor = 'pointer';
      try { host.focus({ preventScroll: true }); } catch (e) { /* not focusable here */ }
      return new Promise(resolve => {
        const board = event => {
          if (event && event.type === 'keydown' && event.key !== 'Enter' && event.key !== ' ') return;
          event?.preventDefault();
          if (boarding) return;
          boarding = true;
          host.removeEventListener('click', board);
          host.removeEventListener('keydown', board);
          host.style.cursor = '';
          // runs synchronously inside the press (when there is one), so the caller can start audio here
          try { onPress?.(); } catch (e) { console.warn('Departure board press handler failed:', e); }
          const dark = reducedMotion ? 0 : 340;
          powerDownAt = (performance.now() - t0) / 1000;
          powerDownHum((dark + fade) / 1000);
          setTimeout(() => {
            host.style.transition = `opacity ${reducedMotion ? 0 : fade}ms ease`;
            host.style.opacity = '0';
            setTimeout(resolve, reducedMotion ? 0 : fade);
          }, dark);
        };
        boardFn = board;
        host.addEventListener('click', board);
        host.addEventListener('keydown', board);
      });
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      cancelAnimationFrame(raf);
      ro.disconnect();
      window.removeEventListener('pointermove', onPointer);
      scene.traverse(o => { o.geometry?.dispose(); [].concat(o.material || []).forEach(m => { m.map?.dispose(); m.dispose(); }); });
      texture.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
      canvas.remove();
      for (const k of gestureKinds) document.removeEventListener(k, resumeHum, true);
      if (actx) { const c = actx; setTimeout(() => c.close().catch(() => {}), 400); actx = null; }
    },
    // read-only diagnostics for tests
    status: () => ({ departing, hum: actx ? actx.state : 'off', humLevel: hum ? +hum.out.gain.value.toFixed(3) : 0, boarding, poweredDown: !!powerDownAt }),
  };
}
