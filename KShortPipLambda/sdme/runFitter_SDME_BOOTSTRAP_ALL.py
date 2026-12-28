#!/usr/bin/env python3
"""bootstrapAll_SDME.py -- bootstrap every SDME (TwoPiAngles) cfg in both mass windows.

Lives in .../sdme/ next to bootstrap_sdme.py.  Plain python3 on ifarm, no container.

  # 1) test: ONE replica of ONE fit
  python3 bootstrapAll_SDME.py submit -n 1 --only K892_M080100/fit_TwoPiAngles_allPol_BW_t0103

  # 2) everything (replicas that already have a result are skipped)
  python3 bootstrapAll_SDME.py submit -n 100 --dry-run
  python3 bootstrapAll_SDME.py submit -n 100

  # 3) once fits are complete: write bootstrap_errors.csv into each nominal fit folder
  python3 bootstrapAll_SDME.py collect
    It should end with: wrote bootstrap_errors.csv for ## (e.g. 48) fits.  Look over the used, median ratio and max |shift| columns before trusting the numbers.

  # 4) then run: makdFitPlots_sdme and makeFitPlots_sdme_cosTheta.  All the bootstrapped errors will automatically be used when plotting (i.e. the plotters pull errors from bootstrap error csv files which the above script placed in all the matching fit folders.  It's like magic!)
"""
import argparse, csv, glob, os, re, statistics, subprocess, sys
from datetime import datetime

BASE = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme"
FARM = "/farm_out/dbarton"
WINDOWS = ["K892_M080100", "K892_M064118"]
HELPER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_bootstrap_configFiles_sdme.py")


def fit_name(cfg):
    for ln in open(cfg):
        w = ln.split()
        if len(w) == 2 and w[0] == "fit":
            return w[1]
    sys.exit(f"ERROR: no 'fit NAME' line in {cfg}")


def nominal_cfgs(only):
    for win in WINDOWS:
        for cfg in sorted(glob.glob(os.path.join(BASE, f"config_{win}", "fit_TwoPiAngles_allPol*_t????.cfg"))):
            name = os.path.basename(cfg)[:-4]
            if not only or only in f"{win}/{name}":
                yield win, name, cfg


def submit(a):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    workflow = f"bootstrap_sdme_{stamp}"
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
        root = os.path.join(BASE, "fits", f"{win}_BOOTSTRAP", name)
        todo = []
        for k in range(1, a.n + 1):
            rundir = os.path.join(root, f"boot{k:03d}")
            if os.path.exists(os.path.join(rundir, fit_name(cfg) + ".fit")):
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
                f.write(f"\ncd {rundir} && fit -r {a.restarts} -c {bcfg} > fit.log 2>&1\n")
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


def collect(a):
    report = os.path.join(BASE, f"bootstrap_summary_{datetime.now():%Y%m%d_%H%M%S}.txt")
    print(f"{'fit':62s}{'used':>6s}{'median ratio':>14s}{'max |shift|':>13s}")
    done = 0
    with open(report, "w") as rep:
        for win, name, cfg in nominal_cfgs(a.only):
            label, fname = f"{win}/{name}", fit_name(cfg) + ".fit"
            reps = sorted(glob.glob(os.path.join(BASE, "fits", f"{win}_BOOTSTRAP", name, "boot*", fname)))
            if not reps:
                continue
            noms = sorted(f for f in glob.glob(os.path.join(BASE, "fits", win, name + "_*", fname))
                          if re.fullmatch(re.escape(name) + r"_\d{8}_\d{6}", os.path.basename(os.path.dirname(f))))
            if not noms:
                print(f"{label:62s}  NO NOMINAL FIT FOUND")
                continue
            nom = noms[-1]                     # newest timestamp
            out = os.path.join(os.path.dirname(nom), "bootstrap_errors.csv")
            r = subprocess.run([sys.executable, HELPER, "collect", nom] + reps + ["--csv", out],
                               capture_output=True, text=True)
            rep.write(f"\n===== {label}\n{r.stdout}{r.stderr}")
            if r.returncode:
                print(f"{label:62s}  FAILED (see summary file)")
                continue
            used = re.search(r"replicas: (\d+) converged", r.stdout)[1]
            rows = list(csv.DictReader(open(out)))
            ratio = statistics.median(float(x["ratio"]) for x in rows)
            shift = max(abs(float(x["boot_mean"]) - float(x["nominal"])) / float(x["boot_err"]) for x in rows)
            flag = "  NOMINAL NOT CONVERGED" if "NOT CONVERGED" in r.stdout else ""
            print(f"{label:62s}{used:>6s}{ratio:14.2f}{shift:13.2f}{flag}")
            done += 1
    print(f"\nwrote bootstrap_errors.csv for {done} fits\nfull tables: {report}")


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(dest="cmd", required=True)
p = sub.add_parser("submit")
p.add_argument("-n", type=int, default=100, help="replicas per fit (default 100)")
p.add_argument("-r", "--restarts", type=int, default=5, help="random starts per replica (default 5)")
p.add_argument("--per-job", type=int, default=5, help="replicas per farm job (default 5)")
p.add_argument("--hours", type=int, default=12, help="time limit per job (default 12)")
p.add_argument("--only", help="only fits whose <window>/<cfg name> contains this text")
p.add_argument("--dry-run", action="store_true", help="write cfgs and job scripts, submit nothing")
p.set_defaults(func=submit)
p = sub.add_parser("collect")
p.add_argument("--only", help="only fits whose <window>/<cfg name> contains this text")
p.set_defaults(func=collect)
args = ap.parse_args()
args.func(args)