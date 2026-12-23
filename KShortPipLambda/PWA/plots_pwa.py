import os
import glob
import re
import time
from dataclasses import dataclass
import argparse
import ROOT

ROOT.gROOT.SetBatch(True)

from pyamptools import atiSetup
atiSetup.setup(globals(), use_fsroot=True)

parser = argparse.ArgumentParser(
    prog="plots_pwa.py",
    description="PWA fit plots for ONE outputTree folder. For normal use run the wrapper makePlots_pwa, "
                "which handles wildcards, the container and parallel jobs.",
    epilog="""\
Normal usage (wrapper, works from any directory):
  makePlots_pwa <outputTree_folder> [<outputTree_folder> ...]     (wildcards OK)

  makePlots_pwa 'fit_*bkgBernstein*'            # from .../PWA/outputTrees/K892_M064118
  makePlots_pwa /work/halld/home/dbarton/gluex/KShortPipLambda/PWA/outputTrees/K892_M064118/fit_PWA_SPwave_BW_t0103_20261211_122151
  JOBS=1 makePlots_pwa 'fit_*'                  # run sequentially

Output: plots/pwa_<tag>_<stamp>.pdf under the PWA folder (run  makePlots_pwa -h  for details).

Direct usage (inside the container, one folder at a time):
  python3 plots_pwa.py <outputTree_folder> [--sdme <SDME KsPipLamb_*.root>]
""",
    formatter_class=argparse.RawDescriptionHelpFormatter,
)
parser.add_argument("path", help="outputTree fit folder (contains KsPipLamb_ALL.root) or the ROOT file itself")
parser.add_argument("--sdme", default="", help="optional SDME KsPipLamb_*.root for the Phi comparison printout")
_args = parser.parse_args()
FND = _args.path
SDME_FND = _args.sdme

T_SCALE = 0.1   # folder tag t0103 -> 0.1 - 0.3 GeV^2


# -----------------------------
# Config parsed from the path
# -----------------------------
@dataclass
class Config:
    root_file: str
    fit_dir: str
    mlo: float
    mhi: float
    tlo: float
    thi: float
    stamp: str
    has_bw: bool
    has_bkg: bool
    has_swave: bool
    tag: str
    c_lo: float = None
    c_hi: float = None
    c_tag: str = ""


def parse_config(path):
    path = os.path.abspath(path)
    root_file = path if path.endswith(".root") else os.path.join(path, "KsPipLamb_ALL.root")
    fit_dir = os.path.dirname(root_file)
    name = os.path.basename(fit_dir)

    m = re.search(r"K892_M(\d{3})(\d{3})", path)
    t = re.search(r"_t(\d{2})(\d{2})_", name)
    s = re.search(r"(\d{8}_\d{6})$", name)
    if not (m and t):
        raise RuntimeError(f"Cannot parse mass window / t-bin from: {path}")
    cw = re.search(r"_([pn])(\d{3})([pn])(\d{3})_", name)   # optional cos(theta) window, e.g. p075p100

    mlo, mhi = int(m.group(1)) / 100.0, int(m.group(2)) / 100.0
    tlo, thi = int(t.group(1)) * T_SCALE, int(t.group(2)) * T_SCALE
    stamp = s.group(1) if s else "nostamp"

    has_bw    = "_BW_" in name
    has_bkg   = "bkg" in name.lower()
    has_swave = not re.search(r"onlyP|noS", name)

    c_lo = (-1 if cw[1] == "n" else 1) * int(cw[2]) / 100 if cw else None
    c_hi = (-1 if cw[3] == "n" else 1) * int(cw[4]) / 100 if cw else None
    c_tag = f"_cos{cw[1]}{cw[2]}{cw[3]}{cw[4]}" if cw else ""

    tag = (f"M{m.group(1)}{m.group(2)}_t{t.group(1)}{t.group(2)}"
           f"_{'BW' if has_bw else 'noBW'}"
           f"_{'bern' if has_bkg else 'nobern'}"
           f"_{'SP' if has_swave else 'Ponly'}{c_tag}")
    return Config(root_file, fit_dir, mlo, mhi, tlo, thi, stamp, has_bw, has_bkg, has_swave, tag,
                  c_lo, c_hi, c_tag)


