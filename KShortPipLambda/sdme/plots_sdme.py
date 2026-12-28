import os
import re
import time
from dataclasses import dataclass
import argparse
import ROOT

ROOT.gROOT.SetBatch(True)

from pyamptools import atiSetup
atiSetup.setup(globals(), use_fsroot=True)

parser = argparse.ArgumentParser(
    prog="plots_sdme.py",
    description="SDME fit plots for ONE outputTree folder. For normal use run the wrapper makePlots_sdme, "
                "which handles wildcards, the container and parallel jobs.",
    epilog="""\
Normal usage (wrapper, works from any directory):
  makePlots_sdme <outputTree_folder> [<outputTree_folder> ...]     (wildcards OK)

  makePlots_sdme 'fit_*bkgBernstein*'           # from .../sdme/outputTrees/K892_M064118
  makePlots_sdme /work/halld/home/dbarton/gluex/KShortPipLambda/sdme/outputTrees/K892_M064118/fit_TwoPiAngles_allPol_BW_t0103_20261020_121824
  JOBS=1 makePlots_sdme 'fit_*'                 # run sequentially

Output: plots/sdme_<tag>_<stamp>.pdf under the sdme folder (run  makePlots_sdme -h  for details).

Direct usage (inside the container, one folder at a time):
  python3 plots_sdme.py <outputTree_folder>

The path must look like  .../K892_M0xxyyy/fit_TwoPiAngles_allPol[_BW][_bkgBernstein]_tAABB_YYYYMMDD_HHMMSS
(or be the KsPipLamb_ALL.root inside such a folder).
""",
    formatter_class=argparse.RawDescriptionHelpFormatter,
)
parser.add_argument("path", help="outputTree fit folder (contains KsPipLamb_ALL.root) or the ROOT file itself")
_args = parser.parse_args()
FND = _args.path

ROOT_FILENAME = "KsPipLamb_ALL.root"   # appended if FND is a folder
T_SCALE = 0.1  # Do not edit.  This converts"0103" -> 0.1 - 0.3 GeV^2

# -----------------------------
# Config parsed from the path
# -----------------------------
@dataclass
class Config:
    root_file: str
    fit_dir: str
    m_lo: float
    m_hi: float
    t_lo: float
    t_hi: float
    has_bw: bool
    has_bkg: bool
    stamp: str
    c_lo: float = None
    c_hi: float = None
    c_tag: str = ""


def parse_config(path):
    if os.path.isdir(path):
        path = os.path.join(path, ROOT_FILENAME)
    fit_dir = os.path.basename(os.path.dirname(path))
    m  = re.search(r"K892_M(\d{3})(\d{3})", path)
    t  = re.search(r"_t(\d{2})(\d{2})_", fit_dir)
    s  = re.search(r"(\d{8}_\d{6})$", fit_dir)
    cw = re.search(r"_([pn])(\d{3})([pn])(\d{3})_", fit_dir)   # e.g. p075p100 -> +0.75..+1.00, n025p000 -> -0.25..0.00
    if not (m and t):
        raise ValueError(f"Cannot parse mass window / t-bin from: {path}")
    return Config(
        root_file=path,
        fit_dir=fit_dir,
        m_lo=int(m[1]) / 100,
        m_hi=int(m[2]) / 100,
        t_lo=int(t[1]) * T_SCALE,
        t_hi=int(t[2]) * T_SCALE,
        has_bw=("_BW_" in fit_dir),
        has_bkg=("bkg" in fit_dir.lower()),
        stamp=s[1] if s else "",
        c_lo=(-1 if cw[1] == "n" else 1) * int(cw[2]) / 100 if cw else None,
        c_hi=(-1 if cw[3] == "n" else 1) * int(cw[4]) / 100 if cw else None,
        c_tag=f"_cos{cw[1]}{cw[2]}{cw[3]}{cw[4]}" if cw else "",
    )


CFG = parse_config(FND)

TAG = (f"{'BW' if CFG.has_bw else 'noBW'}_{'bernBkg' if CFG.has_bkg else 'noBernBkg'}"
       f"_M{CFG.m_lo:.2f}-{CFG.m_hi:.2f}_t{CFG.t_lo:g}-{CFG.t_hi:g}{CFG.c_tag}")
allPlots = f"plots/sdme_{TAG}_{CFG.stamp}.pdf"

t_bin = f"#bf{{-t = ({CFG.t_lo:g} - {CFG.t_hi:g}) GeV^{{2}}}}"   # label for plots

# Keep ROOT objects alive
_KEEP = []


