import math
import sys, os
import time
import ROOT

ROOT.gROOT.SetBatch(True)

from pyamptools import atiSetup
atiSetup.setup(globals(), use_fsroot=True)

ROOT.TGaxis.SetMaxDigits(3)

# path to shared libraries
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "libraries"))

logFile = "plots/plotEventSelection.txt"
allPlots = "plots/plots.pdf"
# allPlots = "KShortPipLambda/eventSelection/plots"
treeName = "ntFSGlueX_100000000_1100"
bggen = False

from gluex_style import gluex_style
gluex_style()

# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
def main():
    t0 = time.time()
    os.makedirs("plots", exist_ok=True)

    # open the multipage PDF
    c_doc = ROOT.TCanvas("c_doc", "", 1000, 1300)
    keep(c_doc)
    c_doc.Print(f"{allPlots}[")

    
    massPlots_KShort_flightLength(allPlots)
    massPlots_KShort_sideBands(allPlots)
    massPlots_KShort_FINAL_SELECTION(allPlots)
    massPlots_Lambda_flightLength(allPlots)
    massPlots_Lambda_sideBands(allPlots)
    massPlots_Lambda_FINAL_SELECTION(allPlots)
    massPlots_lambdaPiBackground2D(allPlots)
    massPlots_lambdaPiBackground1D(allPlots)
    massPlots_KStar_flightLength(allPlots)
    massPlots_KStar_unusedEnergyStudy(allPlots)
    massPlots_KStar_DATA_and_MC_eventSelectionCuts(allPlots)

    massPlots_KStar_FINAL_SELECTION(allPlots)
    massPlots_KStar_FSROOTrelativisticFit(allPlots)
    massPlots_KStar_relROOFIT(allPlots)

    cosThetaHelicity_KShort_DATA_and_MC_eventSelectionPlot(allPlots)

    cosTheta_vs_lambdaPi_eventSelection(allPlots)

    # cosThetaProduction_kStar_eventSelectionSkim(allPlots)

    # close the multipage PDF
    c_doc.Print(f"{allPlots}]")

    dt = time.time() - t0
    print(f"Total execution time: {dt:.1f} s")

# ------------------------------------------------------------
# Files
# ------------------------------------------------------------
# ------ Fit results histogram(s) for K Pi system
# FND_fits = SEE PLOTTING FUNCTION BELOW (massPlots_KStar_relROOFIT) for the file used.

# ------ Use to plot variables used as 'global' cuts (beam energy, unused shower, etc).  These are unskimmed files. ---------------------
FND_unSkimmed = "/volatile/halld/home/dbarton/pipkslamb/data/sp18fa18sp20/tree_pipkslamb__B4_M16_M18_FSFlat_sum_*_sp18fa18sp20_40856_73266.root"
FND_unSkimmed_MC = "/volatile/halld/home/dbarton/pipkslamb/mc/fall2018/PS10022026/root/trees/flatten/tree_pipkslamb__B4_M16_M18_gen_amp_V2_FSflat_sum_sp18fa18sp20.root"

# Not used:
# FND_unSkimmed_MC_THROWN.  For plotting, use 'FND_signalSkims_MC_THROWN' (created below).

# ------ Use to plot Ks and Lambda, K*, etc. pre-fit distributions -------------------------------------------
# FND_eventSelectionCuts_ALLpols = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_ALLpols.root"
FND_eventSelectionCuts_ALLpols = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_pol*.root"
# FND_eventSelectionCuts_MC_sp18fa18sp20 = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_MC_sp18fa18sp20.root"
FND_eventSelectionCuts_MC_sp18fa18sp20 = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_MC_????.root"
FND_eventSelectionCuts_MC_sp18fa18sp20_THROWN = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_THROWN_MC_sp18fa18sp20.root"

# ------ Use to plot final signal distributions that would be used for AmpTools fits. These are the ACTUAL trees fed into AmpTools.  ----
# --- cosTheta bins ---
FND_signalSkims_cosTheta = "/work/halld/home/dbarton/gluex/KShortPipLambda/fitSourceFiles/tree_pipkslamb__B4_M16_M18_SIGNAL_SKIM_K892_t0110_cosTheta_n100p100_ALLpols.root"
FND_signalSkims_cosTheta_MC = "/work/halld/home/dbarton/gluex/KShortPipLambda/fitSourceFiles/tree_pipkslamb__B4_M16_M18_SIGNAL_SKIM_K892_MC_t0110_cosTheta_n100p100.root"
FND_signalSkims_cosTheta_MC_THROWN = "/work/halld/home/dbarton/gluex/KShortPipLambda/fitSourceFiles/tree_pipkslamb_THROWN_SKIM_K892_t0110_cosTheta_n100p100_????.root"

# Label each plot as either DATA or Monte Carlo:
def file_label(fname):
    s = fname.lower()
    return "MC" if ("mc" in s or "bggen" in s) else "Data"


# =========================================================
# CUTS — imported from the shared module (single source of truth)
# =========================================================

from cuts_kStar import (   # noqa: I001
    # particle names (needed by the MASS(...) f-strings throughout)
    DecayingLambda, Proton, PiMinus2, DecayingKShort, PiPlus2, PiMinus1, PiPlus1,
    # t-bin lists
    ALL_T_BINS, EVENT_SELECTION_T_BINS,
    # cut registration
    setup, setup_genmc,
    # cut strings referenced by name in this file
    generalCuts_eventSelection, baseCuts, sidebandCuts,
)

T_BINS                = ALL_T_BINS            # subset if only plotting a few t-bins
T_BIN_EVENT_SELECTION = EVENT_SELECTION_T_BINS

setup(T_BINS, T_BIN_EVENT_SELECTION)          # registers all reconstructed cuts
setup_genmc(T_BINS, T_BIN_EVENT_SELECTION)
ROOT.FSTree.addFriendTree("HybridChi2Rank") # pull in friend trees to access 'bestCombo' cut
ROOT.FSTree.defineFourVector("MCGLUEXBEAM", "MCEnPB", "MCPxPB", "MCPyPB", "MCPzPB")




# =========================================================
# Import helper functions
# =========================================================
from plots_helperFunctions import (  # noqa: I001
    keep,
    make_panel_grid,
    draw_info_pad,
    _draw_pad_separator,
    _normalize_note_lines,
    draw_notes_pad,
    make_breit_wigner,
    make_expo2,
    make_voigtian,
    make_voigtian_plus_expo2,
    make_bernstein,
    make_two_voigtians_plus_bernstein,
    make_component_funcs_kstar,
    fit_integral_voigt1,
    fit_integral_voigt2,
    fit_integral_bernstein,
    compute_figureOfMerit_kstar,
    make_component_funcs,
    fit_integral_signal,
    fit_integral_background,
    compute_figureOfMerit,
    log_fit_results,
    vecs_to_tgraph,
    integral_between,
    make_two_breitwigners_plus_bernstein,
    make_component_funcs_kstar_2bw,
    compute_figureOfMerit_kstar_2bw,
    draw_vertical_lines,
    draw_horizontal_lines,
    fs_get_th1,
    fs_get_th2,
    draw_mc_same,
)



# ------------------------------------------------------------
# KSHORT & LAMBDA MASS PLOTS
# ------------------------------------------------------------


# -------- KSHORT FLIGHTLENGTH STUDY -------------
def massPlots_KShort_flightLength(pdf_path):
    c = ROOT.TCanvas("c_mass_ks", "c_mass_ks", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    hData_FLoff = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort})",
        "(60,0.35,0.65)",
        "CUT(rejectSigma1385,rf,Lambda)"
    )

    hData_FLon = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort})",
        "(60,0.35,0.65)",
        "CUT(rejectSigma1385,flightLengthKShort,rf,Lambda)"
    )

    fit_FLoff = make_voigtian_plus_expo2(
        name="fit_ks_FLoff_voigt_exp",
        xmin=0.35,
        xmax=0.65,
        amp=8.0,
        mean=0.4976,
        sigma=0.003,
        width=0.0025,
        p0=1.0,
        p1=2.0,
        p2=0.0,
    )
    fit_FLoff.SetParLimits(2, 0.0001, 0.01)   # sigma
    fit_FLoff.SetParLimits(3, 0.0001, 0.01)   # width

    fit_FLon = make_voigtian_plus_expo2(
        name="fit_ks_FLon_voigt_exp",
        xmin=0.35,
        xmax=0.65,
        amp=8.0,
        mean=0.4976,
        sigma=0.003,
        width=0.0025,
        p0=0.0,
        p1=0.3,
        p2=0.0,
    )
    hData_FLon.SetLineColor(ROOT.kBlue)
    hData_FLon.SetFillColor(ROOT.kBlue -5)
    hData_FLoff.SetLineColor(ROOT.kBlack)
    hData_FLoff.SetXTitle("M(#pi^{+}#pi^{-}) [GeV/c^{2}]")
    hData_FLoff.SetYTitle("combos / 5 MeV")
    hData_FLoff.Draw("pE")
    hData_FLon.Draw("hist same")

    # Fitting
    # fit_FLoff.SetParLimits(2, 0.0001, 0.01)   # sigma
    # fit_FLoff.SetParLimits(3, 0.0001, 0.01)   # width

    # par limits option 2 (debugging)
    fit_FLon.SetParLimits(2, 0.0001, 0.01)   # sigma
    fit_FLon.SetParLimits(3, 0.0001, 0.01)   # width
    
    hData_FLoff.Fit(fit_FLoff, "R0")
    hData_FLon.Fit(fit_FLon, "R0")

    fit_FLoff.SetLineColor(ROOT.kBlack)
    fit_FLoff.SetLineWidth(2)

    fit_FLon.SetLineColor(ROOT.kRed)
    fit_FLon.SetLineWidth(2)

    fit_FLoff.Draw("same")
    fit_FLon.Draw("same")

    # fit_FLoff_voigt, fit_FLoff_expo2 = make_component_funcs(fit_FLoff, xmin=0.35, xmax=0.65)
    # fit_FLoff_voigt.SetLineColor(ROOT.kBlue)
    # fit_FLoff_expo2.SetLineColor(ROOT.kRed)
    # fit_FLoff_voigt.Draw("same")
    # fit_FLoff_expo2.Draw("same")

    p["plot"].Modified()
    p["plot"].Update()

    # ----- Integration limits for signal and background functions
    xmin, xmax = 0.4976 - 0.03, 0.4976 + 0.03
    bin_width = hData_FLoff.GetXaxis().GetBinWidth(1)

    # integrate under histograms
    integral_FLoff = integral_between(hData_FLoff, xmin, xmax)
    integral_FLon  = integral_between(hData_FLon,  xmin, xmax)

    # integrate under signal and background components separately
    integral_fit_FLoff_voigt = fit_integral_signal(fit_FLoff, xmin, xmax, bin_width=bin_width)
    integral_fit_FLoff_expo2 = fit_integral_background(fit_FLoff, xmin, xmax, bin_width=bin_width)

    # ----- Figures of merit
    S_off, B_off, SB_off, significance_off, purity_off = compute_figureOfMerit(
        fit_FLoff, xmin, xmax, bin_width=bin_width
    )
    S_on, B_on, SB_on, significance_on, purity_on = compute_figureOfMerit(
        fit_FLon, xmin, xmax, bin_width=bin_width
    )

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hData_FLoff, "Ks FL OFF " f"(Integral: {integral_FLoff:.0f})", "pE"),
            (hData_FLon,  "Ks FL ON "  f"(Integral: {integral_FLon:.0f})",  "f"),
            (fit_FLoff,   "Ks FL OFF Fit", "l"),
            (fit_FLon,    "Ks FL ON Fit",  "l"),
        ],
        notes=[
            f"Signal / Background FL_OFF: {SB_off:.2f}",
            f"Signal / Background FL_ON:  {SB_on:.2f}",
            # f"Significance (Sig/#sqrt{{Sig+Bkg}}) FL_OFF: {significance_off:.2f}",
            # f"Significance (Sig/#sqrt{{Sig+Bkg}}) FL_ON:  {significance_on:.2f}",
            f"Purity [Sig/(Sig+Bkg)] FL_OFF: {purity_off:.2f}",
            f"Purity [Sig/(Sig+Bkg)] FL_ON:  {purity_on:.2f}",
        ],

        # --- layout tweaks ---
        legend_box=(0.48, 0.22, 0.96, 0.84),
        legend_text_size=0.13,

        label_pos=(0.06, 0.90),
        label_size=0.16,

        notes_start_y=0.70,
        notes_text_size=0.118,
        notes_step=0.16,
    )

    draw_notes_pad(
        p["info_notes"],
        title="#bf{Cuts used}",
        notes=[
            f"Global cuts: {generalCuts_eventSelection}",
            "hist FL_OFF: CUT(rejectSigma1385,rf,Lambda)",
            "hist FL_ON: CUT(rejectSigma1385,flightLengthKShort,rf,Lambda)",
            "#bf{Figure of merit raw values}",
            f"Sig FL_OFF: {S_off:.0f}, Bkg FL_OFF: {B_off:.0f}. Compare to #rightarrow  voigt: {integral_fit_FLoff_voigt:.0f}, exp: {integral_fit_FLoff_expo2:.0f}",
            f"Sig FL_ON:  {S_on:.0f}, Bkg FL_ON:  {B_on:.0f}",
        ],

        # --- bottom pad tweaks ---
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.075,
        notes_step=0.11,
    )

    c.Print(pdf_path)
    ROOT.FSHistogram.clearHistogramCache()




