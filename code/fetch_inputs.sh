#!/bin/bash
# Download the public inputs into ./data (about 450 MB). Run inside code/.
set -eu
cd "$(dirname "$0")"; mkdir -p data
[ -s data/l3_pce.csv ] || curl -sSfL --retry 3 -o data/l3_pce.csv \
  https://raw.githubusercontent.com/acep-uaf/ak-energy-statistics/4f2420b531/data/l3/consolidated/l3_pce.csv
[ -s data/public_monthly_generation.csv ] || curl -sSfL --retry 3 -o data/public_monthly_generation.csv \
  https://raw.githubusercontent.com/acep-aedg/aedg-data-pond/182c2ad/data/public/public_monthly_generation/public_monthly_generation.csv
python3 -c "
import csv,os
for f in ('communities.csv','extra_sites.csv'):
    if os.path.exists(f):
        for r in csv.DictReader(open(f,encoding='utf-8-sig')):
            print('\t'.join((list(r.values())[0],r['lat'],r['lon'])))" |
while IFS=$'\t' read -r site lat lon; do bash fetch_pv.sh "$site" "$lat" "$lon"; done
