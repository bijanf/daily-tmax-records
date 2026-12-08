# Project notes for Claude sessions

Read this first, on any machine. It is the project's memory between sessions: keep it short, and update
"Status" at the end of a working session. This repository is public: no secrets, tokens or personal details here.

## What this project is

Data-driven climate reels for Instagram, mostly in Persian, about climate change and its impacts in Iran
(the first reels were about Europe). Every number in a reel is computed here from open data and logged.
Owner's goal (8 Dec 2026): grow the account from about 3,700 to 5,000 followers. Reach has dropped lately,
so a new reel must look clearly different from the earlier ones (new look, new colours), not "the same Iran map again".

## Working rules (set by the owner)

1. **Ask first.** Propose the steps and wait for a yes before doing, writing or computing anything.
2. **Save tokens.** Simple routine work (installs, file listings, tables, reading logs, boilerplate) goes to a
   cheaper model (Haiku or Sonnet subagent). The top model is for science, design and final judgement.
3. **Numbers before pictures.** Compute, log and cross-check with a second data source before a film is designed;
   the data decide the headline, not the wish. Pattern: `src/shomal_checks/README.md` on branch `coasts`.
4. **No secrets in git.** The Instagram token, the CDS key and the like stay outside the repository.

## Where to run

| Place | Has | Use it for |
|---|---|---|
| Ubuntu laptop (home of the project) | `data/`, outputs, Blender, `ssh hpc` (PIK cluster), `~/Documents/instagram_research/`, Instagram API access (owner's word; not checked) | almost everything |
| MacBook | Chrome; the rest not set up yet (see plan, step 9) | browser work, later the same pipeline |
| Cloud session | only this repository | reading and writing code; it cannot reach the laptops or the cluster |

Start a session on a laptop: `claude` in the repository folder. To steer that session from another device:
`claude remote-control` in the same folder. Code moves between machines through GitHub; data does not.

## Branches

`main` is old (27 Oct 2026); `README.md` is the same on every branch and stops at the heat-deaths reel.
The newest code is on `coasts` (2 Dec 2026, 222 commits ahead of `main`); it contains every other branch except
4 commits on `elnino-iran` and 11 on `kerman3d`. The newer reels are documented only in their scripts' docstrings.
This file was written on `claude/gallant-hopper-fzf4q2` (same commit as `main`). Which branch the rain reel
starts from is the owner's decision; `coasts` is the natural base.

## How the recent reels are made (branch `coasts`)

1. `get_<story>.py` fetches data; `<story>.py` computes and prints the numbers to a log; `<story>_texts.py` holds the Persian texts and sources.
2. `<story>3d.py` prepares terrain (GMT `@earth_relief`, satellite images); `<story>_blender.py` and `<story>_render.sh`
   render the 3D scenes frame by frame (Blender 4.5 LTS, EEVEE, at `~/opt/blender-4.5.17-linux-x64/`).
3. `src/<story>_page/film.{html,css,js}` is the text and chart layer (three.js is vendored in `src/cycles_page/vendor/`).
   `onebit_<story>.py` lays it over the frames in headless Chromium (Playwright), 1080 x 1920, 25 fps, and encodes with ffmpeg.
   Text and data stay inside x 96-924 and above y 1540 (Instagram's own buttons).
4. `onebit_score_<story>.py` synthesizes the soundtrack; `<story>_voice.py` adds the voice.

Cluster (read-only over `ssh hpc`): hourly ERA5-Land at
`/p/projects/climate_data_central/reanalysis/ERA5-Land/<variable>/<variable>_ERA5-Land_YYYYMMDD-YYYYMMDD.nc`,
CHIRPS v3.0 at `/p/projects/climate_data_central/observation/CHIRPS/v3.0/R05/{rnl,sat}`. Job pattern:
`src/kerman_chill.sbatch` (account `climreg`, partition `io`, work in `/p/tmp/<user>/`). Reader pattern: `src/get_chirps.py`.

## Next reel: extreme rain on the world's mountains (story key `peaks`)

Owner's brief (8 Dec 2026, replaces the Iran-only rain plan): a Persian reel from ERA5-Land with real 3D relief and a
moving camera, on how extreme precipitation is changing where the terrain is complex (Himalaya and Tibet, Alps, Andes,
Rockies, Central Asia, the Iranian plateau). What works on the account: the Damavand reel (`alborzice`) still gains
followers because it is 3D, turns, and looks real, "like a PlayStation game"; the last four reels gained about two.

Scientific spine: Ombadi et al. 2023 (Nature 619, 305-310, doi:10.1038/s41586-023-06092-7): in high mountains of the
Northern Hemisphere, rainfall extremes rise about 15 % per degree of warming, twice the water-vapour rate, because snow
turns to rain. To be reproduced here, not just quoted.

Agreed with the owner:
- This reel covers the past only (1951-2025): ERA5-Land has no future. The future is a closing sentence from the
  literature, or a later reel.
- One main reel of about 45 s (flight around the globe, three or four ranges, ending on Alborz and Zagros), then a
  series, one range per reel, with the same tools.
- Not claimed without evidence: "heavier snow everywhere" (the finding is snow turning to heavy rain; ERA5-Land has
  snowfall, so rain = total - snowfall) and jet-stream meandering (disputed).
- Caution: ERA5-Land precipitation is ERA5's (31 km) interpolated to 9 km and has no gauges; weakest exactly in complex
  terrain. Cross-check with stations (GHCN-Daily) before any picture carries a number.

Look test (done 8 Dec 2026 in a cloud session, the owner's verdict is pending):
`src/get_peaks.sh` -> `src/peaks_ground.py` -> `src/peaks_blender.py` give one 1080 x 1920 frame of snowy Damavand:
Copernicus GLO-30 heights, Sentinel-2 L2A of 17 Mar 2025 at 10 m with part of its own shading removed, Blender 5.3 as
the `bpy` Python module, Cycles on CPU (about 3 minutes a frame on 4 cores), low golden sun, valley mist.
From a cloud session these hosts answer: `copernicus-dem-30m.s3.amazonaws.com`, `sentinel-cogs.s3.us-west-2.amazonaws.com`,
PyPI, apt, conda-forge. Blocked there: `download.blender.org`, the GMT data server, EOX, NASA GIBS, Planetary Computer.

Next steps (each needs the owner's yes when it starts):
1. Done: the owner likes the look (8 Dec 2026). A 3 s camera-move test was rendered in the cloud session.
2. Ubuntu and cluster, approved by the owner: `src/peaks_era5land.py` (job: `src/peaks_era5land.sbatch`) writes, per
   0.1-degree cell and year 1951-2025, the largest daily rain, snowfall and total, the sums, wet days, days of rain
   >= 20 mm and the longest dry run. Its logic matches a hand-made truth on made-up files in both possible layouts
   (accumulated from 00 UTC, or hourly amounts); it has NOT yet read the cluster's real files. Run `probe` first and
   read what it prints (folder names, variable names, how `tp` accumulates); then the job. Then: the change per degree
   of warming, by elevation, as in Ombadi et al.
3. Cross-check with stations; numbers to the owner before any design.
4. Scenes, Persian texts, final render on the Ubuntu laptop (GPU), sound. The owner posts.
5. Same setup on both laptops: one environment file and one install script.

Still open: the Instagram handle and API host for the statistics review; own voice or text and music only.

## Status

- 8 Dec 2026: repository read in a cloud session; `CLAUDE.md` written. Brief changed to the mountain reel (`peaks`);
  look test rendered and approved by the owner; cluster job written, not yet run. No ERA5-Land number computed yet.
  Next: on the Ubuntu laptop, step 2 (probe, then the job).
