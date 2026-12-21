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
allPlots = "plots/plots_globalCuts.pdf"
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

    # # GLOBAL CUT / EVENT-SELECTION PLOTS
    unusedShowerEnergy(allPlots)
    unusedTracks(allPlots)
    numberOfCombos(allPlots)
    RFDeltaT_vs_numberOfCombos(allPlots)
    RFDeltaT(allPlots)
    productionVertex(allPlots)
    tRange(allPlots)
    coherentPeak(allPlots)
    chi2DOF(allPlots)
    flightLengthLambda(allPlots)
    flightLengthKShort(allPlots)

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
# t-range strings for the global-cut QA plots (single source of truth)
#   QA plots cut on the EVENT-SELECTION t-range (T_BIN_EVENT_SELECTION).
#   tuple fields: (label, reco_cut_name, thrown_cut_name, lo, hi)
#   [0] = (0.1, 2.5) full range;  [1] = (0.1, 1.0)  -- change the index to switch.
# =========================================================
_, TRANGE, TRANGE_THROWN, TRANGE_LO, TRANGE_HI = T_BIN_EVENT_SELECTION[0]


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


# ============================================================
# Unused shower energy
# ============================================================
def unusedShowerEnergy(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_unusedE", "c_eventCuts_unusedE", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        "EnUnusedSh",
        "(100,0.06,2.5)",
        f"CUT({TRANGE},rf)"
    )
    h1.SetXTitle("Unused shower energy [GeV]")
    h1.SetYTitle("Combos")
    h1.SetLineColor(ROOT.kBlack)

    h1b = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20,
        "EnUnusedSh",
        "(100,0.06,2.5)",
        f"CUT({TRANGE},rf)"
    )
    h1b.SetXTitle("Unused shower energy [GeV]")
    h1b.SetYTitle("Combos")
    h1b.SetLineColor(ROOT.kBlue)
    h1b.SetFillColor(ROOT.kBlue - 5)

    integral_data = integral_between(h1, 0.1, 2.5)
    integral_MC_raw   = integral_between(h1b, 0.1, 2.5)
    if integral_MC_raw > 0:
        scaleFactor = integral_data / integral_MC_raw
        h1b.Scale(scaleFactor)
    else:
        print("WARNING: MC integral is zero, not scaling")
    integral_MC_scaled = integral_between(h1b, 0.1, 2.5)

    # after scaling
    h1b.SetMinimum(0.5)
    h1.SetMinimum(0.5)

    h1b.Draw("hist")
    h1.Draw("pE same")   # use E1 instead of pE for safer error bars

    # p["plot"].SetLogy(1)
    p["plot"].Modified()
    p["plot"].Update()


    if bggen:
        draw_mc_same(
            FND_eventSelectionCuts_MC_sp18fa18sp20, "EnUnusedSh", "(100,0.0,1.0)",
            "CUT()"
        )

    draw_info_pad(
        p["info_main"],
        "#bf{No cut on this var. in analysis.}",
        legend_items=[(h1, "Data " "(integral: " f"{integral_data:.0f})", "pE"),
                      (h1b, f"MC scaled (raw: {integral_MC_raw:.0f} -> scaled: {integral_MC_scaled:.0f})", "f"),
                      ],
        # notes=["Cut: E_{unused} < 0.1 GeV", "log scale"],
        notes=["Unused Shower Energy",
                # "Log scale",
               "Integral between (0.1, 2.5)"
               ],
        
        # middle pad tweaks
        legend_box=(0.33, 0.18, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            "Global cuts: CUT(chi2DOF,unusedTracks,coherentPeak,targetZ)",
            f"Histogram cuts: CUT({TRANGE},rf)",
            "#bf{Notes:} Signal MC in good agreement with DATA.  Therefore, it is ",
            "unlikely events from #it{Unused shower energy} are wrong topology.",
            "#bf{Further Study:} consider generating background MC with different",
             "topology (i.e. an extra #pi^{0}, etc.) and compare #it{that} to data.",
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.12,

    )

    c.Print(pdf_path)

# ============================================================
# Unused tracks
# ============================================================
def unusedTracks(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_unusedTracks", "c_eventCuts_unusedTracks", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_unSkimmed,
        "NumUnusedTracks",
        "(100,-1.25,1.25)",
        "CUT(rf,chi2DOF,coherentPeak,targetZ)"
    )
    h1.SetXTitle("Unused tracks")
    h1.SetYTitle("Combos")
    h1.SetLineColor(ROOT.kBlack)

    h2 = fs_get_th1(
        FND_unSkimmed_MC,
        "NumUnusedTracks",
        "(100,-1.25,1.25)",
        "CUT(rf,chi2DOF,coherentPeak,targetZ)"
    )
    h2.SetXTitle("Unused tracks")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColor(ROOT.kBlue - 5)

    integral_data = integral_between(h1, -1.25, 1.25)
    integral_MC_raw   = integral_between(h2, -1.25, 1.25)
    if integral_MC_raw > 0:
        scaleFactor = integral_data / integral_MC_raw
        h2.Scale(scaleFactor)
    else:
        print("WARNING: MC integral is zero, not scaling")
    integral_MC_scaled = integral_between(h2, -1.25, 1.25)

    h2.Draw("hist")
    h1.Draw("same pE")

    if bggen:
        draw_mc_same(
            FND_unSkimmed, "NumUnusedTracks", "(100,0.0,1.0)",
            "CUT()"
        )

    draw_info_pad(
        p["info_main"],
        "#bf{Data and MC.}",
        legend_items=[(h1, f"Data (integral: {integral_data:.0f})", "pE"),
                      (h2, f"MC scaled (raw: {integral_MC_raw:.0f} -> scaled: {integral_MC_scaled:.0f})", "f"),
                      ],
        # notes=["Cut: E_{unused} < 0.1 GeV", "log scale"],
        notes=["Unused Tracks",
               "Cut value: N_{unused} < 1",
               ],
        
        # middle pad tweaks
        legend_box=(0.33, 0.18, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            "Global cuts: CUT()",
            "Histogram cuts: CUT(rf,chi2DOF,coherentPeak,targetZ)",
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.12,

    )

    c.Print(pdf_path)

# ============================================================
# Combos  --  effect of the bestCombo (HybridChi2Rank==1) selection
# ============================================================
def numberOfCombos(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_NumCombos", "c_eventCuts_NumCombos", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    BINS = "(20,0.0,40.0)"   # 1 bin per combo count

    # ---- DATA, no bestCombo ----
    hData = fs_get_th1(
        FND_unSkimmed,
        "NumCombos", BINS,
        "CUT(chi2DOF,unusedTracks,coherentPeak,targetZ,flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892)*CUTWT(rf,KShort,Lambda)"
    )
    
    # ---- DATA, with bestCombo ----
    hData_best = fs_get_th1(
        FND_unSkimmed,
        "NumCombos", BINS,
        "CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ,flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892)*CUTWT(rf,KShort,Lambda)"
    )


    int_data      = integral_between(hData,      0.0, 40.0)
    int_data_best = integral_between(hData_best, 0.0, 40.0)

    hData.SetXTitle("Combinations per event")
    hData.SetYTitle("Combinations")        # or "Entries" to cover both series honestly

    hData.SetLineColor(ROOT.kBlack)
    hData.SetMarkerColor(ROOT.kBlack)

    hData_best.SetLineColor(ROOT.kBlue)
    hData_best.SetLineWidth(2)
    hData_best.SetFillColor(ROOT.kBlue -5)

    hData.SetMinimum(0.0)
    # hData.SetMaximum(1.3 * hData.GetMaximum())
    hData.Draw("pE")
    hData_best.Draw("hist same")
    p["plot"].Modified(); p["plot"].Update()

    draw_info_pad(
        p["info_main"],
        "#bf{Effect of best-combo selection}",
        legend_items=[
            (hData,      f"Data, no bestCombo (int: {int_data:.0f})", "pE"),
            (hData_best, f"Data, bestCombo (int: {int_data_best:.0f})", "f"),
        ],
        notes=[
            "Combos per event, before/after",
            "the best-combo (rank==1) cut",
        ],

        # middle pad tweaks
        legend_box=(0.38, 0.18, 0.96, 0.84),
        legend_text_size=0.13,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.68,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "Global skim cuts: CUT()"),
            (0.08, "Data, no bestCombo: CUT(chi2DOF,unusedTracks,coherentPeak,targetZ,flightLengthKShort,"),
            (0.10, "flightLengthLambda,rejectSigma1385,selectKSTAR892)*CUTWT(rf,KShort,Lambda)"),
            (0.08, "Data, with bestCombo: CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ,"),
            (0.10, "flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892)"),
            (0.10, "*CUTWT(rf,KShort,Lambda)"),
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.085,
        notes_step=0.11,
    )

    c.Print(pdf_path)


# ============================================================
# Combos vs. Beam photons
# ============================================================
def RFDeltaT_vs_numberOfCombos(pdf_path):
    c = ROOT.TCanvas("c_RFDeltaT_vs_numberOfCombos", "c_RFDeltaT_vs_numberOfCombos", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()
    ROOT.gPad.SetRightMargin(0.16)

    # ---- DATA, with bestCombo ----
    hData_RFDeltaT_vs_bestCombo = fs_get_th2(FND_eventSelectionCuts_ALLpols, 
        "NumCombos:RFDeltaT", "(100,-18.0,18.0,20,0.0,40.0)","CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)"
    )

    hData_RFDeltaT_vs_bestCombo.SetXTitle("RFDeltaT [ns]")
    hData_RFDeltaT_vs_bestCombo.SetYTitle("NumCombos per event")
    hData_RFDeltaT_vs_bestCombo.Draw("colz")

    draw_info_pad(
        p["info_main"],
        "#bf{Compare combos per event vs. RFDeltaT}",
        legend_items=[
        ],
        notes=[
            "bestCombo = HybridChi2Rank==1",
            "(one combo per photon)",
        ],

        # middle pad tweaks
        legend_box=(0.38, 0.18, 0.96, 0.84),
        legend_text_size=0.13,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.68,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "Global skim cuts: CUT(CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ))"),
            (0.08, "Cuts: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,"),
            (0.10, "rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)"),
            (0.08, "bestCombo = HybridChi2Rank==1 (one combo per photon)"),
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.085,
        notes_step=0.11,
    )

    c.Print(pdf_path)

# ============================================================
# RFDeltaT
# ============================================================
def RFDeltaT(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_RFDeltaT", "c_eventCuts_RFDeltaT", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        "RFDeltaT",
        "(100,-18.0,18.0)",
        "CUT()"
    )
    h1.SetXTitle("RFDeltaT")
    h1.SetYTitle("Count")
    h1.SetLineColor(ROOT.kBlack)
    h1.SetFillColorAlpha(ROOT.kBlack, 0.10)
    h1.SetFillStyle(1001)

    h2 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        "RFDeltaT",
        "(100,-18.0,18.0)",
        "CUT(rf)"
    )
    h2.SetXTitle("RFDeltaT")
    h2.SetYTitle("Count")
    h2.SetLineColor(ROOT.kRed)
    h2.SetFillColorAlpha(ROOT.kRed, 0.60)

    h3 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        "RFDeltaT",
        "(100,-18.0,18.0)",
        "CUT()*CUTSB(rf)"
    )
    h3.SetXTitle("RFDeltaT")
    h3.SetYTitle("Count")
    h3.SetLineColor(ROOT.kMagenta)
    h3.SetFillColorAlpha(ROOT.kMagenta, 0.60)

    h4 = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20,
        "RFDeltaT",
        "(100,-18.0,18.0)",
        "CUT()"
    )
    h4.SetLineColor(ROOT.kBlue)
    h4.SetFillColor(ROOT.kBlue - 5)
    h4.SetXTitle("RFDeltaT")
    h4.SetYTitle("Count")
    

    integral_data = integral_between(h1, -2.04, 2.04)
    integral_MC_raw   = integral_between(h4, -2.04, 2.04)

    # scale h4 to match h1 integral
    if integral_MC_raw > 0:
        scaleFactor = (integral_data / integral_MC_raw)/2.0 # scale by 1/2 for visualization.
        h4.Scale(scaleFactor)

    # h4.Draw("hist E")
    h2.Draw("hist E")
    h3.Draw("hist E same")
    h1.Draw("hist E same")
    h4.Draw("hist E same")



    if bggen:
        draw_mc_same(
            FND_eventSelectionCuts_ALLpols, "RFDeltaT", "(100,-18.0,18.0)",
            "CUT()"
        )

    draw_info_pad(
        p["info_main"],
        "#bf{Data}",
        legend_items=[(h1, "Data", "f"),
                      (h2, "Data (prompt region)", "f"),
                      (h3, "Data (sideband region, #it{weighted})", "f"),
                      (h4, "Monte Carlo (scaled down below data)", "f"),
                      ],
        notes=["Prompt peak: |RFDeltaT| < 2.004 ns",
               "Out of time: |RFDeltaT| > 6.0 ns",
               ],
        
        # middle pad tweaks
        # xmin, ymin, xmax, ymax
        legend_box=(0.42, 0.20, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.16,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "Global cuts: CUT(chi2DOF,unusedTracks,coherentPeak,targetZ)"),
            (0.08, "Data cuts: CUT()"),
            (0.08, "Data prompt peak region cut: CUT(rf)"),
            (0.08, "Data sideband region cut: CUT()*CUTSB(rf)"),
            (0.08, "Monte Carlo (MC) cuts: CUT()"),
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.12,

    )

    c.Print(pdf_path)

