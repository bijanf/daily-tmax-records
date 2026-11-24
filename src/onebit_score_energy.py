"""The sound of the renewables reel (energy_fa, no narration): the "pulse" the owner chose on 23 Nov 2026 (daf, tombak
and a santur figure at about 100 beats a minute under a bowed kamancheh), in Mahur on C for a hopeful film (the Kerman
reel's was Chahargah), and a layer of sound tied to what the picture does. Written without being heard (the writer has
no ears): checked for level, evenness and how much of it a phone's speaker can play; the ear is his.

    the layer   a low blow and a shimmer at frame 0 as Iran lights up; a soft ping when the legend comes; a santur note
                for each bar as it grows and a chime when Riyadh's length is carried down to Kerman's; wind over the
                wind map, a ping as each windy place lands, a whoosh and a blow into the windmills; a whoosh as the
                camera flies in, a knock as each square lands; the earth's low rumble under Sabalan; a whoosh and a daf
                stroke into every scene, a last open chord over Manjil's turbines
    the music   one sustained ground on C and G (C3 and up: a phone plays nothing under 150 Hz); the groove light under
                the sun, fuller from the bars on, thinned under Sabalan, full at the end; the kamancheh climbing
                through the film and coming home to the tonic at the last line

    python -I src/onebit_score_energy.py     # outputs/onebit/social/energy_fa_music.wav and, when the silent reel is
                                              # there, energy_fa_music_reel.mp4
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
FILM = ROOT / "outputs" / "onebit" / "energy" / "film.json"
BASE = "energy_fa"
SR = kit.SR
LUFS, MASTER_TP, TP_AAC = doc.LUFS, doc.MASTER_TP, doc.TP_AAC      # -16 LUFS, the level the owner heard last
MODE = "mahur"                                        # C, D, E, F, G, A, B
TONIC = kit.note_hz("C4")
ROOM, ROOM_T60, TOP_HZ = 0.32, 3.0, 5800.0


def hz(step: int, octave: int = 0) -> float:
    return kit.degree(MODE, step, octave, TONIC)


def layer(mx, c: dict, q: dict) -> None:
    rng, put = mx.rng, mx.put
    put(kit.impact(2.0, vel=0.24, pitch=52.0), 0.0)                                         # frame 0: Iran lights up
    put(doc.whoosh(rng, 0.9, 0.14, 200.0, 2400.0), 0.0)
    for j, step in enumerate((0, 4, 7)):
        put(kit.santur(hz(step, 1), dur=2.6, vel=0.11, t60=2.2, detune=2.0, spread=0.35, bright=0.35), 0.05 + 0.09 * j, 1.0, 0.3 - 0.3 * j)
    s0 = c["sun"][0]
    put(kit.santur(hz(4, 1), dur=2.0, vel=0.09, t60=1.6, detune=2.0, spread=0.3, bright=0.3), s0 + q["sun"]["legend"], 1.0, 0.3)
    h0 = c["heat"][0]                                                                        # the bars, one note each
    for i in range(5):
        put(kit.santur(hz(i, 1), dur=1.8, vel=0.12, t60=1.4, detune=2.0, spread=0.3, bright=0.3), h0 + q["heat"]["bars"][0] + 0.18 * i, 1.0, 0.35 - 0.17 * i)
    for j, step in enumerate((4, 7)):                                                        # Riyadh's length carried to Kerman's
        put(kit.santur(hz(step, 1), dur=2.6, vel=0.14 - 0.02 * j, t60=2.2, detune=2.0, spread=0.35, bright=0.35), h0 + q["heat"]["ratio"] + 0.1 * j, 1.0, -0.2 + 0.4 * j)
    w0 = c["wind"][0]                                                                        # the wind over the map
    sw0, sw1 = q["wind"]["swap"]
    put(doc.wash(rng, sw0 + 0.6, 0.16), w0 + 0.1)
    put(doc.whoosh(rng, 1.6, 0.14, 300.0, 1800.0), w0 + q["wind"]["glow"][0])
    for k, t in enumerate(q["wind"]["chips"]):
        put(kit.santur(hz(2 + 2 * k, 1), dur=2.0, vel=0.12, t60=1.8, detune=2.0, spread=0.3, bright=0.3), w0 + t, 1.0, 0.3 - 0.3 * k)
    put(doc.whoosh(rng, 0.9, 0.16, 160.0, 1600.0), w0 + sw0)                                 # into the windmills
    put(kit.impact(1.6, vel=0.2, pitch=60.0), w0 + sw1 - 0.3)
    put(doc.wash(rng, c["wind"][1] - (w0 + sw1), 0.07), w0 + sw1)
    q0 = c["square"][0]                                                                      # the camera flies in; the squares land
    f0, f1 = q["square"]["fly"]
    put(kit.riser(f1 - f0, vel=0.12, f0=140.0, f1=820.0), q0 + f0)
    put(kit.tombak("tom", vel=0.22, pitch=95.0), q0 + q["square"]["iran"][1] - 0.05)
    put(kit.santur(hz(7, 1), dur=2.4, vel=0.13, t60=2.0, detune=2.0, spread=0.3, bright=0.35), q0 + q["square"]["iran"][1])
    put(kit.impact(1.8, vel=0.2, pitch=56.0), q0 + q["square"]["mideast"][1] - 0.1)
    put(kit.santur(hz(4, 1), dur=2.6, vel=0.12, t60=2.2, detune=2.0, spread=0.3, bright=0.35), q0 + q["square"]["mideast"][1])
    b0, b1 = c["sabalan"]                                                                    # the earth's heat: a low rumble
    put(kit.sub(kit.note_hz("C2"), b1 - b0, vel=0.06, drive=0.7), b0)
    put(kit.impact(2.2, vel=0.24, pitch=44.0), b0 + 0.02)
    e0, e1 = c["today"]                                                                      # Manjil: the last open chord
    put(doc.wash(rng, e1 - e0, 0.08), e0)
    for j, step in enumerate((0, 4, 7, 9)):
        put(kit.santur(hz(step % 7, 1 + step // 7), dur=4.0, vel=0.12, t60=3.0, detune=2.0, spread=0.4, bright=0.35), e0 + q["today"]["small"][-1] + 0.08 * j, 1.0, 0.3 - 0.2 * j)
    for key in ("heat", "wind", "square", "sabalan", "today"):                               # into each scene
        put(doc.whoosh(rng, 0.6, 0.18), c[key][0] - 0.42)
        put(kit.daf("bam", vel=0.2, pitch=70.0), c[key][0] + 0.02)


def ground(mx, c: dict) -> None:
    low = dict(C=kit.note_hz("C3"), G=kit.note_hz("G3"), c=kit.note_hz("C4"), E=kit.note_hz("E4"), A=kit.note_hz("A3"), F=kit.note_hz("F3"), g=kit.note_hz("G4"))
    notes = dict(sun=("C", "G", "c", "E"), heat=("C", "G", "c", "E"), wind=("A", "c", "E", "g"), square=("F", "c", "E", "g"),
                 sabalan=("C", "G", "c"), today=("C", "G", "c", "E", "g"))
    vel = dict(sun=0.15, heat=0.15, wind=0.15, square=0.16, sabalan=0.15, today=0.17)
    end = max(b for _, b in c.values())
    for i, key in enumerate(notes):
        t0, t1 = c[key]
        start, stop = (t0 if i == 0 else t0 - 1.4), min(t1 + 1.6, end + 3.0)
        mx.put(kit.pad([low[n] for n in notes[key]], stop - start, vel=vel[key], width=0.85, detune=6.0,
                       cutoff=1400.0, attack=0.5 if i == 0 else 2.2, release=2.8), start)
        mx.put(kit.sub(low["C"] / 2, stop - start - 0.4, vel=0.045, drive=0.5), start + 0.2)


def groove(mx, c: dict, q: dict) -> None:
    """Daf, tombak and the santur in eighths; every scene holds a whole number of beats (about 100 a minute)."""
    beats = {k: round((t1 - t0) / 0.6) for k, (t0, t1) in c.items()}
    drum = dict(sun=0.6, heat=0.9, wind=0.85, square=1.0, sabalan=0.7, today=1.0)
    figure = dict(sun=(0, 4, 2, 4), heat=(0, 2, 4, 2), wind=(0, 4, 5, 4), square=(0, 2, 4, 7), sabalan=(0, 4, 2, 4), today=(0, 4, 7, 4))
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
                mx.put(kit.santur(hz(step % 7, step // 7), dur=1.4, vel=(0.13 if e == 0 and k % 2 == 0 else 0.09) * min(1.0, 0.55 + 0.5 * g),
                                  t60=1.1, detune=2.0, spread=0.3, bright=0.3), tb + 0.5 * e * b + j(0.004), 1.0, 0.35 if e else -0.35)


def voice(mx, c: dict) -> None:
    def sing(t: float, dur: float, step: int, octave: int = 0, vel: float = 0.46) -> None:
        f = hz(step, octave)
        mx.put(kit.kamancheh(f, dur=dur + 0.25, vel=vel, vib_hz=4.6, vib_cents=22.0, bow=min(0.7, 0.3 * dur)), t, 1.0, -0.12)
        mx.put(kit.kamancheh(f / 2, dur=dur + 0.25, vel=0.42 * vel, vib_hz=4.2, vib_cents=14.0, bow=min(0.9, 0.36 * dur)), t + 0.03, 1.0, 0.16)
    # each scene's phrase as (share of the scene where a note starts, share it lasts, step, octave, strength)
    tune = dict(sun=((0.06, 0.30, 0, 0, 0.40), (0.40, 0.25, 2, 0, 0.42), (0.68, 0.30, 4, 0, 0.44)),
                heat=((0.04, 0.28, 4, 0, 0.44), (0.36, 0.26, 5, 0, 0.46), (0.66, 0.32, 4, 0, 0.44)),
                wind=((0.04, 0.22, 2, 0, 0.44), (0.28, 0.20, 4, 0, 0.46), (0.52, 0.20, 5, 0, 0.48), (0.76, 0.22, 7, 0, 0.50)),
                square=((0.05, 0.28, 7, 0, 0.50), (0.38, 0.26, 9 - 7, 1, 0.50), (0.68, 0.30, 7, 0, 0.50)),
                sabalan=((0.06, 0.40, 5, 0, 0.44), (0.52, 0.44, 4, 0, 0.44)),
                today=((0.05, 0.26, 4, 0, 0.48), (0.35, 0.24, 2, 0, 0.48), (0.62, 0.36, 0, 0, 0.50)))   # home to the tonic
    for key, notes in tune.items():
        t0, t1 = c[key]
        L = t1 - t0
        for a, d, step, octave, vel in notes:
            sing(t0 + a * L, d * L, step, octave, vel)


def score(film: dict) -> tuple:
    c = {s["key"]: (s["start"], s["start"] + s["length"]) for s in film["scenes"]}
    q, end = film["cues"], film["end"]
    mx = doc.Mix(end, 1405)
    layer(mx, c, q)
    ground(mx, c)
    groove(mx, c, q)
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
