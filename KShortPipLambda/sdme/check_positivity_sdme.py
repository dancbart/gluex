#!/usr/bin/env python3
"""check_positivity_sdme.py -- test whether nominal SDMEs form a physical density matrix.

Run from .../sdme/ after 'collect' (it reads every fits/K892_M*/*/bootstrap_errors.csv).

For fully linearly polarized photons at any angle Phi, the K* density matrix
    M(Phi) = rho0 - cos(2 Phi) rho1 - sin(2 Phi) rho2
must have no negative eigenvalue. Elements this measurement cannot see are set to zero.
This is a necessary condition (circular polarization, rho3, is not tested).

The same test is applied to each converged bootstrap replica in
fits/K892_M*_BOOTSTRAP/<cfg name>/boot*/ to give the fraction that are physical.
"""
import csv, glob, math, os, re


def matrix(v, phi):
    r00 = v["rho000"]
    c = (1.0 - r00) / 2.0
    a0, b0 = v["rho100"], v["rho1m10"]
    r0 = [[c, a0, b0], [a0, r00, -a0], [b0, -a0, c]]
    d1, a1, b1, c1 = v["rho001"], v["rho101"], v["rho1m11"], v["rho111"]
    r1 = [[c1, a1, b1], [a1, d1, -a1], [b1, -a1, c1]]
    d, e = 1j * v["rho102"], 1j * v["rho1m12"]
    r2 = [[0, d, e], [-d, 0, -d], [-e, d, 0]]
    cs, sn = math.cos(2 * phi), math.sin(2 * phi)
    return [[r0[i][j] - cs * r1[i][j] - sn * r2[i][j] for j in range(3)] for i in range(3)]


def min_eigenvalue(m):
    """Smallest eigenvalue of a 3x3 Hermitian matrix (closed form)."""
    off = abs(m[0][1]) ** 2 + abs(m[0][2]) ** 2 + abs(m[1][2]) ** 2
    q = sum(m[i][i].real for i in range(3)) / 3.0
    p = math.sqrt((sum((m[i][i].real - q) ** 2 for i in range(3)) + 2 * off) / 6.0)
    if p == 0:
        return q
    b = [[(m[i][j] - (q if i == j else 0)) / p for j in range(3)] for i in range(3)]
    det = (b[0][0] * (b[1][1] * b[2][2] - b[1][2] * b[2][1])
           - b[0][1] * (b[1][0] * b[2][2] - b[1][2] * b[2][0])
           + b[0][2] * (b[1][0] * b[2][1] - b[1][1] * b[2][0]))
    ang = math.acos(max(-1.0, min(1.0, det.real / 2.0))) / 3.0
    return q + 2 * p * math.cos(ang + 2 * math.pi / 3)


def worst(v):
    return min(min_eigenvalue(matrix(v, math.pi * k / 360)) for k in range(360))


def read_replica(path):
    """Parameter values from a .fit file, or None if it did not converge."""
    with open(path) as fh:
        lines = fh.read().split("\n")
    try:
        stat = {w[0]: w[1] for w in (l.split() for l in lines[:200]) if len(w) == 2}
        if stat.get("lastMinuitCommandStatus") != "0" or stat.get("eMatrixStatus") != "3":
            return None
        i = next(k for k, l in enumerate(lines) if "Parameter Values and Errors" in l)
        n = int(lines[i + 1])
        return {w[0]: float(w[1]) for w in (l.split() for l in lines[i + 2:i + 2 + n])}
    except (StopIteration, ValueError, IndexError):
        return None


def replica_eigenvalues(folder):
    """Most negative eigenvalue of every converged replica belonging to a nominal fit folder."""
    win = os.path.basename(os.path.dirname(folder))
    name = re.sub(r"_\d{8}_\d{6}$", "", os.path.basename(folder))
    out = []
    for boot in sorted(glob.glob(os.path.join("fits", win + "_BOOTSTRAP", name, "boot*"))):
        # <fit>.fit is the best result; <fit>_0.fit, _1.fit ... are the random starts
        best = [f for f in glob.glob(os.path.join(boot, "*.fit")) if not re.search(r"_\d+\.fit$", f)]
        if len(best) != 1:
            continue
        v = read_replica(best[0])
        if v is not None:
            out.append(worst(v))
    return out


def main():
    files = sorted(glob.glob("fits/K892_M??????/*/bootstrap_errors.csv"))
    nbad = 0
    print(f"{'nominal':>9s}{'replicas':>10s}{'physical':>10s}   fit      (* = nominal unphysical)")
    for f in files:
        with open(f) as fh:
            v = {r["par"]: float(r["nominal"]) for r in csv.DictReader(fh)}
        folder = os.path.dirname(f)
        w = worst(v)
        bad = w < -1e-6
        nbad += bad
        reps = replica_eigenvalues(folder)
        frac = f"{100 * sum(x >= -1e-6 for x in reps) / len(reps):.0f}%" if reps else "-"
        label = re.sub(r"_\d{8}_\d{6}$", "", folder.replace("fits/", ""))
        label = label.replace("fit_TwoPiAngles_allPol_", "")
        print(f"{w:+9.3f}{len(reps):10d}{frac:>10s} {'*' if bad else ' '} {label}")
    print(f"\n{len(files)} fits checked, {nbad} with an unphysical nominal result")
    print("nominal  = most negative eigenvalue (physical: not below 0)")
    print("physical = share of converged bootstrap replicas with a physical density matrix")


if __name__ == "__main__":
    main()