CFG = parse_config(FND)
allPlots = f"plots/pwa_{CFG.tag}_{CFG.stamp}.pdf"
t_bin = f"#bf{{#minust = ({CFG.tlo:.1f} #minus {CFG.thi:.1f}) GeV^{{2}}}}"


def mass_label():
    return f"M(Ks #pi^{{+}}) = ({CFG.mlo:.2f} #minus {CFG.mhi:.2f}) GeV/c^{{2}}"


def model_label():
    waves = "S_{wave} + P_{wave}" if CFG.has_swave else "P only"
    bw = "#timesBW" if CFG.has_bw else " (no BW)"
    bkg = " + Bernstein Poly" if CFG.has_bkg else ""
    return f"Model: {waves}{bw}{bkg}"

def window_label():
    if CFG.c_lo is None:
        return None
    return f"cos#theta_{{K*}} = ({CFG.c_lo:.2f} #minus {CFG.c_hi:.2f})"


# Keep ROOT objects alive
_KEEP = []

def keep(*objs):
    _KEEP.extend(objs)


# -----------------------------
# Style / setup
# -----------------------------
def gluex_style():
    style = ROOT.TStyle("GlueX", "Default GlueX Style")
    style.SetCanvasBorderMode(0)
    style.SetPadBorderMode(0)
    style.SetPadColor(0)
    style.SetCanvasColor(0)
    style.SetTitleColor(0)
    style.SetStatColor(0)
    style.SetCanvasDefW(900)
    style.SetCanvasDefH(800)
    style.SetPadBottomMargin(0.16)
    style.SetPadLeftMargin(0.16)
    style.SetPadTopMargin(0.05)
    style.SetPadRightMargin(0.06)
    style.SetStripDecimals(0)
    style.SetLabelSize(0.045, "xyz")
    style.SetTitleSize(0.055, "xyz")
    style.SetTitleFont(42, "xyz")
    style.SetLabelFont(42, "xyz")
    style.SetTitleOffset(1.25, "y")
    style.SetTitleOffset(1.05, "x")
    style.SetOptStat(0)
    style.SetOptTitle(0)
    style.SetHistLineWidth(2)
    style.SetHistFillColor(920)
    style.SetPalette(ROOT.kViridis)
    ROOT.gROOT.SetStyle("GlueX")
    ROOT.gROOT.ForceStyle()


def setup():
    if ROOT.FSModeCollection.modeVector().size() != 0:
        return
    ROOT.FSModeCollection.addModeInfo("100000000_1100").addCategory("m100000000_1100")


# -----------------------------
# Histogram loading
# -----------------------------
BASES = ["CosThetaM2_hel", "PhiM2_hel", "BigPhi_hel", "BigPhiOffset_hel",
         "PhiMinusBigPhiM2_hel", "hMass23"]

def _get(f, name, required=True):
    h = f.Get(name)
    if not h:
        if required:
            raise RuntimeError(f"Histogram '{name}' not found in {CFG.root_file}")
        return None
    h = h.Clone(name)
    h.SetDirectory(0)
    return h


def load_histograms(filename):
    f = ROOT.TFile.Open(filename)
    if not f or f.IsZombie():
        raise RuntimeError(f"Could not open ROOT file: {filename}")

    suffixes = ["dat", "acc_All_Full", "bkg", "acc_1P_BothRefl"]
    for m in ("+1", "+0", "-1"):
        suffixes += [f"acc_1P{m}p_BothRefl", f"acc_1P{m}n_BothRefl"]
    if CFG.has_swave:
        suffixes.append("acc_0S_BothRefl")

    hist = {}
    for base in BASES:
        for suf in suffixes:
            hist[f"{base}_{suf}"] = _get(f, f"{base}_{suf}")
        hist[f"{base}_bern"] = (_get(f, f"{base}_acc_bernsteinBkg_noRefl", required=False)
                                if CFG.has_bkg else None)
    f.Close()
    return hist

# -----------------------------
# Fit yields +/- errors from the .fit file (FitResults::intensity, full covariance)
# -----------------------------
YIELDS = {}   # key (same keys as get_set) -> (yield, error); filled in main()

