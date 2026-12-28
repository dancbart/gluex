#!/usr/bin/env python3
"""runFitter_PWA_BOOTSTRAP_ALL.py -- bootstrap every PWA (Zlm) cfg in both mass windows.

Lives in .../PWA/.  Plain python3 on ifarm, no container.  Replica cfgs are written by the
SDME helper, ../sdme/make_bootstrap_configFiles_sdme.py (same data/bkgnd line format).

  # 1) test: ONE replica of ONE fit, then check its fit.log and run time
  python3 runFitter_PWA_BOOTSTRAP_ALL.py submit -n 1 --only K892_M080100/fit_PWA_SPwave_BW_bkgBernstein_t0103

  # 2) everything (replicas that already have a result are skipped)
  python3 runFitter_PWA_BOOTSTRAP_ALL.py submit -n 100 --dry-run
  python3 runFitter_PWA_BOOTSTRAP_ALL.py submit -n 100

  # 3) see how many replicas have a result
  python3 runFitter_PWA_BOOTSTRAP_ALL.py status

  # 4) no 'collect' step: run makeSDME_from_zlm as usual, it picks up the replicas
"""
import argparse, glob, os, re, subprocess, sys
from datetime import datetime

BASE = "/work/halld/home/dbarton/gluex/KShortPipLambda/PWA"
HELPER = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/make_bootstrap_configFiles_sdme.py"
FARM = "/farm_out/dbarton"
WINDOWS = ["K892_M080100", "K892_M064118"]


def fit_name(cfg):
    with open(cfg) as fh:
        for ln in fh:
            w = ln.split()
            if len(w) == 2 and w[0] == "fit":
                return w[1]
    sys.exit(f"ERROR: no 'fit NAME' line in {cfg}")


def nominal_cfgs(only):
    for win in WINDOWS:
        for cfg in sorted(glob.glob(os.path.join(BASE, f"config_{win}", "fit_PWA_*_t????.cfg"))):
            name = os.path.basename(cfg)[:-4]
            if not only or only in f"{win}/{name}":
                yield win, name, cfg


def replica_root(win, name):
    return os.path.join(BASE, "fits", f"{win}_BOOTSTRAP", name)


def submit(a):
    if not os.path.isfile(HELPER):
        sys.exit(f"ERROR: helper not found: {HELPER}")
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    workflow = f"bootstrap_pwa_{stamp}"
    jobs, nfits, nskip, failed = [], 0, 0, []

    for win, name, cfg in nominal_cfgs(a.only):
        bdir = os.path.join(BASE, f"config_{win}_BOOTSTRAP", name)
        r = subprocess.run([sys.executable, HELPER, "make", cfg, "-n", str(a.n), "-o", bdir],
                           capture_output=True, text=True)
        if r.returncode:
            failed.append(f"{win}/{name}: {(r.stderr or r.stdout).strip()}")
            continue
        nfits += 1
        stem, tbin = re.match(r"(.*)(_t\d{4})$", name).groups()
        root, result = replica_root(win, name), fit_name(cfg) + ".fit"
        todo = []
        for k in range(1, a.n + 1):
            rundir = os.path.join(root, f"boot{k:03d}")
            if os.path.exists(os.path.join(rundir, result)):
                nskip += 1
                continue
            todo.append((rundir, os.path.join(bdir, f"{stem}_boot{k:03d}{tbin}.cfg")))
        for j in range(0, len(todo), a.per_job):
            jobs.append((win, name, root, todo[j:j + a.per_job], j // a.per_job + 1))

    for msg in failed:
        print("SKIPPED", msg)
    if not jobs:
        sys.exit(f"Nothing to submit ({nfits} cfgs, {nskip} replicas already done).")

    if not a.dry_run:
        os.makedirs(os.path.join(FARM, workflow), exist_ok=True)
        subprocess.check_call(["swif2", "create", "-workflow", workflow])

    for win, name, root, chunk, num in jobs:
        os.makedirs(os.path.join(root, "jobs"), exist_ok=True)
        script = os.path.join(root, "jobs", f"{stamp}_job{num:03d}.sh")
        with open(script, "w") as f:
            f.write("#!/bin/bash\necho \"Start: $(date)\"\n")
            for rundir, bcfg in chunk:
                os.makedirs(rundir, exist_ok=True)
                f.write(f"\ncd {rundir} && {a.fit_exe} -r {a.restarts} -c {bcfg} > fit.log 2>&1\n")
                f.write(f"echo \"{os.path.basename(rundir)} done: $(date)\"\n")
        os.chmod(script, 0o755)
        if not a.dry_run:
            job = f"{win}_{name}_{num:03d}"
            out = os.path.join(FARM, workflow, job)
            subprocess.check_call([
                "swif2", "add-job", "-workflow", workflow, "-account", "halld", "-partition", "production",
                "-name", job, "-constraint", "el9", "-stdout", out + ".out", "-stderr", out + ".err",
                "-cores", "1", "-disk", "6GB", "-ram", "10GB", "-time", f"{a.hours}hours", script])
    if not a.dry_run:
        subprocess.check_call(["swif2", "run", workflow])

    nrep = sum(len(j[3]) for j in jobs)
    print(f"\n{'DRY RUN, nothing submitted' if a.dry_run else 'Submitted workflow ' + workflow}: "
          f"{nfits} cfgs, {nrep} replicas, {len(jobs)} jobs, {a.restarts} starts each "
          f"({nskip} already done, {len(failed)} cfgs skipped)")
    if not a.dry_run:
        print(f"Job logs : {os.path.join(FARM, workflow)}")


def status(a):
    total = 0
    for win, name, cfg in nominal_cfgs(a.only):
        done = len(glob.glob(os.path.join(replica_root(win, name), "boot*", fit_name(cfg) + ".fit")))
        total += done
        print(f"{done:5d}  {win}/{name}")
    print(f"{total:5d}  replicas with a result (convergence is checked by makeSDME_from_zlm)")


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(dest="cmd", required=True)
p = sub.add_parser("submit")
p.add_argument("-n", type=int, default=100, help="replicas per fit (default 100)")
p.add_argument("-r", "--restarts", type=int, default=10, help="random starts per replica (default 10)")
p.add_argument("--per-job", type=int, default=5, help="replicas per farm job (default 5)")
p.add_argument("--hours", type=int, default=24, help="time limit per job (default 24)")
p.add_argument("--fit-exe", default="fit", help="fit executable, as in your PWA runFitter (default fit)")
p.add_argument("--only", help="only fits whose <window>/<cfg name> contains this text")
p.add_argument("--dry-run", action="store_true", help="write cfgs and job scripts, submit nothing")
p.set_defaults(func=submit)
p = sub.add_parser("status")
p.add_argument("--only", help="only fits whose <window>/<cfg name> contains this text")
p.set_defaults(func=status)
args = ap.parse_args()
args.func(args)
