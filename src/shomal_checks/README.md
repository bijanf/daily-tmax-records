# Gates for the Caspian rain reel (shomal_fa), 26 Nov 2026

Scripts run before the film was designed, to decide what the pictures may show. Data: `python -I src/get_shomal.py ...`.
Each takes the data folder (`data/shomal`) as its first argument; `gates.py` also an output folder.

| Script | Question | Result (26 Nov 2026) |
|---|---|---|
| `ghcn_clim.py` | Station rain climatology from GHCN-Daily (second method beside the WMO normals) | Gappy (10-16 of 30 years per month) but within ~10 % of WMO 1991-2020: Anzali 1,711 vs 1,713.8 mm |
| `seabreeze_isd.py` | Sea breeze in hourly station winds (NOAA ISD-lite 2001-2020), projected on each station's onshore direction, local hour UTC+3:30 | Every Mazandaran/Gilan coastal station reverses daily; Ramsar JJA onshore 08:30-18:30 (92 % of hours at 11:30), offshore at night; inland stations peak later (Rasht, Sari 14:30) |
| `era5_breeze.py` | Does ERA5 (JJA hour-of-day means) reproduce it? | Day phase yes everywhere; night reversal at Rasht, Sari, Anzali, not at Ramsar/Nowshahr (narrow plain inside one cell) |
| `gates.py` | CHELSA V2.1 against WMO normals; ridge, forest edge (WorldCover tree > 20 %) and isohyets on one map; profiles | CHELSA fails: lee side 1.46-1.61x too wet, Firuzkuh 3.9x, rain maximum put at 2,800-3,100 m against the stations' wettest coast. Forest edge = ridge only in Gilan; in the high central Alborz the forest stops 10-30 km before the crest |
| `raindays.py` | Coastal winds and air temperature on Anzali's heavy-rain days (GHCN >= 20 mm, Sep-Dec 2001-2020) | 309 days: Anzali wind from 345 deg at 3.9 m/s (all days 1.5), onshore 70 % of hours (50 %), air 2.0 C colder than the season's mean |
| `chelsa_probe.py`, `terraclimate_test.py` | Access probes | CHELSA reads as a window; TerraClimate's 1991-2020 summary is no longer on the THREDDS server |

Station normals (WMO 1991-2020, Iran's submission to WMO via NCEI accession 0253808 v6.6) and the literature are in
`~/Documents/shomal_reel/checks/research_sources.md`.