WAVE_TESTS = {                       # test on the amplitude name (last '::' field)
    "acc":  lambda a: True,                      # all amplitudes = total fit
    "S":    lambda a: a.startswith("0S"),
    "P":    lambda a: a.startswith("1P"),
    "Pp1":  lambda a: a.startswith("1P+1"),      # 1P+1p and 1P+1n
    "P0":   lambda a: a.startswith("1P+0"),
    "Pm1":  lambda a: a.startswith("1P-1"),
    "bern": lambda a: a.startswith("bernsteinBkg"),
}


def load_fit_yields(fit_dir):
    """Accepted yields with errors, from the .fit in the matching PWA/fits/<folder>."""
    d = fit_dir.replace("/outputTrees/", "/fits/")
    fits = sorted(glob.glob(os.path.join(d, "*.fit")))
    frs = [(ROOT.FitResults(f), f) for f in fits]
    frs = [(fr, f) for fr, f in frs
           if fr.valid() and fr.lastMinuitCommandStatus() == 0 and fr.eMatrixStatus() == 3]
    if not frs:
        print(f"WARNING: no valid .fit in {d} -- legends show histogram integrals")
        return {}
    fr, fpath = min(frs, key=lambda x: x[0].likelihood())   # best of any restarts
    print(f"Fit file  : {fpath}")
    amps = [str(a) for a in fr.ampList()]
    out = {}
    for key, test in WAVE_TESTS.items():
        sel = [a for a in amps if test(a.split("::")[-1])]
        if sel:
            v = fr.intensity(ROOT.std.vector('string')(sel), False)   # False = accepted yield
            out[key] = (v.first, v.second)
    return out


def legend_text(key, text, h):
    if key in YIELDS:
        v, e = YIELDS[key]
        if CFG.has_bkg and key in ("acc", "bern"):   # intensity() error unreliable here
            return f"{text} ({v:.0f})"
        return f"{text} ({v:.0f} #pm {e:.0f})"
    return f"{text} (Int: {h.Integral():.0f})"

# -----------------------------
# Layout helpers
# -----------------------------
def ensure_plot_dir(pdf_path):
    outdir = os.path.dirname(pdf_path)
    if outdir:
        os.makedirs(outdir, exist_ok=True)


def make_canvas_with_bottompad(name, width=1000, height=1100, info_frac=0.22,
                               left_margin=0.18, right_margin=0.06, top_margin=0.08,
                               bottom_margin_plot=0.18, top_margin_info=0.02,
                               bottom_margin_info=0.20):
    c = ROOT.TCanvas(name, name, width, height)

    pad_plot = ROOT.TPad(f"{name}_plot", f"{name}_plot", 0.0, info_frac, 1.0, 1.0)
    pad_plot.SetFillColor(0)
    pad_plot.SetBorderMode(0)
    pad_plot.SetLeftMargin(left_margin)
    pad_plot.SetRightMargin(right_margin)
    pad_plot.SetTopMargin(top_margin)
    pad_plot.SetBottomMargin(bottom_margin_plot)
    pad_plot.Draw()

    pad_info = ROOT.TPad(f"{name}_info", f"{name}_info", 0.0, 0.0, 1.0, info_frac)
    pad_info.SetFillColor(0)
    pad_info.SetBorderMode(0)
    pad_info.SetLeftMargin(left_margin)
    pad_info.SetRightMargin(right_margin)
    pad_info.SetTopMargin(top_margin_info)
    pad_info.SetBottomMargin(bottom_margin_info)
    pad_info.Draw()

    keep(c, pad_plot, pad_info)
    return c, pad_plot, pad_info


def draw_bottom_info_pad(info_pad, label_text, legend_items=None, notes=None):
    info_pad.cd()
    info_pad.Clear()

    line = ROOT.TLine(0.0, 0.98, 1.0, 0.98)
    line.SetNDC(True)
    line.SetLineColor(ROOT.kGray + 1)
    line.Draw()
    keep(line)

    if legend_items:
        leg = ROOT.TLegend(0.58, 0.18, 0.90, 0.86)
        leg.SetBorderSize(0)
        leg.SetFillStyle(0)
        leg.SetTextSize(0.10 if len(legend_items) <= 8 else 0.085)
        for obj, text, opt in legend_items:
            leg.AddEntry(obj, text, opt)
        leg.Draw()
        keep(leg)

    tex = ROOT.TLatex()
    tex.SetNDC(True)
    tex.SetTextFont(42)
    tex.SetTextAlign(13)
    tex.SetTextSize(0.18)
    tex.DrawLatex(0.06, 0.92, f"#bf{{{label_text}}}")
    keep(tex)

    if notes:
        y = 0.63
        step = min(0.13, 0.60 / max(len(notes), 1))
        for note in notes:
            t = ROOT.TLatex()
            t.SetNDC(True)
            t.SetTextFont(42)
            t.SetTextSize(0.12)
            t.SetTextAlign(11)
            # t.DrawLatex(0.06, y, note)
            t.DrawLatex(0.06, y, note + "#color[0]{^{2}}")
            keep(t)
            y -= step

    info_pad.Modified()
    info_pad.Update()


