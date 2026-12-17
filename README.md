# Battery reserve and critical-load supply during diesel outages at 59 Alaskan village plants

Adds a battery reserve to the hourly dispatch of 59 village plants and computes how long PV and storage carry the critical loads when diesel stops, from every hour of 19 years.

在 59 个村级电站的逐时调度中加入电池备用，计算 19 年中任一小时柴油中断后，光伏和储能能为关键负荷供电多久。

## Run

```sh
pip install numpy pandas scipy matplotlib
bash code/fetch_inputs.sh      # about 450 MB of public inputs
python3 code/main.py           # needs a C compiler; about 3 minutes
```

## Check

On 17 December 2026 the core scripts were run with newly downloaded inputs. Fifteen of the 17 tables they write match the archived ones to rounding error; the two tender-case tables differ by at most 0.7 gallons a year because the PVGIS series was downloaded again. The meter and NSRDB checks were not re-run.

## Contents

- `code/` C kernels, Python scripts, plant and unit lists
- `results/` result tables
- `figures/` figures
- `REPRODUCTION.md` full description, including the checks that need data not included here

## Data

PCE reports, water-plant and clinic meter readings and the Kotzebue generation table are not included; see `REPRODUCTION.md`. Archive of the paper: https://doi.org/10.5281/zenodo.25309822

## Licence and AI use

Code: MIT (`LICENSE`). Third-party data keep their source terms. AI tools helped write this code; see `AI_ASSISTANCE.md`.

Author: Gang Wang (WG Solar Pte Ltd, Singapore), ORCID [0009-0005-6614-9558](https://orcid.org/0009-0005-6614-9558)
