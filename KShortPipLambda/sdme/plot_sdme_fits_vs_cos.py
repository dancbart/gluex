#!/usr/bin/env python
"""plot_sdme_fits_vs_cos.py

Draw the nine K*(892) SDMEs versus the production angle cos(theta_K*) (CM frame)
from AmpTools TwoPiAngles .fit files (one fit per cosTheta window), in the same
3x3 layout and bottom info/legend pad as plot_sdme_fits.py. With --parity it
plots the parity asymmetry P_sigma = 2 rho^1_{1-1} - rho^1_{00} instead.

Everything is parsed from the paths, as in the other workflows:
  - cosTheta window  'cosTheta_[t<lo><hi>_]<s>NNN<s>NNN'  (s = p for +, n or m for -,
                      NNN = |value|*100), e.g. cosTheta_t0110_p075p100 or cosTheta_p075p100
  - t-bin            '_t<lo><hi>_' (tenths of GeV^2), e.g. t0110 -> -t = 0.1-1.0
  - mass window      'K892_M<lo><hi>' (hundredths of GeV), e.g. M080100 -> 0.80-1.00
  - model            '_BW_' and 'bkgBernstein' in the fit folder name
Each token is looked for first in the fit folder path / file name, then in the
data/bkgnd/accmc/genmc lines of the config embedded in the .fit file. If the mass
token is missing there too, a data path in the default skim dir 'fitSourceFiles/'
is taken as the M064118 window.

Fits with different models (e.g. noBW and BW folders passed together) are drawn
as separate series; within one model and cosTheta window the lowest-NLL fit wins.

Output (default): plots_sdmeResults/<sdmeVsCos|parityVsCos>_M<mass>_t<lo><hi>_<model>_cos<lo><hi>_<stamp>.pdf
Run through the makeFitPlots-style wrapper, which picks the PDF up from the final
'Wrote <path>' line.
"""

import argparse
import glob
import os
import re
import sys
import csv

import ROOT

ROOT.gROOT.SetBatch(True)

_KEEP = []  # keep ROOT objects alive

# -----------------------------------------------------------------------------
# Panel definitions (row-major). (param, label, reference line, ymin, ymax)
# -----------------------------------------------------------------------------
SDME_PANELS = [
    ("rho000",  "#rho^{0}_{00}",     0.0, -1.0, 1.0),
    ("rho100",  "Re #rho^{0}_{10}",  0.0, -1.0, 1.0),
    ("rho1m10", "#rho^{0}_{1-1}",    0.0, -1.0, 1.0),
    ("rho111",  "#rho^{1}_{11}",     0.0, -1.0, 1.0),
    ("rho001",  "#rho^{1}_{00}",     0.0, -1.0, 1.0),
    ("rho101",  "Re #rho^{1}_{10}",  0.0, -1.0, 1.0),
    ("rho1m11", "#rho^{1}_{1-1}",    0.0, -1.0, 1.0),
    ("rho102",  "Im #rho^{2}_{10}",  0.0, -1.0, 1.0),
    ("rho1m12", "Im #rho^{2}_{1-1}", 0.0, -1.0, 1.0),
]

AXIS_TITLE = "cos#theta_{K*}"   # production angle in the beam-target CM frame

# Path tokens (same conventions as plots_pwa.py / plot_sdme_fits.py)
COS_RE   = re.compile(r"cosTheta_(?:t\d{4}_)?([pmn])(\d{3})([pmn])(\d{3})")
T_RE     = re.compile(r"_t(\d{2})(\d{2})(?=_)")
MASS_RE  = re.compile(r"K892_M(\d{3})(\d{3})")
STAMP_RE = re.compile(r"(\d{8}_\d{6})")
DEFAULT_SKIM_MASS = ("064", "118")   # trees in plain fitSourceFiles/ are the M064118 window

# One style per model series: (color, marker, x-nudge)
SERIES_STYLE = [
    (ROOT.kBlack,    20,  0.000),
    (ROOT.kBlue + 1, 21,  0.025),
    (ROOT.kRed + 1,  22, -0.025),
    (ROOT.kGreen + 2, 33, 0.050),
]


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
# Path parsing
# -----------------------------------------------------------------------------
def _sign(s):
    return 1 if s == "p" else -1