def integral_between(hist, xmin, xmax):
    ax = hist.GetXaxis()
    return hist.Integral(ax.FindBin(xmin), ax.FindBin(xmax))


def open_pdf(canvas, pdf_path):
    canvas.Print(f"{pdf_path}(")


def add_pdf_page(canvas, pdf_path):
    canvas.Print(pdf_path)


def close_pdf(canvas, pdf_path):
    canvas.Print(f"{pdf_path})")


# -----------------------------
# Generic plot sets
# -----------------------------
def get_set(hist, base, name):
    """Clone everything needed for one variable, with unique ROOT names."""
    g = lambda suf: hist[f"{base}_{suf}"].Clone(f"h_{name}_{suf}")
    def wave(m):
        """m-wave summed over both reflectivity amplitudes (1P<m>p + 1P<m>n)."""
        h = g(f"acc_1P{m}p_BothRefl")
        h.Add(hist[f"{base}_acc_1P{m}n_BothRefl"])
        return h
    d = {
        "data":   g("dat"),
        "acc":    g("acc_All_Full"),
        "bkg":    g("bkg"),
        "Pp1":    wave("+1"),
        "P0":     wave("+0"),
        "Pm1":    wave("-1"),
        "P":      g("acc_1P_BothRefl"),
        "S":      g("acc_0S_BothRefl") if CFG.has_swave else None,
        "bern":   None,
    }
    hb = hist.get(f"{base}_bern")
    if hb is not None:
        d["bern"] = hb.Clone(f"h_{name}_bern")
    return d


def style_waves(d):
    d["bkg"].SetLineColor(ROOT.kRed - 3)
    d["bkg"].SetFillColorAlpha(ROOT.kRed - 4, 0.60)
    d["bkg"].SetFillStyle(1001)

    if d["S"] is not None:
        d["S"].SetLineColor(ROOT.kBlack)
    d["Pp1"].SetLineColor(ROOT.kRed + 1)
    d["P0"].SetLineColor(ROOT.kOrange + 7)
    d["Pm1"].SetLineColor(ROOT.kMagenta + 1)
    d["P"].SetLineColor(ROOT.kBlue + 1)
    # d["P"].SetLineStyle(1)


    for h in wave_list(d):
        h.SetLineWidth(1)
        h.SetMarkerColor(h.GetLineColor())
        h.SetMarkerStyle(20)
        h.SetMarkerSize(0.5)

    if d["bern"] is not None:
        d["bern"].SetLineColor(ROOT.kCyan + 2)
        d["bern"].SetLineWidth(2)
        d["bern"].SetLineStyle(2)

    d["data"].SetLineColor(ROOT.kBlack)
    d["data"].SetLineWidth(2)


def wave_list(d):
    return [h for h in (d["S"], d["Pp1"], d["P0"], d["Pm1"], d["P"]) if h is not None]


def wave_legend(d):
    items = []
    if d["S"] is not None:
        items.append((d["S"], "0S wave", "l"))
    items += [(d["Pp1"], "P+1 wave", "l"), (d["P0"], "P0 wave", "l"),
              (d["Pm1"], "P-1 wave", "l"), (d["P"], "All P waves", "l")]
    if d["bern"] is not None:
        items.append((d["bern"], "Bernstein Poly", "l"))
    return items


def draw_waves(d):
    for key in ("S", "Pp1", "P0", "Pm1", "P"):
        h = d[key]
        if h is not None:
            h.Draw("hist same")    # line
            # h.Draw("P same")       # dots on top