# -------- KSHORT SIDEBAND STUDY -------------
def massPlots_KShort_sideBands(pdf_path):
    c = ROOT.TCanvas("c_mass_ks", "c_mass_ks", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.38)
    p = panels[0]
    p["plot"].cd()

    hData = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort})",
        "(60,0.35,0.65)",
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,Lambda)",
    )
    hSig = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort})",
        "(60,0.35,0.65)",
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,Lambda)*CUTWT(rf,KShort)",
    )

    # hBkg = fs_get_th1(
    #     FND_eventSelectionCuts_ALLpols,
    #     f"MASS({DecayingKShort})",
    #     "(60,0.35,0.65)",
    #     "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,Lambda)*CUTSBWT(rf,KShort)",
    # )
    # hBkgNegative = hBkg.Clone("hBkgNegative")
    # hBkgNegative.Scale(-1.0)

    hData.SetXTitle("M(#pi^{+}#pi^{-}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 5 MeV")
    # hData.SetMinimum(-1.2 * abs(hBkgNegative.GetMinimum()))

    hData.SetLineColor(ROOT.kBlue)
    hData.SetFillColor(ROOT.kBlue - 5)
    hSig.SetLineColor(ROOT.kBlack)
    # hBkgNegative.SetLineColor(ROOT.kRed)
    # hBkgNegative.SetFillColor(ROOT.kRed - 3)


    hData.Draw("hist")
    hSig.Draw("pE same")
    # hBkgNegative.Draw("hist same")

    xmin, xmax = 0.4976 - 0.03, 0.4976 + 0.03
    integral_ks = integral_between(hData, xmin, xmax)
    integral_ksSig = integral_between(hSig, xmin, xmax)
    # integral_ksBkg = integral_between(hBkg, xmin, xmax)

    draw_vertical_lines(hData, [xmin, xmax])
    draw_vertical_lines(hData, [0.4976 + 0.0974 - 0.015, 0.4976 + 0.0974 + 0.015], color=ROOT.kRed)
    draw_vertical_lines(hData, [0.4976 - 0.1226 - 0.015, 0.4976 - 0.1226 + 0.015], color=ROOT.kRed)

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hData, "M(#pi^{+} #pi^{-}) " "(Integral: " f"{integral_ks:.0f})", "f"),
            (hSig, "K_{s} Signal " "(Integral: " f"{integral_ksSig:.0f})", "pE"),
            # (hBkgNegative, "K_{s} Background " "(Integral: " f"{integral_ksBkg:.0f})", "f"),
        ],
        notes=["K_{S} Sideband study"],

        # --- layout tweaks ---
        legend_box=(0.44, 0.22, 0.96, 0.84),
        legend_text_size=0.13,

        label_pos=(0.06, 0.90),
        label_size=0.16,

        notes_start_y=0.68,
        notes_text_size=0.16,
        notes_step=0.08,
    )

    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.06, f"Global cuts: {generalCuts_eventSelection}"),
            (0.06, "M(#pi^{+} #pi^{-}): CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,Lambda)"),
            (0.06, "Signal: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,Lambda)"),
            (0.18, "*CUTWT(rf,KShort)"),
            # (0.06, "Background: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,"),
            # (0.18, "rf,Lambda)*CUTSBWT(rf,KShort,Lambda)"),
        ],

        # --- bottom pad tweaks ---
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.75,
        notes_text_size=0.08,
        notes_step=0.10,
    )

    c.Print(pdf_path)
    ROOT.FSHistogram.clearHistogramCache()




# -------- KSHORT FINAL SELECTION -------------
def massPlots_KShort_FINAL_SELECTION(pdf_path):
    c = ROOT.TCanvas("c_mass_ks", "c_mass_ks", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.38)
    p = panels[0]
    p["plot"].cd()

    hData = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort})",
        "(60,0.35,0.65)",
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,rf,Lambda)*CUTWT(rf,Lambda)"
    )
    hSig = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort})",
        "(60,0.35,0.65)",
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)",
    )

    hData.SetXTitle("M(#pi^{+}#pi^{-}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 5 MeV")

    hData.SetLineColor(ROOT.kBlue)
    hData.SetFillColor(ROOT.kBlue - 5)
    hSig.SetLineColor(ROOT.kBlack)

    hData.Draw("hist")
    hSig.Draw("pE same")


    xmin, xmax = 0.4976 - 0.03, 0.4976 + 0.03   # K_S mass 0.4976 +/- 0.03
    integral_ks = integral_between(hData, xmin, xmax)
    integral_ksSig = integral_between(hSig,xmin, xmax)



    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hData, "M(#pi^{+} #pi^{-}) " "(Integral: " f"{integral_ks:.0f})", "f"),
            (hSig, "K_{s} Signal " "(Integral: " f"{integral_ksSig:.0f})", "pE"),
        ],
        notes=["K_{S} final selection"],

        # --- layout tweaks ---
        legend_box=(0.44, 0.22, 0.96, 0.84),
        legend_text_size=0.13,

        label_pos=(0.06, 0.90),
        label_size=0.16,

        notes_start_y=0.68,
        notes_text_size=0.16,
        notes_step=0.14,
    )

    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.06, f"Global cuts: {generalCuts_eventSelection}"),
            (0.06, "M(#pi^{+} #pi^{-}): CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,"),
            (0.18, "rf,Lambda)*CUTWT(rf,Lambda)"),
            (0.06, "Signal: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,"),
            (0.18, "rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)"),
        ],

        # --- bottom pad tweaks ---
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.70,
        notes_text_size=0.08,
        notes_step=0.14,
    )

    c.Print(pdf_path)
    ROOT.FSHistogram.clearHistogramCache()


# -------- LAMBDA FLIGHTLENGTH STUDY -------------
def massPlots_Lambda_flightLength(pdf_path):
    c = ROOT.TCanvas("c_mass_lambda", "c_mass_lambda", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    hData_FLoff = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingLambda})",
        "(60,1.08,1.20)",
        "CUT(rejectSigma1385,rf,KShort)"
    )

    hData_FLon = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingLambda})",
        "(60,1.08,1.20)",
        "CUT(rejectSigma1385,flightLengthLambda,rf,KShort)"
    )

    fit_FLoff = make_voigtian_plus_expo2(
    name="fit_lambda_FLoff_voigt_exp",
    xmin=1.08,
    xmax=1.19,
    amp=8.0,
    mean=1.1157,
    sigma=0.003,
    width=0.0029,
    p0=1.0,
    p1=1.0,
    p2=0.0,
    )

    fit_FLon = make_voigtian_plus_expo2(
    name="fit_lambda_FLon_voigt_exp",
    xmin=1.08,
    xmax=1.19,
    amp=8.0,
    mean=1.1157,
    sigma=0.003,
    width=0.0025,
    p0=1.0,
    p1=0.01,
    p2=0.0,
    )

    hData_FLon.SetLineColor(ROOT.kBlue)
    hData_FLon.SetFillColor(ROOT.kBlue -5)
    hData_FLoff.SetLineColor(ROOT.kBlack)
    hData_FLoff.SetXTitle("M(p #pi^{-}) [GeV/c^{2}]")
    hData_FLoff.SetYTitle("combos / 2 MeV")
    hData_FLoff.Draw("pE")
    hData_FLon.Draw("hist same")

    # Fitting
    # fit_FLoff.SetParLimits(2, 0.0001, 0.01)   # sigma
    # fit_FLoff.SetParLimits(3, 0.0001, 0.01)   # width

    # par limits option 2 (debugging)
    fit_FLon.SetParLimits(2, 0.0001, 0.01)   # sigma
    fit_FLon.SetParLimits(3, 0.0001, 0.01)   # width
    
    hData_FLoff.Fit(fit_FLoff, "R0")
    hData_FLon.Fit(fit_FLon, "R0")

    fit_FLoff.SetLineColor(ROOT.kBlack)
    fit_FLoff.SetLineWidth(2)

    fit_FLon.SetLineColor(ROOT.kRed)
    fit_FLon.SetLineWidth(2)

    fit_FLoff.Draw("same")
    fit_FLon.Draw("same")

    # fit_FLoff_voigt, fit_FLoff_expo2 = make_component_funcs(fit_FLoff, xmin=1.08, xmax=1.19)
    # fit_FLoff_voigt.SetLineColor(ROOT.kGreen)
    # fit_FLoff_expo2.SetLineColor(ROOT.kMagenta)
    # fit_FLoff_voigt.Draw("same")
    # fit_FLoff_expo2.Draw("same")

    p["plot"].Modified()
    p["plot"].Update()

    # draw lines at 1.119 +/- 0.01375
    # draw_vertical_lines(hData_FLon, [1.10525,1.13275])

    # ----- Integration limits for signal and background functions
    xmin, xmax = 1.115 - 0.010, 1.115 + 0.010
    bin_width = hData_FLoff.GetXaxis().GetBinWidth(1)
    integral_FLoff = integral_between(hData_FLoff, xmin, xmax)
    integral_FLon  = integral_between(hData_FLon,  xmin, xmax)

    # integrate under signal and background components separately.
    # NOTE: The integrals below are already calculated by 'compute_figureOfMerit' function;
    # They are created here only as a double-check.
    integral_fit_FLoff_voigt = fit_integral_signal(fit_FLoff,     xmin, xmax, bin_width=bin_width)
    integral_fit_FLoff_expo2 = fit_integral_background(fit_FLoff, xmin, xmax, bin_width=bin_width)

    # ----- Sig/Bkg ratios flightlength OFF
    S_off, B_off, SB_off, significance_off, purity_off = compute_figureOfMerit(
            fit_FLoff, xmin, xmax, bin_width=bin_width
        )
    # ----- Sig/Bkg ratios flightlength ON
    S_on, B_on, SB_on, significance_on, purity_on = compute_figureOfMerit(
            fit_FLon, xmin, xmax, bin_width=bin_width
        )

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hData_FLoff, "Lamb FL OFF " "(Integral: " f"{integral_FLoff:.0f})", "pE"),
            (hData_FLon, "Lamb FL ON " "(Integral: " f"{integral_FLon:.0f})", "f"),
            (fit_FLoff, "Lamb FL OFF Fit", "l"),
            (fit_FLon, "Lamb FL ON Fit", "l"),
        ],
        notes=[
            f"Signal / Background FL_OFF: {SB_off:.2f}",
            f"Signal / Background FL_ON:  {SB_on:.2f}",
            # f"Significance (Sig/#sqrt{{Sig+Bkg}}) FL_OFF: {significance_off:.2f}",
            # f"Significance (Sig/#sqrt{{Sig+Bkg}}) FL_ON:  {significance_on:.2f}",
            f"Purity [Sig/(Sig+Bkg)] FL_OFF: {purity_off:.2f}",
            f"Purity [Sig/(Sig+Bkg)] FL_ON:  {purity_on:.2f}",
        ],

        # --- layout tweaks ---
        legend_box=(0.48, 0.22, 0.96, 0.84),
        legend_text_size=0.13,

        label_pos=(0.06, 0.90),
        label_size=0.16,

        notes_start_y=0.70,
        notes_text_size=0.118,
        notes_step=0.16,
    )

    draw_notes_pad(
        p["info_notes"],
        title="#bf{Cuts used}",
            notes=[
            f"Global cuts: {generalCuts_eventSelection}",
            "hist FL_OFF: CUT(rejectSigma1385,rf,KShort)",
            "hist FL_ON: CUT(rejectSigma1385,flightLengthLambda,rf,KShort)",
            "#bf{Figure of merit raw values}",
            f"Sig FL_OFF: {S_off:.0f}, Bkg FL_OFF: {B_off:.0f}. Compare to #rightarrow  voigt: {integral_fit_FLoff_voigt:.0f}, exp: {integral_fit_FLoff_expo2:.0f}",
            f"Sig FL_ON:  {S_on:.0f}, Bkg FL_ON:  {B_on:.0f}",
        ],

        # --- bottom pad tweaks ---
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.075,
        notes_step=0.11,
    )

    c.Print(pdf_path)
    ROOT.FSHistogram.clearHistogramCache()


