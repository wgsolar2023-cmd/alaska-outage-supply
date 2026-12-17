"""Run the core simulations in this folder: python3 main.py   (after bash fetch_inputs.sh)

Covers the 59-plant reserve and outage-supply runs, the case studies, the reserve tables and
the bootstrap. The checks against metered loads and NSRDB need inputs that are not
redistributed; see ../REPRODUCTION.md. ../results holds the archived tables.
"""
import os
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = ["setup23.py", "sens23.py", "run_res_cells.py", "run_res_tables.py", "run_v03_cells.py",
           "run_v06_cells.py", "run_v17_tables.py", "run_v15_bootstrap.py"]

os.chdir(HERE)
for k in ("dispatch", "dispatch_res"):
    subprocess.run(["cc", "-O3", "-shared", "-fPIC", "-o", f"{k}.so", f"{k}.c"], check=True)
session = {"__name__": "session"}
for s in SCRIPTS:
    print("running", s, flush=True)
    exec(compile(open(s, encoding="utf-8").read(), s, "exec"), session)
print("done")
