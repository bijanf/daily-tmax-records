#!/bin/bash
#SBATCH --job-name=peaks
#SBATCH --account=climreg
#SBATCH --partition=io
#SBATCH --qos=io
#SBATCH --time=24:00:00
#SBATCH --mem=24G
#SBATCH --cpus-per-task=1
#SBATCH --output=/p/tmp/%u/peaks/peaks_%j.log
# Yearly extremes of daily rain and snowfall from hourly ERA5-Land (src/peaks_era5land.py), one npz a year in
# /p/tmp/<user>/peaks/parts. Years already written are skipped, so the same job can be sent again after a time limit.
#   mkdir -p /p/tmp/$USER/peaks/parts && cp peaks_era5land.py peaks_era5land.sbatch /p/tmp/$USER/peaks/
#   cd /p/tmp/$USER/peaks && ~/mambaforge/bin/python peaks_era5land.py probe      # read this first
#   sbatch peaks_era5land.sbatch [first last]
cd /p/tmp/$USER/peaks || exit 1
F=${1:-1951}; L=${2:-2025}
~/mambaforge/bin/python peaks_era5land.py year /p/tmp/$USER/peaks/parts $F $L