# -------- LAMBDA SIDEBAND STUDY -------------
def massPlots_Lambda_sideBands(pdf_path):
    c = ROOT.TCanvas("c_mass_ks_lambda", "c_mass_ks_lambda", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    hData = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingLambda})",
        "(90,1.07,1.16)",
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,KShort)",
    )
    hSig = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingLambda})",
        "(90,1.07,1.16)",
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,KShort)*CUTWT(rf,Lambda)",
    )
    # hBkg = fs_get_th1(
    #     FND_eventSelectionCuts_ALLpols,
    #     f"MASS({DecayingLambda})",
    #     "(90,1.07,1.16)",
    #     "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,KShort)*CUTSBWT(rf,KShort,Lambda)",
    # )
    # hBkgNegative = hBkg.Clone("hLambBkgNegative")
    # hBkgNegative.Scale(-1.0)

    hData.SetXTitle("M(p#pi^{-}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 1 MeV")
    # hData.SetMinimum(-1.2 * abs(hBkgNegative.GetMinimum()))

    hData.SetLineColor(ROOT.kBlue)
    hData.SetFillColor(ROOT.kBlue - 5)
    hSig.SetLineColor(ROOT.kBlack)
    # hBkgNegative.SetLineColor(ROOT.kRed)
    # hBkgNegative.SetFillColor(ROOT.kRed - 3)

    hData.Draw("hist")
    hSig.Draw("pE same")
    # hBkgNegative.Draw("hist same")

    xmin, xmax = 1.115 - 0.010, 1.115 + 0.010   # Lambda mass 1.115 +/- 0.01
    integral_Lamb = integral_between(hData, xmin, xmax)
    integral_LambSig = integral_between(hSig, xmin, xmax)
    # integral_LambBkg = integral_between(hBkg, xmin, xmax)

    draw_vertical_lines(hData, [1.115, xmin, xmax])
    draw_vertical_lines(hData, [1.115 + 0.032875 - 0.006875, 1.115 + 0.032875 + 0.006875], color=ROOT.kRed)
    draw_vertical_lines(hData, [1.115 - 0.032125 - 0.006875, 1.115 - 0.032125 + 0.006875], color=ROOT.kRed)

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hData, "M(p #pi^{+}) " "(Integral: " f"{integral_Lamb:.0f})", "f"),
            (hSig, "Lambda Signal " "(Integral: " f"{integral_LambSig:.0f})", "pE"),
            # (hBkgNegative, "Lamb Backgnd " "(Integral: " f"{integral_LambBkg:.0f})", "f"),
        ],
        notes=["Lambda Sideband study"],

        legend_box=(0.44, 0.22, 0.96, 0.84),
        legend_text_size=0.13,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.68,
        notes_text_size=0.16,
        notes_step=0.12,
    )

    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.06, f"Global cuts: {generalCuts_eventSelection}"),
            (0.06, "M(p #pi^{-}): CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,KShort)"),
            (0.18, ""),
            (0.06, "Signal: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,KShort)"),
            (0.18, "*CUTWT(rf,Lambda)"),
            # (0.06, "Background: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,"),
            # (0.18, "rf,KShort)*CUTSBWT(rf,KShort,Lambda)"),
        ],

        # --- bottom pad tweaks ---
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.75,
        notes_text_size=0.08,
        notes_step=0.10,
    )

    c.Print(pdf_path)
    ROOT.FSHistogram.clearHistogramCache()




# -------- LAMBDA FINAL SELECTION -------------
def massPlots_Lambda_FINAL_SELECTION(pdf_path):
    c = ROOT.TCanvas("c_mass_lambda", "c_mass_lambda", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    hData = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingLambda})",
        "(90,1.07,1.16)",
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,rf,KShort)*CUTWT(rf,KShort)"
    )
    hSig = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingLambda})",
        "(90,1.07,1.16)",
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)",
    )

    hData.SetXTitle("M(p #pi^{+}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 1 MeV")

    hData.SetLineColor(ROOT.kBlue)
    hData.SetFillColor(ROOT.kBlue - 5)
    hSig.SetLineColor(ROOT.kBlack)

    hData.Draw("hist")
    hSig.Draw("pE same")

    xmin, xmax = 1.115 - 0.010, 1.115 + 0.010
    integral_ks = integral_between(hData, xmin, xmax)
    integral_ksSig = integral_between(hSig, xmin, xmax)

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hData, "M(p #pi^{-}) " "(Integral: " f"{integral_ks:.0f})", "f"),
            (hSig, "Lambda Signal " "(Integral: " f"{integral_ksSig:.0f})", "pE"),
        ],
        notes=["Lambda final selection"],

        # --- layout tweaks ---
        legend_box=(0.44, 0.22, 0.96, 0.84),
        legend_text_size=0.13,

        label_pos=(0.06, 0.90),
        label_size=0.16,

        notes_start_y=0.68,
        notes_text_size=0.16,
        notes_step=0.12,
    )

    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.06, f"Global cuts: {generalCuts_eventSelection}"),
            (0.06, "M(p #pi^{-}): CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,"),
            (0.18, "rf,KShort)*CUTWT(rf,KShort)"),
            (0.06, "Signal: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,"),
            (0.18, "rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)"),
        ],

        # --- bottom pad tweaks ---
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.70,
        notes_text_size=0.08,
        notes_step=0.14,
    )

    c.Print(pdf_path)
    ROOT.FSHistogram.clearHistogramCache()



# ------------------------------------------------------------
# BACKGROUND PLOT: LAMBDA-PI+  (2D map)
# ------------------------------------------------------------
def massPlots_lambdaPiBackground2D(pdf_path):
    c = ROOT.TCanvas("c_baryon_bkg_2d", "c_baryon_bkg_2d", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.30)
    p = panels[0]
    p["plot"].cd()
    ROOT.gPad.SetRightMargin(0.16)

    h2 = fs_get_th2(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1}):MASS({DecayingLambda},{PiPlus1})",
        "(80,1.20,3.6,80,0.6,2.5)",
        f"CUT(tRange0103,flightLengthKShort,flightLengthLambda)*CUTWT({sidebandCuts})"
    )
    h2.SetXTitle("M(#Lambda#pi^{+}) [GeV/c^{2}]")
    h2.SetYTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    h2.Draw("colz")

    # Draw a vertical line at x = 2.0 to indicate the cut for baryon background
    ylo = h2.GetYaxis().GetXmin()
    yhi = h2.GetYaxis().GetXmax()
    xcut = 2.0
    cutLine = ROOT.TLine(xcut, ylo, xcut, yhi)
    cutLine.SetLineColor(ROOT.kRed)
    cutLine.SetLineWidth(2)
    cutLine.Draw("same")
    keep(cutLine)

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[],
        notes=["Baryon background study (correlation plot)"],
        legend_box=(0.48, 0.22, 0.96, 0.84),
        legend_text_size=0.10,
        label_pos=(0.06, 0.90),
        label_size=0.12,
        notes_start_y=0.68,
        notes_text_size=0.12,
        notes_step=0.12,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            f"CUT(tRange0103,flightLengthKShort,flightLengthLambda)*CUTWT({sidebandCuts})",
        ],
        title_pos=(0.06, 0.88),
        title_size=0.11,
        notes_start_y=0.70,
        notes_text_size=0.075,
        notes_step=0.12,
    )

    c.Print(pdf_path)