def keep(*objs):
    _KEEP.extend(objs)


# -----------------------------
# Label helpers (the only place model text lives)
# -----------------------------
def mass_label():
    return f"M(Ks#pi^{{+}}) window = {CFG.m_lo:.2f} - {CFG.m_hi:.2f} GeV/c^{{2}}"


def sub_label():
    return "Data = data #minus Sidebands (Ks, #Lambda, accidental #gamma)"


def fit_label():
    return "Total fit = accepted MC weighted by fit" + (" + Bern Poly" if CFG.has_bkg else "")


def model_label():
    sig = "BW #times SDME" if CFG.has_bw else "SDME only"
    return f"Model: {sig}" + (" + Bernstein Poly (Bern Poly)" if CFG.has_bkg else "")

def window_label():
    if CFG.c_lo is None:
        return None
    return f"cos#theta_{{K*}} = ({CFG.c_lo:.2f} #minus {CFG.c_hi:.2f})"

def info_notes():
    w = window_label()
    first = t_bin + (f",  {w}" if w else "")
    return [first, mass_label(), "Data = data #minus Sidebands (Ks, #Lambda, accidental #gamma)", fit_label(), model_label()]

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
def get_hist_or_raise(root_file, name):
    h = root_file.Get(name)
    if not h:
        raise RuntimeError(f"Histogram '{name}' not found in {CFG.root_file}")
    h = h.Clone(name)
    h.SetDirectory(0)
    return h


def get_hist_optional(root_file, name):
    return get_hist_or_raise(root_file, name) if root_file.Get(name) else None


def load_histograms(filename):
    f = ROOT.TFile.Open(filename)
    if not f or f.IsZombie():
        raise RuntimeError(f"Could not open ROOT file: {filename}")

    hist = {}
    for key in ("cosTheta", "phi", "Phi", "psi", "MKpi"):
        hist[f"{key}dat"]      = get_hist_or_raise(f, f"{key}dat")
        hist[f"{key}acc_sdme"] = get_hist_or_raise(f, f"{key}acc_sdme")
        hist[f"{key}bkg_sdme"] = get_hist_or_raise(f, f"{key}bkg_sdme")
        # no-background fits may not write these
        hist[f"{key}acc_bernBkg"] = get_hist_optional(f, f"{key}acc_bernBkg")

    f.Close()

    if CFG.has_bkg and hist["MKpiacc_bernBkg"] is None:
        raise RuntimeError("Path says the fit has a background, but *_bernBkg histograms are missing")
    return hist


# -----------------------------
# Small helpers
# -----------------------------
def ensure_plot_dir(pdf_path):
    outdir = os.path.dirname(pdf_path)
    if outdir:
        os.makedirs(outdir, exist_ok=True)


def make_canvas_with_bottompad(
    name,
    width=1000,
    height=1100,
    info_frac=0.22,
    left_margin=0.18,
    right_margin=0.06,
    top_margin=0.08,
    bottom_margin_plot=0.18,
    top_margin_info=0.02,
    bottom_margin_info=0.20,
):
    """Plot pad on top, info pad on bottom (info_frac = fractional height of info pad)."""
    c = ROOT.TCanvas(name, name, width, height)

    pad_plot = ROOT.TPad(f"{name}_plot", f"{name}_plot", 0.00, info_frac, 1.00, 1.00)
    pad_plot.SetFillColor(0)
    pad_plot.SetBorderMode(0)
    pad_plot.SetLeftMargin(left_margin)
    pad_plot.SetRightMargin(right_margin)
    pad_plot.SetTopMargin(top_margin)
    pad_plot.SetBottomMargin(bottom_margin_plot)
    pad_plot.Draw()

    pad_info = ROOT.TPad(f"{name}_info", f"{name}_info", 0.00, 0.00, 1.00, info_frac)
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
    """
    legend_items: list of (obj, text, drawopt)
    notes: list of strings (up to 5 lines fit)
    """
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
        leg.SetTextSize(0.16)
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
        n = len(notes)
        if n <= 4:
            step, size = 0.17, 0.12
        else:                       # squeeze 5+ lines into the pad
            step, size = 0.60 / (n - 1), 0.10
        y = 0.73
        for note in notes:
            t = ROOT.TLatex()
            t.SetNDC(True)
            t.SetTextFont(42)
            t.SetTextSize(size)
            t.SetTextAlign(13)
            t.DrawLatex(0.06, y, note)
            keep(t)
            y -= step

    info_pad.Modified()
    info_pad.Update()


