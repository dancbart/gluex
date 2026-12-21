#!/usr/bin/env python3
"""check_cfgs.py - self-consistency check of AmpTools .cfg files (SDME and PWA).

For every .cfg in the given config folders (default: the four K892 folders) it checks that
the trees the fit reads match the config's own name and folder:

  * folder  config_K892_M080100  -> trees must live in fitSourceFiles_K892_M080100 (M064118 -> fitSourceFiles)
  * cfg name tag (_t0507, optional _cosTheta_p075p100) -> every tree must carry the same tags
  * role: data -> SIGNAL_SKIM (pol tag), bkgnd -> SIDEBAND_SKIM (pol tag), accmc/genmc -> MC
  * polarisation: reader/define name (…0, 45, 90, 135) must match the _polNN tag in the file name
  * every .root / .root.weight file exists (use --no-exist-check off-farm)
  * the define block itself (names SIG*/BKGND*/BKGNDWT*/ACCMC*/GENMC* + pol 0|45|90|135), not how lines reference them
  * bern_xmin / bern_xmax equal the mass window of the folder (M080100 -> 0.80/1.00, M064118 -> 0.64/1.18)
  * across cfgs with the same (mass, t, cosTheta): data and bkgnd file sets must be identical

Commented lines (#) are ignored.  genmc == accmc is reported only as INFO (intentional).

Usage:  python3 check_cfgs.py [-v] [--no-exist-check] [--refs] [-o check_fitConfigFiles.out] [DIR ...]
Also writes check_fitConfigFiles.out (cwd) each run: PART 1 summary (paste this), PART 2 per-cfg detail,
PART 3 file inventory with sizes/dates (historical record).
Exit status 1 if any ERROR was found.
"""
import argparse, glob, os, re, sys
from collections import defaultdict

BASE = "/work/halld/home/dbarton/gluex/KShortPipLambda"
DEFAULT_DIRS = [f"{BASE}/{w}/config_K892_{m}" for w in ("PWA", "sdme") for m in ("M064118", "M080100")]
ROLES = ("data", "bkgnd", "accmc", "genmc")

RE_DEFINE = re.compile(r"^\s*define\s+(\S+)\s+(\S+)")
RE_REF = re.compile(r"@(\w+)")
RE_POL = re.compile(r"_pol(\d+)\.root")
RE_T = re.compile(r"_t(\d{4})(?!\d)")
RE_COS = re.compile(r"cosTheta_(?:t\d{4}_)?([pn]\d{3}[pn]\d{3})")   # cfg: cosTheta_t0110_p075p100, tree: t0110_cosTheta_p075p100
RE_MASS = re.compile(r"fitSourceFiles_K892_(M\d{6})")


def active_lines(path):
    for i, ln in enumerate(open(path, errors="replace"), 1):
        s = ln.strip()
        if s and not s.startswith("#"):
            yield i, ln.rstrip("\n")


def cfg_identity(cfg, folder):
    """(mass, tbin, cos, notes) from the folder / file name."""
    name = os.path.basename(cfg)
    notes = []
    m = re.search(r"config_K892_(M\d{6})", folder)
    mass = m[1] if m else None
    t = RE_T.search(name)
    if t:
        tbin = t[1]
    else:
        t2 = re.search(r"_(\d{4})(?=[_.])", name)
        tbin = t2[1] if t2 else None
        if tbin:
            notes.append(f"WARN cfg name has no 't' prefix before {tbin}: {name}")
    c = RE_COS.search(name)
    return mass, tbin, (c[1] if c else None), notes


def role_ok(role, base):
    if role == "data":
        return "SIGNAL_SKIM" in base and "_MC_" not in base and "THROWN" not in base
    if role == "bkgnd":
        return "SIDEBAND_SKIM" in base
    return "SIGNAL_SKIM" in base and ("_MC_" in base or "THROWN" in base)   # accmc / genmc