# ------------------------------------------------------------
# BACKGROUND PLOT: LAMBDA-PI+  (1D projection)
# ------------------------------------------------------------
def massPlots_lambdaPiBackground1D(pdf_path):
    c = ROOT.TCanvas("c_baryon_bkg_1d", "c_baryon_bkg_1d", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.30)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingLambda},{PiPlus1})",
        "(80,1.20,3.60)",
        f"CUT(tRange0103,flightLengthKShort,flightLengthLambda)*CUTWT({sidebandCuts})"
    )
    h1.SetXTitle("M(#Lambda#pi^{+}) [GeV/c^{2}]")
    h1.SetYTitle("combos")
    h1.SetMinimum(0.0)
    h1.SetLineColor(ROOT.kBlack)
    h1.Draw("pE")

    draw_vertical_lines(h1, [2.0, 2.0])

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[(h1, "Data", "pE")],
        notes=["#Sigma(1385) veto: 2.0 < M(#Lambda#pi^{+})"],
        legend_box=(0.48, 0.22, 0.96, 0.84),
        legend_text_size=0.10,
        label_pos=(0.06, 0.90),
        label_size=0.12,
        notes_start_y=0.68,
        notes_text_size=0.16,
        notes_step=0.12,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            f"CUT(tRange0103,flightLengthKShort,flightLengthLambda)*CUTWT({sidebandCuts})",
        ],
        title_pos=(0.06, 0.88),
        title_size=0.11,
        notes_start_y=0.70,
        notes_text_size=0.075,
        notes_step=0.12,
    )

    c.Print(pdf_path)


# ------------------------------------------------------------
# KSTAR MASS PLOTS -- DATA FLIGHT LENGTH STUDY
# ------------------------------------------------------------
def massPlots_KStar_flightLength(pdf_path):
    c = ROOT.TCanvas("c_kstar_sidebands", "c_kstar_sidebands", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    hSig1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(50,0.5,2.5)",
        f"CUT(rejectSigma1385)*CUTWT({sidebandCuts})"
        # "CUT(rejectSigma1385,nonLambda)*CUTWT(rf,KShort)"
    )
    hSig2 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(50,0.5,2.5)",
        f"CUT(flightLengthKShort,rejectSigma1385)*CUTWT({sidebandCuts})"
        # "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,nonLambda)*CUTWT(rf,KShort)"
    )
    hSig3 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(50,0.5,2.5)",
        f"CUT(flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts})"
        # "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,nonLambda)*CUTWT(rf,KShort)"
    )
    
    hSig4 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(50,0.5,2.5)",
        f"CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts})"
        # "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,nonLambda)*CUTWT(rf,KShort)"
    )


    hSig1.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hSig1.SetYTitle("combos / 40 MeV")

    hSig1.SetLineColor(ROOT.kGray + 3)
    hSig1.SetFillColor(ROOT.kGray + 2)
    hSig2.SetLineColor(ROOT.kMagenta)
    hSig2.SetFillColor(ROOT.kMagenta - 3)
    hSig3.SetLineColor(ROOT.kGreen)
    hSig3.SetFillColor(ROOT.kGreen - 3)
    hSig4.SetLineColor(ROOT.kBlue)
    hSig4.SetFillColor(ROOT.kBlue - 5)

    hSig1.Draw("hist")
    hSig2.Draw("hist same")
    hSig3.Draw("hist same")
    hSig4.Draw("hist same")

    integral_kStarSig1 = integral_between(hSig1, 0.8, 1.0)
    integral_kStarSig2 = integral_between(hSig2, 0.8, 1.0)
    integral_kStarSig3 = integral_between(hSig3, 0.8, 1.0)
    integral_kStarSig4 = integral_between(hSig4, 0.8, 1.0)

    # ----- Fitting
    fit1_kstar = make_two_voigtians_plus_bernstein(
        name="fit_kstar_2voigt_bern",
        # xmin, xmax for fitting (integration limits defined elsewhere).
        xmin=0.6,
        xmax=2.5,
        bern_degree=3,
        # K*(892)
        amp1=500.0, mean1=0.892, sigma1=0.003, width1=0.050,
        # K*(1430)
        amp2=200.0, mean2=1.43,  sigma2=0.003, width2=0.100,
        coeffs=[100.0, 100.0, 100.0, 100.0],
    )
    # Keep sigma physically small, let width carry the Lorentzian broadening
    fit1_kstar.SetParLimits(2, 0.0001, 0.02)   # voigt1 sigma
    fit1_kstar.SetParLimits(3, 0.010,  0.150)  # voigt1 width
    fit1_kstar.SetParLimits(6, 0.0001, 0.02)   # voigt2 sigma
    fit1_kstar.SetParLimits(7, 0.050,  0.300)  # voigt2 width
    # Bernstein coeffs must stay positive to be well-behaved
    for i in range(4):
        fit1_kstar.SetParLimits(8 + i, 0.0, 1e6)

    hSig1.Fit(fit1_kstar, "R0")
    fit1_kstar.SetLineColor(ROOT.kBlack)
    fit1_kstar.SetLineWidth(2)
    # fit1_kstar.Draw("same")

    fit2_kstar = make_two_voigtians_plus_bernstein(
        name="fit_kstar_2voigt_bern",
        # xmin, xmax for fitting (integration limits defined elsewhere).
        xmin=0.6,
        xmax=2.5,
        bern_degree=3,
        # K*(892)
        amp1=500.0, mean1=0.892, sigma1=0.003, width1=0.050,
        # K*(1430)
        amp2=400.0, mean2=1.43,  sigma2=0.003, width2=0.100,
        coeffs=[100.0, 100.0, 100.0, 100.0],
    )
    # Keep sigma physically small, let width carry the Lorentzian broadening
    fit2_kstar.SetParLimits(2, 0.0001, 0.02)   # voigt1 sigma
    fit2_kstar.SetParLimits(3, 0.010,  0.150)  # voigt1 width
    fit2_kstar.SetParLimits(6, 0.0001, 0.02)   # voigt2 sigma
    fit2_kstar.SetParLimits(7, 0.050,  0.300)  # voigt2 width
    # Bernstein coeffs must stay positive to be well-behaved
    for i in range(4):
        fit2_kstar.SetParLimits(8 + i, 0.0, 1e6)

    hSig2.Fit(fit2_kstar, "R0")
    fit2_kstar.SetLineColor(ROOT.kBlue)
    fit2_kstar.SetLineWidth(2)
    # fit2_kstar.Draw("same")

    fit3_kstar = make_two_voigtians_plus_bernstein(
        name="fit_kstar_2voigt_bern",
        # xmin, xmax for fitting (integration limits defined elsewhere).
        xmin=0.6,
        xmax=2.5,
        bern_degree=3,
        # K*(892)
        amp1=500.0, mean1=0.892, sigma1=0.003, width1=0.050,
        # K*(1430)
        amp2=400.0, mean2=1.43,  sigma2=0.003, width2=0.100,
        coeffs=[100.0, 100.0, 100.0, 100.0],
    )
    # Keep sigma physically small, let width carry the Lorentzian broadening
    fit3_kstar.SetParLimits(2, 0.0001, 0.02)   # voigt1 sigma
    fit3_kstar.SetParLimits(3, 0.010,  0.150)  # voigt1 width
    fit3_kstar.SetParLimits(6, 0.0001, 0.02)   # voigt2 sigma
    fit3_kstar.SetParLimits(7, 0.050,  0.300)  # voigt2 width
    # Bernstein coeffs must stay positive to be well-behaved
    for i in range(4):
        fit3_kstar.SetParLimits(8 + i, 0.0, 1e6)

    hSig3.Fit(fit3_kstar, "R0")
    fit3_kstar.SetLineColor(ROOT.kBlue)
    fit3_kstar.SetLineWidth(2)
    # fit3_kstar.Draw("same")

    fit4_kstar = make_two_voigtians_plus_bernstein(
        name="fit_kstar_2voigt_bern",
        # xmin, xmax for fitting (integration limits defined elsewhere).
        xmin=0.6,
        xmax=2.5,
        bern_degree=3,
        # K*(892)
        amp1=500.0, mean1=0.892, sigma1=0.003, width1=0.050,
        # K*(1430)
        amp2=400.0, mean2=1.43,  sigma2=0.003, width2=0.100,
        coeffs=[100.0, 100.0, 100.0, 100.0],
    )
    # Keep sigma physically small, let width carry the Lorentzian broadening
    fit4_kstar.SetParLimits(2, 0.0001, 0.02)   # voigt1 sigma
    fit4_kstar.SetParLimits(3, 0.010,  0.150)  # voigt1 width
    fit4_kstar.SetParLimits(6, 0.0001, 0.02)   # voigt2 sigma
    fit4_kstar.SetParLimits(7, 0.050,  0.300)  # voigt2 width
    # Bernstein coeffs must stay positive to be well-behaved
    for i in range(4):
        fit4_kstar.SetParLimits(8 + i, 0.0, 1e6)

    hSig4.Fit(fit4_kstar, "R0")
    fit4_kstar.SetLineColor(ROOT.kBlue)
    fit4_kstar.SetLineWidth(2)
    # fit4_kstar.Draw("same")

    # Extract individual voigtian and bernstein parameters from above fit.  Then plot those lines individually.
    fit_voigt1, fit_voigt2, fit_bern = make_component_funcs_kstar(fit2_kstar, xmin=0.6, xmax=2.5, bern_degree=3)
    fit_voigt1.SetLineColor(ROOT.kBlue)
    fit_voigt1.SetLineStyle(2)
    fit_voigt2.SetLineColor(ROOT.kBlue)
    fit_voigt2.SetLineStyle(2)
    fit_bern.SetLineColor(ROOT.kRed + 2)
    fit_bern.SetLineStyle(2)
    # fit_voigt1.Draw("same")
    # fit_voigt2.Draw("same")
    # fit_bern.Draw("same")

    p["plot"].Modified()
    p["plot"].Update()

    # xmin, xmax for integration.
    xmin, xmax = 0.80, 1.00
    bin_width = hSig1.GetXaxis().GetBinWidth(1)

    S1_h1, S2_h1, S_h1, B_h1, SB_h1, significance_h1, purity_h1 = compute_figureOfMerit_kstar(
        fit1_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3
    )
    S1_h2, S2_h2, S_h2, B_h2, SB_h2, significance_h2, purity_h2 = compute_figureOfMerit_kstar(
        fit2_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3
    )
    S1_h3, S2_h3, S_h3, B_h3, SB_h3, significance_h3, purity_h3 = compute_figureOfMerit_kstar(
        fit3_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3
    )
    S1_h4, S2_h4, S_h4, B_h4, SB_h4, significance_h4, purity_h4 = compute_figureOfMerit_kstar(
        fit4_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3
    )

    # draw_vertical_lines(hSig1, [0.8, 1.0], color=ROOT.kRed)

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hSig1, "M(Ks #pi^{+}) Sig1 (no FL. Int: " f"{integral_kStarSig1:.0f})", "f"),
            (hSig2, "M(Ks #pi^{+}) Sig2 (Ks FL. Int: " f"{integral_kStarSig2:.0f})", "f"),
            (hSig3, "M(Ks #pi^{+}) Sig3 (Lam FL. Int: " f"{integral_kStarSig3:.0f})", "f"),
            (hSig4, "M(Ks #pi^{+}) Sig4 (Ks & Lamb FL. Int: " f"{integral_kStarSig4:.0f})", "f"),
            # (fit1_kstar, "Sig1: 2 Voigt + Bernstein fit", "l"),
            # (fit2_kstar, "Sig2: 2 Voigt + Bernstein fit", "l"),
            # (fit3_kstar, "Sig3: 2 Voigt + Bernstein fit", "l"),
            # (fit4_kstar, "Sig4: 2 Voigt + Bernstein fit", "l"),
        ],
        notes=[
            (0.08, "K*(892) yield, Sig/Bkg, purity [S/(S+B)]"),
            (0.08, f"Sig1 yld: {S1_h1:.0f} S/B: {SB_h1:.2f} Purty: {purity_h1:.2f}"),
            (0.08, f"Sig2 yld: {S1_h2:.0f} S/B: {SB_h2:.2f} Purty: {purity_h2:.2f}"),
            (0.08, f"Sig3 yld: {S1_h3:.0f} S/B: {SB_h3:.2f} Purty: {purity_h3:.2f}"),
            (0.08, f"Sig4 yld: {S1_h4:.0f} S/B: {SB_h4:.2f} Purty: {purity_h4:.2f}"),
        ],

        # middle pad tweaks
        legend_box=(0.48, 0.18, 0.96, 0.84),
        legend_text_size=0.10,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.78,
        notes_text_size=0.12,
        notes_step=0.15,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "Global cuts: CUT(tRange0103,chi2DOF,unusedTracks,coherentPeak,targetZ)"),
            (0.08, f"Sig1: CUT(rejectSigma1385)*CUTWT({sidebandCuts}). Sig: {S1_h1:.0f}, Bkg: {B_h1:.0f}"),
            (0.08, f"Sig2: CUT(flightLengthKShort,rejectSigma1385)*CUTWT({sidebandCuts}), Sig: {S1_h2:.0f}, Bkg:  {B_h2:.0f}"),
            (0.08, f"Sig3: CUT(flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts}), Sig: {S1_h3:.0f}, Bkg:  {B_h3:.0f}"),
            (0.08, f"Sig4: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts}), Sig: {S1_h4:.0f}, Bkg:  {B_h4:.0f}"),
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.060,
        notes_step=0.09,
    )

    c.Print(pdf_path)

