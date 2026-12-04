"""Synthesises the intro video's soundtrack: music.wav (48 kHz stereo).

Everything is generated (no samples, no licences). The music is a soft
electronic bed at 114 BPM, and every scene cut lands on a beat (on a bar line
in the hero cut). Sound effects are placed
at the exact timestamps where scene.html animates the matching event.

    python music.py                 # hero cut     → music.wav
    python music.py --cut narrated  # narrated cut → narrated-music.wav

Scene timings come from timeline.js, so the effects follow the picture in
either cut.

To use a real track instead, pass it to render.mjs: `node render.mjs --music track.mp3`.
"""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt
from scipy.io import wavfile

HERE = Path(__file__).parent
CUT = sys.argv[sys.argv.index("--cut") + 1] if "--cut" in sys.argv else "hero"


def load_timeline(cut):
    src = (HERE / "timeline.js").read_text(encoding="utf-8")
    marker = "\nwindow.TIMELINES ="  # the code line, not the header comment that names it
    start = src.index(marker) + len(marker)
    return json.loads(src[start : src.rindex(";")])[cut]


TL = load_timeline(CUT)
S = {k: v[0] for k, v in TL["scenes"].items()}  # scene start times

SR = 48_000
DUR = float(TL["duration"])
N = int(SR * DUR)
rng = np.random.default_rng(924)

BPM = 114
BEAT = 60 / BPM
BAR = BEAT * 4
ORDER = sorted(S, key=S.get)  # scene ids in play order
CUTS = [S[k] for k in ORDER[1:]]
GRID0 = CUTS[0]  # the first scene cut, where the beat comes in
GROOVE_END = S["s6"]
# The lesson scene (narrated cut) drops the drums: a calmer "teaching" moment.
QUIET = (S["lesson"], S[ORDER[ORDER.index("lesson") + 1]]) if "lesson" in S else (0, 0)

L = np.zeros(N)
R = np.zeros(N)


def t_axis(n):
    return np.arange(n) / SR


def hz(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def add(sig, at, gain=1.0, pan=0.0):
    """Mix a mono signal into the stereo bus at time `at` (s), equal-power pan."""
    i = int(at * SR)
    if i >= N:
        return
    sig = sig[: N - i]
    a = (pan + 1) * np.pi / 4
    L[i : i + len(sig)] += sig * gain * np.cos(a)
    R[i : i + len(sig)] += sig * gain * np.sin(a)


def env(n, attack, release_tau):
    t = t_axis(n)
    a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-t / release_tau)


def lowpass(x, cutoff, order=2):
    return sosfilt(butter(order, cutoff, "low", fs=SR, output="sos"), x)


def highpass(x, cutoff, order=2):
    return sosfilt(butter(order, cutoff, "high", fs=SR, output="sos"), x)


