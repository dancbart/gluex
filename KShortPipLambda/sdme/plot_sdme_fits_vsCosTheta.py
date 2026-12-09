#!/usr/bin/env python
"""plot_sdme_fits.py

Draw the nine K*(892) SDMEs versus the production angle cosTheta_CM from a
folder of AmpTools TwoPiAngles .fit files (one fit per cosTheta bin), in the
standard 3x3 layout. Also plots the parity asymmetry P_sigma vs cosTheta.

The cosTheta bin of each fit is parsed from the 'cosTheta_<s>NNN<s>NNN' token
(s = p/m sign, NNN = |value|*100) found in the data-file paths inside each
.fit file's embedded config. Files without a recognizable token are skipped.
"""

import argparse
import glob
import os
import re
import sys

import ROOT

ROOT.gROOT.SetBatch(True)

_KEEP = []  # keep ROOT objects alive

# -----------------------------------------------------------------------------
# Panel definitions (row-major). (param, y-label, reference line, ymin, ymax)
# -----------------------------------------------------------------------------
SDME_PANELS = [
    ("rho000",  "#rho^{0}_{00}",    0.0, -1.0, 1.0),
    ("rho100",  "Re #rho^{0}_{10}", 0.0, -1.0, 1.0),
    ("rho1m10", "#rho^{0}_{1-1}",   0.0, -1.0, 1.0),
    ("rho111",  "#rho^{1}_{11}",    0.0, -1.0, 1.0),
    ("rho001",  "#rho^{1}_{00}",    0.0, -1.0, 1.0),
    ("rho101",  "Re #rho^{1}_{10}", 0.0, -1.0, 1.0),
    ("rho1m11", "#rho^{1}_{1-1}",   0.0, -1.0, 1.0),
    ("rho102",  "Im #rho^{2}_{10}", 0.0, -1.0, 1.0),
    ("rho1m12", "Im #rho^{2}_{1-1}",0.0, -1.0, 1.0),
]

# cosTheta token: cosTheta_<s>NNN<s>NNN, s = p (+) / m (-), NNN = |value|*100
COS_TOKEN_RE = re.compile(r"cosTheta_([pm])(\d{3})([pm])(\d{3})")

AXIS_TITLE = "cos#theta_{K*}"   # production angle in the beam-target CM frame


# -----------------------------------------------------------------------------
# AmpTools / ROOT setup
# -----------------------------------------------------------------------------
def load_amptools():
    """Load AmpTools libraries so ROOT.FitResults is available."""
    try:
        from pyamptools import atiSetup
        atiSetup.setup(globals(), use_fsroot=True)
    except Exception as exc:
        print(f"WARNING: pyamptools atiSetup failed ({exc}).")
    if not hasattr(ROOT, "FitResults"):
        raise RuntimeError(
            "ROOT.FitResults is not available. Load AmpTools first "
            "(e.g. 'source setup_gluex.csh' and atiSetup).")


# -----------------------------------------------------------------------------
# File discovery / parsing
# -----------------------------------------------------------------------------
def parse_costheta_range(path):
    """(cos_lo, cos_hi) from a 'cosTheta_p075p100' token in the string, or None."""
    m = COS_TOKEN_RE.search(path)
    if not m:
        return None
    s1, n1, s2, n2 = m.groups()
    lo = (1 if s1 == "p" else -1) * int(n1) / 100.0
    hi = (1 if s2 == "p" else -1) * int(n2) / 100.0
    return (lo, hi) if lo <= hi else (hi, lo)


def parse_costheta_from_fit(fit_path):
    """cosTheta range from the filename, else from data-file paths in the config."""
    r = parse_costheta_range(os.path.basename(fit_path))
    if r:
        return r
    try:
        with open(fit_path, "r", errors="ignore") as fh:
            for line in fh:
                s = line.lstrip()
                if s.startswith(("data ", "bkgnd ", "accmc ", "genmc ")):
                    r = parse_costheta_range(s)
                    if r:
                        return r
    except OSError:
        pass
    return None


def read_best_minimum(fit_path):
    """The fit's bestMinimum (NLL) from the .fit text, or None."""
    try:
        with open(fit_path, "r", errors="ignore") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) == 2 and parts[0] == "bestMinimum":
                    return float(parts[1])
    except (OSError, ValueError):
        pass
    return None