# ------------------------------------------------------------
# KSTAR MASS PLOTS -- UNUSED ENERGY STUDY STUDY
# ------------------------------------------------------------
def massPlots_KStar_unusedEnergyStudy(pdf_path):
    c = ROOT.TCanvas("c_kstar_sidebands", "c_kstar_sidebands", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    hSig1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(50,0.5,2.5)",
        f"CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts})"
    )
    hSig2 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(50,0.5,2.5)",
        f"CUT(unusedE,flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts})"
    )
    

    hSig1.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hSig1.SetYTitle("combos / 40 MeV")

    hSig1.SetLineColor(ROOT.kBlue)
    hSig1.SetFillColor(ROOT.kBlue -5)
    hSig2.SetLineColor(ROOT.kBlack)
    # hSig2.SetFillColor(ROOT.kBlue)

    hSig1.Draw("hist")
    hSig2.Draw("pE same")

    integral_kStarSig1 = integral_between(hSig1, 0.8, 1.0)
    integral_kStarSig2 = integral_between(hSig2, 0.8, 1.0)

    # ----- Fitting
    fit1_kstar = make_two_voigtians_plus_bernstein(
        name="fit_kstar_2voigt_bern",
        # xmin, xmax for fitting (integration limits defined elsewhere).
        xmin=0.6,
        xmax=2.5,
        bern_degree=3,
        # K*(892)
        amp1=500.0, mean1=0.892, sigma1=0.003, width1=0.050,
        # K*(1430)
        amp2=200.0, mean2=1.43,  sigma2=0.003, width2=0.100,
        coeffs=[100.0, 100.0, 100.0, 100.0],
    )
    # Keep sigma physically small, let width carry the Lorentzian broadening
    fit1_kstar.SetParLimits(2, 0.0001, 0.02)   # voigt1 sigma
    fit1_kstar.SetParLimits(3, 0.010,  0.150)  # voigt1 width
    fit1_kstar.SetParLimits(6, 0.0001, 0.02)   # voigt2 sigma
    fit1_kstar.SetParLimits(7, 0.050,  0.300)  # voigt2 width
    # Bernstein coeffs must stay positive to be well-behaved
    for i in range(4):
        fit1_kstar.SetParLimits(8 + i, 0.0, 1e6)

    hSig1.Fit(fit1_kstar, "R0")
    fit1_kstar.SetLineColor(ROOT.kBlack)
    fit1_kstar.SetLineWidth(2)
    # fit1_kstar.Draw("same")

    fit2_kstar = make_two_voigtians_plus_bernstein(
        name="fit_kstar_2voigt_bern",
        # xmin, xmax for fitting (integration limits defined elsewhere).
        xmin=0.6,
        xmax=2.5,
        bern_degree=3,
        # K*(892)
        amp1=500.0, mean1=0.892, sigma1=0.003, width1=0.050,
        # K*(1430)
        amp2=400.0, mean2=1.43,  sigma2=0.003, width2=0.100,
        coeffs=[100.0, 100.0, 100.0, 100.0],
    )
    # Keep sigma physically small, let width carry the Lorentzian broadening
    fit2_kstar.SetParLimits(2, 0.0001, 0.02)   # voigt1 sigma
    fit2_kstar.SetParLimits(3, 0.010,  0.150)  # voigt1 width
    fit2_kstar.SetParLimits(6, 0.0001, 0.02)   # voigt2 sigma
    fit2_kstar.SetParLimits(7, 0.050,  0.300)  # voigt2 width
    # Bernstein coeffs must stay positive to be well-behaved
    for i in range(4):
        fit2_kstar.SetParLimits(8 + i, 0.0, 1e6)

    hSig2.Fit(fit2_kstar, "R0")
    fit2_kstar.SetLineColor(ROOT.kBlue)
    fit2_kstar.SetLineWidth(2)
    # fit2_kstar.Draw("same")


    # Extract individual voigtian and bernstein parameters from above fit.  Then plot those lines individually.
    fit_voigt1, fit_voigt2, fit_bern = make_component_funcs_kstar(fit2_kstar, xmin=0.6, xmax=2.5, bern_degree=3)
    fit_voigt1.SetLineColor(ROOT.kBlue)
    fit_voigt1.SetLineStyle(2)
    fit_voigt2.SetLineColor(ROOT.kBlue)
    fit_voigt2.SetLineStyle(2)
    fit_bern.SetLineColor(ROOT.kRed + 2)
    fit_bern.SetLineStyle(2)
    # fit_voigt1.Draw("same")
    # fit_voigt2.Draw("same")
    # fit_bern.Draw("same")

    p["plot"].Modified()
    p["plot"].Update()

    # xmin, xmax for integration.
    xmin, xmax = 0.80, 1.00
    bin_width = hSig1.GetXaxis().GetBinWidth(1)

    S1_h1, S2_h1, S_h1, B_h1, SB_h1, significance_h1, purity_h1 = compute_figureOfMerit_kstar(
        fit1_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3
    )
    S1_h2, S2_h2, S_h2, B_h2, SB_h2, significance_h2, purity_h2 = compute_figureOfMerit_kstar(
        fit2_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3
    )

    # draw_vertical_lines(hSig1, [0.8, 1.0], color=ROOT.kRed)

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hSig1, "M(Ks #pi^{+}) Sig1 (no unused shower Int: " f"{integral_kStarSig1:.0f})", "f"),
            (hSig2, "M(Ks #pi^{+}) Sig2 (w/unused shower Int: " f"{integral_kStarSig2:.0f})", "l"),
            # (fit1_kstar, "Sig1: 2 Voigt + Bernstein fit", "l"),
            # (fit2_kstar, "Sig2: 2 Voigt + Bernstein fit", "l"),
        ],
        notes=[
            (0.08, "Unused Shower Energy Study"),
            (0.08, "K*(892) yield, Sig/Bkg, purity [S/(S+B)]"),
            (0.08, f"Sig1 yld: {S1_h1:.0f} S/B: {SB_h1:.2f} Purty: {purity_h1:.2f}"),
            (0.08, f"Sig2 yld: {S1_h2:.0f} S/B: {SB_h2:.2f} Purty: {purity_h2:.2f}"),
        ],

        # middle pad tweaks
        legend_box=(0.48, 0.18, 0.96, 0.84),
        legend_text_size=0.10,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.78,
        notes_text_size=0.12,
        notes_step=0.15,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "Global cuts: CUT(tRange0103,chi2DOF,unusedTracks,coherentPeak,targetZ)"),
            (0.08, f"Sig1: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts}), Sig: {S1_h1:.0f}, Bkg:  {B_h1:.0f}"),
            (0.08, f"Sig2: CUT(unusedE,flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts}), Sig: {S1_h2:.0f}, Bkg:  {B_h2:.0f}"),
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.060,
        notes_step=0.09,
    )

    c.Print(pdf_path)




# ------------------------------------------------------------
# KSTAR MASS PLOTS -- FINAL SELECTION
# ------------------------------------------------------------
def massPlots_KStar_FINAL_SELECTION(pdf_path):
    c = ROOT.TCanvas("c_kstar_sidebands", "c_kstar_sidebands", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    hData = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(63,0.634,2.203)",
        "CUT(tRange0103,flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,KShort,Lambda)"
    )
    hSig = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(63,0.634,2.203)",
        f"CUT(tRange0103,flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts})"
    )
    hBkg = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(63,0.634,2.203)",
        f"CUT(tRange0103,flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTSBWT({sidebandCuts})"
    )
    hBkgNegative = hBkg.Clone("hBkgNegative")
    hBkgNegative.Scale(-1.0)

    hData.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 25 MeV")
    hData.SetMinimum(-1.2 * abs(hBkgNegative.GetMinimum()))

    hData.SetLineColor(ROOT.kBlue)
    hData.SetFillColor(ROOT.kBlue - 5)
    hSig.SetLineColor(ROOT.kBlack)
    hBkgNegative.SetLineColor(ROOT.kRed)
    hBkgNegative.SetFillColor(ROOT.kRed - 3)

    hData.Draw("hist")
    hSig.Draw("pE same")
    hBkgNegative.Draw("hist same")

    integral_kStarSig  = integral_between(hSig,  0.634,2.203)
    
    p["plot"].Modified()
    p["plot"].Update()


    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[
            (hData, "M(Ks #pi^{+}) Data", "f"),
            (hSig, f"M(Ks #pi^{{+}}) Signal {integral_kStarSig:.0f} M(0.634,2.203)", "pE"),
            (hBkgNegative, "M(Ks #pi^{+}) SB Background", "f"),
        ],
        notes=[
            (0.08, "Final K* Selection"),
            (0.08, "3D sideband background = "),
            (0.10, "accidental beam photons x"),
            (0.12, "x Ks sidebands x Lambda sidebands"),
        ],
        legend_box=(0.48, 0.18, 0.96, 0.84),
        legend_text_size=0.10,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.78,
        notes_text_size=0.12,
        notes_step=0.15,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "Global skim cuts: CUT(tRange0103,chi2DOF,unusedTracks,coherentPeak,targetZ)"),
            (0.08, "Data: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,KShort,Lambda)"),
            (0.08, "Histogram cuts Sig:  CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385)"),
            (0.10, f"*CUTWT({sidebandCuts})"),
            (0.08, f"Bkg:  CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTSBWT({sidebandCuts})"),
        ],
        title_pos=(0.06, 0.88),
        title_size=0.11,
        notes_start_y=0.72,
        notes_text_size=0.060,
        notes_step=0.09,
    )

    c.Print(pdf_path)


    
