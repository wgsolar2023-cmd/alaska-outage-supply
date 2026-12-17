#!/bin/bash
f="data/pv_${1// /_}.csv"; [ -s "$f" ] && exit 0
curl -sSfL --retry 3 -m 120 -o "$f.part" "https://re.jrc.ec.europa.eu/api/v5_3/seriescalc?lat=$2&lon=$3&raddatabase=PVGIS-ERA5&startyear=2005&endyear=2023&pvcalculation=1&peakpower=1&loss=14&angle=45&aspect=0&outputformat=csv" && mv "$f.part" "$f"