def find_fit_bins(fit_dir, recursive=False):
    """Scan for .fit files, group by cosTheta bin, keep the best (lowest-NLL) each.

    Returns (bins, skipped): bins = [(best_fit_path, cos_lo, cos_hi)] sorted by
    cos_lo; skipped lists files with no resolvable cosTheta range.
    """
    pattern = os.path.join(fit_dir, "**", "*.fit") if recursive \
        else os.path.join(fit_dir, "*.fit")
    files = sorted(glob.glob(pattern, recursive=recursive))

    groups, skipped = {}, []
    for f in files:
        rng = parse_costheta_from_fit(f)
        if rng is None:
            skipped.append(f)
            continue
        groups.setdefault(rng, []).append((f, read_best_minimum(f)))

    bins = []
    for (lo, hi), members in groups.items():
        best = sorted(members, key=lambda m: (m[1] is None, m[1]))[0][0]
        if len(members) > 1:
            print(f"  cosTheta = {lo:.2f}..{hi:.2f}: {len(members)} fits, "
                  f"using best NLL -> {os.path.basename(best)}")
        bins.append((best, lo, hi))
    bins.sort(key=lambda b: b[1])
    return bins, skipped


def read_sdmes_from_fit(fit_path, par_names):
    """{par_name: (value, error)} from a .fit file via AmpTools FitResults."""
    r = ROOT.FitResults(fit_path)
    if not r.valid():
        raise RuntimeError(f"Invalid fit results in file: {fit_path}")
    return {name: (r.parValue(name), r.parError(name)) for name in par_names}


def read_parity_asym_from_fit(fit_path):
    """P_sigma = 2*rho^1_{1-1} - rho^1_{00}, full 2-parameter error propagation."""
    r = ROOT.FitResults(fit_path)
    if not r.valid():
        raise RuntimeError(f"Invalid fit results: {fit_path}")
    a, b = "rho1m11", "rho001"
    va, vb = r.parValue(a), r.parValue(b)
    ea, eb = r.parError(a), r.parError(b)
    cov = r.covariance(a, b)
    P = 2.0 * va - vb
    var = 4.0 * ea * ea + eb * eb - 4.0 * cov
    return P, (var ** 0.5 if var > 0 else 0.0)


# -----------------------------------------------------------------------------
# Drawing helpers
# -----------------------------------------------------------------------------
def draw_grid(pad, xmin, xmax, ymin, ymax, xticks, yticks):
    """Manual light-grey grid at the given tick positions."""
    pad.cd()
    for x in xticks:
        l = ROOT.TLine(x, ymin, x, ymax)
        l.SetLineColor(ROOT.kGray); l.SetLineStyle(1); l.SetLineWidth(1)
        l.Draw(); _KEEP.append(l)
    for y in yticks:
        l = ROOT.TLine(xmin, y, xmax, y)
        l.SetLineColor(ROOT.kGray); l.SetLineStyle(1); l.SetLineWidth(1)
        l.Draw(); _KEEP.append(l)


