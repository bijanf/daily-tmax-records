"""CASPIAN COAST (coastline_fa): Gomishan's shift measured to the 1374 WATER EDGE (the landward edge of the sea-connected
water of 1995: the flooded lagoon's inner shore, the gold line of the reel), against the later sea edge, row by row (the
coast runs north-south). Audit round 1 (30 Nov 2026) found the first-edge transects of get_coastline.py mix a thin 1995 sea
strip with the lagoon's shore; this is the measure the screen now uses.

Per row (Iran's side, both years known along the span): the 1995 edge = the easternmost pixel of the 1995 sea counted from
the west edge without a gap (the sea-connected water, the lagoon included); the later edge = the first non-sea pixel from
the west in the later year; shift = their distance (km, east-west pixels ~26.6 m). Rules half and strict; later 2025 and 2026.

    python -I src/coastline_landward.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from get_coastline import G, NORTH_LIMIT, OUT, SEGMENTS, sea_of, water  # noqa: E402


def stats() -> dict:
    """{(rule, later): (median, p90, max)} of the shift to the 1374 water edge, km."""
    import contextlib
    import io
    res = {}
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        main(res)
    return res


def main(res: dict | None = None) -> None:
    seg = "gomishan"
    box, _, side = SEGMENTS[seg]
    W, S, E, N = box
    px = G * 111.32 * np.cos(np.radians((S + N) / 2))
    z = {y: dict(np.load(OUT / f"{seg}_{y}.npz")) for y in (1995, 2025, 2026)}
    ny, nx = z[1995]["nclear"].shape
    lat = N - (np.arange(ny) + 0.5) * G
    for rule in ("half", "strict"):
        s0 = sea_of(water(z[1995], rule), side)
        for later in (2025, 2026):
            s1 = sea_of(water(z[later], rule), side)
            known = (z[1995]["nclear"] >= 2) & (z[later]["nclear"] >= 2)
            out = []
            for i in range(ny):
                if lat[i] > NORTH_LIMIT[seg] or not (s0[i, 0] and s1[i, 0]):
                    continue
                r0, r1 = s0[i], s1[i]
                land0 = np.nonzero(~r0)[0]
                e0 = land0[0] if len(land0) else nx                 # the 1995 sea runs from the west edge to here
                # the landward edge: the farthest 1995 sea pixel connected to this run (sea_of already keeps only
                # sea-connected water; take the last sea pixel of the row east of the first gap only if it is the
                # same component, i.e. the lagoon reached through the opening of the barrier)
                sea_cols = np.nonzero(r0)[0]
                e0_far = sea_cols.max() + 1 if len(sea_cols) else 0
                land1 = np.nonzero(~r1)[0]
                e1 = land1[0] if len(land1) else nx
                if not known[i, min(e1, e0_far - 1):e0_far].all():
                    continue
                out.append(((e0_far - e1) * px, (e0 - e1) * px))
            a = np.array(out)
            if res is not None:
                res[(rule, later)] = (float(np.median(a[:, 0])), float(np.percentile(a[:, 0], 90)), float(a[:, 0].max()))
            print(f"{rule:6s} 1995->{later}: rows {len(a):4d}  to the 1374 water edge (gold line): median {np.median(a[:, 0]):.2f} km, "
                  f"p90 {np.percentile(a[:, 0], 90):.2f}, max {a[:, 0].max():.2f}  | to the first 1995 edge: median {np.median(a[:, 1]):.2f}")


if __name__ == "__main__":
    main()
