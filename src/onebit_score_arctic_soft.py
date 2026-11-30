"""Two soft, melodic scores for the Arctic paper film (arctic_fa, «این سامانه‌ی بارشی سوختش را از کجا می‌آورد؟»), of the kind the
owner approved on 19 November 2026 for the Caspian film: a real melody over an accompaniment, every sound plucked or
struck and dying away, quiet (-22 LUFS). The machinery is the ice-age film's (src/onebit_score_cycles_soft.py); the
keys and metres are new (Caspian E minor 4/4, Hormuz D Dorian 6/8, Khuzestan A minor 3/4 and 3+3+2 on G, Köppen F major
4/4 and B minor 12/8, the ice-age film C minor 4/4 and E major 12/8).

    north    D minor in four-four, a slow walk: low setar on the first and fifth eighth, santur on the off-beats.
    vapour   G major in twelve-eight: low setar on each bar's first and seventh eighth, santur in the groups of three.
    The melody follows the story: a question at the hook, a rise for the two fuels, a climb while the Arctic's bar
    grows, a long climb while the models' dots cross the line, a settling for the paper, a warm resolution for the
    call; one open chord at the end.

The bars are counted from the film's clock (outputs/onebit/arctic/film.json), so a change of words or cues needs no
change here.

    python -I src/onebit_score_arctic_soft.py         # both: outputs/onebit/social/arctic_fa_<tune>_music.wav and
                                                      # arctic_fa_<tune>_music_reel.mp4 (the picture untouched)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import onebit  # noqa: E402
import onebit_persian as kit  # noqa: E402
import onebit_score_air_light as light  # noqa: E402
import onebit_score_cycles_soft as soft  # noqa: E402  (the bar, the melody, the room, the checks' levels)
from onebit_score_khazar_soft import LUFS, MASTER_TP, TP_AAC  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FILM = ROOT / "outputs" / "onebit" / "arctic" / "film.json"
BASE = "arctic_fa"
SR = kit.SR
# a chord: its low note and its tones (MIDI); added to the ice-age film's table
soft.CHORDS.update(Dm=(50, (57, 62, 65, 69)), Gm=(43, (55, 58, 62, 67)), F=(41, (57, 60, 65, 69)), C=(48, (55, 60, 64, 67)),
                   A7=(45, (57, 61, 64, 67)), D=(50, (57, 62, 66, 69)), Em=(52, (55, 59, 64, 67)), Am=(45, (57, 60, 64, 69)),
                   Bm=(47, (59, 62, 66, 71)))
# each scene: the chords it walks through (repeated to fill its bars) and the melody's line (MIDI, from, to)
TUNES = dict(
    north=dict(steps=8, low=(0, 4), comp=((1, 1, 0.20), (3, 2, 0.24), (5, 1, 0.20), (7, 3, 0.22)), beats=(0, 2, 4, 6),
               pace=(2.0, 2.8), bar=2.4, scale=(65, 67, 69, 70, 72, 74, 76, 77, 79, 81),
               walk=dict(hook=(("Dm", "Bb", "A7"), (72, 76)), fuels=(("Dm", "Gm", "Bb", "C"), (69, 77)),
                         warm=(("F", "C", "Dm", "Bb", "Gm", "A7"), (69, 81)), line=(("Dm", "Bb", "F", "C", "Gm", "Dm", "Bb", "A7"), (67, 81)),
                         paper=(("Bb", "F", "Gm", "A7"), (77, 70))),
               last=("call", ("Bb", "F", "Dm"), 2.3, (72, 77)), end=(38, 45, 50, 57, 62, 65)),
    vapour=dict(steps=12, low=(0, 6), comp=((1, 1, 0.19), (2, 2, 0.21), (4, 1, 0.19), (5, 3, 0.21), (7, 1, 0.19), (8, 2, 0.21), (10, 1, 0.19), (11, 3, 0.21)),
                beats=(0, 3, 6, 9), pace=(2.0, 3.8), bar=2.9, scale=(64, 66, 67, 69, 71, 72, 74, 76, 78, 79),
                walk=dict(hook=(("Em", "C", "D"), (71, 74)), fuels=(("G", "Em", "C", "D"), (67, 76)),
                          warm=(("C", "G", "Am", "D", "Em", "D"), (67, 79)), line=(("Em", "C", "G", "D", "Am", "Em", "C", "D"), (66, 79)),
                          paper=(("C", "G", "Am", "D"), (76, 69))),
                last=("call", ("C", "G", "G"), 2.3, (71, 76)), end=(43, 50, 55, 59, 62, 67)),
)


def laid_out(film: dict, tune: dict) -> dict:
    """The tune with its scenes' chords counted from the film's clock: each scene gets as many bars as fit its length
    at about the tune's bar length, its chords repeated to fill them."""
    out = dict(tune)
    scenes = []
    for s in film["scenes"]:
        if s["key"] == tune["last"][0]:
            continue
        chords, line = tune["walk"][s["key"]]
        n = max(2, round(s["length"] / tune["bar"]))
        while s["length"] / n >= tune["pace"][1]:
            n += 1
        while s["length"] / n <= tune["pace"][0] and n > 1:
            n -= 1
        scenes.append((s["key"], tuple(chords[k % len(chords)] for k in range(n)), line))
    out["scenes"] = tuple(scenes)
    return out