# ------------------------------------------------------------
# KSTAR MASS -- FSRoot FITS(2BW + phase-space_MC_as_bkg), looped over t-bins
# ------------------------------------------------------------
def massPlots_KStar_FSROOTrelativisticFit(pdf_path):

    BINS = "(60,0.5,2.0)"
    FIT_LO, FIT_HI = 0.5, 2.0
    PLOT_T_BINS = [
        # ("t0125", "tRange0125", "tRangeTHROWN0125", 0.1, 2.5),
        ("t0103", "tRange0103", "tRangeTHROWN0103", 0.1, 0.3),
        # ("t0305", "tRange0305", "tRangeTHROWN0305", 0.3, 0.5),
        # ("t0507", "tRange0507", "tRangeTHROWN0507", 0.5, 0.7),
        # ("t0710", "tRange0710", "tRangeTHROWN0710", 0.7, 1.0),
        # ("t1015", "tRange1015", "tRangeTHROWN1015", 1.0, 1.5),
        # ("t1525", "tRange1525", "tRangeTHROWN1525", 1.5, 2.5),
    ]

    for (label, trange, trange_thrown, t_lo, t_hi) in PLOT_T_BINS:

        c = ROOT.TCanvas(f"c_kstar_relbw_{label}", f"c_kstar_relbw_{label}", 1000, 1300)
        keep(c)

        panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
        p = panels[0]
        p["plot"].cd()

        hData = fs_get_th1(
            FND_eventSelectionCuts_ALLpols,
            f"MASS({DecayingKShort},{PiPlus1})",
            BINS,
            f"CUT({trange},flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts})"
        )

        hData.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
        hData.SetYTitle("combos / 25 MeV")
        hData.SetLineColor(ROOT.kBlack)
        hData.SetMarkerStyle(20)
        hData.SetMarkerSize(0.7)


        # # ---- phase-space MC background function template (same binning + selection) ----
        hMCbkg = fs_get_th1(
            FND_eventSelectionCuts_MC_sp18fa18sp20,
            f"MASS({DecayingKShort},{PiPlus1})",
            BINS,
            f"CUT({trange},flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts})"
        )

        # ---- FSRoot fit: total = sig(2 rel. BW) + bkg(MC template) ----
        ROOT.FSFitUtilities.clear()
        ROOT.FSFitUtilities.createFunction(ROOT.FSFit2RELBW("sig", FIT_LO, FIT_HI))
        ROOT.FSFitUtilities.setParameters("sig", 50.0, 0.892, 0.050, 20.0, 1.430, 0.100, 0.00)
        ROOT.FSFitUtilities.fixParameter("sig:M1", 0.892)
        ROOT.FSFitUtilities.fixParameter("sig:W1", 0.050)
        ROOT.FSFitUtilities.fixParameter("sig:M2", 1.430)
        ROOT.FSFitUtilities.fixParameter("sig:W2", 0.100)

        ROOT.FSFitUtilities.createFunction(ROOT.FSFitHIST("bkg", hMCbkg))
        ROOT.FSFitUtilities.setParameters("bkg", 0.0001)

        ROOT.FSFitUtilities.createFunction("total", "sig+bkg")
        ROOT.FSFitUtilities.createDataSet("data", hData)
        ROOT.FSFitUtilities.createMinuit("minuit")
        ROOT.FSFitUtilities.addFitComponent("minuit", "data", "total")
        ROOT.FSFitUtilities.migrad("minuit")
        ROOT.FSFitUtilities.showParameters("total")

        N1      = ROOT.FSFitUtilities.getParameterValue("sig:N1")
        N2      = ROOT.FSFitUtilities.getParameterValue("sig:N2")
        phi12   = ROOT.FSFitUtilities.getParameterValue("sig:PHI12")
        chi2    = ROOT.FSFitUtilities.chisquare("minuit")
        ndof    = ROOT.FSFitUtilities.nDOF("minuit")
        status  = ROOT.FSFitUtilities.fitStatus("minuit")

        f_total = ROOT.FSFitUtilities.getTF1("total"); keep(f_total)
        f_sig   = ROOT.FSFitUtilities.getTF1("sig");   keep(f_sig)
        f_bkg   = ROOT.FSFitUtilities.getTF1("bkg");   keep(f_bkg)

        f_bkg.SetLineColor(ROOT.kRed - 3)
        f_bkg.SetFillColorAlpha(ROOT.kRed - 4, 0.60); f_bkg.SetFillStyle(1001)
        f_sig.SetLineColor(ROOT.kBlue - 3)
        f_sig.SetFillColorAlpha(ROOT.kBlue, 0.30);    f_sig.SetFillStyle(1001)
        f_total.SetLineColor(ROOT.kGreen - 6)
        f_total.SetFillColorAlpha(ROOT.kGreen - 2, 0.50); f_total.SetFillStyle(1001)

        hData.Draw("pE")
        f_total.Draw("hist same")
        f_sig.Draw("hist same")
        f_bkg.Draw("hist same")
        hData.Draw("pE same")
        p["plot"].Modified(); p["plot"].Update()

        draw_info_pad(
            p["info_main"],
            file_label(FND_eventSelectionCuts_ALLpols),
            legend_items=[
                (hData, f"Data (int: {integral_between(hData, 0.5, 2.0):.0f})", "pE"),
                (f_sig,  f"Fit signal: 2 rel. BW (interfering) {integral_between(f_sig, 0.5, 2.0):.0f}", "f"),
                (f_bkg,  f"Fit bkg: phase-space MC {integral_between(f_bkg, 0.5, 2.0):.0f}", "f"),
                (f_total, f"Total fit: (int 0.8-1.0: {integral_between(f_total, 0.5, 2.0):.0f})", "f"),
            ],
            notes=[
                (0.08, f"#bf{{Current t-bin:}} {t_lo} < -t < {t_hi} GeV^{{2}}"),
                (0.08, "#bf{NOT acceptance-corrected data, sideband-subtracted}"),
                (0.08, "Hypothesis: background = K#pi phase space (MC)"),
                (0.08, "K*(892), K*(1430) fixed"),
                (0.08, f"#chi^{{2}}/dof = {chi2:.1f}/{ndof} = {chi2/ndof if ndof else 0:.2f}  (status {status})"),
                (0.08, f"N1={N1:.1f}  N2={N2:.1f}  #phi_{{12}}={phi12:.2f}"),
            ],
            legend_box=(0.54, 0.18, 0.96, 0.84),
            legend_text_size=0.10,
            label_pos=(0.06, 0.90),
            label_size=0.10,
            notes_start_y=0.80,
            notes_text_size=0.095,
            notes_step=0.12,
        )
        draw_notes_pad(
            p["info_notes"],
            title="Cuts used",
            notes=[
                (0.08, f"Data: CUT({trange},flightLengthKShort,flightLengthLambda,rejectSigma1385)"),
                (0.10, f"*CUTWT({sidebandCuts})"),
                (0.08, f"MC template: phase-space PS MC, CUT({trange_thrown})"),
                (0.08, "Fit range: M(K_{S}#pi^{+}) = [0.5, 2.0] GeV/c^{2}"),
            ],
            title_pos=(0.06, 0.88),
            title_size=0.11,
            notes_start_y=0.72,
            notes_text_size=0.070,
            notes_step=0.10,
        )

        c.Print(pdf_path)
        ROOT.FSHistogram.clearHistogramCache()