def role_of(name):
    """(role, pol, is_weight) from a define name such as SIG45, BKGNDWT135, ACCMC0, GENMC90."""
    for pre, role, w in (("BKGNDWT", "bkgnd", True), ("ACCMCWT", "accmc", True), ("GENMCWT", "genmc", True),
                         ("BKGND", "bkgnd", False), ("ACCMC", "accmc", False), ("GENMC", "genmc", False),
                         ("SIG", "data", False)):
        m = re.fullmatch(pre + r"(0|45|90|135)", name)
        if m:
            return role, m[1], w
    return None


CHECK_REFS = False
# M064118 trees sit in the default skim directory; M080100 has its own suffixed directory
SRC_DIR = {"M064118": lambda m: "fitSourceFiles", "M080100": lambda m: f"fitSourceFiles_K892_{m}"}
WINDOW = {"M080100": (0.80, 1.00), "M064118": (0.64, 1.18)}


def check_cfg(cfg, folder, exist):
    """Checks the 'define' block directly (macro names carry the role and polarisation),
    so it does not depend on how the data/bkgnd/accmc/genmc lines reference the macros."""
    errs, warns, infos = [], [], []
    mass, tbin, cos, notes = cfg_identity(cfg, folder)
    warns += [n[5:] for n in notes]
    if not (mass and tbin):
        errs.append(f"cannot read mass/t-bin from folder/cfg name ({mass}, {tbin})")
        return errs, warns, infos, (mass, tbin, cos), {}

    defs, other = {}, []
    body = []
    for i, ln in active_lines(cfg):
        d = RE_DEFINE.match(ln)
        if d:
            if d[1] in defs and defs[d[1]] != d[2]:
                errs.append(f"line {i}: define {d[1]} redefined with a different value")
            defs[d[1]] = d[2]
        else:
            body.append(ln)
    text = "\n".join(body)

    got = defaultdict(dict)                       # role -> pol -> path
    for name, path in defs.items():
        r = role_of(name)
        if not r:
            continue
        role, pol, is_w = r
        if is_w:
            tree = defs.get(name.replace("WT", "", 1))
            if tree is not None and path != tree + ".weight":
                errs.append(f"{name}: should be {name.replace('WT','',1)} + '.weight' (got {os.path.basename(path)})")
            continue
        got[role][pol] = path
        base = os.path.basename(path)
        where = f"{name}"
        want_dir = SRC_DIR[mass](mass) if mass in SRC_DIR else f"fitSourceFiles_K892_{mass}"
        if os.path.basename(os.path.dirname(path)) != want_dir:
            errs.append(f"{where}: not in {want_dir}/: {path}")
        ts = RE_T.findall(base)
        if not ts or ts[0] != tbin:
            errs.append(f"{where}: t-bin {ts[0] if ts else 'none'} != cfg t{tbin}: {base}")
        cs = RE_COS.search(base)
        if (cs[1] if cs else None) != cos:
            errs.append(f"{where}: cosTheta tag {cs[1] if cs else 'none'} != cfg {cos}: {base}")
        if not role_ok(role, base):
            errs.append(f"{where}: does not look like a {role} tree: {base}")
        if role in ("data", "bkgnd"):
            pm = RE_POL.search(base)
            if not pm or pm[1] != pol:
                errs.append(f"{where}: file pol tag {pm[1] if pm else 'none'} != {pol}: {base}")
        if exist and not os.path.isfile(path):
            errs.append(f"{where}: file missing: {path}")
        if CHECK_REFS and not re.search(r"(?<![A-Za-z0-9_])" + re.escape(name) + r"(?![A-Za-z0-9_])", text):
            warns.append(f"{name} defined but not referenced outside the define block")
    for name, path in defs.items():                # weight files: existence + referenced
        r = role_of(name)
        if r and r[2] and exist and not os.path.isfile(path):
            errs.append(f"{name}: weight file missing: {path}")

    for role in ROLES:
        miss = sorted({"0", "45", "90", "135"} - set(got[role]))
        if miss:
            errs.append(f"{role}: no active define for pol {','.join(miss)}")
    for p in ("0", "45", "90", "135"):             # BKGND needs its weight
        if p in got["bkgnd"] and f"BKGNDWT{p}" not in defs:
            warns.append(f"BKGNDWT{p} not defined (sideband weights)")
    if got["accmc"] and got["accmc"] == got["genmc"]:
        infos.append("genmc == accmc (accepted-MC shortcut, intentional)")

    lo_hi = WINDOW.get(mass)                       # Bernstein range should equal the mass window
    for nm, want in (("bern_xmin", lo_hi and lo_hi[0]), ("bern_xmax", lo_hi and lo_hi[1])):
        if nm in defs and want is not None:
            try:
                if abs(float(defs[nm].split()[0]) - want) > 1e-6:
                    errs.append(f"{nm} = {defs[nm]} but mass window {mass} implies {want}")
            except ValueError:
                warns.append(f"{nm} is not numeric: {defs[nm]}")
    sets = {r: frozenset(got[r].values()) for r in ("data", "bkgnd")}
    sets["got"] = {r: dict(got[r]) for r in ROLES}
    sets["weights"] = {n: p for n, p in defs.items() if (role_of(n) or (0, 0, False))[2]}
    sets["bern"] = {k: defs[k] for k in ("bern_xmin", "bern_xmax", "bern_deg") if k in defs}
    return errs, warns, infos, (mass, tbin, cos), sets


