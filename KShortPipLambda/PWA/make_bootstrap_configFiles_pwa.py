#!/usr/bin/env python3
"""bootstrap_sdme.py -- bootstrap errors for AmpTools fits (plain python, no container needed).

  1) make N resampled copies of a cfg:
       python3 bootstrap_sdme.py make NOMINAL.cfg -n 200 -o OUTDIR
     Each copy reads data and bkgnd through FSRootDataReaderBootstrap with its own seeds.
     accmc and genmc are not resampled. Only the data/bkgnd lines change.

  2) fit every cfg in OUTDIR the usual way (one output folder per fit)

  3) compare the spread of the results with the MINUIT errors:
       python3 bootstrap_sdme.py collect NOMINAL.fit REPLICA1.fit REPLICA2.fit ... [--csv out.csv]
"""
import argparse, math, os, re, statistics as st, sys

RHOS = ["rho000", "rho100", "rho1m10", "rho111", "rho001", "rho101", "rho1m11", "rho102", "rho1m12"]


def make(a):
    lines = open(a.cfg).read().split("\n")
    m = re.match(r"(.*)(_t\d{4})\.cfg$", os.path.basename(a.cfg))
    if not m:
        sys.exit("ERROR: cfg name must end in _tAABB.cfg")
    os.makedirs(a.outdir, exist_ok=True)
    for k in range(1, a.n + 1):
        out, seen = [], {"data": 0, "bkgnd": 0}
        for ln in lines:
            w = ln.split()
            if len(w) > 3 and w[0] in seen and w[2] == "FSRootDataReader":
                if len(w) != {"data": 6, "bkgnd": 9}[w[0]]:
                    sys.exit(f"ERROR: unexpected number of arguments:\n  {ln}")
                if not w[1].startswith("LOOP"):
                    sys.exit("ERROR: expected one looped data line and one looped bkgnd line")
                # 8 different non-zero seeds per replica (seed 0 would not be reproducible)
                s0 = 10 * k + (0 if w[0] == "data" else 4)
                name = "LOOPSEED" + w[0].upper()
                out.append(f"loop {name} " + " ".join(str(s0 + i) for i in range(1, 5)))
                w[2] = "FSRootDataReaderBootstrap"
                out.append(" ".join(w + [name]))
                seen[w[0]] += 1
            else:
                out.append(ln)
        if seen != {"data": 1, "bkgnd": 1}:
            sys.exit(f"ERROR: expected 1 data and 1 bkgnd line, found {seen}")
        with open(os.path.join(a.outdir, f"{m[1]}_boot{k:03d}{m[2]}.cfg"), "w") as fh:
            fh.write("\n".join(out))
    print(f"wrote {a.n} cfgs to {a.outdir}")


def read_fit(path):
    """(values, covariance function, converged) from the .fit text."""
    L = open(path).read().split("\n")
    stat = {p[0]: p[1] for p in (l.split() for l in L[:200]) if len(p) == 2}
    i = next(k for k, l in enumerate(L) if "Parameter Values and Errors" in l)
    n = int(L[i + 1])
    pars = [l.split() for l in L[i + 2:i + 2 + n]]
    idx = {p[0]: k for k, p in enumerate(pars)}
    val = {p[0]: float(p[1]) for p in pars}
    cov = [[float(x) for x in l.split()] for l in L[i + 2 + n:i + 2 + 2 * n]]
    ok = stat.get("lastMinuitCommandStatus") == "0" and stat.get("eMatrixStatus") == "3"
    return val, (lambda p, q: cov[idx[p]][idx[q]]), ok


def collect(a):
    v0, c0, ok0 = read_fit(a.nominal)
    if any(r not in v0 for r in RHOS):
        sys.exit("ERROR: this is not a Schilling (TwoPiAngles) fit")
    P = lambda v: 2 * v["rho1m11"] - v["rho001"]
    names = RHOS + ["P_sigma"]
    nom = {r: v0[r] for r in RHOS}; nom["P_sigma"] = P(v0)
    err = {r: math.sqrt(c0(r, r)) for r in RHOS}
    err["P_sigma"] = math.sqrt(4 * c0("rho1m11", "rho1m11") + c0("rho001", "rho001")
                               - 4 * c0("rho1m11", "rho001"))
    boot, bad = {n: [] for n in names}, []
    for f in a.replicas:
        try:
            v, _, ok = read_fit(f)
        except (StopIteration, ValueError, IndexError):
            ok = False
        if not ok:
            bad.append(f); continue
        for r in RHOS:
            boot[r].append(v[r])
        boot["P_sigma"].append(P(v))
    n = len(boot["P_sigma"])
    if n < 2:
        sys.exit("ERROR: fewer than 2 converged replicas")
    print(f"nominal : {a.nominal}" + ("" if ok0 else "   ** NOT CONVERGED **"))
    print(f"replicas: {n} converged, {len(bad)} dropped.  Bootstrap errors are good to ~{100/math.sqrt(2*(n-1)):.0f}%\n")
    print(f"{'':10s}{'nominal':>10s}{'MINUIT err':>12s}{'boot err':>10s}{'ratio':>8s}{'boot mean':>11s}{'shift/err':>11s}")
    rows = []
    for q in names:
        s, mean = st.stdev(boot[q]), st.fmean(boot[q])
        rows.append((q, nom[q], err[q], s, s / err[q], mean))
        print(f"{q:10s}{nom[q]:10.4f}{err[q]:12.4f}{s:10.4f}{s/err[q]:8.2f}{mean:11.4f}{(mean-nom[q])/s:11.2f}")
    if a.csv:
        with open(a.csv, "w") as fh:
            fh.write("par,nominal,minuit_err,boot_err,ratio,boot_mean\n")
            for r in rows:
                fh.write(r[0] + "," + ",".join(f"{x:.6f}" for x in r[1:]) + "\n")
        print(f"\nwrote {a.csv}")


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = ap.add_subparsers(dest="cmd", required=True)
p = sub.add_parser("make"); p.add_argument("cfg"); p.add_argument("-n", type=int, default=200)
p.add_argument("-o", "--outdir", required=True); p.set_defaults(func=make)
p = sub.add_parser("collect"); p.add_argument("nominal"); p.add_argument("replicas", nargs="+")
p.add_argument("--csv"); p.set_defaults(func=collect)
args = ap.parse_args()
args.func(args)