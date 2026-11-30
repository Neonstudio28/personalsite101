#!/usr/bin/env python3
"""Cut, loop-bake and level the CC0 field recordings used by balcony_output/world_audio.js.

Usage: build_audio.py RAW_DIR OUT_DIR
RAW_DIR holds the downloaded sources named as in SOURCES below (see AUDIO_CREDITS.md).
Every output is levelled to a known RMS (loops/beds) or peak (one-shots) so the gains in
world_audio.js stay meaningful.
"""
import array, math, os, subprocess, sys, tempfile

RAW, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
TMP = tempfile.mkdtemp()


def ff(*args):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], check=True)


def pcm(path, ch=1, sr=22050):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-ac', str(ch), '-ar', str(sr), '-f', 's16le', '-'],
                         capture_output=True, check=True).stdout
    a = array.array('h'); a.frombytes(raw)
    return a


def rms_db(path):
    a = pcm(path)
    return 10 * math.log10(max(sum(x * x for x in a) / len(a), 1) / 32768 ** 2)


def peak_db(path):
    a = pcm(path)
    return 20 * math.log10(max(max(abs(x) for x in a), 1) / 32768)


def cut(src, start, dur, dst, af='', ch=None, sr=None):
    args = ['-ss', str(start), '-t', str(dur), '-i', src]
    if af: args += ['-af', af]
    if ch: args += ['-ac', str(ch)]
    if sr: args += ['-ar', str(sr)]
    ff(*args, dst)


def loop_bake(src, start, length, xf, dst, af='', ch=1, sr=22050):
    """Seamless loop: out[0:xf] = tail-continuation faded out + head faded in."""
    a, b = os.path.join(TMP, 'a.wav'), os.path.join(TMP, 'b.wav')
    cut(src, start, length, a, af, ch, sr)
    cut(src, start + length, xf, b, af, ch, sr)
    ff('-i', b, '-i', a, '-filter_complex', f'acrossfade=d={xf}:c1=qsin:c2=qsin', dst)


def level(src, dst, target_db, mode='rms', codec=None):
    cur = rms_db(src) if mode == 'rms' else peak_db(src)
    gain = target_db - cur
    args = ['-i', src, '-af', f'volume={gain:.2f}dB,alimiter=limit=0.95']
    if codec: args += codec
    ff(*args, dst)
    return round(cur, 1), round(gain, 1)


def mp3(): return ['-c:a', 'libmp3lame', '-b:a', '96k']
def mp3_mono(): return ['-c:a', 'libmp3lame', '-b:a', '80k', '-ac', '1']
def wav(): return ['-c:a', 'pcm_s16le']

R = lambda n: os.path.join(RAW, n)
T = lambda n: os.path.join(TMP, n)
report = {}

# ---- listener-wide beds (stereo mp3, RMS -20 dBFS; engine gain sets the final level)
cut(R('night_tokyo.mp3'), 25, 70, T('night.wav'), 'highpass=f=40')
report['bed_tokyo_night.mp3'] = level(T('night.wav'), os.path.join(OUT, 'bed_tokyo_night.mp3'), -20, codec=mp3())
# ---- crickets/insects of Kashiwa, Japan (mono, placed in the world by the engine)
cut(R('insects_kashiwa.mp3'), 150, 50, T('insects.wav'), 'highpass=f=300', ch=1)
report['insects_kashiwa.mp3'] = level(T('insects.wav'), os.path.join(OUT, 'insects_kashiwa.mp3'), -20, codec=mp3_mono())

# ---- breeze bed (leaf rustle is now synthesised in world_audio.js)
cut(R('breeze.mp3'), 20, 50, T('breeze.wav'), 'highpass=f=80', ch=1)
report['breeze.mp3'] = level(T('breeze.wav'), os.path.join(OUT, 'breeze.mp3'), -20, codec=mp3_mono())
# ---- train rumble: a steady stretch of an express passing on the Keio Line, baked as a loop
loop_bake(R('trains_keio.mp3'), 25.0, 7.0, 1.0, T('rumble.wav'), 'highpass=f=30,lowpass=f=6000')
report['train_rumble.wav'] = level(T('rumble.wav'), os.path.join(OUT, 'train_rumble.wav'), -20, codec=wav())