def norm_error(e):
    """'GENMC45: t-bin 0103 != cfg t1015: tree_..._MC_t0103.root' -> ('GENMC*', 't-bin 0103 != cfg t1015: MC_t0103.root')"""
    name, _, msg = e.partition(": ")
    if not re.fullmatch(r"[A-Z]+(WT)?(0|45|90|135)", name):
        return "", e
    msg = re.sub(r"/\S*/", "", msg)                       # keep only file names
    msg = re.sub(r"tree_pipkslamb__B4_M16_M18_", "", msg)
    msg = re.sub(r"_pol(0|45|90|135)\b", "_polN", msg)
    msg = re.sub(r"\bpol(0|45|90|135)\b", "polN", msg)
    return re.sub(r"(0|45|90|135)$", "*", name), msg


def make_summary(folders, bad_cross, n_cfg, n_err, n_warn, exist):
    import datetime
    L = []
    L.append("PART 1: check_cfgs summary  " + datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
    L.append(f"{n_cfg} cfg files in {len(folders)} folders | {n_err} error(s), {n_warn} warning(s) | "
             f"file-existence check {'ON' if exist else 'OFF'}")
    L.append("VERDICT: " + ("ALL CLEAN" if n_err == 0 else "PROBLEMS FOUND (details below)"))
    L.append("")
    for fd in folders:
        res = fd["res"]
        nfail = sum(1 for r in res if r["errs"])
        L.append(f"[{fd['kind']} {fd['mass']}]  {fd['dir']}")
        sets = defaultdict(list)
        for r in res:
            sets[re.sub(r"_(t\d{4}|0\d{3}|1\d{3})(?=\.cfg$)", "", r["name"][:-4] + ".cfg")[:-4]].append(r["t"] or "?")
        for sname, ts in sorted(sets.items()):
            L.append(f"    {len(ts):2d}x  {sname}   t: {' '.join(sorted(ts))}")
        L.append(f"    -> {len(res)-nfail}/{len(res)} cfgs clean")
        kinds = defaultdict(list)
        for r in res:
            for e in r["errs"]:
                kinds[norm_error(e)].append(r["name"])
        for (nm, msg), names in sorted(kinds.items(), key=lambda kv: -len(set(kv[1]))):
            u = sorted(set(names))
            who = f"all {len(res)} cfgs" if len(u) == len(res) and len(res) > 1 else (
                  ", ".join(x[:-4] for x in u) if len(u) <= 3 else f"{len(u)} cfgs, e.g. {u[0][:-4]}")
            L.append(f"    ERROR {nm + ': ' if nm else ''}{msg}")
            L.append(f"          in {who}")
        for r in res:
            for w in r["warns"]:
                L.append(f"    warn  {r['name'][:-4]}: {w}")
        L.append("")
    L.append("Cross-check (same mass window, t-bin, cos window -> identical data and bkgnd trees):")
    L.append("    " + ("OK" if not bad_cross else f"{len(bad_cross)} mismatch(es):"))
    for b in bad_cross:
        L.append("    " + b)
    L.append("")
    L.append("Checks per cfg: define block (SIG/BKGND/BKGNDWT/ACCMC/ACCMCWT/GENMC x pol 0,45,90,135); trees in the right")
    L.append("source dir (M080100 -> fitSourceFiles_K892_M080100, M064118 -> fitSourceFiles); t-bin, cos window and pol tag")
    L.append("match cfg/macro names; weight = tree + .weight; bern_xmin/xmax = mass window; files exist.")
    L.append("genmc == accmc is allowed (accepted-MC shortcut).")
    L.append("")
    L.append("---- end of summary (paste this part) ----  full per-cfg detail (PART 2) and file inventory (PART 3) follow ----")
    L.append("")
    L += make_body(folders, exist)
    return "\n".join(L) + "\n"


def short(p):
    return p.replace(BASE + "/", "")


def pol_collapse(paths_by_pol):
    """{'0': '.../x_pol0.root', ...} -> ['.../x_polN.root  (pol 0,45,90,135)'] when only the pol differs."""
    pats = {re.sub(r"_pol(0|45|90|135)\.root$", "_polN.root", p) for p in paths_by_pol.values()}
    pols = ",".join(sorted(paths_by_pol, key=int))
    if len(pats) == 1 and all("_pol" in p for p in paths_by_pol.values()):
        return [f"{short(next(iter(pats)))}   [pol {pols}]"]
    if len({*paths_by_pol.values()}) == 1:
        return [f"{short(next(iter(paths_by_pol.values())))}   [pol {pols}, same file]"]
    return [f"pol{k}: {short(v)}" for k, v in sorted(paths_by_pol.items(), key=lambda kv: int(kv[0]))]


def make_body(folders, exist):
    import datetime
    L = ["PART 2: per-cfg detail (every cfg, including clean ones) - historical record of the trees each fit reads",
         "=" * 100]
    seen = {}
    for fd in folders:
        L.append("")
        L.append(f"### {fd['kind']} {fd['mass']}   {fd['dir']}")
        for r in fd["res"]:
            st = "OK  " if not r["errs"] else "FAIL"
            try:
                stt = os.stat(r["path"])
                meta = f"{datetime.datetime.fromtimestamp(stt.st_mtime):%Y-%m-%d %H:%M}  {stt.st_size/1024:.1f}K"
            except (KeyError, OSError):
                meta = ""
            L.append(f"{st} {r['name']}   t={r['t']}   cfg mtime {meta}")
            sets = r.get("sets") or {}
            got = sets.get("got", {})
            for role in ROLES:
                if got.get(role):
                    paths = got[role]
                    for k, line in enumerate(pol_collapse(paths)):
                        L.append(f"      {role if k == 0 else '':6s} {line}")
                    for p in paths.values():
                        seen[p] = fd["mass"]
            if got.get("accmc") and got["accmc"] == got.get("genmc"):
                L.append("      (genmc == accmc)")
            if sets.get("bern"):
                L.append("      bern   " + "  ".join(f"{k}={v}" for k, v in sets["bern"].items()))
            for w in (sets.get("weights") or {}).values():
                seen[w] = fd["mass"]
            for e in r["errs"]:
                L.append(f"      ERROR {e[:230]}")
            for w in r["warns"]:
                L.append(f"      warn  {w}")
    L.append("")
    L.append("PART 3: file inventory (every distinct tree/weight file referenced by any cfg above)")
    L.append("=" * 100)
    L.append(f"{'size':>9}  {'modified':16}  path")
    for p in sorted(seen):
        try:
            stt = os.stat(p)
            L.append(f"{stt.st_size/1e6:8.1f}M  {datetime.datetime.fromtimestamp(stt.st_mtime):%Y-%m-%d %H:%M}  {short(p)}")
        except OSError:
            L.append(f"{'-':>9}  {'(not found)':16}  {short(p)}" if exist else f"{'?':>9}  {'(not checked)':16}  {short(p)}")
    L.append(f"{len(seen)} distinct files")
    return L


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dirs", nargs="*", default=DEFAULT_DIRS)
    ap.add_argument("-v", "--verbose", action="store_true", help="also list cfgs with no problems and INFO notes")
    ap.add_argument("--no-exist-check", action="store_true", help="skip file-existence tests")
    ap.add_argument("--refs", action="store_true", help="also warn about defines never referenced outside the define block")
    ap.add_argument("-o", "--out", default="check_fitConfigFiles.out", help="summary file to write (default: check_fitConfigFiles.out in the cwd)")
    a = ap.parse_args()
    global CHECK_REFS
    CHECK_REFS = a.refs
    exist = not a.no_exist_check

    n_cfg = n_err = n_warn = 0
    folders = []
    groups = defaultdict(list)    # (mass, t, cos) -> [(label, data, bkgnd)]
    for d in a.dirs:
        cfgs = sorted(glob.glob(os.path.join(d, "*.cfg")))
        kind = "PWA" if "/PWA/" in d + "/" else "SDME"
        mm = re.search(r"config_K892_(M\d{6})", d)
        fd = {"dir": d, "kind": kind, "mass": mm[1] if mm else "?", "res": []}
        folders.append(fd)
        print(f"== {d}  ({len(cfgs)} cfg)")
        if not cfgs:
            print("   ERROR no .cfg files found"); n_err += 1
            fd["res"].append({"name": "(none).cfg", "t": None, "errs": ["no .cfg files found"], "warns": []})
        for c in cfgs:
            n_cfg += 1
            errs, warns, infos, key, sets = check_cfg(c, d, exist)
            n_err += len(errs); n_warn += len(warns)
            fd["res"].append({"name": os.path.basename(c), "path": c, "t": key[1], "errs": errs, "warns": warns,
                              "sets": sets, "infos": infos})
            if sets:
                groups[key].append((f"{kind}:{os.path.basename(c)}", sets["data"], sets["bkgnd"]))
            if errs or warns or a.verbose:
                print(f"  {'FAIL' if errs else ('warn' if warns else 'ok  ')}  {os.path.basename(c)}")
                for e in errs: print(f"      ERROR {e}")
                for w in warns: print(f"      warn  {w}")
                if a.verbose:
                    for i in infos: print(f"      info  {i}")

    print("\n== cross-check: same (mass, t, cosTheta) must read the same data and bkgnd trees")
    bad = []
    for key, lst in sorted(groups.items(), key=lambda kv: str(kv[0])):
        counts = defaultdict(int)
        for _, dat, bk in lst:
            counts[(dat, bk)] += 1
        maj = max(counts, key=counts.get)          # majority (data, bkgnd) set is the reference
        for name, dat, bk in lst:
            if (dat, bk) != maj:
                bad.append(f"{key}: {name} differs from the majority "
                           f"({'data ' if dat != maj[0] else ''}{'bkgnd' if bk != maj[1] else ''})")
    for b in bad: print("  ERROR " + b)
    if not bad: print("  ok")
    n_err += len(bad)

    print(f"\n{n_cfg} cfg files, {n_err} error(s), {n_warn} warning(s)")
    with open(a.out, "w") as fh:
        fh.write(make_summary(folders, bad, n_cfg, n_err, n_warn, exist))
    print(f"summary written to {os.path.abspath(a.out)}")
    sys.exit(1 if n_err else 0)


if __name__ == "__main__":
    main()