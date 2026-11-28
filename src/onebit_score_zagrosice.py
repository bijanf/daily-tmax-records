"""The sound of the ice sequel (zagrosice_fa, «برف و یخِ سبلان کجا رفت؟», no narration): the "pulse" the owner chose on
23 Nov 2026 (daf, tombak and a santur figure at about 100 beats a minute under a bowed kamancheh), here in Bayat-e Tork on E
(at home in Azerbaijani music, Sabalan's; the rivers and lakes reels were in Shur, the Caspian rain reel in Dashti), and a
layer tied to what the picture does. Written without being heard: checked for level, evenness and how much of it a phone's
speaker can play; the ear is the owner's.

    the layer   a whoosh as each year wipes into the next and a low note under the newer picture; a santur note as each row
                of summers comes in; a falling note under the summer that ended bare (1397) and a brighter one under the
                summer that kept more (1405); a wash and a note as each river draws itself; a note for each pin
    the music   a sustained ground (E4 and up: a phone plays nothing under 150 Hz); the groove light under the hook, fuller
                under the counts; the kamancheh's line coming home to the tonic at the end

    python -I src/onebit_score_zagrosice.py   # outputs/onebit/social/zagrosice_fa_music.wav and, when the silent reel is
                                               # there as zagrosice_fa_reel.mp4, zagrosice_fa_music_reel.mp4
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
import onebit_score_cycles_doc as doc  # noqa: E402  (whoosh, wash, Mix)

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "outputs" / "onebit" / "zagrosice" / "film.json"
BASE = "zagrosice_fa"
SR = kit.SR
LUFS, MASTER_TP, TP_AAC = doc.LUFS, doc.MASTER_TP, doc.TP_AAC      # -16 LUFS, the level of the last reels
MODE = "bayat_tork"                                    # E, F#, G-koron, A, B, C, D
TONIC = kit.note_hz("E4")
ROOM, ROOM_T60, TOP_HZ = 0.30, 3.0, 6200.0
DRUM = dict(hook=0.6, sabalan_count=0.85, zardkuh=0.7, zardkuh_count=0.9, rivers=0.8, icemap=0.75, end=1.0)
FIGURE = dict(hook=(0, 4, 2, 4), sabalan_count=(0, 2, 4, 2), zardkuh=(2, 4, 5, 4), zardkuh_count=(0, 4, 5, 7),
              rivers=(4, 2, 0, 2), icemap=(0, 2, 4, 7), end=(0, 4, 7, 4))
PADS = dict(hook=(0, 4, 7), sabalan_count=(0, 4, 7, 2), zardkuh=(3, 0 + 7, 5), zardkuh_count=(0, 4, 7, 2),
            rivers=(3, 7, 5, 10), icemap=(6, 3, 8), end=(0, 4, 7, 9))


def hz(step: int, octave: int = 0) -> float:
    return kit.degree(MODE, step % 7, octave + step // 7, TONIC)


def layer(mx, c: dict, film: dict) -> None:
    rng, put = mx.rng, mx.put
    put(kit.impact(2.2, vel=0.18, pitch=46.0), 0.0)
    put(doc.whoosh(rng, 1.0, 0.11, 180.0, 2200.0), 0.0)
    for j, step in enumerate((0, 4, 7)):
        put(kit.santur(hz(step), dur=2.6, vel=0.10, t60=2.2, detune=2.0, spread=0.35, bright=0.35), 0.05 + 0.1 * j, 1.0, 0.3 - 0.3 * j)
    for s in film["scenes"]:
        t0 = c[s["key"]][0]
        if "wipe" in s:                                                      # one year wiping into the next
            a, b = s["wipe"]
            put(doc.whoosh(rng, b - a + 0.3, 0.12, 900.0, 220.0), t0 + a)
            put(kit.santur(hz(0, -1), dur=3.0, vel=0.12, t60=2.6, detune=2.0, spread=0.4, bright=0.2), t0 + b)
        if "tiles" in s:                                                     # each row of summers, then its count
            at = s["card_at"]
            for r in range(2):
                for j, step in enumerate((0, 2, 4)):
                    put(kit.santur(hz(step + 2 * r), dur=1.6, vel=0.08, t60=1.3, detune=2.0, spread=0.3, bright=0.3),
                        t0 + at[r] + 0.12 * j, 1.0, 0.25 - 0.25 * j)
            put(kit.santur(hz(4), dur=2.0, vel=0.11, t60=1.6, detune=2.0, spread=0.3, bright=0.35), t0 + at[2])
            mk = (s.get("mark") or [{}])[0]
            if mk.get("py") == 1405:                                         # the summer that kept more: a brighter note
                put(kit.santur(hz(9), dur=2.4, vel=0.11, t60=2.0, detune=2.0, spread=0.3, bright=0.4), t0 + at[3])
            elif mk:                                                         # the summer that ended bare: a falling pair
                put(kit.santur(hz(2), dur=1.6, vel=0.11, t60=1.4, detune=2.0, spread=0.3, bright=0.3), t0 + at[3])
                put(kit.santur(hz(0, -1), dur=2.6, vel=0.12, t60=2.2, detune=2.0, spread=0.3, bright=0.2), t0 + at[3] + 0.32)
        for j, (_, a, b) in enumerate(s.get("draw", [])):                    # a river drawing itself
            put(doc.wash(rng, b - a + 0.6, 0.10), t0 + a)
            put(kit.santur(hz(2 * j), dur=2.0, vel=0.10, t60=1.6, detune=2.0, spread=0.3, bright=0.3), t0 + a + 0.05, 1.0, 0.2 - 0.15 * j)
        for j, (_, at) in enumerate(s.get("pins", [])):
            step = (7, 5, 4, 2, 4, 5, 7)[j % 7]
            put(kit.santur(hz(step), dur=1.4, vel=0.07, t60=1.1, detune=2.0, spread=0.3, bright=0.3), t0 + at, 1.0, 0.25 if j % 2 else -0.25)
    for key in list(c)[1:]:                                                  # into each scene
        put(doc.whoosh(rng, 0.6, 0.15), c[key][0] - 0.42)
        put(kit.daf("bam", vel=0.2, pitch=70.0), c[key][0] + 0.02)


def ground(mx, c: dict) -> None:
    end = max(b for _, b in c.values())
    for i, key in enumerate(c):
        t0, t1 = c[key]
        start, stop = (t0 if i == 0 else t0 - 1.4), min(t1 + 1.6, end + 3.0)
        mx.put(kit.pad([hz(s) for s in PADS[key]], stop - start, vel=0.15, width=0.85, detune=6.0,
                       cutoff=1400.0, attack=0.5 if i == 0 else 2.2, release=2.8), start)
        mx.put(kit.sub(TONIC / 2, stop - start - 0.4, vel=0.04, drive=0.5), start + 0.2)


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
                mx.put(kit.santur(hz(step), dur=1.4, vel=(0.13 if e == 0 and k % 2 == 0 else 0.09) * min(1.0, 0.55 + 0.5 * g),
                                  t60=1.1, detune=2.0, spread=0.3, bright=0.3), tb + 0.5 * e * b + j(0.004), 1.0, 0.35 if e else -0.35)


def voice(mx, c: dict) -> None:
    def sing(t: float, dur: float, step: int, vel: float) -> None:
        f = hz(step)
        mx.put(kit.kamancheh(f, dur=dur + 0.25, vel=vel, vib_hz=4.6, vib_cents=22.0, bow=min(0.7, 0.3 * dur)), t, 1.0, -0.12)
        mx.put(kit.kamancheh(f / 2, dur=dur + 0.25, vel=0.42 * vel, vib_hz=4.2, vib_cents=14.0, bow=min(0.9, 0.36 * dur)), t + 0.03, 1.0, 0.16)
    # Bayat-e Tork's line leans on its fourth (A) and its koron third, and comes home to E at the end;
    # (share of the scene where a note starts, share it lasts, step, strength)
    tune = dict(hook=((0.10, 0.34, 3, 0.40), (0.52, 0.40, 2, 0.42)),
                sabalan_count=((0.04, 0.28, 3, 0.42), (0.36, 0.26, 4, 0.44), (0.66, 0.30, 2, 0.42)),
                zardkuh=((0.05, 0.30, 4, 0.42), (0.40, 0.44, 3, 0.44)),
                zardkuh_count=((0.04, 0.22, 3, 0.44), (0.28, 0.20, 4, 0.46), (0.52, 0.20, 5, 0.48), (0.76, 0.22, 3, 0.46)),
                rivers=((0.06, 0.40, 2, 0.44), (0.52, 0.44, 1, 0.44)),
                icemap=((0.05, 0.28, 3, 0.46), (0.38, 0.26, 4, 0.48), (0.68, 0.30, 2, 0.46)),
                end=((0.05, 0.26, 3, 0.48), (0.35, 0.24, 1, 0.48), (0.62, 0.36, 0, 0.50)))
    for key, (t0, t1) in c.items():
        L = t1 - t0
        for a, d, step, vel in tune[key]:
            sing(t0 + a * L, d * L, step, vel)


def score(film: dict) -> tuple:
    c = {s["key"]: (s["start"], s["start"] + s["length"]) for s in film["scenes"]}
    end = film["end"]
    mx = doc.Mix(end, 1405)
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
    kit.reseed(1405)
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