def common_notes(extra):
    return [f"{t_bin}   {mass_label()}",
            model_label(),
            "All pol (0,45,90,135); sp18, fa18, sp20",
            extra]


def build_fit_and_data(d, name):
    """Data minus 3D sidebands; total fit = acc_All_Full (already includes the Bernstein)."""
    h_data = d["data"].Clone(f"h_{name}_data_minus3DSB")
    h_data.Sumw2()
    h_data.Add(d["bkg"], -1)
    h_data.SetLineColor(ROOT.kBlack)
    h_data.SetMarkerStyle(20)
    h_data.SetMarkerSize(0.8)

    h_total = d["acc"].Clone(f"h_{name}_totalFit")
    if d["bern"] is not None:
        d["bern"].SetLineColor(ROOT.kViolet - 3)
        d["bern"].SetFillColorAlpha(ROOT.kViolet - 2, 0.50)
        d["bern"].SetFillStyle(1001)
        d["bern"].SetLineStyle(1)
    h_total.SetLineColor(ROOT.kBlue - 3)
    h_total.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h_total.SetFillStyle(1001)
    h_total.SetTitle("")
    return h_data, h_total


def draw_fit_page(d, name, xtitle, ytitle, label, pdf_path, first=False, last=False, xrange=None):
    c, pad_plot, pad_info = make_canvas_with_bottompad(f"c_{name}")
    pad_plot.cd()

    h_data, h_total = build_fit_and_data(d, name)
    h_total.SetXTitle(xtitle)
    h_total.SetYTitle(ytitle)
    h_total.SetMinimum(0)
    h_total.SetMaximum(1.15 * max(h_total.GetMaximum(), h_data.GetMaximum()))

    if xrange:
        # frame clips anything outside xrange (a partial bin below the minimum is cut off)
        frame = pad_plot.DrawFrame(xrange[0], 0, xrange[1], h_total.GetMaximum())
        frame.SetXTitle(xtitle)
        frame.SetYTitle(ytitle)
        keep(frame)
        h_total.Draw("hist E same")
    else:
        h_total.Draw("hist E")
    h_data.Draw("pE same")
    if d["bern"] is not None:
        d["bern"].Draw("hist E same")
    draw_waves(d)

    waves = "S #plus P" if CFG.has_swave else "P"
    bw = " #times BW" if CFG.has_bw else ""
    legend = [(h_data, f"Data (Int: {h_data.Integral():.0f})", "pE"),
              (h_total, legend_text("acc", "Total fit (Model)", h_total), "f")]
    if d["bern"] is not None:
        legend.append((d["bern"], legend_text("bern", "Bernstein Poly", d["bern"]), "f"))
    if d["S"] is not None:
        legend.append((d["S"], legend_text("S", "0S wave", d["S"]), "l"))
    legend += [(d["Pp1"], legend_text("Pp1", "P+1 wave", d["Pp1"]), "l"),
               (d["P0"],  legend_text("P0",  "P0 wave",  d["P0"]),  "l"),
               (d["Pm1"], legend_text("Pm1", "P-1 wave", d["Pm1"]), "l"),
               (d["P"],   legend_text("P",   "All P waves", d["P"]), "l")]

    w = window_label()
    draw_bottom_info_pad(
        pad_info, label, legend,
        [f"{t_bin}",   f"{mass_label()}" + (f",  {w}" if w else ""), 
        "Data = data #minus Sidebands (Ks, #Lambda, accidental #gamma)",
        model_label(),
         ])
    keep(c)
    if first:
        open_pdf(c, pdf_path)
    elif last:
        close_pdf(c, pdf_path)
    else:
        add_pdf_page(c, pdf_path)


def angular_plots(hist, pdf_path, base, name, xtitle, yunit="", first=False, xrange=None):
    d = get_set(hist, base, name)
    style_waves(d)
    ytitle = f"Candidates / {d['data'].GetBinWidth(1):.3g}{yunit}"
    draw_fit_page(d, name, xtitle, ytitle, "Not acceptance-corrected", pdf_path, first=first, xrange=xrange)