# ============================================================
# Production vertex z
# ============================================================
def productionVertex(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_targetZ", "c_eventCuts_targetZ", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()
    ROOT.gPad.SetLogy(False)

    h1 = fs_get_th1(
        FND_unSkimmed,
        "ProdVz",
        "(100,40.0,90.0)",
        f"CUT({TRANGE},rf,chi2DOF,unusedTracks,coherentPeak)"
    )
    h1.SetXTitle("Production vertex z-position [cm]")
    h1.SetYTitle("Combos")
    h1.Draw("pE")

    h2 = fs_get_th1(
        FND_unSkimmed,
        "ProdVz",
        "(100,40.0,90.0)",
        f"CUT({TRANGE},rf,chi2DOF,unusedTracks,coherentPeak,targetZ)"
    )
    h2.SetXTitle("Production vertex z-position [cm]")
    h2.SetYTitle("Combos")
    # set color as my standard blue
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColor(ROOT.kBlue - 5)
    h2.Draw("hist same")

    h3 = fs_get_th1(
        FND_unSkimmed_MC,
        "ProdVz",
        "(100,40.0,90.0)",
        f"CUT({TRANGE},rf,chi2DOF,unusedTracks,coherentPeak)"
    )
    h3.SetXTitle("Production vertex z-position [cm]")
    h3.SetYTitle("Combos")
    # set color as my standard blue
    h3.SetLineColor(ROOT.kMagenta)
    h3.SetFillColorAlpha(ROOT.kMagenta, 0.40)
    # scale MC to match data integral
    integral_data = integral_between(h1, 40.0, 90.0)
    integral_MC_raw   = integral_between(h3, 40.0, 90.0)
    if integral_MC_raw > 0:
        scaleFactor = integral_data / integral_MC_raw
        h3.Scale(scaleFactor)
    h3.Draw("hist same")

    if bggen:
        draw_mc_same(
            FND_unSkimmed, "ProdVz", "(100,40.0,90.0)",
            f"CUT({TRANGE},rf,chi2DOF,unusedTracks,coherentPeak)"
        )
    draw_vertical_lines(h1, [51.2, 78.8])

    draw_info_pad(
        p["info_main"],
        file_label(FND_unSkimmed),
        legend_items=[(h1, "Data without targetZ cut", "pE"),
                      (h2, "Data with targetZ cut", "f"),
                      (h3, "MC without targetZ cut", "f")],
        notes=["Cut: 51.2 < V_{z} < 78.8 cm"],

        # middle pad tweaks
        legend_box=(0.33, 0.18, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.12,

        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,


    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            "Global cuts: CUT()",
            f"Cuts without targetZ: CUT({TRANGE},rf,chi2DOF,unusedTracks,coherentPeak)",
            f"Cuts with targetZ: CUT({TRANGE},rf,chi2DOF,unusedTracks,coherentPeak,targetZ)",
            f"MC cuts without targetZ: CUT({TRANGE},rf,chi2DOF,unusedTracks,coherentPeak)",
            "Plotted variable: ProdVz",
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.08,
        notes_step=0.12,

    )

    c.Print(pdf_path)


# ============================================================
# t-range  (displays the physics bins from T_BINS)
# ============================================================
def tRange(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_tRange", "c_eventCuts_tRange", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    T_VAR       = f"abs(-1*MASS2(GLUEXBEAM,-{DecayingKShort},-{PiPlus1}))"   # reco t
    T_VAR_THROWN = "abs(-1*MCMASS2(MCGLUEXBEAM,-2,-3))"                        # thrown t  (see note)
    T_BINS_STR  = "(100,0,3.0)"

    # --- physics bins to display, derived from T_BINS ---
    # edges: all bin boundaries (deduped); sub-bins: bins that don't contain another bin
    _edges = sorted({b[3] for b in T_BINS} | {b[4] for b in T_BINS})
    _subbins = [b for b in T_BINS
                if not any(o is not b and b[3] <= o[3] and o[4] <= b[4]
                           and (b[3] < o[3] or o[4] < b[4]) for o in T_BINS)]
    _tbin_notes = [f" {b[3]:.1f} < -t < {b[4]:.1f}" for b in _subbins]

    # ---- raw data (sideband-subtracted) ----
    hData_raw = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        T_VAR, T_BINS_STR,
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)"
    )

    # ---- accepted MC: binned in THROWN t, with reco selection cuts ----
    hAccMC = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20,
        T_VAR_THROWN, T_BINS_STR,           # <-- thrown t for binning (migration-free efficiency)
        "CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892,KShort,Lambda)*CUTWT(KShort,Lambda)"
    )

    # ---- thrown MC: generated sample, thrown t ----
    hGenMC = fs_get_th1(
        FND_eventSelectionCuts_MC_sp18fa18sp20_THROWN,
        T_VAR_THROWN, T_BINS_STR,
        "CUT()"             # match whatever generation-level cuts define the sample
    )

    hEff = hAccMC.Clone("hEff_t"); keep(hEff)
    hEff.Divide(hGenMC)

    EFF_MIN = 0.001
    for i in range(1, hEff.GetNbinsX() + 1):
        if hGenMC.GetBinContent(i) == 0 or hEff.GetBinContent(i) < EFF_MIN:
            hEff.SetBinContent(i, 0.0); hEff.SetBinError(i, 0.0)

    hData_effCorr = hData_raw.Clone("hData_t_accCorr"); keep(hData_effCorr)
    hData_effCorr.Divide(hEff)

    hData_effCorr.SetXTitle("-t [GeV^{2}]")
    hData_effCorr.SetYTitle("corrected yield / bin")
    hData_effCorr.SetMinimum(0.5)
    hData_effCorr.SetLineColor(ROOT.kBlack)

    hGenMC.SetXTitle("-t [GeV^{2}]")
    hGenMC.SetYTitle("Combos")
    hGenMC.SetLineColor(ROOT.kBlue)
    hGenMC.SetFillColor(ROOT.kBlue - 5)

    integral_data = integral_between(hData_effCorr, 0.0, 3.0)
    integral_MC = integral_between(hGenMC, 0.0, 3.0)

    if integral_MC > 0:
        hGenMC.Scale(integral_data / integral_MC)
        integral_MC_scaled = integral_between(hGenMC, 0.0, 3.0)

    else:
        integral_MC_scaled = 0.0
        print("WARNING: MC integral is zero, not scaling")

    hGenMC.Draw("hist E")
    hData_effCorr.Draw("pE1 same")

    p["plot"].SetLogy(1)                  # on the plot pad (already current from cd() at top)
    p["plot"].Modified()
    p["plot"].Update()                    # finalize range BEFORE the lines read it


    # --- fit DATA t-slope (straight line on log-y == exponential) ---
    t_fit_lo, t_fit_hi = 0.5, 2.5
    fit_slope = ROOT.TF1("fit_tslope", "[0]*exp([1]*x)", t_fit_lo, t_fit_hi)
    b0 = hData_effCorr.GetBinContent(hData_effCorr.FindBin(t_fit_lo))     # value near the low edge
    fit_slope.SetParameter(0, b0 / math.exp(-2.3 * t_fit_lo))  # back out the intercept
    fit_slope.SetParameter(1, -2.3)
    hData_effCorr.Fit(fit_slope, "R0")
    keep(fit_slope)

    fit_slope.SetLineColor(ROOT.kRed)
    fit_slope.SetLineWidth(2)
    fit_slope.Draw("same")

    b_slope1 = fit_slope.GetParameter(1); b_err1 = fit_slope.GetParError(1)

    draw_vertical_lines(hData_effCorr, _edges, color=ROOT.kGray + 1)

    if bggen:
        draw_mc_same(
            FND_eventSelectionCuts_ALLpols,
            f"abs(-1*MASS2(GLUEXTARGET,-{DecayingLambda}))",
            "(100,0,3.0)",
            "CUT(rf)"
        )

    draw_info_pad(
        p["info_main"],
        "#bf{t-bins used in analysis:}",
        legend_items=[
            (hData_effCorr, "Data (acceptanc corrected)", "pE1"),
            (hGenMC, "THROWN MC", "f"),
            (fit_slope, f"Data fit: slope = {b_slope1:.2f} #pm {b_err1:.2f}", "l"),
        ],
        notes=_tbin_notes,

        # middle pad tweaks
        legend_box=(0.33, 0.18, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.76,
        notes_text_size=0.12,
        notes_step=0.13,

    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "Global cuts: CUT(chi2DOF,unusedTracks,coherentPeak,targetZ)"),
            (0.08, "Data Hist cuts: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,"),
            (0.10, "selectKSTAR892,rf,KShort,Lambda)*CUTWT(rf,KShort,Lambda)"),
            (0.08, "MC Hist cuts: CUT(flightLengthKShort,flightLengthLambda,rejectSigma1385,"),
            (0.10, "selectKSTAR892,KShort,Lambda)*CUTWT(KShort,Lambda)"),
            (0.08, f"Plotted variable: abs(-1*MASS2(GLUEXBEAM,-{DecayingKShort},-{PiPlus1}))"),
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.12,

    )

    c.Print(pdf_path)