# ------------------------------------------------------------
# KSTAR MASS PLOTS -- relativistic 2 Breit-Wigners (Roo2BW port) + Bernstein(q), in-plotter TF1 fit
# acceptance-corrected data, one page per t-bin
# ------------------------------------------------------------
def massPlots_KStar_relROOFIT(pdf_path):

    BINS = "(27,0.64,1.18)"
    FIT_LO, FIT_HI = 0.64, 1.18        # fit range; FIT_LO must be above K_S pi+ threshold (0.6372)
    FOM_LO, FOM_HI = 0.64, 1.18        # FOM integration window
    BERN_DEGREE = 2
    SPIN2 = 2                          # 2 = K2*(1430); 0 = K0*(1430) (then start width2 ~0.27)
    FIX_INTERFERENCE = True           # True -> phi = rInt = 0 (incoherent sum)
    EFF_MIN = 0.001                    # efficiency guard: below this, bin is dropped
    PLOT_T_BINS = [
        # ("t0125", "tRange0125", "tRangeTHROWN0125", 0.1, 2.5),
        ("t0103", "tRange0103", "tRangeTHROWN0103", 0.1, 0.3),
        # ("t0305", "tRange0305", "tRangeTHROWN0305", 0.3, 0.5),
        # ("t0507", "tRange0507", "tRangeTHROWN0507", 0.5, 0.7),
        # ("t0710", "tRange0710", "tRangeTHROWN0710", 0.7, 1.0),
        # ("t1015", "tRange1015", "tRangeTHROWN1015", 1.0, 1.5),
        # ("t1525", "tRange1525", "tRangeTHROWN1525", 1.5, 2.5),
    ]

    for (label, trange, trange_thrown, t_lo, t_hi) in PLOT_T_BINS:

        c = ROOT.TCanvas(f"c_kstar_relbw_{label}", f"c_kstar_relbw_{label}", 1000, 1300)
        keep(c)

        panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
        p = panels[0]
        p["plot"].cd()

        # ---- data (signal region, NOT yet sideband-subtracted) ----
        hData_raw = fs_get_th1(
            FND_eventSelectionCuts_ALLpols,
            f"MASS({DecayingKShort},{PiPlus1})",
            BINS,
            f"CUT({trange},flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892_wide,rf,KShort,Lambda)"
        )

        # ---- accidental/sideband background to subtract (same binning, same region cuts) ----
        hBkg = fs_get_th1(
            FND_eventSelectionCuts_ALLpols,
            f"MASS({DecayingKShort},{PiPlus1})",
            BINS,
            f"CUT({trange},flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892_wide)*CUTSBWT({sidebandCuts})"
        )
        keep(hBkg)

        # ---- background subtracted data ----
        hData_accCorr = hData_raw.Clone(f"hData_sbSub_{label}"); keep(hData_accCorr)
        hData_accCorr.Add(hBkg, -1.0)        # data - sideband  (Add with -1 = subtract)
        hData_accCorr.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
        hData_accCorr.SetYTitle("candidates / 20 MeV")
        hData_accCorr.SetLineColor(ROOT.kBlack)
        hData_accCorr.SetMarkerStyle(20)
        hData_accCorr.SetMarkerSize(0.7)
        # hData_accCorr.SetMaximum(1.2 * hData_accCorr.GetMaximum())
        b_lo, b_hi = hData_accCorr.FindBin(FIT_LO), hData_accCorr.FindBin(FIT_HI)
        ymax = max(hData_accCorr.GetBinContent(i) for i in range(b_lo, b_hi + 1))
        hData_accCorr.SetMinimum(0.0)
        hData_accCorr.SetMaximum(1.2 * ymax)
        hData_accCorr.Draw("pE")

        # integral_kStarSig = integral_between(hData_accCorr, 0.634, 2.203)
        integral_kStarSig = integral_between(hData_accCorr, FIT_LO, FIT_HI)

        # ----- Fit: 2 relativistic BWs + Bernstein(q)
        fitSig_kstar = make_two_breitwigners_plus_bernstein(
            name=f"fitSig_kstar_2bw_bern_{label}", xmin=FIT_LO, xmax=FIT_HI, bern_degree=BERN_DEGREE,
            mass1=0.89167, width1=0.0514, spin1=1,
            mass2=1.4273,  width2=0.100,  spin2=SPIN2,
            scale=0.2, use_q=True,
            hist=hData_accCorr,              # guesses amp + Bernstein starting values
            fix_interference=FIX_INTERFERENCE,
        )
        fitSig_kstar.SetParLimits(2, 0.030, 0.200)       # K*(892) width, PDG ~51 MeV
        for i in range(BERN_DEGREE + 1):
            fitSig_kstar.SetParLimits(8 + i, 0.0, 1e9)   # background >= 0; corrected scale is ~1/eff larger
            fitSig_kstar.SetParameter(5, 0.0)   # bw2_frac -> 0  (turn off 2nd BW)
            fitSig_kstar.FixParameter(5, 0.0)

        bern_init = [fitSig_kstar.GetParameter(8 + i) for i in range(BERN_DEGREE + 1)]

        hData_accCorr.Fit(fitSig_kstar, "R0")
        log_fit_results(fitSig_kstar,
                        hist_name=f"hData_accCorr_{label}",
                        cut_string=f"CUT({trange},flightLengthKShort,flightLengthLambda,rejectSigma1385)*CUTWT({sidebandCuts})",
                        xmin=FIT_LO, xmax=FIT_HI,
                        logFile=logFile,
                        notes=[f"t-bin {label}: {t_lo} < -t < {t_hi}",
                            #    f"Acceptance-corrected (EFF_MIN={EFF_MIN}, {nkilled} bins zeroed)",
                               f"FOM integration range: ({FOM_LO:.2f}, {FOM_HI:.2f})",
                               f"Relativistic 2BW (spin1=1, spin2={SPIN2}) + Bernstein(q) deg {BERN_DEGREE}"])
        fitSig_kstar.SetLineColor(ROOT.kMagenta + 2)
        fitSig_kstar.SetLineWidth(3)
        fitSig_kstar.Draw("same")

        # components use the stored fit range/config automatically
        fit_bw1, fit_bw2, fit_int, fit_bern = make_component_funcs_kstar_2bw(fitSig_kstar)
        for fc in (fit_bw1, fit_bw2):
            fc.SetLineColor(ROOT.kOrange)
            fc.SetLineStyle(ROOT.kDotted)
            fc.SetLineWidth(3)
        fit_int.SetLineColor(ROOT.kAzure + 1)
        fit_int.SetLineStyle(ROOT.kDashed)
        fit_int.SetLineWidth(2)
        fit_bern.SetLineColor(ROOT.kOrange + 7)
        fit_bern.SetLineStyle(ROOT.kDotted)
        fit_bern.SetLineWidth(2)
        fit_bw1.Draw("same")
        fit_bw2.Draw("same")
        # if not FIX_INTERFERENCE:
        #     fit_int.Draw("same")
        fit_bern.Draw("same")
        hData_accCorr.Draw("pE same")        # data points on top

        p["plot"].Modified()
        p["plot"].Update()

        bin_width = hData_accCorr.GetXaxis().GetBinWidth(1)

        # Bernstein coefficients for the notes pad
        bern_init_str = ", ".join(f"{v:.1f}" for v in bern_init)
        bern_fit_str  = ", ".join(
            f"{fitSig_kstar.GetParameter(8 + i):.1f}#pm{fitSig_kstar.GetParError(8 + i):.1f}"
            for i in range(BERN_DEGREE + 1)
        )
        c0_fit = fitSig_kstar.GetParameter(8)
        bern_ratio_str = ", ".join(
            f"c_{{{i}}} = {fitSig_kstar.GetParameter(8 + i) / c0_fit:.4f}"
            for i in range(BERN_DEGREE + 1)
        ) if c0_fit > 0 else "n/a"

        S1_h2, S2_h2, Sint_h2, S_h2, B_h2, SB_h2, significance_h2, purity_h2 = compute_figureOfMerit_kstar_2bw(
            fitSig_kstar, FOM_LO, FOM_HI, bin_width=bin_width
        )

        # integrals over the full fit range (the fit functions only exist there)
        S1_full, S2_full, Sint_full, S_full, B_full, *_ = compute_figureOfMerit_kstar_2bw(
            fitSig_kstar, FIT_LO, FIT_HI, bin_width=bin_width
        )
        fit_total_full = S_full + B_full

        legend_items = [
            (hData_accCorr, f"M(Ks #pi^{{+}}) acc.-corr. int {integral_kStarSig:.0f}", "pE"),
            (fitSig_kstar,  f"Total Fit: 1 BW + Bernstein(q), int {fit_total_full:.0f}", "l"),
            (fit_bw1,       f"Fit: Breit-Wigner, int {S1_full:.0f}", "l"),
            (fit_bern,      f"Fit: Bernstein(q), int {B_full:.0f}", "l"),
        ]
        # if not FIX_INTERFERENCE:
        #     legend_items.insert(3, (fit_int, f"Fit: interference, int {Sint_full:.0f}", "l"))

        draw_info_pad(
            p["info_main"],
            f"{file_label(FND_eventSelectionCuts_ALLpols)}   {t_lo} < -t < {t_hi} GeV^{{2}}",
            legend_items=legend_items,
            notes=[
                (0.08, "#bf{Not acceptance-corrected data}"),
                (0.08, f"Integrals: M(Ks #pi^{{+}}) = ({FOM_LO:.2f}, {FOM_HI:.2f}) GeV/c^{{2}}"),
                (0.08, "K*(892) yield, Sig/Bkg, Purity S/(S+B):"),
                (0.08, f"Sig. yield: {S1_h2:.0f}  S/B: {SB_h2:.2f}  Purity: {purity_h2:.2f}"),
            ],
            legend_box=(0.48, 0.18, 0.96, 0.84),
            legend_text_size=0.10,
            label_pos=(0.06, 0.90),
            label_size=0.10,
            notes_start_y=0.78,
            notes_text_size=0.12,
            notes_step=0.15,
        )
        draw_notes_pad(
            p["info_notes"],
            title="Cuts used",
            notes=[
                (0.08, "Global skim cuts: CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ)"),
                (0.08, f"Histogram cuts Sig:  CUT(CUT({trange},flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892_wide,)"),
                (0.10, f"rf,KShort,Lambda)*CUTWT({sidebandCuts}). Sig: {S1_h2:.0f}, Bkg: {B_h2:.0f}"),
                # (0.08, f"Efficiency: acc. MC / thrown CUT({trange_thrown}), EFF_MIN={EFF_MIN}, {nkilled} bins zeroed"),
                (0.08, f"Bernstein(q) c_{{i}}/c_{{0}} (for AmpTools): {bern_ratio_str}"),
            ],
            title_pos=(0.06, 0.88),
            title_size=0.11,
            notes_start_y=0.76,
            notes_text_size=0.070,
            notes_step=0.09,
        )

        c.Print(pdf_path)


# ------------------------------------------------------------
# KSTAR MASS PLOTS  -- DATA and MONTE CARLO EVENT SELECTION CUTS
# ------------------------------------------------------------
def massPlots_KStar_DATA_and_MC_eventSelectionCuts(pdf_path):
    c = ROOT.TCanvas("c_kstar_data_mc", "c_kstar_data_mc", 1150, 1400)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    ROOT.FSCut.defineCut("selectKPiSystem",
        f"MASS({DecayingKShort},{PiPlus1})>0.50 && MASS({DecayingKShort},{PiPlus1})<2.00")

    hData = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(100,0.5,2.5)",
        "CUT(selectKPiSystem,bestCombo,flightLengthKShort,flightLengthLambda,rejectSigma1385,tRange0103,rf,KShort,Lambda)"
        # "CUT()"
    )

    hMC = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20,
        f"MASS({DecayingKShort},{PiPlus1})",
        "(100,0.5,2.5)",
        "CUT(selectKPiSystem,bestCombo,flightLengthKShort,flightLengthLambda,rejectSigma1385,tRange0103,rf,KShort,Lambda)"
        # "CUT()"
    )
    integral_data = integral_between(hData, 0.5, 2.0)
    integral_MC = integral_between(hMC, 0.5, 2.0)

    hData.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hData.SetYTitle("combos")
    hData.SetLineColor(ROOT.kBlack)

    hMC.SetLineColor(ROOT.kBlue -3)
    hMC.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hMC.SetFillStyle(1001)
    hMC.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hMC.SetYTitle("Combos")
    # set hMC height to match hData integral for visual comparison
    hMC.Scale(integral_data / integral_MC)
    hMC.Scale(0.3)

    hData.Draw("pE")
    hMC.Draw("hist E same")

    draw_vertical_lines(hData, [0.50, 2.00])

    draw_info_pad(
        p["info_main"],
        f"{file_label(FND_unSkimmed)}, {file_label(FND_unSkimmed_MC)}",
        legend_items=[
            (hData, "Data " "(Int: " f"{integral_data:.0f})", "pE"),
            (hMC,   "MC " "(Int: " f"{integral_MC:.0f})",   "f"),
        ],
        notes=[
            "Integrals between",
            "M(K_{S}#pi^{+}) = [0.5, 2.0] GeV / c^{2}",
        ],

        legend_box=(0.45, 0.22, 0.96, 0.84),
        legend_text_size=0.14,

        label_pos=(0.06, 0.90),
        label_size=0.16,

        notes_start_y=0.66,
        notes_text_size=0.18,
        notes_step=0.14,
    )

    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            "Global Data cuts: CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ)",
            "Global MC cuts: CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ)",
            "Histogram cuts (Data & MC): CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,tRange0103,rf,KShort,Lambda)",
        ],

        title_pos=(0.06, 0.88),
        title_size=0.16,

        notes_start_y=0.70,
        notes_text_size=0.12,
        notes_step=0.16,
    )

    c.Print(pdf_path)

# ------------------------------------------------------------
# ANGULAR PLOTS
# ------------------------------------------------------------


