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

## Next reel: rain extremes in Iran

Idea (owner, 8 Dec 2026): under one minute, maps and 3D, on how the heaviest rain is changing: the tail of the
daily-rain distribution, how often and how long, plus dry and wet spells and SPI. Open-source tools throughout.

Caution agreed before any computing: "extreme rain is becoming more likely in Iran" is a hypothesis, not a result.
ERA5-Land rain is model rain (no gauges, convective extremes too weak, 1951-1978 less constrained), so it is
checked against CHIRPS v3 and GHCN-Daily stations. A possible outcome is "less rain, in fewer and heavier days".

Proposed steps (shown to the owner; each still needs a yes when it starts):

1. Run on the Ubuntu laptop.
2. Review the earlier reels and their statistics (Instagram API: reach, views, watch time, shares, saves, follows per reel).
3. Cluster: hourly ERA5-Land precipitation to daily totals over Iran, 1951 to now. First check that the files exist
   and how `tp` accumulates within the day.
4. Indices per water year (Oct-Sep): Rx1day, Rx5day, R95pTOT, R99p, R10mm, R20mm, SDII, CDD, CWD, SPI-3 and SPI-12;
   wet-day distribution 1951-1980 against 1996-2025; probability ratio and return period with confidence intervals.
5. Cross-check with CHIRPS v3 and stations; report the numbers to the owner before any design.
6. New look: one still frame for approval. First proposal: the distribution in 3D, decade by decade, with a growing,
   glowing tail, then Iran by night with luminous rain columns; dark navy with turquoise, violet and magenta; 35-45 s.
7. Install what is missing and render (Blender, GMT, three.js, ffmpeg; Inkscape only if vector work is needed).
8. Sound, Persian texts, cover, caption. The owner posts.
9. Same setup on both laptops: one environment file and one install script.

Open questions for the owner: the Instagram handle and which API host the token is for (`graph.facebook.com` or
`graph.instagram.com`); the two comparison periods; own voice or text and music only.

## Status

- 8 Dec 2026: repository read in a cloud session; plan above proposed. Nothing installed, computed or rendered.
  Next: step 1, then the open questions.
