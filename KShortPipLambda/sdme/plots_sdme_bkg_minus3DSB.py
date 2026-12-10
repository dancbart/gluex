import os
import time
import ROOT

ROOT.gROOT.SetBatch(True)

from pyamptools import atiSetup
atiSetup.setup(globals(), use_fsroot=True)
allPlots = "plots/sdme_plots_bkg_minus3DSB.pdf"

# -----------------------------
# Files / globals
# -----------------------------
t_bin = "#bf{-t = (0.1 - 0.3) GeV^{2}}" # t_bin label for plots.  MUST match the t_bin used to create the ROOT file.


# testing bern bkg fit parameters for wider Kpi mass range and specific t-bins now (12/10/26)
FND = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/outputTrees/fit_TwoPiAngles_allPol_BW_bkgBernstein_t0103_20261209_213323/KsPipLamb_ALL.root"
# FND = ""
# FND = ""
# FND = ""
# FND = ""
# FND = ""

# FND = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/outputTrees/fit_TwoPiAngles_allPol_bkg_0103_20260927_211600/KsPipLamb_ALL.root"
# FND = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/outputTrees/fit_TwoPiAngles_allPol_bkg_0305_20260927_211600/KsPipLamb_ALL.root"
# FND = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/outputTrees/fit_TwoPiAngles_allPol_bkg_0507_20260927_211600/KsPipLamb_ALL.root"
# FND = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/outputTrees/fit_TwoPiAngles_allPol_bkg_0710_20260927_211600/KsPipLamb_ALL.root"
# FND = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/outputTrees/fit_TwoPiAngles_allPol_bkg_1015_20260927_211600/KsPipLamb_ALL.root"
# FND = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/outputTrees/fit_TwoPiAngles_allPol_bkg_1525_20260927_211600/KsPipLamb_ALL.root"

NT = "ntFSGlueX_MODECODE"
TREENAME = "ntFSGlueX_100000000_1100"

# Keep ROOT objects alive if needed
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
def get_hist_or_raise(root_file, name):
    h = root_file.Get(name)
    if not h:
        raise RuntimeError(f"Histogram '{name}' not found in file")
    h = h.Clone(name)
    h.SetDirectory(0)
    return h