# ---- crossing bell: three 1.363 s strike cycles from the steady warning section
loop_bake(R('crossing.mp3'), 10.89, 4.09, 0.12, T('bell.wav'), 'highpass=f=300')
report['crossing_bell.wav'] = level(T('bell.wav'), os.path.join(OUT, 'crossing_bell.wav'), -20, codec=wav())

# ---- airliner: level the pass-by so it reads as a steady engine drone, then bake as a loop
cut(R('plane.mp3'), 26, 24, T('plane_raw.wav'), 'dynaudnorm=f=300:g=7:p=0.9:m=40,highpass=f=60,lowpass=f=5000', ch=1, sr=22050)
loop_bake(T('plane_raw.wav'), 0, 20, 3, T('plane_loop.wav'), '', sr=22050)
report['plane_engine.wav'] = level(T('plane_loop.wav'), os.path.join(OUT, 'plane_engine.wav'), -20, codec=wav())

# ---- cat purr: Kerzoven's seamless loop, resampled
ff('-i', R('cat_purrsleepy_loop.wav'), '-ac', '1', '-ar', '22050', T('purr.wav'))
report['cat_purr.wav'] = level(T('purr.wav'), os.path.join(OUT, 'cat_purr.wav'), -20, codec=wav())

# ---- cup & spoon one-shots (peak -6 dBFS)
for i, n in enumerate(['cup1', 'cup2', 'cup3'], 1):
    ff('-i', R(n + '.mp3'), '-af', 'highpass=f=100', '-ac', '1', T(f'cup{i}.wav'))
    report[f'cup_{i}.mp3'] = level(T(f'cup{i}.wav'), os.path.join(OUT, f'cup_{i}.mp3'), -6, mode='peak', codec=mp3_mono())

def mp3_mono_lo(): return ['-c:a', 'libmp3lame', '-b:a', '64k', '-ac', '1']

# ---- recordings supplied by the site owner (Pixabay downloads; see AUDIO_CREDITS.md)
# Japanese cicada chorus: steady 0-5.8 s only (a handling thump follows at 6 s).
loop_bake(R('pixabay_japanese_cicada.mp3'), 0.2, 5.0, 0.6, T('cicada.wav'), 'highpass=f=1200', sr=24000)
report['cicada_japan.wav'] = level(T('cicada.wav'), os.path.join(OUT, 'cicada_japan.wav'), -20, codec=wav())

# Tokyo street traffic, steady: the road directly below the balcony.
cut(R('pixabay_tokyo_street.mp3'), 0, 22.4, T('street.wav'), 'highpass=f=40', ch=1)
report['traffic_street.mp3'] = level(T('street.wav'), os.path.join(OUT, 'traffic_street.mp3'), -20, codec=mp3_mono())

# Busy Tokyo street, evening rush: one whole traffic-light cycle (quiet -> surge -> quiet),
# 100-232 s, so the loop point falls in a lull.
cut(R('pixabay_tokyo_rush.mp3'), 100, 132, T('rush.wav'), 'highpass=f=40', ch=1)
report['traffic_rush.mp3'] = level(T('rush.wav'), os.path.join(OUT, 'traffic_rush.mp3'), -20, codec=mp3_mono_lo())

# Wind chimes and bells: the whole continuous texture (the engine rides its level on the wind).
cut(R('pixabay_wind_chimes_bells.mp3'), 0, 84.3, T('chimes.wav'), 'highpass=f=250', ch=1)
report['wind_chimes_bells.mp3'] = level(T('chimes.wav'), os.path.join(OUT, 'wind_chimes_bells.mp3'), -20, codec=['-c:a', 'libmp3lame', '-b:a', '96k', '-ac', '1'])

for k, v in report.items():
    print(k, v, os.path.getsize(os.path.join(OUT, k)) // 1024, 'KB')