def bandpass(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


# ── instruments ───────────────────────────────────────────────
def pad_voice(freq, length):
    n = int(length * SR)
    t = t_axis(n)
    out = np.zeros(n)
    for detune in (-0.08, 0.0, 0.07):  # semitone-ish cents spread
        f = freq * 2 ** (detune / 12)
        ph = rng.uniform(0, 1)
        out += 2 * ((t * f + ph) % 1) - 1  # saw
    out = lowpass(out / 3, 1400, 2)
    shape = np.minimum(np.clip(t / 0.6, 0, 1), np.clip((length - t) / 0.8, 0, 1))
    return out * shape


def chord_pad(notes, at, length, gain):
    for k, m in enumerate(notes):
        add(pad_voice(hz(m), length), at, gain / len(notes), pan=(-0.5 + k / max(1, len(notes) - 1)) * 0.8)


def pluck(midi, at, gain, pan=0.0, decay=0.22):
    n = int(0.9 * SR)
    t = t_axis(n)
    f = hz(midi)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
    add(s * env(n, 0.004, decay), at, gain, pan)


def bell(midi, at, gain, pan=0.0):
    """FM bell for 'success' moments."""
    n = int(2.4 * SR)
    t = t_axis(n)
    f = hz(midi)
    mod = np.sin(2 * np.pi * f * 3.5 * t) * 2.2 * np.exp(-t / 0.35)
    s = np.sin(2 * np.pi * f * t + mod)
    add(s * env(n, 0.002, 0.75), at, gain, pan)


def kick(at, gain):
    n = int(0.45 * SR)
    t = t_axis(n)
    f = 46 + 110 * np.exp(-t / 0.035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    s = np.sin(ph) * np.exp(-t / 0.16)
    s += 0.25 * lowpass(rng.standard_normal(n), 3000) * np.exp(-t / 0.004)
    add(np.tanh(s * 1.6), at, gain)


def hat(at, gain, pan=0.15, open_=False):
    n = int((0.25 if open_ else 0.07) * SR)
    t = t_axis(n)
    s = highpass(rng.standard_normal(n), 7500, 4) * np.exp(-t / (0.06 if open_ else 0.018))
    add(s, at, gain, pan)


def clap(at, gain):
    n = int(0.3 * SR)
    t = t_axis(n)
    burst = sum(np.exp(-np.clip(t - d, 0, None) / 0.008) * (t >= d) for d in (0, 0.011, 0.022))
    s = bandpass(rng.standard_normal(n), 900, 2600) * (burst + 0.5 * np.exp(-t / 0.09))
    add(s, at, gain, pan=-0.1)


def bass(midi, at, length, gain):
    n = int(length * SR)
    t = t_axis(n)
    f = hz(midi)
    s = np.sin(2 * np.pi * f * t) + 0.3 * np.tanh(3 * np.sin(2 * np.pi * f * t))
    shape = np.clip(t / 0.01, 0, 1) * np.clip((length - t) / 0.04, 0, 1)
    add(lowpass(s, 600) * shape, at, gain)


def whoosh(at, length, gain, rising=True):
    n = int(length * SR)
    t = t_axis(n)
    noise = rng.standard_normal(n)
    # sweep a band-pass by filtering short blocks with moving centre
    out = np.zeros(n)
    blk = 1024
    for i in range(0, n, blk):
        p = i / n if rising else 1 - i / n
        c = 300 + 6000 * p**2
        seg = noise[i : i + blk]
        out[i : i + blk] = bandpass(seg, c * 0.7, min(c * 1.4, SR / 2 - 100), 1)
    shape = np.sin(np.pi * np.clip(t / length, 0, 1)) ** (1.5 if rising else 0.7)
    if rising:
        shape *= np.clip(t / length, 0, 1)
    add(out * shape, at - (length if rising else 0), gain)


def click(at, gain):
    n = int(0.05 * SR)
    t = t_axis(n)
    s = np.sin(2 * np.pi * 1800 * t) * np.exp(-t / 0.006) + 0.4 * highpass(rng.standard_normal(n), 4000) * np.exp(-t / 0.003)
    add(s, at, gain, pan=0.3)


def blip(midi, at, gain, pan=0.2, length=0.12):
    n = int(length * SR)
    t = t_axis(n)
    s = np.sign(np.sin(2 * np.pi * hz(midi) * t)) * 0.5 + np.sin(2 * np.pi * hz(midi) * t)
    add(lowpass(s, 3500) * env(n, 0.002, length / 3), at, gain, pan)


# ── arrangement ───────────────────────────────────────────────
# A minor: Am9 → Fmaj7 → C(add9) → G6, one bar each.
CHORDS = [
    (45, [57, 60, 64, 67, 71]),  # Am9
    (41, [53, 57, 60, 64]),  # Fmaj7
    (48, [55, 60, 64, 62 + 12]),  # Cadd9
    (43, [55, 59, 62, 64]),  # G6
]
ARP = [0, 2, 1, 3, 2, 1, 3, 2]  # index into chord tones, eighth notes

# Intro: one long Am9 pad swell, a shimmer as the logo lands, a riser into the beat.
chord_pad([57, 60, 64, 67, 71], 0.0, GRID0 + 0.5, 0.55)
for k, m in enumerate([81, 84, 88]):
    bell(m, 0.55 + k * 0.09, 0.10, pan=-0.3 + k * 0.3)
whoosh(GRID0, 1.6, 0.20, rising=True)

bar = 0
while GRID0 + bar * BAR < GROOVE_END - 0.01:
    t0 = GRID0 + bar * BAR
    root, tones = CHORDS[bar % 4]
    chord_pad(tones, t0, BAR + 0.4, 0.42)
    for b in range(4):
        tb = t0 + b * BEAT
        if tb >= GROOVE_END:
            break
        if not QUIET[0] <= tb < QUIET[1]:
            kick(tb, 0.55)
            if b in (1, 3):
                clap(tb, 0.16)
        hat(tb + BEAT / 2, 0.11, open_=(b == 3))
        hat(tb + BEAT / 4 * 3, 0.05, pan=-0.2)
        # pumping bass: off-beat eighths
        bass(root, tb + BEAT / 2, BEAT / 2 * 0.85, 0.32)
    for e in range(8):
        te = t0 + e * BEAT / 2
        if te >= GROOVE_END:
            break
        note = tones[ARP[e] % len(tones)] + 12
        pluck(note, te, 0.085 if e % 2 == 0 else 0.06, pan=0.35 if e % 2 else -0.35)
    bar += 1

# Scene cuts: a soft down-whoosh on each transition after the first.
for c in CUTS[1:]:
    whoosh(c, 0.7, 0.09, rising=False)

# ── synced effects (offsets mirror the animation in scene.html) ──
if "s2" in S:
    click(S["s2"] + 2.4, 0.35)  # "Backend engineer" picked
    blip(76, S["s2"] + 2.42, 0.10)
if "goal" in S:  # each track lights as it is named, then "Upload a JD" is clicked
    a = S["goal"]
    for k, off in enumerate([1.85, 3.11, 4.16, 4.9, 5.54, 6.31, 7.85]):
        blip([69, 72, 74, 76, 79, 81, 84][k], a + off, 0.06, pan=-0.3 + k * 0.1, length=0.1)
    click(a + 9.15, 0.35)
    blip(81, a + 9.17, 0.09)
if "jd" in S:  # file drops in, scan, skills pop, roadmap ready
    a = S["jd"]
    kick(a + 0.55, 0.25)
    whoosh(a + 2.6, 1.6, 0.07, rising=True)
    for k in range(7):
        blip(76 + (k % 3) * 3, a + 1.4 + k * 0.2, 0.055, pan=0.35, length=0.08)
    for k, m in enumerate([79, 83, 86]):
        bell(m, a + 3.2 + k * 0.06, 0.08, pan=0.1 + k * 0.1)
if "lesson" in S:  # wrong answer, honest hint, right answer, next lesson unlocks
    a = S["lesson"]
    blip(52, a + 2.7, 0.12, pan=0.2, length=0.22)
    blip(49, a + 2.82, 0.10, pan=0.2, length=0.22)
    click(a + 4.0, 0.3)
    for k, m in enumerate([76, 79, 84]):
        bell(m, a + 4.02 + k * 0.08, 0.09, pan=-0.1 + k * 0.1)
    bell(91, a + 4.25, 0.06, pan=0.3)
if "progress" in S:  # tiles count up, report downloads
    a = S["progress"]
    for k in range(10):
        p = k / 9
        blip(72 + round(p * 10), a + 0.5 + 1.1 * (0.5 - np.cos(np.pi * p) / 2), 0.035, pan=-0.3, length=0.05)
    click(a + 2.45, 0.35)
    bell(84, a + 2.6, 0.08, pan=0.3)
    bell(88, a + 2.68, 0.06, pan=0.35)
if "community" in S:  # follow, then three messages
    a = S["community"]
    click(a + 1.9, 0.35)
    blip(79, a + 1.92, 0.09)
    for k in range(3):
        blip(84 if k % 2 == 0 else 79, a + 2.4 + k * 0.8, 0.08, pan=0.4 if k % 2 else -0.2, length=0.09)
for k in range(2):  # roadmap steps 1 and 2 tick to done
    bell(84 + k * 3, S["s3"] + 1.4 + k * 0.5, 0.09, pan=0.25)
bell(91, S["s3"] + 2.5, 0.07, pan=0.25)  # step 3 goes live
blip(52, S["s4"] + 1.9, 0.13, pan=0.2, length=0.22)  # line 4 flagged (low, "uh-oh")
blip(49, S["s4"] + 2.02, 0.11, pan=0.2, length=0.22)
blip(79, S["s4"] + 2.5, 0.08)  # review card pops in
# Score counts 0 → 86 over 1.5 s from s5 + 0.9: rising ticks, then a success chord.
for k in range(14):
    p = k / 13
    at = S["s5"] + 0.9 + 1.5 * (0.5 - np.cos(np.pi * p) / 2)  # same in-out ease as the counter
    blip(72 + round(p * 14), at, 0.045, pan=0.3, length=0.06)
for k, m in enumerate([72, 76, 79, 84]):
    bell(m, S["s5"] + 2.5 + k * 0.05, 0.10, pan=-0.2 + k * 0.15)

# Outro: the groove drops out; a wide C major 9 blooms under the tagline.
O = S["s6"]
TAIL = DUR - O
whoosh(O, 1.2, 0.16, rising=True)
chord_pad([48, 55, 59, 62, 64, 67], O, TAIL + 0.2, 0.62)
bass(36, O, TAIL - 0.2, 0.30)
kick(O, 0.5)
for k, m in enumerate([76, 79, 83, 86]):
    pluck(m, O + 0.35 + k * BEAT / 2, 0.08, pan=-0.4 + k * 0.27, decay=0.5)
bell(88, O + 1.45, 0.08, pan=0.1)  # CTA pops in

# ── master ────────────────────────────────────────────────────
ir_n = int(2.2 * SR)
ir_t = t_axis(ir_n)
ir_l = rng.standard_normal(ir_n) * np.exp(-ir_t / 0.55)
ir_r = rng.standard_normal(ir_n) * np.exp(-ir_t / 0.55)
ir_l, ir_r = lowpass(ir_l, 5000), lowpass(ir_r, 5000)
ir_l /= np.sqrt(np.sum(ir_l**2))
ir_r /= np.sqrt(np.sum(ir_r**2))
wet_l = fftconvolve(L, ir_l)[:N]
wet_r = fftconvolve(R, ir_r)[:N]
mix_l = L + 0.22 * wet_l
mix_r = R + 0.22 * wet_r

# Low-cut the rumble, gentle glue, then fades so the loop seam is silent.
mix_l, mix_r = highpass(mix_l, 30), highpass(mix_r, 30)
peak = max(np.abs(mix_l).max(), np.abs(mix_r).max())
mix_l, mix_r = np.tanh(mix_l / peak * 1.4), np.tanh(mix_r / peak * 1.4)
t = t_axis(N)
fade = np.clip(t / 0.25, 0, 1) * np.clip((DUR - t) / 1.4, 0, 1) ** 1.5
mix_l, mix_r = mix_l * fade, mix_r * fade
peak = max(np.abs(mix_l).max(), np.abs(mix_r).max())
# Peak at -5.5 dBFS lands around -16 LUFS: background level, so unmuting never startles.
gain = 10 ** (-5.5 / 20) / peak
stereo = np.stack([mix_l, mix_r], axis=1) * gain

out = HERE / ("music.wav" if CUT == "hero" else f"{CUT}-music.wav")
wavfile.write(out, SR, (stereo * 32767).astype(np.int16))
print(f"wrote {out} ({CUT} cut, {DUR}s, {SR} Hz)")