# ------- cosTheta Helicity eventSelection --------
def cosThetaHelicity_KShort_DATA_and_MC_eventSelectionPlot(pdf_path):

    BINS = "(36,-1.0,1.0)"
    PLOT_T_BINS = [
        # ("t0125", "tRange0125", "tRangeTHROWN0125", 0.1, 2.5),
        ("t0103", "tRange0103", "tRangeTHROWN0103", 0.1, 0.3),
        # ("t0305", "tRange0305", "tRangeTHROWN0305", 0.3, 0.5),
        # ("t0507", "tRange0507", "tRangeTHROWN0507", 0.5, 0.7),
        # ("t0710", "tRange0710", "tRangeTHROWN0710", 0.7, 1.0),
        # ("t1015", "tRange1015", "tRangeTHROWN1015", 1.0, 1.5),
        # ("t1525", "tRange1525", "tRangeTHROWN1525", 1.5, 2.5),
    ]

    c = ROOT.TCanvas("c_costheta_hel_data", "c_costheta_hel_data", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        f"HELCOSTHETA({DecayingKShort};{PiPlus1};{DecayingLambda})",
        BINS,
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,tRange0103,rf,KShort,Lambda)"
    )

    h2 = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20,
        f"HELCOSTHETA({DecayingKShort};{PiPlus1};{DecayingLambda})",
        BINS,
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,tRange0103,rf,KShort,Lambda)"
    )

    h3 = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20_THROWN,
        f"MCHELCOSTHETA({DecayingKShort};{PiPlus1};{DecayingLambda})",
        BINS,
        "CUT(tRangeTHROWN0103)"
    )

    integral_data = integral_between(h1,-1.0,1.0)
    integral_MC = integral_between(h2,-1.0,1.0)
    integral_MC_THROWN = integral_between(h3, -1.0, 1.0)

    h1.SetXTitle("cos#theta_{Helicity}(K_{S})")
    h1.SetYTitle("Combos / 5 deg.")
    h1.GetXaxis().SetNdivisions(505)
    h1.SetLineColor(ROOT.kBlack)
    h1.SetLineWidth(2)
    h1.SetMarkerStyle(20)
    h1.SetMarkerColor(ROOT.kBlack)
    h1.SetMarkerSize(0.8)
    h1.SetMinimum(0.0)
    
    h2.SetXTitle("cos#theta_{Helicity}(K_{S})")
    h2.SetYTitle("Combos / 5 deg.")
    h2.GetXaxis().SetNdivisions(505)
    h2.SetLineColor(ROOT.kBlue -3)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h2.SetFillStyle(1001)

    h3.SetXTitle("cos#theta_{Helicity}(K_{S})")
    h3.SetYTitle("Combos / 5 deg.")
    h3.GetXaxis().SetNdivisions(505)
    h3.SetLineColor(ROOT.kGreen - 6)
    h3.SetFillColorAlpha(ROOT.kGreen - 2, 0.50)
    h3.SetFillStyle(1001)
    
    h3.Draw("hist E")
    h2.Draw("hist E same")
    h1.Draw("pE same")

    draw_info_pad(
        p["info_main"],
        "#bf{Event selection plot (Not acceptance-corrected)}",
        legend_items=[(h1, "Data", "pE"),
                      (h2, "MC", "f"),
                      (h3, "THROWN", "f"),
                      ],
        notes=[
            "NOT weighted",
            "#bf{Data int. (-1.0, 1.0): }" f"{integral_data:.0f}",
            "#bf{MC int. (-1.0, 1.0): }" f"{integral_MC:.0f}",
            "#bf{THROWN int. (-1.0, 1.0): }" f"{integral_MC_THROWN:.0f}",
        ],

        # --- layout ---
        legend_box=(0.55, 0.32, 0.95, 0.80),
        legend_text_size=0.16,

        label_pos=(0.06, 0.90),
        label_size=0.14,

        notes_start_y=0.66,
        notes_text_size=0.16,
        notes_step=0.13,
    )

    draw_notes_pad(
        p["info_notes"],
        title="Cuts used:",
        notes=[
            (0.08, "DATA & MC Global cuts: CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ)"),
            (0.08, "Data hist cuts: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,"),
            (0.10, "selectKSTAR892,tRange0103,rf,KShort,Lambda)"),
            (0.08, "MC hist cuts: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,"),
            (0.10, "selectKSTAR892,tRange0103,rf,KShort,Lambda)"),
            (0.08, "THROWN hist cuts: CUT(coherentPeakTHROWN,selectKSTAR892THROWN,tRangeTHROWN0103)"),
            # (0.10, ")"),


        ],

        # --- bottom pad ---
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.075,
        notes_step=0.15,
    )

    c.Print(pdf_path)




# ------- cosThetaProduction Event Selection plot --------
# (production angle of K* in gamma-p CM frame)
def cosThetaProduction_kStar_eventSelectionSkim(pdf_path):

    BINS = "(36,-1.0,1.0)"
    PLOT_T_BINS = [
        # ("t0125", "tRange0125", "tRangeTHROWN0125", 0.1, 2.5),
        ("t0103", "tRange0103", "tRangeTHROWN0103", 0.1, 0.3),
        # ("t0305", "tRange0305", "tRangeTHROWN0305", 0.3, 0.5),
        # ("t0507", "tRange0507", "tRangeTHROWN0507", 0.5, 0.7),
        # ("t0710", "tRange0710", "tRangeTHROWN0710", 0.7, 1.0),
        # ("t1015", "tRange1015", "tRangeTHROWN1015", 1.0, 1.5),
        # ("t1525", "tRange1525", "tRangeTHROWN1525", 1.5, 2.5),
    ]

    c = ROOT.TCanvas("c_costheta_prod_data", "c_costheta_prod_data", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    COSTHETA_PROD        = f"PRODCOSTHETA({DecayingKShort},{PiPlus1};{DecayingLambda};GLUEXBEAM)"
    COSTHETA_PROD_THROWN = f"MCPRODCOSTHETA({DecayingKShort},{PiPlus1};{DecayingLambda};MCGLUEXBEAM)"

    h1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        COSTHETA_PROD,
        BINS,
        "CUT()"
    )
    h2 = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20,
        COSTHETA_PROD,
        BINS,
        "CUT()"
    )
    h3 = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20_THROWN,
        COSTHETA_PROD_THROWN,
        BINS,
        "CUT()"
    )

    integral_data      = integral_between(h1, -1.0, 1.0)
    integral_MC        = integral_between(h2, -1.0, 1.0)
    integral_MC_THROWN = integral_between(h3, -1.0, 1.0)

    XT = "cos#theta_{K*}^{prod} (#gamma p CM)"
    for h in (h1, h2, h3):
        h.SetXTitle(XT)
        h.SetYTitle("Combos / bin")
        h.GetXaxis().SetNdivisions(505)

    h1.SetLineColor(ROOT.kBlack); h1.SetLineWidth(2)
    h1.SetMarkerStyle(20); h1.SetMarkerColor(ROOT.kBlack); h1.SetMarkerSize(0.8)
    h1.SetMinimum(0.0)

    h2.SetLineColor(ROOT.kBlue - 3)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30); h2.SetFillStyle(1001)
    # scale h2 to match h1 integral for visual comparison
    h2.Scale(integral_data / integral_MC)

    h3.SetLineColor(ROOT.kGreen - 6)
    h3.SetFillColorAlpha(ROOT.kGreen - 2, 0.50); h3.SetFillStyle(1001)
    # scale h3 to match h1 integral for visual comparison
    h3.Scale(integral_data / integral_MC_THROWN)

    h3.Draw("hist E")
    h2.Draw("hist E same")
    h1.Draw("pE same")

    draw_info_pad(
        p["info_main"],
        "#bf{Event selection plot (Not acceptance-corrected)}",
        legend_items=[(h1, "Data", "pE"),
                      (h2, "Accpted MC", "f"),
                      (h3, "THROWN MC", "f")],
        notes=[
            "K* production angle, #gamma p CM frame",
            "NOT weighted",
            "#bf{Data int. (-1.0, 1.0): }"   f"{integral_data:.0f}",
            "#bf{MC int. (-1.0, 1.0): }"     f"{integral_MC:.0f}",
            "#bf{THROWN int. (-1.0, 1.0): }" f"{integral_MC_THROWN:.0f}",
        ],
        legend_box=(0.55, 0.32, 0.95, 0.80),
        legend_text_size=0.16,
        label_pos=(0.06, 0.90),
        label_size=0.14,
        notes_start_y=0.66,
        notes_text_size=0.14,
        notes_step=0.12,
    )

    draw_notes_pad(
        p["info_notes"],
        title="Cuts used:",
        notes=[
            (0.08, "DATA & MC global (skim) cuts: CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,"),
            (0.10, "targetZ)"),
            (0.08, "Data skim cuts: CUT()"),
            (0.08, "THROWN global cuts: CUT(coherentPeakTHROWN)"),
            (0.08, "Variable: PRODCOSTHETA(K*;#Lambda;beam), boosted to #gamma p CM"),
        ],
        title_pos=(0.06, 0.88),
        title_size=0.11,
        notes_start_y=0.72,
        notes_text_size=0.075,
        notes_step=0.14,
    )

    c.Print(pdf_path)



# ------- cosTheta vs Lambda Pi EVENT SELECTION SKIM --------
def cosTheta_vs_lambdaPi_eventSelection(pdf_path):

    BINS = "(36,-1.0,1.0)"
    PLOT_T_BINS = [
        # ("t0125", "tRange0125", "tRangeTHROWN0125", 0.1, 2.5),
        ("t0103", "tRange0103", "tRangeTHROWN0103", 0.1, 0.3),
        # ("t0305", "tRange0305", "tRangeTHROWN0305", 0.3, 0.5),
        # ("t0507", "tRange0507", "tRangeTHROWN0507", 0.5, 0.7),
        # ("t0710", "tRange0710", "tRangeTHROWN0710", 0.7, 1.0),
        # ("t1015", "tRange1015", "tRangeTHROWN1015", 1.0, 1.5),
        # ("t1525", "tRange1525", "tRangeTHROWN1525", 1.5, 2.5),
    ]

    c = ROOT.TCanvas("c_costheta_hel_data", "c_costheta_hel_data", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h = fs_get_th2(
        FND_eventSelectionCuts_ALLpols,
        f"HELCOSTHETA({DecayingKShort};{PiPlus1};{DecayingLambda}):MASS({DecayingLambda},{PiPlus1})",
        "(36,0.6,2.5,36,-1.0,1.0)",
        f"CUT(flightLengthKShort,flightLengthLambda,selectKSTAR892,rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)"
    )

    # integral = integral_between(h,-1.0,0.5)

    h.SetXTitle("M(#Lambda#pi^{+}) [GeV/c^{2}]")
    h.SetYTitle("cos#theta_{Helicity}(K_{S})")
    h.GetXaxis().SetNdivisions(505)
    h.SetLineColor(ROOT.kBlack)
    h.SetLineWidth(2)
    h.SetMarkerStyle(20)
    h.SetMarkerColor(ROOT.kBlack)
    h.SetMarkerSize(0.8)
    h.SetMinimum(0.0)
    h.Draw("colz")

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols) + "#bf{ (Not acceptance-corrected)}",
        legend_items=[(h, "Event Selection skim", "colz")],
        notes=[
            # "#bf{Integral (-1.0, 0.5): }" f"{integral:.0f}",
        ],

        # --- layout ---
        legend_box=(0.55, 0.32, 0.95, 0.80),
        legend_text_size=0.16,

        label_pos=(0.06, 0.90),
        label_size=0.14,

        notes_start_y=0.66,
        notes_text_size=0.16,
        notes_step=0.13,
    )

    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "GeneralCuts_eventSelection: CUT(tRange0103,chi2DOF,unusedE,unusedTracks,coherentPeak,targetZ)"),
            (0.08, "Histogram cuts: CUT(flightLengthKShort,flightLengthLambda,selectKSTAR892,"),
            (0.10, "rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)"),
        ],

        # --- bottom pad ---
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.075,
        notes_step=0.15,
    )

    c.Print(pdf_path)

if __name__ == "__main__":
    main()