def _config_data_lines(fit_path):
    """data/bkgnd/accmc/genmc lines of the config embedded in the .fit file."""
    out = []
    try:
        with open(fit_path, "r", errors="ignore") as fh:
            for line in fh:
                s = line.lstrip()
                if s.startswith(("data ", "bkgnd ", "accmc ", "genmc ")):
                    out.append(s)
    except OSError:
        pass
    return out


def parse_fit(fit_path):
    """Everything the plot needs from one .fit file's path (and embedded config)."""
    path = os.path.abspath(fit_path)
    folder = os.path.basename(os.path.dirname(path))
    name = folder + "/" + os.path.basename(path)
    cfg = _config_data_lines(path)
    sources = [path] + cfg                      # path first, then config lines

    def first(regex):
        for s in sources:
            m = regex.search(s)
            if m:
                return m.groups()
        return None

    cw = first(COS_RE)
    tt = first(T_RE)
    mass = first(MASS_RE)
    if mass is None and any("/fitSourceFiles/" in s for s in cfg):
        mass = DEFAULT_SKIM_MASS
    stamp = STAMP_RE.search(path)

    cos = None
    if cw:
        lo, hi = _sign(cw[0]) * int(cw[1]) / 100.0, _sign(cw[2]) * int(cw[3]) / 100.0
        cos = (min(lo, hi), max(lo, hi))
    return {
        "path": path,
        "cos": cos,
        "t": (int(tt[0]) / 10.0, int(tt[1]) / 10.0) if tt else None,
        "mass": mass,
        "has_bw": bool(re.search(r"_BW(_|/|$)", name)),
        "has_bkg": "bkgbernstein" in name.lower(),
        "stamp": stamp.group(1) if stamp else None,
        "nll": read_best_minimum(path),
    }


def read_best_minimum(fit_path):
    """bestMinimum (NLL) from the .fit text, or None if the fit did not converge."""
    try:
        with open(fit_path, "r", errors="ignore") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) != 2:
                    continue
                if parts[0] == "lastMinuitCommandStatus" and parts[1] != "0":
                    return None
                if parts[0] == "eMatrixStatus" and parts[1] != "3":
                    return None
                if parts[0] == "bestMinimum":
                    return float(parts[1])
    except (OSError, ValueError):
        pass
    return None


def find_fits(fit_dir, recursive=False):
    """(parsed fits, skipped paths) for every .fit file under fit_dir."""
    pattern = os.path.join(fit_dir, "**", "*.fit") if recursive \
        else os.path.join(fit_dir, "*.fit")
    fits, skipped = [], []
    for f in sorted(glob.glob(pattern, recursive=recursive)):
        p = parse_fit(f)
        (fits if p["cos"] is not None else skipped).append(p if p["cos"] is not None else f)
    return fits, skipped


def model_key(p):
    return (p["has_bw"], p["has_bkg"])


def model_suffix(key):
    has_bw, has_bkg = key
    return (" #times BW" if has_bw else "") + (" + Bern" if has_bkg else "")


def group_series(fits):
    """{model key: [(fit dict, cos_lo, cos_hi)]}, lowest NLL per (model, cos window)."""
    groups = {}
    for p in fits:
        groups.setdefault((model_key(p), p["cos"]), []).append(p)
    series = {}
    for (key, (lo, hi)), members in groups.items():
        best = sorted(members, key=lambda m: (m["nll"] is None, m["nll"]))[0]
        if len(members) > 1:
            print(f"  {model_suffix(key) or ' no BW'}: cosTheta = {lo:.2f}..{hi:.2f}: "
                  f"{len(members)} fits, using best NLL -> {os.path.basename(best['path'])}")
        series.setdefault(key, []).append((best, lo, hi))
    for key in series:
        series[key].sort(key=lambda b: b[1])
    # order: no BW, BW, BW + Bern
    return dict(sorted(series.items(), key=lambda kv: (kv[0][0], kv[0][1])))