def load_histograms(filename):
    f = ROOT.TFile.Open(filename)
    if not f or f.IsZombie():
        raise RuntimeError(f"Could not open ROOT file: {filename}")

    hist = {
        "cosThetadat":      get_hist_or_raise(f, "cosThetadat"),
        "cosThetaacc_sdme": get_hist_or_raise(f, "cosThetaacc_sdme"),
        "cosThetagen_sdme": get_hist_or_raise(f, "cosThetagen_sdme"),
        "cosThetabkg_sdme": get_hist_or_raise(f, "cosThetabkg_sdme"),
        "cosThetaacc_bernBkg": get_hist_or_raise(f, "cosThetaacc_bernBkg"),

        "phidat":      get_hist_or_raise(f, "phidat"),
        "phiacc_sdme": get_hist_or_raise(f, "phiacc_sdme"),
        "phigen_sdme": get_hist_or_raise(f, "phigen_sdme"),
        "phibkg_sdme": get_hist_or_raise(f, "phibkg_sdme"),
        "phiacc_bernBkg": get_hist_or_raise(f, "phiacc_bernBkg"),

        "Phidat":      get_hist_or_raise(f, "Phidat"),
        "Phiacc_sdme": get_hist_or_raise(f, "Phiacc_sdme"),
        "Phigen_sdme": get_hist_or_raise(f, "Phigen_sdme"),
        "Phibkg_sdme": get_hist_or_raise(f, "Phibkg_sdme"),
        "Phiacc_bernBkg": get_hist_or_raise(f, "Phiacc_bernBkg"),

        "psidat":      get_hist_or_raise(f, "psidat"),
        "psiacc_sdme": get_hist_or_raise(f, "psiacc_sdme"),
        "psigen_sdme": get_hist_or_raise(f, "psigen_sdme"),
        "psibkg_sdme": get_hist_or_raise(f, "psibkg_sdme"),
        "psiacc_bernBkg": get_hist_or_raise(f, "psiacc_bernBkg"),

        "MKpidat":         get_hist_or_raise(f, "MKpidat"),
        "MKpiacc_sdme":    get_hist_or_raise(f, "MKpiacc_sdme"),
        "MKpibkg_sdme":    get_hist_or_raise(f, "MKpibkg_sdme"),
        "MKpiacc_bernBkg": get_hist_or_raise(f, "MKpiacc_bernBkg"),
    }

    f.Close()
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
    """
    Layout:
      - plot pad on top
      - info pad on bottom

    info_frac is the fractional height of the bottom info pad.
    """
    c = ROOT.TCanvas(name, name, width, height)

    # Top plot pad: y from info_frac to 1
    pad_plot = ROOT.TPad(
        f"{name}_plot", f"{name}_plot",
        0.00, info_frac, 1.00, 1.00
    )
    pad_plot.SetFillColor(0)
    pad_plot.SetBorderMode(0)
    pad_plot.SetLeftMargin(left_margin)
    pad_plot.SetRightMargin(right_margin)
    pad_plot.SetTopMargin(top_margin)
    pad_plot.SetBottomMargin(bottom_margin_plot)
    pad_plot.Draw()

    # Bottom info pad: y from 0 to info_frac
    pad_info = ROOT.TPad(
        f"{name}_info", f"{name}_info",
        0.00, 0.00, 1.00, info_frac
    )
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
    notes: list of strings
    """
    info_pad.cd()
    info_pad.Clear()

    # separator line at top of info pad
    line = ROOT.TLine(0.0, 0.98, 1.0, 0.98)
    line.SetNDC(True)
    line.SetLineColor(ROOT.kGray + 1)
    line.Draw()
    keep(line)

    # Legend on right
    if legend_items:
        leg = ROOT.TLegend(0.58, 0.18, 0.90, 0.86)
        leg.SetBorderSize(0)
        leg.SetFillStyle(0)
        leg.SetTextSize(0.16)
        for obj, text, opt in legend_items:
            leg.AddEntry(obj, text, opt)
        leg.Draw()
        keep(leg)

    # Label + notes on left
    tex = ROOT.TLatex()
    tex.SetNDC(True)
    tex.SetTextFont(42)
    tex.SetTextAlign(13)

    tex.SetTextSize(0.18)
    tex.DrawLatex(0.06, 0.92, f"#bf{{{label_text}}}")
    keep(tex)

    if notes:
        y = 0.73
        for note in notes:
            t = ROOT.TLatex()
            t.SetNDC(True)
            t.SetTextFont(42)
            t.SetTextSize(0.12)
            t.SetTextAlign(13)
            t.DrawLatex(0.06, y, note)
            keep(t)
            y -= 0.17

    info_pad.Modified()
    info_pad.Update()


def integral_between(hist, xmin, xmax):
    ax = hist.GetXaxis()
    bin1 = ax.FindBin(xmin)
    bin2 = ax.FindBin(xmax)
    return hist.Integral(bin1, bin2)


def open_pdf(canvas, pdf_path):
    canvas.Print(f"{pdf_path}(")


def add_pdf_page(canvas, pdf_path):
    canvas.Print(pdf_path)


def close_pdf(canvas, pdf_path):
    canvas.Print(f"{pdf_path})")


def style_data_mc_overlay(h_data, h_sum, h_bkg):
    h_data.SetLineColor(ROOT.kBlack)
    h_data.SetLineWidth(2)
    h_data.SetMinimum(0)

    h_sum.SetLineColor(ROOT.kGreen - 6)
    h_sum.SetFillColorAlpha(ROOT.kGreen - 2, 0.60)
    h_sum.SetFillStyle(1001)

    h_bkg.SetLineColor(ROOT.kRed - 6)
    h_bkg.SetFillColorAlpha(ROOT.kRed - 4, 0.60)
    h_bkg.SetFillStyle(1001)

def make_efficiency_corrected(h_data, h_acc, h_gen, name):
    """
    Divide data by (acc/gen) bin-by-bin.
    Bins where gen == 0 are set to 0.
    """
    h_eff = h_acc.Clone(f"h_eff_{name}")
    h_eff.Divide(h_gen)  # eff = acc / gen, bin-by-bin

    h_corr = h_data.Clone(f"h_corr_{name}")
    for i in range(1, h_corr.GetNbinsX() + 1):
        eff_val = h_eff.GetBinContent(i)
        if eff_val > 0:
            h_corr.SetBinContent(i, h_data.GetBinContent(i) / eff_val)
            # Error propagation: δ(data/eff) ≈ sqrt(data)/eff  (stat. only)
            h_corr.SetBinError(i, h_data.GetBinError(i) / eff_val)
        else:
            h_corr.SetBinContent(i, 0)
            h_corr.SetBinError(i, 0)
    return h_corr



def cosTheta_plots(hist, pdf_path):
    cosThetadat         = hist["cosThetadat"]
    cosThetaacc_sdme    = hist["cosThetaacc_sdme"]
    cosThetabkg_sdme    = hist["cosThetabkg_sdme"]
    cosThetagen_sdme    = hist["cosThetagen_sdme"]
    cosThetaacc_bernBkg = hist["cosThetaacc_bernBkg"]

    # -----------------------------
    # CosineTheta of Ks in helicity frame
    # -----------------------------
    c1, pad_plot, pad_info = make_canvas_with_bottompad("c1_cosTheta", info_frac=0.22)
    pad_plot.cd()

    h_data       = cosThetadat.Clone("h_data_cos")
    h_acc        = cosThetaacc_sdme.Clone("h_acc_cos")
    h_accidental = cosThetabkg_sdme.Clone("h_accidental_cos")
    h_bern       = cosThetaacc_bernBkg.Clone("h_bern_cos")

    # accidental sidebands
    h_accidental.SetFillStyle(1001)

    # accidental + bernstein
    h_bkg_total = h_accidental.Clone("h_bkg_total_cos")
    h_bkg_total.Add(h_bern)

    # signal MC
    h_acc.SetLineColor(ROOT.kBlue - 3)
    h_acc.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h_acc.SetFillStyle(1001)

    # Data minus background (accidental + bernstein)
    h_data_minus3DSB = h_data.Clone("h_data_minus3DSB")
    h_data_minus3DSB.Sumw2()  # enable proper error propagation for Add()
    h_data_minus3DSB.Add(h_bkg_total, -1)
    h_data_minus3DSB.SetLineColor(ROOT.kBlack)
    h_data_minus3DSB.SetLineWidth(2)
    h_data_minus3DSB.SetMarkerStyle(20)
    h_data_minus3DSB.SetMarkerSize(0.8)
    h_data_minus3DSB.SetTitle("")
    h_data_minus3DSB.SetXTitle("cos#theta_{K_{S}} (Helicity frame)")
    h_data_minus3DSB.SetYTitle("Candidates / 0.056")

    # Draw largest first so smaller layers appear on top
    ymax = max(h_data_minus3DSB.GetMaximum(), h_acc.GetMaximum())
    h_data_minus3DSB.SetMaximum(1.15 * ymax)
    # set minimum to zero.
    h_data_minus3DSB.SetMinimum(0)
    h_data_minus3DSB.Draw("pE")
    h_acc.Draw("hist E same")

    data_int = integral_between(h_data_minus3DSB, -1.0, 1.0)
    acc_int  = integral_between(h_acc,  -1.0, 1.0)

    draw_bottom_info_pad(
        pad_info,
        label_text="Not acceptance-corrected",
        legend_items=[
            (h_data_minus3DSB, f"Data ({data_int:.0f})", "pE"),
            (h_acc,            f"Total fit ({acc_int:.0f})", "f"),
        ],
        notes=[
            f"Current Mand. t bin: {t_bin}",
            "Data = data - (3D SB + Bernstein bkg)",
            "Total fit = accepted MC weighted by fit",
            "#bf{DATA} & #bf{MC:} sp18, fa18, sp20.",
        ],
    )

    open_pdf(c1, pdf_path)        # ← FIRST: opens the PDF with c1


def phi_plots(hist, pdf_path):
    phidat         = hist["phidat"]
    phiacc_sdme    = hist["phiacc_sdme"]
    phibkg_sdme    = hist["phibkg_sdme"]
    phiacc_bernBkg = hist["phiacc_bernBkg"]

    c1, pad_plot, pad_info = make_canvas_with_bottompad("c_phi", info_frac=0.22)
    pad_plot.cd()

    h_data       = phidat.Clone("h_phi_data")
    h_acc        = phiacc_sdme.Clone("h_phi_acc")
    h_accidental = phibkg_sdme.Clone("h_phi_accidental")
    h_bern       = phiacc_bernBkg.Clone("h_phi_bern")

    # accidental + bernstein (used only for the subtraction)
    h_bkg_total = h_accidental.Clone("h_phi_bkg_total")
    h_bkg_total.Add(h_bern)

    # Total fit (accepted MC weighted by fit)
    h_acc.SetLineColor(ROOT.kBlue - 3)
    h_acc.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h_acc.SetFillStyle(1001)

    # Data minus background (accidental + bernstein)
    h_data_minus3DSB = h_data.Clone("h_phi_data_minus3DSB")
    h_data_minus3DSB.Sumw2()  # enable proper error propagation for Add()
    h_data_minus3DSB.Add(h_bkg_total, -1)
    h_data_minus3DSB.SetLineColor(ROOT.kBlack)
    h_data_minus3DSB.SetLineWidth(2)
    h_data_minus3DSB.SetMarkerStyle(20)
    h_data_minus3DSB.SetMarkerSize(0.8)
    h_data_minus3DSB.SetTitle("")
    h_data_minus3DSB.SetXTitle("#phi_{K_{s}} (rad) (Helicity frame)")
    h_data_minus3DSB.SetYTitle("Candidates / 10^{#circ}")

    ymax = max(h_data_minus3DSB.GetMaximum(), h_acc.GetMaximum())
    h_data_minus3DSB.SetMaximum(1.15 * ymax)
    h_data_minus3DSB.SetMinimum(0)
    h_data_minus3DSB.Draw("pE")
    h_acc.Draw("hist E same")

    data_int = h_data_minus3DSB.Integral()
    acc_int  = h_acc.Integral()

    draw_bottom_info_pad(
        pad_info,
        label_text="Azimuthal angle of Ks",
        legend_items=[
            (h_data_minus3DSB, f"Data ({data_int:.0f})",      "pE"),
            (h_acc,            f"Total fit ({acc_int:.0f})",  "f"),
        ],
        notes=[
            f"Current Mand. t bin: {t_bin}",
            "Data = data - (3D SB + Bernstein bkg)",
            "Total fit = accepted MC weighted by fit",
            "#bf{DATA} & #bf{MC:} sp18, fa18, sp20.",
        ],
    )

    add_pdf_page(c1, pdf_path)


def bigPhi_plots(hist, pdf_path):
    Phidat         = hist["Phidat"]
    Phiacc_sdme    = hist["Phiacc_sdme"]
    Phibkg_sdme    = hist["Phibkg_sdme"]
    Phiacc_bernBkg = hist["Phiacc_bernBkg"]

    c1, pad_plot, pad_info = make_canvas_with_bottompad("c_bigPhi", info_frac=0.22)
    pad_plot.cd()

    h_data       = Phidat.Clone("h_bigPhi_data")
    h_acc        = Phiacc_sdme.Clone("h_bigPhi_acc")
    h_accidental = Phibkg_sdme.Clone("h_bigPhi_accidental")
    h_bern       = Phiacc_bernBkg.Clone("h_bigPhi_bern")

    # accidental + bernstein (used only for the subtraction)
    h_bkg_total = h_accidental.Clone("h_bigPhi_bkg_total")
    h_bkg_total.Add(h_bern)

    # Total fit (accepted MC weighted by fit)
    h_acc.SetLineColor(ROOT.kBlue - 3)
    h_acc.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h_acc.SetFillStyle(1001)

    # Data minus background (accidental + bernstein)
    h_data_minus3DSB = h_data.Clone("h_bigPhi_data_minus3DSB")
    h_data_minus3DSB.Sumw2()  # enable proper error propagation for Add()
    h_data_minus3DSB.Add(h_bkg_total, -1)
    h_data_minus3DSB.SetLineColor(ROOT.kBlack)
    h_data_minus3DSB.SetLineWidth(2)
    h_data_minus3DSB.SetMarkerStyle(20)
    h_data_minus3DSB.SetMarkerSize(0.8)
    h_data_minus3DSB.SetTitle("")
    h_data_minus3DSB.SetXTitle("#Phi_{K_{s}} (rad) (Helicity frame)")
    h_data_minus3DSB.SetYTitle("Candidates / 10^{#circ}")

    ymax = max(h_data_minus3DSB.GetMaximum(), h_acc.GetMaximum())
    h_data_minus3DSB.SetMaximum(1.15 * ymax)
    h_data_minus3DSB.SetMinimum(0)
    h_data_minus3DSB.Draw("pE")
    h_acc.Draw("hist E same")

    data_int = h_data_minus3DSB.Integral()
    acc_int  = h_acc.Integral()

    draw_bottom_info_pad(
        pad_info,
        label_text="Polarization angle of Ks",
        legend_items=[
            (h_data_minus3DSB, f"Data ({data_int:.0f})",      "pE"),
            (h_acc,            f"Total fit ({acc_int:.0f})",  "f"),
        ],
        notes=[
            f"Current Mand. t bin: {t_bin}",
            "Data = data - (3D SB + Bernstein bkg)",
            "Total fit = accepted MC weighted by fit",
            "#bf{DATA} & #bf{MC:} sp18, fa18, sp20.",
        ],
    )

    add_pdf_page(c1, pdf_path)


def phi_minus_bigPhi_plots(hist, pdf_path):
    psidat         = hist["psidat"]
    psiacc_sdme    = hist["psiacc_sdme"]
    psibkg_sdme    = hist["psibkg_sdme"]
    psiacc_bernBkg = hist["psiacc_bernBkg"]

    c, pad_plot, pad_info = make_canvas_with_bottompad("c_psi", info_frac=0.22)
    pad_plot.cd()

    h_data       = psidat.Clone("h_psi_data")
    h_acc        = psiacc_sdme.Clone("h_psi_acc")
    h_accidental = psibkg_sdme.Clone("h_psi_accidental")
    h_bern       = psiacc_bernBkg.Clone("h_psi_bern")

    # accidental + bernstein (used only for the subtraction)
    h_bkg_total = h_accidental.Clone("h_psi_bkg_total")
    h_bkg_total.Add(h_bern)

    # Total fit (accepted MC weighted by fit)
    h_acc.SetLineColor(ROOT.kBlue - 3)
    h_acc.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h_acc.SetFillStyle(1001)

    # Data minus background (accidental + bernstein)
    h_data_minus3DSB = h_data.Clone("h_psi_data_minus3DSB")
    h_data_minus3DSB.Sumw2()  # enable proper error propagation for Add()
    h_data_minus3DSB.Add(h_bkg_total, -1)
    h_data_minus3DSB.SetLineColor(ROOT.kBlack)
    h_data_minus3DSB.SetLineWidth(2)
    h_data_minus3DSB.SetMarkerStyle(20)
    h_data_minus3DSB.SetMarkerSize(0.8)
    h_data_minus3DSB.SetTitle("")
    h_data_minus3DSB.SetXTitle("(#phi - #Phi)_{Ks} (rad) (Helicity frame)")
    h_data_minus3DSB.SetYTitle("Candidates / 10^{#circ}")

    ymax = max(h_data_minus3DSB.GetMaximum(), h_acc.GetMaximum())
    h_data_minus3DSB.SetMaximum(1.15 * ymax)
    h_data_minus3DSB.SetMinimum(0)
    h_data_minus3DSB.Draw("pE")
    h_acc.Draw("hist E same")

    data_int = h_data_minus3DSB.Integral()
    acc_int  = h_acc.Integral()

    draw_bottom_info_pad(
        pad_info,
        label_text="azimuthal - pol. angle",
        legend_items=[
            (h_data_minus3DSB, f"Data ({data_int:.0f})",      "pE"),
            (h_acc,            f"Total fit ({acc_int:.0f})",  "f"),
        ],
        notes=[
            f"Current Mand. t bin: {t_bin}",
            "Data = data - (3D SB + Bernstein bkg)",
            "Total fit = accepted MC weighted by fit",
            "#bf{DATA} & #bf{MC:} sp18, fa18, sp20.",
        ],
    )

    add_pdf_page(c, pdf_path)


def MKpi_plots(hist, pdf_path):
    MKpidat         = hist["MKpidat"]
    MKpiacc_sdme    = hist["MKpiacc_sdme"]
    MKpibkg_sdme    = hist["MKpibkg_sdme"]
    MKpiacc_bernBkg = hist["MKpiacc_bernBkg"]

    c, pad_plot, pad_info = make_canvas_with_bottompad("c_MKpi", info_frac=0.22)
    pad_plot.cd()

    h_data        = MKpidat.Clone("h_MKpi_data")
    h_3Dsidebands = MKpibkg_sdme.Clone("h_MKpi_3D_SB")
    h_bern        = MKpiacc_bernBkg.Clone("h_MKpi_bern")
    h_acc         = MKpiacc_sdme.Clone("h_MKpi_acc")

    # Data with 3D sideband accidentals subtracted
    h_data_minus3DSB = h_data.Clone("h_MKpi_data_minus3DSB")
    h_data_minus3DSB.Sumw2()   # ensure errors propagate through the subtraction
    h_data_minus3DSB.Add(h_3Dsidebands, -1)
    h_data_minus3DSB.SetLineColor(ROOT.kBlack)
    h_data_minus3DSB.SetMarkerStyle(20)
    h_data_minus3DSB.SetMarkerSize(0.8)

    # Bernstein alone for display
    h_bern_only = h_bern.Clone("h_MKpi_bern_only")
    h_bern_only.SetLineColor(ROOT.kViolet - 3)
    h_bern_only.SetFillColorAlpha(ROOT.kViolet - 2, 0.50)
    h_bern_only.SetFillStyle(1001)

    # Total Fit (Signal MC + Bernstein)
    h_totalFit = h_acc.Clone("h_MKpi_totalFit")
    h_totalFit.Add(h_bern_only)
    h_totalFit.SetLineColor(ROOT.kBlue - 3)
    h_totalFit.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h_totalFit.SetFillStyle(1001)


    h_totalFit.SetTitle("")
    h_totalFit.SetXTitle("M(Ks #pi^{+}) [GeV/c^{2}]")
    h_totalFit.SetYTitle("Candidates / 20 MeV")
    h_totalFit.SetMinimum(0)

    # Draw largest first so smaller layers appear on top
    ymax = max(h_totalFit.GetMaximum(), h_data_minus3DSB.GetMaximum())
    h_totalFit.SetMaximum(1.15 * ymax)
    h_totalFit.Draw("hist E")
    h_data_minus3DSB.Draw("pE same")
    h_bern_only.Draw("hist E same")

    draw_bottom_info_pad(
        pad_info,
        label_text="M(Ks #pi^{+}) SDME fit",
        legend_items=[
            (h_data_minus3DSB, f"Data (Int: {h_data_minus3DSB.Integral():.0f})", "pE"),
            (h_totalFit, f"Total fit (Int: {h_totalFit.Integral():.0f})", "f"),
            (h_bern_only,  f"Backgnd (Int: {h_bern_only.Integral():.0f})", "f"),
        ],
        notes=[
            f"Current Mand. t bin: {t_bin}",
            "Data are 3D_Bkg-sideband-subtracted",
            "Total fit = Breit-Wigner + Backgnd",
            "''Backgnd'' is a Bernstein polynomial",
        ],
    )

    keep(c)
    close_pdf(c, pdf_path)


# -----------------------------
# Main
# -----------------------------
def main():
    start_time = time.time()

    ensure_plot_dir(allPlots)
    gluex_style()
    setup()
    hist = load_histograms(FND)

    cosTheta_plots(hist, allPlots)
    phi_plots(hist, allPlots)
    bigPhi_plots(hist, allPlots)
    phi_minus_bigPhi_plots(hist, allPlots)
    MKpi_plots(hist, allPlots) 

    end_time = time.time()
    print(f"Time to run: {end_time - start_time:.1f} seconds")


if __name__ == "__main__":
    main()
