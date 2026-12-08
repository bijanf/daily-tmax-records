#!/bin/bash
# Look test of the mountain reel (peaks): Sentinel-2 L2A of 17 Mar 2025 (tiles 39SWV, 39SXV; red, green, blue at 10 m) and
# Copernicus DEM GLO-30 around Damavand, both from AWS Open Data (no key). About 1.3 GB into data/peaks/raw.
set -e
cd "$(dirname "$0")/.." && mkdir -p data/peaks/raw && cd data/peaks/raw
S=https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/39/S
D=https://copernicus-dem-30m.s3.amazonaws.com
( for t in WV XV; do for b in B04 B03 B02; do echo "$S/$t/2025/3/S2B_39S${t}_20250317_0_L2A/$b.tif ${t}_$b.tif"; done; done
  for ll in N35_00_E051 N35_00_E052 N36_00_E051 N36_00_E052; do
    echo "$D/Copernicus_DSM_COG_10_${ll}_00_DEM/Copernicus_DSM_COG_10_${ll}_00_DEM.tif dem_$ll.tif"; done ) |
  xargs -P 6 -n 2 sh -c 'test -s "$1" || curl -s -f --retry 3 -o "$1" "$0" || echo "FAILED $1"'
ls -la