def common_info(series):
    """Shared labels (t, mass, cos coverage, stamp); warns if fits disagree."""
    allfits = [b[0] for bins in series.values() for b in bins]

    def one(values, what):
        vals = sorted({v for v in values if v is not None})
        if len(vals) > 1:
            print(f"WARNING: fits disagree on {what}: {vals} -- labels use the first")
        return vals[0] if vals else None

    t = one([p["t"] for p in allfits], "t-bin")
    mass = one([p["mass"] for p in allfits], "mass window")
    los = [b[1] for bins in series.values() for b in bins]
    his = [b[2] for bins in series.values() for b in bins]
    stamps = [p["stamp"] for p in allfits if p["stamp"]]
    return {
        "t": t,
        "mlo": int(mass[0]) / 100 if mass else None,
        "mhi": int(mass[1]) / 100 if mass else None,
        "mass_tag": f"M{mass[0]}{mass[1]}" if mass else "Munknown",
        "clo": min(los), "chi": max(his),
        "nbins": len({(b[1], b[2]) for bins in series.values() for b in bins}),
        "stamp": max(stamps) if stamps else "nostamp",
        "models": list(series.keys()),
    }


def info_notes(info):
    """Bottom-pad text lines, styled like plots_pwa.py / plot_sdme_fits.py."""
    if info["t"]:
        t = f"#bf{{#minust = ({info['t'][0]:.1f} #minus {info['t'][1]:.1f}) GeV^{{2}}}}"
    else:
        t = "#bf{#minust bin: not found in path}"
    t += (f",  {AXIS_TITLE} = ({info['clo']:.2f} #minus {info['chi']:.2f}),"
          f"  {info['nbins']} bin{'s' if info['nbins'] != 1 else ''}")
    if info["mlo"] is not None:
        m = f"M(Ks #pi^{{+}}) = ({info['mlo']:.2f} #minus {info['mhi']:.2f}) GeV/c^{{2}}"
    else:
        m = "M(Ks #pi^{+}) window: not found in path"
    if len(info["models"]) == 1:
        has_bw, has_bkg = info["models"][0]
        model = ("Model: Schilling SDMEs (P wave)" + (" #times BW" if has_bw else ", no BW")
                 + (" + Bernstein Poly" if has_bkg else ""))
    else:
        model = "Model: Schilling SDMEs (P wave), variants in legend"
    return [t, m,
            "Data = data #minus Sidebands (Ks, #Lambda, accidental #gamma)",
            model,
            "SDMEs acceptance-corrected (accepted-MC normalization)"]


def auto_output_name(info, parity=False):
    """plots_sdmeResults/<sdmeVsCos|parityVsCos>_M<mass>_t<lo><hi>_<model>_cos<lo><hi>_<stamp>.pdf"""
    t = f"t{round(info['t'][0]*10):02d}{round(info['t'][1]*10):02d}" if info["t"] else "tunknown"
    if len(info["models"]) == 1:
        has_bw, has_bkg = info["models"][0]
        model = f"{'BW' if has_bw else 'noBW'}_{'bern' if has_bkg else 'nobern'}"
    else:
        model = "multiModel"
    c = lambda v: f"{'n' if v < 0 else 'p'}{round(abs(v)*100):03d}"
    cos = f"cos{c(info['clo'])}{c(info['chi'])}"
    prefix = "parityVsCos" if parity else "sdmeVsCos"
    return f"plots_sdmeResults/{prefix}_{info['mass_tag']}_{t}_{model}_{cos}_{info['stamp']}.pdf"


# -----------------------------------------------------------------------------
# Fit results
# -----------------------------------------------------------------------------
def load_boot(fit_path):
    """{par: bootstrap error} from bootstrap_errors.csv next to the .fit, or {} if there is none."""
    f = os.path.join(os.path.dirname(fit_path), "bootstrap_errors.csv")
    found = os.path.isfile(f)
    print(f"Errors    : {'BOOTSTRAP' if found else 'MINUIT   '}  {fit_path}")
    if not found:
        return {}
    with open(f) as fh:
        return {row["par"]: float(row["boot_err"]) for row in csv.DictReader(fh)}

def read_sdmes_from_fit(fit_path, par_names):
    """{par_name: (value, error)} from a .fit file via AmpTools FitResults."""
    r = ROOT.FitResults(fit_path)
    if not r.valid():
        raise RuntimeError(f"Invalid fit results in file: {fit_path}")
    boot = load_boot(fit_path)
    return {name: (r.parValue(name), boot.get(name, r.parError(name))) for name in par_names}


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
    return P, load_boot(fit_path).get("P_sigma", var ** 0.5 if var > 0 else 0.0)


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