def build(name: str, film: dict) -> list:
    social = onebit.OUT / "social"
    video = social / f"{BASE}_reel.mp4"
    wav, mp4 = social / f"{BASE}_{name}_music.wav", social / f"{BASE}_{name}_music_reel.mp4"
    kit.reseed(71 + len(name))
    shim = dict(cuts=dict(a=dict(scenes=film["scenes"], end=film["end"])))          # the form the ice-age film's score reads
    track, onsets, end, t_end = soft.score(shim, laid_out(film, TUNES[name]), seed=37 + len(name))
    music = kit.master(track, lufs=LUFS, tp=MASTER_TP, seconds=end, fade_out=1.2)
    light.write_wav(wav, music)
    kit.mux(video, wav, mp4)
    m = light._read_wav(wav)
    lufs, tp, aac = kit.integrated_lufs(m), kit.true_peak_dbtp(m), kit.aac_true_peak(mp4)
    mono = m.mean(axis=1)
    rms = [20 * np.log10(np.sqrt(np.mean(mono[k:k + SR] ** 2)) + 1e-12) for k in range(0, len(mono) - SR, SR // 10)]
    body = rms[:int((t_end - 1.0) * 10)]
    gap = float(np.diff(onsets).max())
    fails = []
    print(f"\n{name}\nlevel     {lufs:+.2f} LUFS (aim {LUFS:+.0f}); true peak WAV {tp:+.2f} dBTP, decoded AAC {aac:+.2f} dBTP")
    if abs(lufs - LUFS) > 0.5 or aac > TP_AAC:
        fails.append("level")
    print(f"evenness  one-second windows before the ending: quietest {min(body):.1f} dBFS, loudest {max(body):.1f} dBFS")
    if min(body) < -70 or max(body) - min(body) > 12:
        fails.append("uneven")
    print(f"notes     {len(onsets)}; first at {onsets[0]:.3f} s; longest gap between two notes {gap:.2f} s; the last bar ends at {t_end:.2f} of {end:.2f} s")
    if onsets[0] > 0.1 or gap > 1.2:
        fails.append("a gap in the music")
    if light._md5(video, "0:v:0") != light._md5(mp4, "0:v:0"):
        fails.append("the picture changed")
    print("saved", wav, "\nsaved", mp4)
    return [f"{name}: {f}" for f in fails]


def main() -> None:
    names = sys.argv[1:] or list(TUNES)
    assert all(n in TUNES for n in names), names
    film = json.loads(FILM.read_text(encoding="utf-8"))
    fails = [f for n in names for f in build(n, film)]
    if fails:
        sys.exit("CHECKS NOT PASSED: " + "; ".join(fails))
    print("\nall checks pass")


if __name__ == "__main__":
    main()
