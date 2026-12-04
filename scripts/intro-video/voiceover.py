"""Builds the narrated cut's soundtrack: narrated-mix.wav (voice over ducked music).

Voice lines and their start times come from the "narrated" entry in timeline.js.
Each line is spoken by Piper (open-source neural TTS that runs locally: no
account, no API key, nothing leaves the machine), cleaned up, placed on the
timeline, and the music is ducked under it.

Setup (once):
    pip install piper-tts numpy scipy
    # voice model (~120 MB, MIT-licensed Piper voice) into ./voices/
    curl -L -o voices/en_US-ryan-high.onnx      https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/ryan/high/en_US-ryan-high.onnx
    curl -L -o voices/en_US-ryan-high.onnx.json https://huggingface.co/rhasspy/piper-voices/resolve/v1.0.0/en/en_US/ryan/high/en_US-ryan-high.onnx.json

Run:
    python music.py --cut narrated      # → narrated-music.wav
    python voiceover.py                 # → narrated-mix.wav (+ voice-only narrated-voice.wav)
    node render.mjs --cut narrated      # → frontend/public/video/praxis-intro-narrated.*

Options:
    --voice PATH    another Piper .onnx voice
    --pace 0.92     speaking speed (lower = faster; 1.0 is the model's default)
    --vo FILE.wav   skip TTS and use a recorded voiceover (one file, already timed)
"""

import io
import json
import sys
import wave
from math import gcd
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, resample_poly, sosfilt

HERE = Path(__file__).parent
SR = 48_000


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def load_timeline(cut):
    src = (HERE / "timeline.js").read_text(encoding="utf-8")
    marker = "\nwindow.TIMELINES ="  # the code line, not the header comment that names it
    start = src.index(marker) + len(marker)
    return json.loads(src[start : src.rindex(";")])[cut]


def sos(kind, f, order=2):
    return butter(order, f, kind, fs=SR, output="sos")


def smooth_env(x, attack, release):
    """Peak follower with separate attack/release (seconds)."""
    a = np.exp(-1 / (attack * SR))
    r = np.exp(-1 / (release * SR))
    out = np.empty_like(x)
    level = 0.0
    for i, v in enumerate(x):
        c = a if v > level else r
        level = c * level + (1 - c) * v
        out[i] = level
    return out


def to_mono_48k(data, rate):
    if data.ndim > 1:
        data = data.mean(axis=1)
    if data.dtype.kind == "i":
        data = data / np.iinfo(data.dtype).max
    g = gcd(rate, SR)
    return resample_poly(data.astype(float), SR // g, rate // g)


def speak(voice, text, pace):
    from piper import SynthesisConfig

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        voice.synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=pace))
    buf.seek(0)
    rate, data = wavfile.read(buf)
    return to_mono_48k(data, rate)


def polish(v):
    """Broadcast-ish voice chain: low cut, a touch of presence, gentle compression."""
    v = sosfilt(sos("high", 85), v)
    v = v + 0.18 * sosfilt(sos("band", [2500, 6000]), v)  # presence lift
    # Downward compression ~3:1 above -20 dBFS, smooth so it never pumps.
    env = smooth_env(np.abs(v), 0.005, 0.12)
    thr = 10 ** (-20 / 20)
    gain = np.where(env > thr, (thr / np.maximum(env, 1e-9)) ** (1 - 1 / 3), 1.0)
    v = v * gain
    return v / (np.abs(v).max() + 1e-9)


def main():
    tl = load_timeline("narrated")
    dur = float(tl["duration"])
    n = int(dur * SR)
    voice_track = np.zeros(n)

    if "--vo" in sys.argv:
        rate, data = wavfile.read(arg("--vo"))
        vo = polish(to_mono_48k(data, rate))[:n]
        voice_track[: len(vo)] = vo
    else:
        from piper import PiperVoice

        model = Path(arg("--voice", HERE / "voices" / "en_US-ryan-high.onnx"))
        if not model.exists():
            sys.exit(f"Voice model not found: {model}\nSee the setup steps at the top of voiceover.py.")
        pace = float(arg("--pace", 0.92))
        voice = PiperVoice.load(str(model))
        lines = tl["voice"]
        for i, (start, text) in enumerate(lines):
            clip = polish(speak(voice, text, pace))
            # Trim the model's leading/trailing silence so `start` is when the word begins.
            loud = np.flatnonzero(np.abs(clip) > 0.02)
            clip = clip[max(loud[0] - int(0.02 * SR), 0) : loud[-1] + int(0.08 * SR)]
            end = start + len(clip) / SR
            limit = lines[i + 1][0] if i + 1 < len(lines) else dur - 0.6
            flag = "  <-- OVERLAPS next line / end" if end > limit else ""
            print(f"  line {i + 1}: {start:5.2f}s -> {end:5.2f}s (room until {limit:5.2f}s){flag}")
            a = int(start * SR)
            voice_track[a : a + len(clip)] += clip[: n - a]

    music_path = HERE / "narrated-music.wav"
    if not music_path.exists():
        sys.exit("narrated-music.wav missing: run `python music.py --cut narrated` first.")
    rate, m = wavfile.read(music_path)
    music = m.astype(float) / 32767
    music = music[:n] if len(music) >= n else np.pad(music, ((0, n - len(music)), (0, 0)))

    # Ducking: a talk gate (voice present / absent), glided so the music sinks
    # ~11 dB under each line and swells back in the gaps without pumping on words.
    talk = (smooth_env(np.abs(voice_track), 0.005, 0.25) > 0.03).astype(float)
    talk = smooth_env(talk, 0.06, 0.45)
    duck = 1 - 0.72 * talk

    # Aim: voice ~12-15 dB above the music while talking (broadcast VO range).
    voice_gain = 1.0
    music_gain = 0.6
    left = music[:, 0] * duck * music_gain + voice_track * voice_gain
    right = music[:, 1] * duck * music_gain + voice_track * voice_gain
    mix = np.stack([left, right], axis=1)
    peak = np.abs(mix).max()
    mix *= 10 ** (-1.5 / 20) / peak  # true loudness is checked with ffmpeg ebur128

    wavfile.write(HERE / "narrated-mix.wav", SR, (mix * 32767).astype(np.int16))
    wavfile.write(HERE / "narrated-voice.wav", SR, (voice_track / (np.abs(voice_track).max() + 1e-9) * 0.9 * 32767).astype(np.int16))
    print(f"wrote {HERE / 'narrated-mix.wav'} ({dur}s)")


if __name__ == "__main__":
    main()