def make_canvas_with_bottompad(name, width, height, info_frac=0.20):
    """Plot pad on top, info/legend pad below (same layout as plots_pwa.py)."""
    c = ROOT.TCanvas(name, name, width, height)
    top = ROOT.TPad(f"{name}_plot", "", 0.0, info_frac, 1.0, 1.0)
    bot = ROOT.TPad(f"{name}_info", "", 0.0, 0.0, 1.0, info_frac)
    for p in (top, bot):
        p.SetFillStyle(0); p.SetBorderMode(0); p.Draw()
    _KEEP.extend([c, top, bot])
    return c, top, bot


def draw_bottom_info_pad(info_pad, title, legend_items, notes, ncol=1):
    info_pad.cd()
    line = ROOT.TLine(0.0, 0.98, 1.0, 0.98)
    line.SetNDC(True); line.SetLineColor(ROOT.kGray + 1); line.Draw()
    _KEEP.append(line)

    if legend_items:
        leg = ROOT.TLegend(0.62, 0.08, 0.99, 0.94)
        leg.SetBorderSize(0); leg.SetFillStyle(0)
        leg.SetTextFont(132); leg.SetTextSize(0.085)
        leg.SetNColumns(ncol)
        for obj, text, opt in legend_items:
            leg.AddEntry(obj, text, opt)
        leg.Draw(); _KEEP.append(leg)

    tex = ROOT.TLatex()
    tex.SetNDC(True); tex.SetTextFont(42); tex.SetTextAlign(13); tex.SetTextSize(0.13)
    tex.DrawLatex(0.02, 0.93, f"#bf{{{title}}}")
    _KEEP.append(tex)

    y, step = 0.66, min(0.13, 0.62 / max(len(notes), 1))
    for note in notes:
        t = ROOT.TLatex()
        t.SetNDC(True); t.SetTextFont(42); t.SetTextSize(0.085); t.SetTextAlign(11)
        t.DrawLatex(0.02, y, note + "#color[0]{^{2}_{y}}")   # phantom keeps line spacing even
        _KEEP.append(t)
        y -= step
    info_pad.Modified(); info_pad.Update()


def style_graph(gr, k):
    col, mk, _ = SERIES_STYLE[k % len(SERIES_STYLE)]
    gr.SetMarkerStyle(mk); gr.SetMarkerSize(1.0)
    gr.SetMarkerColor(col); gr.SetLineColor(col); gr.SetLineWidth(2)


def nudge(k):
    return SERIES_STYLE[k % len(SERIES_STYLE)][2]


# -----------------------------------------------------------------------------
# SDME grid plot vs cosTheta
# -----------------------------------------------------------------------------
def sdme_vs_cos_plots(series, info, out_path, xmin=-1.0, xmax=1.0):
    outdir = os.path.dirname(out_path)
    if outdir:
        os.makedirs(outdir, exist_ok=True)

    par_names = [p[0] for p in SDME_PANELS]
    ROOT.gStyle.SetEndErrorSize(2)

    # {model: (centers, halfwidths, {par: values}, {par: errors})}
    data = {}
    for key, bins in series.items():
        cen, hw = [], []
        vals = {n: [] for n in par_names}
        errs = {n: [] for n in par_names}
        for p, lo, hi in bins:
            res = read_sdmes_from_fit(p["path"], par_names)
            cen.append(0.5 * (lo + hi)); hw.append(0.5 * (hi - lo))
            for n in par_names:
                vals[n].append(res[n][0]); errs[n].append(res[n][1])
        data[key] = (cen, hw, vals, errs)

    c, grid_pad, info_pad = make_canvas_with_bottompad("c_sdme_vs_cos", 1300, 1150, info_frac=0.20)
    grid_pad.Divide(3, 3, 0.001, 0.001)

    handles = {}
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
        _KEEP.extend([frame, line])

        for k, (key, (cen, hw, vals, errs)) in enumerate(data.items()):
            gr = ROOT.TGraphErrors(len(cen))
            for j in range(len(cen)):
                gr.SetPoint(j, cen[j] + nudge(k), vals[name][j])
                gr.SetPointError(j, hw[j], errs[name][j])
            style_graph(gr, k)
            gr.Draw("P same"); _KEEP.append(gr)
            handles[key] = gr

        pad.RedrawAxis()

    items = [(handles[key], "Schilling SDME fit" + model_suffix(key), "pe") for key in data]
    draw_bottom_info_pad(info_pad, f"K*(892) SDMEs vs {AXIS_TITLE}", items, info_notes(info))

    c.Update(); c.Print(out_path); _KEEP.append(c)
    return c


