"""The sound of the Caspian rain reel (shomal_fa, «یک کوه، دو دنیا», no narration): the "pulse" the owner chose on 23 Nov 2026
(daf, tombak and a santur figure at about 100 beats a minute under a bowed kamancheh), here in Dashti on G, the avaz of the
north's songs (Gilaki and Amiri are sung in it), and a layer of sound tied to what the picture does. Written without being
heard (the writer has no ears): checked for level, evenness and how much of it a phone's speaker can play; the ear is his.

    the layer   wind over the cloud sea of the hook; surf under the sea breeze, quieter at dusk with a low bell; a rising
                line as the air climbs the slope, rain when the cloud rains, a dry gust past the crest; steady rain and a
                low roll in autumn, a note as each season's bar grows; a santur note as each column of water fills; a rise
                as the forest's edge draws itself and a bright chord when the summer clouds come up to it; a whoosh and a
                daf stroke into every scene; an open chord home on G under the call
    the music   a sustained ground on G and D (G3 and up: a phone plays nothing under 150 Hz); the groove light under the
                hook, full in the cutaway and the line, gentle under the columns; the kamancheh rising through the film and
                coming home to the tonic at the last line

    python -I src/onebit_score_shomal.py     # outputs/onebit/social/shomal_fa_music.wav and, when the silent reel is
                                              # there, shomal_fa_music_reel.mp4
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit  # noqa: E402
import onebit_persian as kit  # noqa: E402
import onebit_score_air_light as light  # noqa: E402
import onebit_score_cycles_doc as doc  # noqa: E402  (whoosh, wash, tick, Mix)

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "outputs" / "onebit" / "shomal" / "film.json"
BASE = "shomal_fa"
SR = kit.SR
LUFS, MASTER_TP, TP_AAC = doc.LUFS, doc.MASTER_TP, doc.TP_AAC      # -16 LUFS, the level the owner heard last
MODE = "dashti"                                       # G, A-koron, Bb, C, D, Eb, F
TONIC = kit.note_hz("G3")
ROOM, ROOM_T60, TOP_HZ = 0.30, 3.0, 6200.0


def hz(step: int, octave: int = 0) -> float:
    return kit.degree(MODE, step, octave, TONIC)


def rain(rng, dur: float, vel: float = 0.2) -> np.ndarray:
    """Rain: a hiss in the band a phone plays (1.5-7 kHz) with drops in it, swelling in and out over the first and last
    second."""
    n = int(dur * SR)
    x = rng.normal(0, 1, n)
    hiss = sosfilt(butter(4, [1500.0, 7000.0], "bandpass", fs=SR, output="sos"), x) * 0.35
    drops = np.zeros(n)
    k = rng.integers(0, n, int(dur * 140))
    drops[k] = rng.uniform(0.3, 1.0, len(k)) * rng.choice([-1, 1], len(k))
    drops = sosfilt(butter(2, [2500.0, 9000.0], "bandpass", fs=SR, output="sos"), drops) * 2.2
    env = np.minimum(1.0, np.minimum(np.arange(n) / SR, (n - np.arange(n)) / SR) / 1.0)
    y = (hiss + drops) * env * vel
    return np.c_[y, np.roll(y, int(0.011 * SR))]


def layer(mx, c: dict, film: dict) -> None:
    rng, put = mx.rng, mx.put
    sc = {s["key"]: s for s in film["scenes"]}
    h0, h1 = c["hook"]                                                       # the cloud sea: wind from frame 0
    put(kit.impact(2.2, vel=0.22, pitch=50.0), 0.0)
    put(doc.whoosh(rng, 1.0, 0.13, 180.0, 2200.0), 0.0)
    put(doc.wash(rng, h1 - h0 + 0.6, 0.12), 0.0)
    for j, step in enumerate((0, 4, 7)):
        put(kit.santur(hz(step, 1), dur=2.6, vel=0.10, t60=2.2, detune=2.0, spread=0.35, bright=0.35), 0.05 + 0.1 * j, 1.0, 0.3 - 0.3 * j)
    put(kit.santur(hz(4, 1), dur=2.2, vel=0.12, t60=1.8, detune=2.0, spread=0.3, bright=0.35), h0 + sc["hook"]["small_at"][-1])   # «چرا؟»
    b0, b1 = c["breeze"]                                                     # surf; dusk at the night
    put(doc.wash(rng, 6.6, 0.15), b0)
    put(doc.wash(rng, b1 - b0 - 6.4, 0.08), b0 + 6.4)
    put(kit.santur(hz(0, 0), dur=3.2, vel=0.12, t60=2.8, detune=2.0, spread=0.4, bright=0.2), b0 + 6.4)
    put(kit.santur(hz(4, 0), dur=3.0, vel=0.09, t60=2.6, detune=2.0, spread=0.4, bright=0.2), b0 + 6.55)
    l0, l1 = c["lift"]                                                       # the air climbs, cools, rains, dries
    at = sc["lift"]["small_at"]
    put(kit.riser(at[1] - 0.4, vel=0.11, f0=150.0, f1=900.0), l0 + 0.4)
    put(kit.santur(hz(4, 1), dur=2.2, vel=0.12, t60=1.8, detune=2.0, spread=0.3, bright=0.35), l0 + at[1])
    put(rain(rng, at[3] - at[2] + 1.2, 0.16), l0 + at[2] - 0.3)
    put(doc.whoosh(rng, 1.4, 0.15, 260.0, 1800.0), l0 + at[3] - 0.2)
    a0, a1 = c["autumn"]                                                     # steady rain, a low roll, the bars
    put(rain(rng, a1 - a0 + 0.4, 0.17), a0 + 0.2)
    put(kit.impact(2.6, vel=0.14, pitch=40.0), a0 + 0.9)
    for j in range(4):
        put(kit.santur(hz(2 * j % 7, 1), dur=1.8, vel=0.11, t60=1.4, detune=2.0, spread=0.3, bright=0.3), a0 + 2.4 + 0.15 * j, 1.0, 0.3 - 0.2 * j)
    g0, g1 = c["gauges"]                                                     # each column of water as it fills
    for j, step in enumerate((7, 4, 2)):
        put(kit.santur(hz(step % 7, 1 + step // 7), dur=2.4, vel=0.13, t60=2.0, detune=2.0, spread=0.3, bright=0.35), g0 + 1.0 + 0.5 * j, 1.0, 0.3 - 0.3 * j)
    n0, n1 = c["line"]                                                       # the edge draws; the clouds come to it
    put(kit.riser(4.4, vel=0.10, f0=180.0, f1=1100.0), n0 + 0.3)
    for j, step in enumerate((0, 4, 7, 9)):
        put(kit.santur(hz(step % 7, 1 + step // 7), dur=3.0, vel=0.12, t60=2.4, detune=2.0, spread=0.4, bright=0.35), n0 + 5.0 + 0.07 * j, 1.0, 0.3 - 0.2 * j)
    e0, e1 = c["end"]                                                        # home
    put(doc.wash(rng, e1 - e0, 0.07), e0)
    for j, step in enumerate((0, 4, 7, 11)):
        put(kit.santur(hz(step % 7, 1 + step // 7), dur=4.0, vel=0.12, t60=3.0, detune=2.0, spread=0.4, bright=0.35), e0 + sc["end"]["small_at"][-1] + 0.08 * j, 1.0, 0.3 - 0.2 * j)
    for key in ("breeze", "lift", "autumn", "gauges", "line", "end"):       # into each scene
        put(doc.whoosh(rng, 0.6, 0.17), c[key][0] - 0.42)
        put(kit.daf("bam", vel=0.2, pitch=70.0), c[key][0] + 0.02)


def ground(mx, c: dict) -> None:
    low = dict(G=kit.note_hz("G3"), D=kit.note_hz("D4"), g=kit.note_hz("G4"), Bb=kit.note_hz("Bb3"), F=kit.note_hz("F4"),
               C=kit.note_hz("C4"), Eb=kit.note_hz("Eb4"), bb=kit.note_hz("Bb4"), d=kit.note_hz("D5"))
    notes = dict(hook=("G", "D", "g"), breeze=("G", "D", "g", "bb"), lift=("C", "G", "Eb", "g"), autumn=("Bb", "F", "bb", "d"),
                 gauges=("G", "D", "g"), line=("Eb", "bb", "g", "d"), end=("G", "D", "g", "bb", "d"))
    vel = dict(hook=0.15, breeze=0.15, lift=0.16, autumn=0.15, gauges=0.14, line=0.16, end=0.17)
    end = max(b for _, b in c.values())
    for i, key in enumerate(notes):
        t0, t1 = c[key]
        start, stop = (t0 if i == 0 else t0 - 1.4), min(t1 + 1.6, end + 3.0)
        mx.put(kit.pad([low[n] for n in notes[key]], stop - start, vel=vel[key], width=0.85, detune=6.0,
                       cutoff=1400.0, attack=0.5 if i == 0 else 2.2, release=2.8), start)
        mx.put(kit.sub(low["G"] / 2, stop - start - 0.4, vel=0.04, drive=0.5), start + 0.2)


def groove(mx, c: dict) -> None:
    """Daf, tombak and the santur in eighths; every scene holds a whole number of beats (about 100 a minute)."""
    beats = {k: round((t1 - t0) / 0.6) for k, (t0, t1) in c.items()}
    drum = dict(hook=0.6, breeze=0.85, lift=1.0, autumn=0.9, gauges=0.7, line=1.0, end=1.0)
    figure = dict(hook=(0, 4, 2, 4), breeze=(0, 2, 4, 2), lift=(0, 4, 5, 7), autumn=(2, 4, 5, 4), gauges=(0, 4, 2, 4),
                  line=(0, 2, 4, 7), end=(0, 4, 7, 4))
    for key, nb in beats.items():
        t0, t1 = c[key]
        b = (t1 - t0) / nb
        assert 0.52 < b < 0.68, (key, b)
        g = drum[key]
        for k in range(nb):
            tb = t0 + k * b
            j = lambda s=0.006: mx.rng.normal(0, s)                                        # noqa: E731
            if k % 2 == 0:
                mx.put(kit.daf("bam", vel=0.34 * g, pitch=112.0), tb + j())
                if g >= 0.7:
                    mx.put(kit.daf("tak", vel=0.15 * g), tb + 0.75 * b + j())
                    mx.put(kit.tombak("tom", vel=0.13 * g, pitch=165.0), tb + 0.5 * b + j())
            else:
                if g >= 0.7:
                    mx.put(kit.daf("tak", vel=0.18 * g), tb + 0.5 * b + j())
                    mx.put(kit.tombak("bak", vel=0.08 * g), tb + 0.25 * b + j(), 1.0, 0.3)
                if g >= 1.0:
                    mx.put(kit.daf("zang", vel=0.05 * g), tb + j())
            for e in range(2):
                step = figure[key][(2 * k + e) % 4]
                mx.put(kit.santur(hz(step % 7, 1 + step // 7), dur=1.4, vel=(0.13 if e == 0 and k % 2 == 0 else 0.09) * min(1.0, 0.55 + 0.5 * g),
                                  t60=1.1, detune=2.0, spread=0.3, bright=0.3), tb + 0.5 * e * b + j(0.004), 1.0, 0.35 if e else -0.35)


def voice(mx, c: dict) -> None:
    def sing(t: float, dur: float, step: int, octave: int = 0, vel: float = 0.46) -> None:
        f = hz(step, octave + 1)
        mx.put(kit.kamancheh(f, dur=dur + 0.25, vel=vel, vib_hz=4.6, vib_cents=22.0, bow=min(0.7, 0.3 * dur)), t, 1.0, -0.12)
        mx.put(kit.kamancheh(f / 2, dur=dur + 0.25, vel=0.42 * vel, vib_hz=4.2, vib_cents=14.0, bow=min(0.9, 0.36 * dur)), t + 0.03, 1.0, 0.16)
    # Dashti's line leans on its fifth (D) and falls back to the tonic; each scene's phrase as (share of the scene where a
    # note starts, share it lasts, step, octave, strength)
    tune = dict(hook=((0.08, 0.34, 4, 0, 0.40), (0.50, 0.40, 2, 0, 0.42)),
                breeze=((0.04, 0.28, 2, 0, 0.42), (0.36, 0.26, 4, 0, 0.44), (0.66, 0.30, 3, 0, 0.42)),
                lift=((0.04, 0.22, 4, 0, 0.44), (0.28, 0.20, 5, 0, 0.46), (0.52, 0.20, 6, 0, 0.48), (0.76, 0.22, 4, 0, 0.48)),
                autumn=((0.05, 0.28, 5, 0, 0.46), (0.38, 0.26, 4, 0, 0.46), (0.68, 0.30, 2, 0, 0.46)),
                gauges=((0.06, 0.40, 4, 0, 0.42), (0.52, 0.44, 3, 0, 0.42)),
                line=((0.05, 0.28, 4, 0, 0.48), (0.38, 0.26, 7, 0, 0.50), (0.68, 0.30, 5, 0, 0.50)),
                end=((0.05, 0.26, 4, 0, 0.48), (0.35, 0.24, 2, 0, 0.48), (0.62, 0.36, 0, 0, 0.50)))    # home to the tonic
    for key, notes in tune.items():
        t0, t1 = c[key]
        L = t1 - t0
        for a, d, step, octave, vel in notes:
            sing(t0 + a * L, d * L, step, octave, vel)


def score(film: dict) -> tuple:
    c = {s["key"]: (s["start"], s["start"] + s["length"]) for s in film["scenes"]}
    end = film["end"]
    mx = doc.Mix(end, 1397)
    layer(mx, c, film)
    ground(mx, c)
    groove(mx, c)
    voice(mx, c)
    wet = kit.reverb(mx.track, t60=ROOM_T60, predelay=0.03, seed=17)[:len(mx.track)]
    track = sosfiltfilt(butter(4, TOP_HZ, "lowpass", fs=SR, output="sos"), mx.track + ROOM * wet, axis=0)
    return light._bass_mono(track), sorted(mx.onsets), end


def main() -> None:
    film = json.loads(FILM.read_text(encoding="utf-8"))
    social = onebit.OUT / "social"
    video, wav, mp4 = social / f"{BASE}_reel.mp4", social / f"{BASE}_music.wav", social / f"{BASE}_music_reel.mp4"
    kit.reseed(1397)
    track, onsets, end = score(film)
    music = kit.master(track, lufs=LUFS, tp=MASTER_TP, seconds=end, fade_out=1.6)
    light.write_wav(wav, music)
    m = light._read_wav(wav)
    lufs, tp = kit.integrated_lufs(m), kit.true_peak_dbtp(m)
    mono = m.mean(axis=1)
    rms = [20 * np.log10(np.sqrt(np.mean(mono[k:k + SR] ** 2)) + 1e-12) for k in range(0, len(mono) - SR, SR // 10)]
    body = rms[:int((end - 2.0) * 10)]
    spec = np.abs(np.fft.rfft(mono * np.hanning(len(mono)))) ** 2
    freq = np.fft.rfftfreq(len(mono), 1 / SR)
    share = lambda lo, hi: float(spec[(freq >= lo) & (freq < hi)].sum() / spec.sum())   # noqa: E731
    fails = []
    print(f"level     {lufs:+.2f} LUFS (aim {LUFS:+.0f}); true peak WAV {tp:+.2f} dBTP")
    if abs(lufs - LUFS) > 0.6:
        fails.append("level")
    print(f"evenness  one-second windows before the ending: quietest {min(body):.1f} dBFS, loudest {max(body):.1f} dBFS")
    if min(body) < -60 or max(body) - min(body) > 18:
        fails.append("uneven")
    print(f"spectrum  energy below 150 Hz {100 * share(0, 150):.0f} %, 150-800 Hz {100 * share(150, 800):.0f} %, above 800 Hz {100 * share(800, 24000):.0f} %")
    if share(150, 24000) < 0.4:
        fails.append("too little above 150 Hz for a phone speaker")
    print(f"sounds    {len(onsets)}; first at {onsets[0]:.3f} s")
    print("saved", wav)
    if video.exists():
        kit.mux(video, wav, mp4)
        aac = kit.aac_true_peak(mp4)
        print(f"decoded AAC true peak {aac:+.2f} dBTP")
        if aac > TP_AAC:
            fails.append("AAC peak")
        if light._md5(video, "0:v:0") != light._md5(mp4, "0:v:0"):
            fails.append("the picture changed")
        print("saved", mp4)
    if fails:
        sys.exit("CHECKS NOT PASSED: " + "; ".join(fails))
    print("all checks pass")


if __name__ == "__main__":
    main()
