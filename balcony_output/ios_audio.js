// iPhone / iPad audio unlock. Call it synchronously inside a tap, click or key handler.
//
// iOS Safari plays Web Audio through the "ambient" audio session by default, and the
// ring/silent switch mutes that session. A tap alone therefore still leaves the site
// silent on a phone in silent mode. Two ways out, depending on the iOS version:
//   - iOS 16.4+: the Audio Session API, navigator.audioSession.type = 'playback'
//   - older iOS: start a looping, silent <audio> element inside the gesture; playing
//     media moves the page into the playback session, and Web Audio follows it.
// Playback mode is what a page that wants to be heard needs. Like a video, it pauses
// other apps' music while the page is playing.

const isIOS = typeof navigator !== 'undefined' && (/iP(hone|ad|od)/.test(navigator.userAgent)
  || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1));   // iPadOS reports as a Mac

let keepAlive = null;

// A 0.25 s silent mono WAV, built in memory (no file to fetch).
function silentWavUrl() {
  const rate = 8000, samples = rate / 4, bytes = 44 + samples * 2;
  const v = new DataView(new ArrayBuffer(bytes));
  const ascii = (o, str) => { for (let i = 0; i < str.length; i++) v.setUint8(o + i, str.charCodeAt(i)); };
  ascii(0, 'RIFF'); v.setUint32(4, bytes - 8, true); ascii(8, 'WAVE');
  ascii(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
  v.setUint32(24, rate, true); v.setUint32(28, rate * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
  ascii(36, 'data'); v.setUint32(40, samples * 2, true);
  return URL.createObjectURL(new Blob([v], { type: 'audio/wav' }));
}

export function unlockIOSAudio() {
  // The Audio Session API is the supported way; harmless on desktop Safari, absent elsewhere.
  try {
    if (navigator.audioSession && navigator.audioSession.type !== 'playback') navigator.audioSession.type = 'playback';
  } catch (e) { /* not allowed here */ }
  if (!isIOS || (navigator.audioSession && navigator.audioSession.type === 'playback')) return;
  // Older iOS: a silent media element, started inside the gesture.
  try {
    if (!keepAlive) {
      keepAlive = document.createElement('audio');
      keepAlive.setAttribute('playsinline', '');
      keepAlive.setAttribute('x-webkit-airplay', 'deny');
      keepAlive.preload = 'auto';
      keepAlive.loop = true;
      keepAlive.src = silentWavUrl();
    }
    if (keepAlive.paused) {
      const p = keepAlive.play();
      if (p && p.catch) p.catch(() => {});
    }
  } catch (e) { /* nothing else to try */ }
}

// For tests and diagnostics.
export function iosAudioStatus() {
  return { isIOS, session: navigator.audioSession ? navigator.audioSession.type : 'unsupported', keepAlive: keepAlive ? (keepAlive.paused ? 'paused' : 'playing') : 'none' };
}

// When the visitor mutes the site, hand the audio session back (other apps' music may resume).
export function releaseIOSAudio() {
  try { if (keepAlive && !keepAlive.paused) keepAlive.pause(); } catch (e) { /* already stopped */ }
  try { if (navigator.audioSession && navigator.audioSession.type === 'playback') navigator.audioSession.type = 'auto'; } catch (e) { /* not allowed */ }
}