# -----------------------------------------------------------------------------
# Parity asymmetry plot vs cosTheta
# -----------------------------------------------------------------------------
def parity_asym_plot(series, info, out_path, xmin=-1.0, xmax=1.0):
    outdir = os.path.dirname(out_path)
    if outdir:
        os.makedirs(outdir, exist_ok=True)
    ROOT.gStyle.SetEndErrorSize(5)

    c, pad, info_pad = make_canvas_with_bottompad("c_parity_cos", 1100, 1100, info_frac=0.24)
    pad.SetLeftMargin(0.15); pad.SetRightMargin(0.05)
    pad.SetBottomMargin(0.12); pad.SetTopMargin(0.03)
    pad.cd()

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

    items = []
    for k, (key, bins) in enumerate(series.items()):
        gr = ROOT.TGraphErrors(len(bins))
        for j, (p, lo, hi) in enumerate(bins):
            P, E = read_parity_asym_from_fit(p["path"])
            gr.SetPoint(j, 0.5 * (lo + hi) + nudge(k), P)
            gr.SetPointError(j, 0.5 * (hi - lo), E)
        style_graph(gr, k)
        gr.Draw("P same"); _KEEP.append(gr)
        items.append((gr, "Schilling SDME fit" + model_suffix(key), "pe"))

    pad.RedrawAxis()
    draw_bottom_info_pad(info_pad, f"Parity asymmetry P_{{#sigma}} vs {AXIS_TITLE}",
                         items, info_notes(info))

    c.Update(); c.Print(out_path); _KEEP.append(c)
    return c


# -----------------------------------------------------------------------------
# Main
# -----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Plot K*(892) SDMEs (or P_sigma) vs cos(theta_K*) from AmpTools .fit files.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Example:\n"
               "  python plot_sdme_vs_cos.py fits/K892_M080100/fit_TwoPiAngles_allPol_*cosTheta_t0110_*\n"
               "  python plot_sdme_vs_cos.py <folders> --parity")
    ap.add_argument("fit_dir", nargs="+",
                    help="One or more fit folders (one cosTheta window each). Folders of "
                         "different models (noBW / BW / BW+Bern) are drawn as separate series.")
    ap.add_argument("-o", "--output", default=None,
                    help="Output PDF. Default: plots_sdmeResults/<sdmeVsCos|parityVsCos>_"
                         "<mass>_<t>_<model>_<cos>_<stamp>.pdf")
    ap.add_argument("--parity", action="store_true",
                    help="Plot the parity asymmetry P_sigma instead of the 9 SDMEs.")
    ap.add_argument("--recursive", action="store_true",
                    help="Search sub-folders for .fit files as well.")
    ap.add_argument("--xmin", type=float, default=-1.0, help="X-axis min (cosTheta).")
    ap.add_argument("--xmax", type=float, default=1.0, help="X-axis max (cosTheta).")
    args = ap.parse_args()

    for d in args.fit_dir:
        if not os.path.isdir(d):
            sys.exit(f"ERROR: not a directory: {d}")

    load_amptools()

    fits, skipped = [], []
    for d in args.fit_dir:
        f, s = find_fits(d, recursive=args.recursive)
        fits.extend(f); skipped.extend(s)

    if skipped:
        print(f"Skipped {len(skipped)} file(s) with no cosTheta token:")
        for f in skipped:
            print(f"    {f}")
    if not fits:
        sys.exit("ERROR: no .fit files with a parseable cosTheta window were found.")

    series = group_series(fits)
    info = common_info(series)

    for key, bins in series.items():
        print(f"Series 'Schilling{model_suffix(key).replace('#times', 'x') or ' (no BW)'}': "
              f"{len(bins)} cosTheta bin(s)")
        for p, lo, hi in bins:
            print(f"    cosTheta = {lo:+.2f}..{hi:+.2f}   {os.path.basename(os.path.dirname(p['path']))}")
    print(f"Labels    : {info['mass_tag']}  -t = {info['t']}  "
          f"cosTheta = {info['clo']:+.2f}..{info['chi']:+.2f}")

    if args.output is None:
        args.output = auto_output_name(info, parity=args.parity)

    if args.parity:
        parity_asym_plot(series, info, args.output, xmin=args.xmin, xmax=args.xmax)
    else:
        sdme_vs_cos_plots(series, info, args.output, xmin=args.xmin, xmax=args.xmax)
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()