def MKpi_plots(hist, pdf_path):
    d = get_set(hist, "hMass23", "MKpi")
    style_waves(d)
    ytitle = f"Candidates / {d['data'].GetBinWidth(1) * 1000:.0f} MeV"
    draw_fit_page(d, "MKpi", "M(Ks #pi^{+}) [GeV/c^{2}]", ytitle,
                  "M(Ks #pi^{+}) PWA fit", pdf_path, last=True)


def compare_phi_to_sdme(hist, sdme_file):
    """Print how well each PWA Phi histogram matches the SDME 'Phidat' under shifts / mirroring."""
    f = ROOT.TFile.Open(sdme_file)
    if not f or f.IsZombie():
        print(f"[compare_phi] cannot open {sdme_file}")
        return
    h_sdme = f.Get("Phidat")
    if not h_sdme:
        print("[compare_phi] 'Phidat' not found in SDME file")
        return
    n = h_sdme.GetNbinsX()
    a = [h_sdme.GetBinContent(i) for i in range(1, n + 1)]

    for key in ("BigPhi_hel_dat", "BigPhiOffset_hel_dat"):
        h = hist.get(key)
        if h is None or h.GetNbinsX() != n:
            print(f"[compare_phi] skipping {key} (missing or different binning)")
            continue
        b = [h.GetBinContent(i) for i in range(1, n + 1)]
        print(f"\n[compare_phi] SDME Phidat vs {key}   integrals: {sum(a):.0f} vs {sum(b):.0f}")
        print(f"  (1 bin = {2 * 3.14159265 / n:.3f} rad; {n // 4} bins = pi/2, {n // 2} = pi)")

        res = []
        for flip in (False, True):
            bb = b[::-1] if flip else b
            for k in range(n):
                r = bb[k:] + bb[:k]
                res.append((sum((p - q) ** 2 for p, q in zip(a, r)),
                            "mirror" if flip else "same", k))
        print("  chi2 (sum sq diff), mode, shift-in-bins  -- best 5:")
        for r in sorted(res)[:5]:
            print(f"   {r[0]:10.1f}  {r[1]:6s}  {r[2]:2d}")
    f.Close()


# -----------------------------
# Main
# -----------------------------
def main():
    start_time = time.time()

    print(f"ROOT file : {CFG.root_file}")
    print(f"Config    : {CFG.tag}  ({model_label()})")
    if CFG.c_lo is not None:
        print(f"Window    : cos(theta) = {CFG.c_lo:.2f} - {CFG.c_hi:.2f}")
    print(f"Output    : {allPlots}")

    ensure_plot_dir(allPlots)
    gluex_style()
    setup()
    hist = load_histograms(CFG.root_file)

    YIELDS.update(load_fit_yields(CFG.fit_dir))
    if YIELDS:   # cross-check: .fit yield vs histogram integral (should agree to ~1%)
        chk = get_set(hist, "hMass23", "yieldcheck")
        print("Yields    : wave        .fit yield              hist integral")
        for k, (v, e) in YIELDS.items():
            h = chk.get(k)
            hi = f"{h.Integral():10.1f}" if h is not None else "         -"
            print(f"            {k:6s} {v:10.1f} +/- {e:7.1f}   {hi}")

    if SDME_FND:
        compare_phi_to_sdme(hist, SDME_FND)

    angular_plots(hist, allPlots, "CosThetaM2_hel", "cos",
                  "cos#theta_{K_{S}} (Helicity frame)", first=True, xrange=(-1.0, 1.0))
    angular_plots(hist, allPlots, "PhiM2_hel", "phi",
                  "#phi_{K_{S}} (rad) (Helicity frame)", yunit=" rad")
    angular_plots(hist, allPlots, "BigPhi_hel", "bigPhi",
                  "#Phi_{K_{S}} (rad) (Helicity frame)", yunit=" rad")
    angular_plots(hist, allPlots, "BigPhiOffset_hel", "bigPhiOffset",
                  "#Phi_{offset} (pol. angle = 0) (rad) (Helicity frame)", yunit=" rad")
    angular_plots(hist, allPlots, "PhiMinusBigPhiM2_hel", "psi",
                  "(#phi - #Phi)_{K_{S}} (rad) (Helicity frame)", yunit=" rad")
    MKpi_plots(hist, allPlots)

    print(f"Time to run: {time.time() - start_time:.1f} seconds")


if __name__ == "__main__":
    main()