# -----------------------------------------------------------------------------
# SDME grid plot vs cosTheta
# -----------------------------------------------------------------------------
def sdme_vs_cos_plots(fit_bins, out_path="plots/sdme_vs_cos.pdf",
                      xmin=-1.0, xmax=1.0):
    outdir = os.path.dirname(out_path)
    if outdir:
        os.makedirs(outdir, exist_ok=True)

    par_names = [p[0] for p in SDME_PANELS]
    ROOT.gStyle.SetEndErrorSize(2)

    centers, halfwidths = [], []
    values = {name: [] for name in par_names}
    errors = {name: [] for name in par_names}
    for fit_path, lo, hi in fit_bins:
        res = read_sdmes_from_fit(fit_path, par_names)
        centers.append(0.5 * (lo + hi))
        halfwidths.append(0.5 * (hi - lo))
        for name in par_names:
            values[name].append(res[name][0])
            errors[name].append(res[name][1])

    n = len(centers)
    if n == 0:
        raise ValueError("No fit bins to plot.")

    c = ROOT.TCanvas("c_sdme_vs_cos", "SDME vs cosTheta", 1300, 920)
    grid_pad = ROOT.TPad("grid_pad", "grid_pad", 0.0, 0.0, 1.0, 1.0)
    grid_pad.SetFillStyle(0); grid_pad.SetBorderMode(0)
    grid_pad.Draw(); grid_pad.Divide(3, 3, 0.001, 0.001)
    _KEEP.append(grid_pad)

    for i, (name, ylabel, ref, pymin, pymax) in enumerate(SDME_PANELS):
        pad = grid_pad.cd(i + 1)
        pad.SetLeftMargin(0.17); pad.SetRightMargin(0.04)
        pad.SetTopMargin(0.13)
        pad.SetBottomMargin(0.20 if i in (6, 7, 8) else 0.14)

        ymin, ymax = -1.0, 1.0
        frame = pad.DrawFrame(xmin, ymin, xmax, ymax)
        frame.SetLineWidth(1)
        frame.GetYaxis().SetTitle("")
        frame.GetYaxis().SetLabelSize(0.05)
        frame.GetYaxis().SetNdivisions(-4)
        if i in (6, 7, 8):
            frame.GetXaxis().SetTitle(AXIS_TITLE)
            frame.GetXaxis().CenterTitle(True)
        else:
            frame.GetXaxis().SetTitle("")
            frame.GetXaxis().SetLabelSize(0)
        frame.GetXaxis().SetTitleSize(0.085)
        frame.GetXaxis().SetLabelSize(0.070)
        frame.GetXaxis().SetTitleOffset(0.965)
        frame.GetXaxis().SetNdivisions(-4)   # ticks at -1,-0.5,0,0.5,1
        draw_grid(pad, xmin, xmax, ymin, ymax,
                  xticks=[-0.5, 0.0, 0.5], yticks=[-0.5, 0.0, 0.5])
        for ax in (frame.GetXaxis(), frame.GetYaxis()):
            ax.SetTitleFont(132); ax.SetLabelFont(132)

        frame.GetYaxis().ChangeLabel(1,  -1, -1, -1, -1, -1, " ")
        frame.GetYaxis().ChangeLabel(-1, -1, -1, -1, -1, -1, " ")
        frame.GetXaxis().ChangeLabel(1,  -1, -1, -1, -1, -1, " ")
        frame.GetXaxis().ChangeLabel(-1, -1, -1, -1, -1, -1, " ")

        lab = ROOT.TLatex()
        lab.SetNDC(True); lab.SetTextFont(132); lab.SetTextSize(0.075)
        lab.SetTextAlign(23)
        xmid = 0.17 + 0.5 * (1.0 - 0.17 - 0.04)
        lab.DrawLatex(xmid, 0.985, ylabel); _KEEP.append(lab)

        line = ROOT.TLine(xmin, ref, xmax, ref)
        line.SetLineColor(ROOT.kGray + 2); line.SetLineWidth(1); line.Draw()

        gr = ROOT.TGraphErrors(n)
        for j in range(n):
            gr.SetPoint(j, centers[j], values[name][j])
            gr.SetPointError(j, halfwidths[j], errors[name][j])
        gr.SetMarkerStyle(20); gr.SetMarkerSize(1.0)
        gr.SetMarkerColor(ROOT.kBlack); gr.SetLineColor(ROOT.kBlack); gr.SetLineWidth(2)
        gr.Draw("P same")

        pad.RedrawAxis()
        _KEEP.extend([frame, line, gr])

    c.Update(); c.Print(out_path); _KEEP.append(c)
    return c


