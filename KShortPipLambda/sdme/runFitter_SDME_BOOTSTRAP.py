#!/usr/bin/env python3
"""runBootstrap_SDME.py -- submit the cfgs made by 'bootstrap_sdme.py make' to the farm.

  python3 runBootstrap_SDME.py config_K892_M064118_BOOTSTRAP --dry-run    # write scripts, submit nothing
  python3 runBootstrap_SDME.py config_K892_M064118_BOOTSTRAP              # submit

One swif2 workflow, with several replicas per job. Each replica runs in its own folder:
  fits/K892_M064118_BOOTSTRAP/<workflow>/boot001/twoPS_sdme_allPol_bkg.fit   (best of the restarts)
"""
import argparse, os, re, subprocess, sys
from datetime import datetime

BASE = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme"
FARM = "/farm_out/dbarton"

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("config_dir")
ap.add_argument("-r", "--restarts", type=int, default=5, help="random starts per replica (default 5)")
ap.add_argument("--per-job", type=int, default=5, help="replicas per farm job (default 5)")
ap.add_argument("--hours", type=int, default=8, help="time limit per job (default 8)")
ap.add_argument("--dry-run", action="store_true", help="write the job scripts but submit nothing")
a = ap.parse_args()

cdir = os.path.abspath(a.config_dir)
cfgs = sorted(f for f in os.listdir(cdir) if re.search(r"_boot\d+_t\d{4}\.cfg$", f))
if not cfgs:
    sys.exit(f"ERROR: no *_bootNNN_tAABB.cfg files in {cdir}")
sets = {re.sub(r"_boot\d+", "", f[:-4]) for f in cfgs}
if len(sets) > 1:
    sys.exit("ERROR: more than one fit in this folder, run them separately:\n  " + "\n  ".join(sorted(sets)))

workflow = f"{sets.pop()}_BOOTSTRAP_{datetime.now():%Y%m%d_%H%M%S}"
out  = os.path.join(BASE, "fits", os.path.basename(cdir).replace("config_", "", 1), workflow)
farm = os.path.join(FARM, workflow)
os.makedirs(out)
if not a.dry_run:
    os.makedirs(farm, exist_ok=True)
    subprocess.check_call(["swif2", "create", "-workflow", workflow])

njobs = 0
for i in range(0, len(cfgs), a.per_job):
    njobs += 1
    job = f"job{njobs:03d}"
    script = os.path.join(out, f"{job}.sh")
    with open(script, "w") as f:
        f.write("#!/bin/bash\necho \"Start: $(date)\"\n")
        for c in cfgs[i:i + a.per_job]:
            d = os.path.join(out, re.search(r"boot\d+", c)[0])
            os.makedirs(d)
            f.write(f"\ncd {d} && fit -r {a.restarts} -c {os.path.join(cdir, c)} > fit.log 2>&1\n")
            f.write(f"echo \"{os.path.basename(d)} done: $(date)\"\n")
    os.chmod(script, 0o755)
    if not a.dry_run:
        subprocess.check_call([
            "swif2", "add-job", "-workflow", workflow, "-account", "halld", "-partition", "production",
            "-name", f"{workflow}_{job}", "-constraint", "el9",
            "-stdout", os.path.join(farm, f"{job}.out"), "-stderr", os.path.join(farm, f"{job}.err"),
            "-cores", "1", "-disk", "6GB", "-ram", "10GB", "-time", f"{a.hours}hours", script])
if not a.dry_run:
    subprocess.check_call(["swif2", "run", workflow])

print(f"{'DRY RUN, nothing submitted: ' if a.dry_run else 'Submitted '}{len(cfgs)} replicas in {njobs} jobs "
      f"({a.restarts} starts each)\nOutput: {out}")