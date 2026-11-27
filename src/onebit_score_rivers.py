"""The sound of the rivers reel (rivers_fa, «آبِ رودهای ایران کجا می‌رود؟», no narration): the "pulse" the owner chose on
23 Nov 2026 (daf, tombak and a santur figure at about 100 beats a minute under a bowed kamancheh), here in Shur on D, and
a layer tied to what the picture does. Written without being heard (the writer has no ears): checked for level, evenness
and how much of it a phone's speaker can play; the ear is the owner's.

    the layer   the walls rising in the hook (a riser over running water); a wash while each destination's colour runs up
                its rivers; a santur note for each name on the map and each part of the bar; a low stroke under the
                bracket of the last scene; a whoosh and a daf stroke into every scene
    the music   a sustained ground on D and A (D4 and up: a phone plays nothing under 150 Hz); the groove light under the
                hook and growing to the closed basins; the kamancheh's line coming home to the tonic at the end

    python -I src/onebit_score_rivers.py     # outputs/onebit/social/rivers_fa_music.wav and, when the silent reel is
                                              # there, rivers_fa_music_reel.mp4
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfiltfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit  # noqa: E402
import onebit_persian as kit  # noqa: E402
import onebit_score_air_light as light  # noqa: E402
import onebit_score_cycles_doc as doc  # noqa: E402  (whoosh, wash, tick, Mix)

ROOT = Path(__file__).resolve().parents[1]
import os
FILM = Path(os.environ.get("RIVERS_FILM", ROOT / "outputs" / "onebit" / "rivers" / "film.json"))   # lakes_fa: its own
BASE = os.environ.get("RIVERS_BASE", "rivers_fa")
SR = kit.SR
LUFS, MASTER_TP, TP_AAC = doc.LUFS, doc.MASTER_TP, doc.TP_AAC      # -16 LUFS, the level the owner heard last
MODE = "shur"                                          # D, E-koron, F, G, A, Bb, C
TONIC = kit.note_hz("D4")
ROOM, ROOM_T60, TOP_HZ = 0.30, 3.0, 6200.0
# the colour fronts (seconds into the scene), as src/rivers_blender.py FRONTS
FRONTS = dict(gulf=[("gulf", 0.4, 3.8)], caspian=[("caspian", 0.3, 3.3)],
              closed=[("urmia", 0.6, 2.6), ("central", 2.0, 6.0), ("east", 5.6, 7.6), ("karakum", 6.4, 8.4)])
DRUM = dict(hook=0.6, gulf=0.8, caspian=0.85, closed=1.0, tally=0.75, year=1.0, end=1.0)
FIGURE = dict(hook=(0, 4, 2, 4), gulf=(0, 2, 4, 2), caspian=(2, 4, 5, 4), closed=(0, 4, 5, 7), tally=(4, 2, 0, 2),
              year=(0, 2, 4, 7), end=(0, 4, 7, 4))


def hz(step: int, octave: int = 0) -> float:
    return kit.degree(MODE, step, octave, TONIC)


def layer(mx, c: dict, film: dict) -> None:
    rng, put = mx.rng, mx.put
    sc = {s["key"]: s for s in film["scenes"]}
    h0, h1 = c["hook"]                                                       # the walls rise over running water
    put(kit.impact(2.2, vel=0.20, pitch=48.0), 0.0)
    put(doc.whoosh(rng, 1.0, 0.12, 180.0, 2200.0), 0.0)
    put(doc.wash(rng, h1 - h0 + 0.6, 0.11), 0.0)
    put(kit.riser(2.9, vel=0.10, f0=160.0, f1=1000.0), h0 + 0.3)
    for j, step in enumerate((0, 4, 7)):
        put(kit.santur(hz(step % 7, 1 + step // 7), dur=2.6, vel=0.10, t60=2.2, detune=2.0, spread=0.35, bright=0.35), 0.05 + 0.1 * j, 1.0, 0.3 - 0.3 * j)
    put(kit.santur(hz(4, 1), dur=2.2, vel=0.12, t60=1.8, detune=2.0, spread=0.3, bright=0.35), h0 + sc["hook"]["small_at"][-1])
    runs_by_scene = {k: v for k, v in FRONTS.items()}
    if "blender" in film:                                                    # a film with its own colour keys (lakes_fa)
        runs_by_scene = {}
        for d, (k, a, b) in film["blender"].get("fronts", {}).items():
            runs_by_scene.setdefault(k, []).append((d, a, b))
    for key, runs in runs_by_scene.items():                                  # each colour running up its rivers
        if key not in c:
            continue
        t0 = c[key][0]
        for j, (_, a, b) in enumerate(runs):
            put(doc.wash(rng, b - a + 0.6, 0.10), t0 + a)
            put(kit.santur(hz((2 * j) % 7, 1), dur=2.0, vel=0.10, t60=1.6, detune=2.0, spread=0.3, bright=0.3), t0 + a + 0.05, 1.0, 0.2 - 0.15 * j)
    for s in film["scenes"]:                                                 # each name on the map, each part of the bar
        t0 = c[s["key"]][0]
        if "sat" in s:                                                       # a satellite wipe: the water going, then
            a, b = s["sat"]["wipe"]                                          # a low note under the dry picture
            put(doc.whoosh(rng, b - a + 0.3, 0.13, 900.0, 220.0), t0 + a)
            put(kit.santur(hz(0, 0), dur=3.0, vel=0.12, t60=2.6, detune=2.0, spread=0.4, bright=0.2), t0 + b)
            if "then" in s["sat"]:                                           # Urmia's 1405: a brighter note as water comes back
                put(kit.santur(hz(4, 1), dur=2.4, vel=0.11, t60=2.0, detune=2.0, spread=0.3, bright=0.35), t0 + s["sat"]["then_at"][0])
        for j, (_, at) in enumerate(s.get("pins", [])):
            step = (7, 5, 4, 2, 4, 5, 7, 4, 2)[j % 9]
            put(kit.santur(hz(step % 7, 1 + step // 7), dur=1.4, vel=0.07, t60=1.1, detune=2.0, spread=0.3, bright=0.3), t0 + at, 1.0, 0.25 if j % 2 else -0.25)
        for _, at in s.get("bar", []):
            for j, step in enumerate((0, 4)):
                put(kit.santur(hz(step, 1), dur=2.0, vel=0.11, t60=1.6, detune=2.0, spread=0.3, bright=0.35), t0 + at + 0.07 * j)
        if "bracket" in s:
            put(kit.impact(2.6, vel=0.14, pitch=40.0), t0 + s["bracket"]["at"])
            for j, step in enumerate((0, 2, 4, 7)):
                put(kit.santur(hz(step % 7, 1 + step // 7), dur=3.0, vel=0.11, t60=2.4, detune=2.0, spread=0.4, bright=0.35), t0 + s["bracket"]["at"] + 0.08 * j, 1.0, 0.3 - 0.2 * j)
    for key in list(c)[1:]:                                                  # into each scene
        put(doc.whoosh(rng, 0.6, 0.16), c[key][0] - 0.42)
        put(kit.daf("bam", vel=0.2, pitch=70.0), c[key][0] + 0.02)


def ground(mx, c: dict) -> None:
    low = dict(D=kit.note_hz("D4"), A=kit.note_hz("A4"), d=kit.note_hz("D5"), F=kit.note_hz("F4"), C=kit.note_hz("C5"),
               G=kit.note_hz("G4"), Bb=kit.note_hz("Bb4"), f=kit.note_hz("F5"))
    notes = dict(hook=("D", "A", "d"), gulf=("D", "A", "d", "F"), caspian=("G", "D", "Bb", "d"), closed=("F", "C", "A", "f"),
                 tally=("D", "A", "d"), year=("D", "A", "d", "F"), end=("D", "A", "d", "F", "f"))
    end = max(b for _, b in c.values())
    for i, key in enumerate(c):
        t0, t1 = c[key]
        start, stop = (t0 if i == 0 else t0 - 1.4), min(t1 + 1.6, end + 3.0)
        mx.put(kit.pad([low[n] for n in notes.get(key, ("D", "A", "d"))], stop - start, vel=0.15, width=0.85, detune=6.0,
                       cutoff=1400.0, attack=0.5 if i == 0 else 2.2, release=2.8), start)
        mx.put(kit.sub(low["D"] / 2, stop - start - 0.4, vel=0.04, drive=0.5), start + 0.2)


def groove(mx, c: dict) -> None:
    """Daf, tombak and the santur in eighths; every scene holds a whole number of beats (about 100 a minute)."""
    for key, (t0, t1) in c.items():
        nb = round((t1 - t0) / 0.6)
        b = (t1 - t0) / nb
        assert 0.52 < b < 0.68, (key, b)
        g = DRUM.get(key, 0.8)
        fig = FIGURE.get(key, (0, 4, 2, 4))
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
                step = fig[(2 * k + e) % 4]
                mx.put(kit.santur(hz(step % 7, 1 + step // 7), dur=1.4, vel=(0.13 if e == 0 and k % 2 == 0 else 0.09) * min(1.0, 0.55 + 0.5 * g),
                                  t60=1.1, detune=2.0, spread=0.3, bright=0.3), tb + 0.5 * e * b + j(0.004), 1.0, 0.35 if e else -0.35)


def voice(mx, c: dict) -> None:
    def sing(t: float, dur: float, step: int, octave: int = 0, vel: float = 0.46) -> None:
        f = hz(step, octave)
        mx.put(kit.kamancheh(f, dur=dur + 0.25, vel=vel, vib_hz=4.6, vib_cents=22.0, bow=min(0.7, 0.3 * dur)), t, 1.0, -0.12)
        mx.put(kit.kamancheh(f / 2, dur=dur + 0.25, vel=0.42 * vel, vib_hz=4.2, vib_cents=14.0, bow=min(0.9, 0.36 * dur)), t + 0.03, 1.0, 0.16)
    # Shur's line rests on its fourth (G) and falls through the koron second to the tonic; each scene's phrase as
    # (share of the scene where a note starts, share it lasts, step, octave, strength)
    tune = dict(hook=((0.10, 0.34, 3, 0, 0.40), (0.52, 0.40, 2, 0, 0.42)),
                gulf=((0.04, 0.28, 3, 0, 0.42), (0.36, 0.26, 4, 0, 0.44), (0.66, 0.30, 3, 0, 0.42)),
                caspian=((0.05, 0.28, 2, 0, 0.42), (0.38, 0.26, 3, 0, 0.44), (0.68, 0.28, 1, 0, 0.42)),
                closed=((0.04, 0.22, 3, 0, 0.44), (0.28, 0.20, 4, 0, 0.46), (0.52, 0.20, 5, 0, 0.48), (0.76, 0.22, 3, 0, 0.48)),
                tally=((0.06, 0.40, 2, 0, 0.44), (0.52, 0.44, 1, 0, 0.44)),
                year=((0.05, 0.28, 3, 0, 0.46), (0.38, 0.26, 4, 0, 0.48), (0.68, 0.30, 2, 0, 0.46)),
                end=((0.05, 0.26, 3, 0, 0.48), (0.35, 0.24, 1, 0, 0.48), (0.62, 0.36, 0, 0, 0.50)))    # home to the tonic
    for key, (t0, t1) in c.items():
        L = t1 - t0
        for a, d, step, octave, vel in tune.get(key, tune["tally"]):
            sing(t0 + a * L, d * L, step, octave, vel)


def score(film: dict) -> tuple:
    c = {s["key"]: (s["start"], s["start"] + s["length"]) for s in film["scenes"]}
    end = film["end"]
    mx = doc.Mix(end, 1404)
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
    kit.reseed(1404)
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