# ============================================================
# Coherent peak / Beam energy
# ============================================================
def coherentPeak(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_beamE", "c_eventCuts_beamE", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_unSkimmed,
        "EnPB",
        "(100,5,12)",
        "CUT(rf,chi2DOF,unusedTracks,targetZ)"
    )
    h1.SetXTitle("E_{beam} [GeV]")
    h1.SetYTitle("Combos")
    h1.Draw("pE")

    h2 = fs_get_th1(
        FND_unSkimmed,
        "EnPB",
        "(100,5,12)",
        "CUT(rf,chi2DOF,unusedTracks,targetZ,coherentPeak)"
    )
    h2.SetXTitle("E_{beam} [GeV]")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColor(ROOT.kBlue - 5)
    h2.Draw("hist same")


    if bggen:
        draw_mc_same(
            FND_unSkimmed, "EnPB", "(125,5,12)",
            "CUT(rf,chi2DOF,unusedTracks,targetZ)"
        )
    draw_vertical_lines(h1, [8.2, 8.8])
    draw_vertical_lines(h1, [8.0, 8.6], color=ROOT.kRed)

    draw_info_pad(
        p["info_main"],
        file_label(FND_unSkimmed),
        legend_items=[(h1, "Data", "pE"), (h2, "Data with coherent peak", "f")],
        notes=["Coherent peak", 
               "8.2 < E_{beam} < 8.8 GeV (GlueX I, blue lines)",
               "8.0 < E_{beam} < 8.6 GeV (GlueX II, red lines)",
               ],

        # middle pad tweaks
        legend_box=(0.54, 0.18, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,

    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            "Global cuts: CUT()",
            "Histogram cuts: CUT(rf,chi2DOF,unusedTracks,targetZ)",
            "Plotted variable: EnPB",
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.12,

    )

    c.Print(pdf_path)


# ============================================================
# chi2/dof
# ============================================================
def chi2DOF(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_chi2", "c_eventCuts_chi2", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_unSkimmed,
        "Chi2DOF",
        "(80,0,20)",
        f"CUT({TRANGE},rf,unusedTracks,coherentPeak,targetZ)"
    )
    h1.SetXTitle("#chi^{2}/dof")
    h1.SetYTitle("Combos")
    h1.Draw("pE")

    h2 = fs_get_th1(
        FND_unSkimmed,
        "Chi2DOF",
        "(80,0,20)",
        f"CUT({TRANGE},rf,unusedTracks,coherentPeak,targetZ,chi2DOF)"
    )
    h2.SetXTitle("#chi^{2}/dof")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColor(ROOT.kBlue - 5)
    h2.Draw("hist same")

    if bggen:
        draw_mc_same(
            FND_unSkimmed, "Chi2DOF", "(80,0,20)",
            f"CUT({TRANGE},rf,unusedTracks,coherentPeak,targetZ)"
        )
    draw_vertical_lines(h1, [5.0])

    draw_info_pad(
        p["info_main"],
        file_label(FND_unSkimmed),
        legend_items=[(h1, "Data without chi2DOF cut", "pE"),
                      (h2, "Data with chi2DOF cut", "f")],
        notes=["Cut: #chi^{2}/dof < 5"],

        # middle pad tweaks
        legend_box=(0.33, 0.18, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,

    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            (0.08, "Global cuts: CUT()"),
            (0.08, f"Cuts without chi2DOF: CUT({TRANGE},rf,unusedTracks,"),
            (0.10, "coherentPeak,targetZ)"),
            (0.08, f"Cuts with chi2DOF: CUT({TRANGE},rf,unusedTracks,"),
            (0.10, "coherentPeak,targetZ,chi2DOF)"),
            (0.08, "Plotted variable: Chi2DOF"),
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.12,

    )

    c.Print(pdf_path)


# ============================================================
# Flight length for Lambda
# ============================================================
def flightLengthLambda(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_lambdaFL", "c_eventCuts_lambdaFL", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        "VeeLP1",
        "(60,0,10)",
        f"CUT({TRANGE},rf)"
    )
    h1.SetXTitle("#Lambda flight length [cm]")
    h1.SetYTitle("Combos")
    h1.Draw("pE")
    # draw_vertical_lines(h1, [2.0])

    h2 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        "VeeLP1",
        "(60,0,10)",
        f"CUT({TRANGE},rf,flightLengthLambda)"
    )
    h2.SetXTitle("#Lambda flight length [cm]")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColor(ROOT.kBlue - 5)
    h2.Draw("hist same")

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[(h1, "Data", "pE"), (h2, "Data with flight length cut", "f")],
        notes=["Cut: L_{#Lambda} > 2 cm"],

        # middle pad tweaks
        legend_box=(0.33, 0.18, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,

    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            "Global cuts: CUT(chi2DOF,unusedTracks,coherentPeak,targetZ)",
            f"Cuts without flight length: CUT({TRANGE},rf)",
            f"Cuts with flight length: CUT({TRANGE},rf,flightLengthLambda)",
            "Plotted variable: VeeLP1",
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.12,

    )

    c.Print(pdf_path)


# ============================================================
# Flight length for KShort
# ============================================================
def flightLengthKShort(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_kshortFL", "c_eventCuts_kshortFL", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    h1 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        "VeeLP2",
        "(60,0,10)",
        f"CUT({TRANGE},rf)"
    )
    h1.SetXTitle("K_{S} flight length [cm]")
    h1.SetYTitle("Combos")
    h1.Draw("pE")

    h2 = fs_get_th1(
        FND_eventSelectionCuts_ALLpols,
        "VeeLP2",
        "(60,0,10)",
        f"CUT({TRANGE},rf,flightLengthKShort)"
    )
    h2.SetXTitle("K_{S} flight length [cm]")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColor(ROOT.kBlue - 5)
    h2.Draw("hist same")

    # draw_vertical_lines(h7, [2.0])

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[(h1, "Data", "pE"), (h2, "Data with flight length cut", "f")],
        notes=["Cut: L_{K_{S}} > 2 cm"],

        # middle pad tweaks
        legend_box=(0.33, 0.18, 0.96, 0.84),
        legend_text_size=0.12,

        label_pos=(0.06, 0.90),
        label_size=0.10,

        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,

    )
    draw_notes_pad(
        p["info_notes"],
        title="Cuts used",
        notes=[
            "Global cuts: CUT()",
            f"Cuts without flight length: CUT({TRANGE},rf)",
            f"Cuts with flight length: CUT({TRANGE},rf,flightLengthKShort)",
            "Plotted variable: VeeLP2",
        ],

        # bottom pad tweaks
        title_pos=(0.06, 0.88),
        title_size=0.11,

        notes_start_y=0.72,
        notes_text_size=0.10,
        notes_step=0.12,

    )

    c.Print(pdf_path)


if __name__ == "__main__":
    main()