# -----------------------------------------------------------------------------
# Parity asymmetry plot vs cosTheta
# -----------------------------------------------------------------------------
def parity_asym_plot(fit_bins, out_path="plots/parity_vs_cos.pdf",
                     xmin=-1.0, xmax=1.0):
    outdir = os.path.dirname(out_path)
    if outdir:
        os.makedirs(outdir, exist_ok=True)
    ROOT.gStyle.SetEndErrorSize(5)

    cen, hw, P, E = [], [], [], []
    for fit_path, lo, hi in fit_bins:
        p, e = read_parity_asym_from_fit(fit_path)
        cen.append(0.5 * (lo + hi)); hw.append(0.5 * (hi - lo))
        P.append(p); E.append(e)
    n = len(cen)
    if n == 0:
        raise ValueError("No fit bins to plot.")

    c = ROOT.TCanvas("c_parity_cos", "Parity asymmetry", 1100, 850)
    pad = ROOT.gPad
    pad.SetLeftMargin(0.15); pad.SetRightMargin(0.05)
    pad.SetBottomMargin(0.14); pad.SetTopMargin(0.06)

    ymin, ymax = -1.2, 1.2
    frame = pad.DrawFrame(xmin, ymin, xmax, ymax)
    frame.SetLineWidth(1)
    frame.GetXaxis().SetTitle(AXIS_TITLE); frame.GetXaxis().CenterTitle(True)
    frame.GetYaxis().SetTitle("P_{#sigma} = 2#rho^{1}_{1-1} #minus #rho^{1}_{00}")
    for ax in (frame.GetXaxis(), frame.GetYaxis()):
        ax.SetTitleFont(132); ax.SetLabelFont(132)
        ax.SetTitleSize(0.05); ax.SetLabelSize(0.045)
    frame.GetYaxis().SetTitleOffset(1.35)

    draw_grid(pad, xmin, xmax, ymin, ymax,
              xticks=[-0.5, 0.0, 0.5], yticks=[-1.0, -0.5, 0.0, 0.5, 1.0])

    for yref in (1.0,):            # natural-parity-exchange limit; add -1.0 for UPE
        l = ROOT.TLine(xmin, yref, xmax, yref)
        l.SetLineColor(ROOT.kGray + 2); l.SetLineStyle(2); l.SetLineWidth(1); l.Draw()
        _KEEP.append(l)

    gr = ROOT.TGraphErrors(n)
    for j in range(n):
        gr.SetPoint(j, cen[j], P[j]); gr.SetPointError(j, hw[j], E[j])
    gr.SetMarkerStyle(20); gr.SetMarkerSize(1.0)
    gr.SetMarkerColor(ROOT.kBlack); gr.SetLineColor(ROOT.kBlack); gr.SetLineWidth(2)
    gr.Draw("P same"); _KEEP.append(gr)

    pad.RedrawAxis()
    c.Update(); c.Print(out_path); _KEEP.append(c)
    return c


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Plot K*(892) SDMEs vs cosTheta from AmpTools .fit files.")
    ap.add_argument("fit_dir", nargs="+",
                    help="One or more folders, each with the .fit files for a "
                         "cosTheta bin.")
    ap.add_argument("-o", "--output", default="plots/sdme_vs_cos.pdf",
                    help="Output file. Default: plots/sdme_vs_cos.pdf")
    ap.add_argument("--parity", action="store_true",
                    help="Plot the parity asymmetry P_sigma instead of the 9 SDMEs.")
    ap.add_argument("--recursive", action="store_true",
                    help="Search sub-folders for .fit files as well.")
    ap.add_argument("--xmin", type=float, default=-1.0, help="X-axis min (cosTheta).")
    ap.add_argument("--xmax", type=float, default=1.0, help="X-axis max (cosTheta).")
    args = ap.parse_args()

    if args.parity and args.output == "plots/sdme_vs_cos.pdf":
        args.output = "plots/parity_vs_cos.pdf"

    for d in args.fit_dir:
        if not os.path.isdir(d):
            sys.exit(f"ERROR: not a directory: {d}")

    load_amptools()

    bins, skipped = [], []
    for d in args.fit_dir:
        b, s = find_fit_bins(d, recursive=args.recursive)
        bins.extend(b); skipped.extend(s)
    bins.sort(key=lambda x: x[1])

    if skipped:
        print(f"Skipped {len(skipped)} file(s) with no cosTheta token:")
        for f in skipped:
            print(f"    {f}")
    if not bins:
        sys.exit("ERROR: no .fit files with a parseable cosTheta range were found.")

    print(f"Found {len(bins)} cosTheta bin(s):")
    for f, lo, hi in bins:
        print(f"    cosTheta = {lo:.2f}..{hi:.2f}   {os.path.basename(f)}")

    if args.parity:
        parity_asym_plot(bins, out_path=args.output, xmin=args.xmin, xmax=args.xmax)
    else:
        sdme_vs_cos_plots(bins, out_path=args.output, xmin=args.xmin, xmax=args.xmax)
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()