def open_pdf(canvas, pdf_path):
    canvas.Print(f"{pdf_path}(")


def add_pdf_page(canvas, pdf_path):
    canvas.Print(pdf_path)


def close_pdf(canvas, pdf_path):
    canvas.Print(f"{pdf_path})")


def bkg_total(h_sidebands, h_bern, name):
    """3D sidebands, plus Bernstein if the model has one."""
    h = h_sidebands.Clone(name)
    if CFG.has_bkg and h_bern is not None:
        h.Add(h_bern)
    return h


# -----------------------------
# Angular plots (cosTheta, phi, Phi, psi)
# -----------------------------
def angular_plot(hist, pdf_path, key, xtitle, label_text, name, yunit="", first=False):
    h_data  = hist[f"{key}dat"].Clone(f"h_{name}_data")
    h_3D_SB = hist[f"{key}bkg_sdme"].Clone(f"h_{name}_3D_SB")
    h_accmc = hist[f"{key}acc_sdme"].Clone(f"h_{name}_acc")
    h_bern  = hist[f"{key}acc_bernBkg"]         # None for no-background fits

    c, pad_plot, pad_info = make_canvas_with_bottompad(f"c_{name}", info_frac=0.22)
    pad_plot.cd()

    # Data with 3D sideband accidentals subtracted
    h_data_minus_3D_SB = h_data.Clone(f"h_{name}_data_minus3DSB")
    h_data_minus_3D_SB.Sumw2()
    h_data_minus_3D_SB.Add(h_3D_SB, -1)
    if key == "phi":
        for tag, h in (("raw data", h_data), ("sidebands", h_3D_SB), ("subtracted", h_data_minus_3D_SB), ("accepted MC", h_accmc)):
            n = h.GetNbinsX()
            neg = sum(h.GetBinContent(i) for i in range(1, n//2 + 1))
            pos = sum(h.GetBinContent(i) for i in range(n//2 + 1, n + 1))
            err = sum(h.GetBinError(i)**2 for i in range(1, n + 1))**0.5
            if pos + neg != 0:
                print(f"phi asymmetry ({tag}): {(pos-neg)/(pos+neg):+.3f} +- {err/(pos+neg):.3f}")
    h_data_minus_3D_SB.SetLineColor(ROOT.kBlack)
    h_data_minus_3D_SB.SetMarkerStyle(20)
    h_data_minus_3D_SB.SetMarkerSize(0.8)

    # Total fit = signal MC (+ Bernstein if the model has one)
    h_totalFit = h_accmc.Clone(f"h_{name}_totalFit")
    h_bern_only = None
    if CFG.has_bkg and h_bern is not None:
        h_bern_only = h_bern.Clone(f"h_{name}_bern_only")
        h_bern_only.SetLineColor(ROOT.kViolet - 3)
        h_bern_only.SetFillColorAlpha(ROOT.kViolet - 2, 0.50)
        h_bern_only.SetFillStyle(1001)
        h_totalFit.Add(h_bern_only)

    h_totalFit.SetLineColor(ROOT.kBlue - 3)
    h_totalFit.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h_totalFit.SetFillStyle(1001)
    h_totalFit.SetTitle("")
    h_totalFit.SetXTitle(xtitle)
    h_totalFit.SetYTitle(f"Candidates / {h_totalFit.GetBinWidth(1):.3g}{yunit}")
    h_totalFit.SetMinimum(0)

    ymax = max(h_totalFit.GetMaximum(), h_data_minus_3D_SB.GetMaximum())
    h_totalFit.SetMaximum(1.15 * ymax)
    h_totalFit.Draw("hist E")
    h_data_minus_3D_SB.Draw("pE same")
    if h_bern_only is not None:
        h_bern_only.Draw("hist E same")

    legend_items = [
        (h_data_minus_3D_SB, f"Data (Int: {h_data_minus_3D_SB.Integral():.0f})", "pE"),
        (h_totalFit,         f"Total fit (Int: {h_totalFit.Integral():.0f})",    "f"),
    ]
    if h_bern_only is not None:
        legend_items.append((h_bern_only, f"Bern Poly (Int: {h_bern_only.Integral():.0f})", "f"))

    draw_bottom_info_pad(
        pad_info,
        label_text=label_text,
        legend_items=legend_items,
        notes=info_notes(),
    )

    (open_pdf if first else add_pdf_page)(c, pdf_path)


# -----------------------------
# Mass plot
# -----------------------------
def MKpi_plots(hist, pdf_path):
    h_data = hist["MKpidat"].Clone("h_MKpi_data")
    h_3D_SB   = hist["MKpibkg_sdme"].Clone("h_MKpi_3D_SB")
    h_accmc  = hist["MKpiacc_sdme"].Clone("h_MKpi_acc")
    h_bern = hist["MKpiacc_bernBkg"]            # None for no-background fits

    c, pad_plot, pad_info = make_canvas_with_bottompad("c_MKpi", info_frac=0.22)
    pad_plot.cd()

    # Data with 3D sideband accidentals subtracted
    h_data_minus_3D_SB = h_data.Clone("h_MKpi_data_minus3DSB")
    h_data_minus_3D_SB.Sumw2()
    h_data_minus_3D_SB.Add(h_3D_SB, -1)
    h_data_minus_3D_SB.SetLineColor(ROOT.kBlack)
    h_data_minus_3D_SB.SetMarkerStyle(20)
    h_data_minus_3D_SB.SetMarkerSize(0.8)

    # Total fit = signal MC (+ Bernstein if the model has one)
    h_totalFit = h_accmc.Clone("h_MKpi_totalFit")
    h_bern_only = None
    if CFG.has_bkg and h_bern is not None:
        h_bern_only = h_bern.Clone("h_MKpi_bern_only")
        h_bern_only.SetLineColor(ROOT.kViolet - 3)
        h_bern_only.SetFillColorAlpha(ROOT.kViolet - 2, 0.50)
        h_bern_only.SetFillStyle(1001)
        h_totalFit.Add(h_bern_only)

    h_totalFit.SetLineColor(ROOT.kBlue - 3)
    h_totalFit.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h_totalFit.SetFillStyle(1001)
    h_totalFit.SetTitle("")
    h_totalFit.SetXTitle("M(Ks #pi^{+}) [GeV/c^{2}]")
    h_totalFit.SetYTitle(f"Candidates / {h_totalFit.GetBinWidth(1) * 1000:.0f} MeV")
    h_totalFit.SetMinimum(0)

    ymax = max(h_totalFit.GetMaximum(), h_data_minus_3D_SB.GetMaximum())
    h_totalFit.SetMaximum(1.15 * ymax)
    h_totalFit.Draw("hist E")
    h_data_minus_3D_SB.Draw("pE same")
    if h_bern_only is not None:
        h_bern_only.Draw("hist E same")

    legend_items = [
        (h_data_minus_3D_SB,      f"Data (Int: {h_data_minus_3D_SB.Integral():.0f})",           "pE"),
        (h_totalFit, f"Total fit (Int: {h_totalFit.Integral():.0f})", "f"),
    ]
    if h_bern_only is not None:
        legend_items.append((h_bern_only, f"Bern Poly (Int: {h_bern_only.Integral():.0f})", "f"))

    draw_bottom_info_pad(
        pad_info,
        label_text="M(Ks #pi^{+}) SDME fit",
        legend_items=legend_items,
        notes=info_notes(),
    )

    keep(c)
    close_pdf(c, pdf_path)


# -----------------------------
# Main
# -----------------------------
def main():
    start_time = time.time()

    print(f"Input : {CFG.root_file}")
    print(f"Model : {model_label()}  |  M = {CFG.m_lo:.2f}-{CFG.m_hi:.2f}  |  "
          f"t = {CFG.t_lo:g}-{CFG.t_hi:g}")
    if CFG.c_lo is not None:
        print(f"Window: cos(theta) = {CFG.c_lo:.2f} - {CFG.c_hi:.2f}")
    print(f"Output: {allPlots}")

    ensure_plot_dir(allPlots)
    gluex_style()
    setup()
    hist = load_histograms(CFG.root_file)

    angular_plot(hist, allPlots, "cosTheta", "cos#theta_{K_{s}} (Helicity frame)",
                 "Not acceptance-corrected", "cos", first=True)
    angular_plot(hist, allPlots, "phi", "#phi_{K_{s}} (rad) (Helicity frame)",
                 "Azimuthal angle of Ks", "phi", yunit=" rad")
    angular_plot(hist, allPlots, "Phi", "#Phi_{K_{s}} (rad) (Helicity frame)",
                 "Polarization angle of Ks", "bigPhi", yunit=" rad")
    angular_plot(hist, allPlots, "psi", "(#phi - #Phi)_{Ks} (rad) (Helicity frame)",
                 "azimuthal - pol. angle", "psi", yunit=" rad")
    MKpi_plots(hist, allPlots)

    print(f"Time to run: {time.time() - start_time:.1f} seconds")


if __name__ == "__main__":
    main()