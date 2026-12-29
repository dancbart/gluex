import math
import sys, os
import time
import glob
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

# Histogram caching uses FSRoot's built-in cache (FSModeHistogram read/dumpHistogramCache).
#   - Cosmetic edits (axes, colors, legends, scaling) re-run instantly from the cache.
#   - Changing a variable, binning, cut string, or file automatically misses and rescans that histogram.
#   - To force a full rebuild (e.g. after editing a cut DEFINITION in cuts_kStar.py):
#       rm plots/plots_globalCuts.cache.*
CACHE = "plots/plots_globalCuts"   # FSRoot writes plots/plots_globalCuts.cache.*

# RF sideband weight is 1/6 in cuts_kStar.py (defineCut("rf", ..., 1.0/6.0)).
# Multiply CUTSBWT(rf) histograms by this to show the unweighted sideband sample.
RF_SB_SCALE = 6.0

from gluex_style import gluex_style
gluex_style()

# ------------------------------------------------------------
# Main
# ------------------------------------------------------------
def main():
    t0 = time.time()
    os.makedirs("plots", exist_ok=True)

    if glob.glob(CACHE + ".cache*"):                 # skip on the very first run
        ROOT.FSModeHistogram.readHistogramCache(CACHE)

    c_doc = ROOT.TCanvas("c_doc", "", 1000, 1300); keep(c_doc)
    c_doc.Print(f"{allPlots}[")

    # GLOBAL CUT / EVENT-SELECTION PLOTS
    for plot in (unusedShowerEnergy, unusedTracks, numberOfCombos,
                 RFDeltaT_vs_numberOfCombos, RFDeltaT, productionVertex,
                 tRange, coherentPeak, chi2DOF, flightLengthLambda,
                 flightLengthKShort):
        plot(allPlots)
        ROOT.FSModeHistogram.dumpHistogramCache(CACHE)   # save progress after every page

    # close the multipage PDF
    c_doc.Print(f"{allPlots}]")

    print(f"Total execution time: {time.time()-t0:.1f} s")

# ------------------------------------------------------------
# Files
# ------------------------------------------------------------
FND_unSkimmed = "/volatile/halld/home/dbarton/pipkslamb/data/sp18fa18sp20/tree_pipkslamb__B4_M16_M18_FSFlat_sum_*_sp18fa18sp20_40856_73266.root"
# Note: if you ever re-hadd that merged main MC file below (or any other file who has a ranking friend tree), regenerate the *root.HybridChi2Rank "sidecar file" the same way, same period order (sp18->fa18->sp20), or the alignment breaks silently, and 'best combo' cuts will not get applied, and you won't know it!
FND_unSkimmed_MC = "/volatile/halld/home/dbarton/pipkslamb/mc/spring2018/PS10092026/root/trees/flatten/tree_pipkslamb__B4_M16_M18_gen_amp_V2_FSflat_sum_sp18fa18sp20.root"

FND_eventSelectionCuts_ALLpols = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_pol*.root"
FND_eventSelectionCuts_MC_sp18fa18sp20 = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_MC_????.root"
FND_eventSelectionCuts_MC_sp18fa18sp20_THROWN = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_THROWN_MC_sp18fa18sp20.root"

UNSKIMMED_FILES = {FND_unSkimmed, FND_unSkimmed_MC}


# Label each plot as either DATA or Monte Carlo:
def file_label(fname):
    s = fname.lower()
    return "MC" if ("mc" in s or "bggen" in s) else "Data"


# =========================================================
# Event-selection cut system
#   Principle: every histogram gets ALL cuts, EXCEPT the cut on the
#   variable being plotted (an "N-1" distribution).
#
#   all_cuts(exclude=..., mc=..., fnd=...)
#     fnd: the file the histogram reads. If it is an event-selection skim,
#          the skim cuts (NEEDS_UNSKIMMED) are already baked in and are
#          left out of the string (faster: no friend-tree read for bestCombo).
# =========================================================
ALL_CUT_NAMES = [
    "bestCombo", "chi2DOF", "unusedTracks", "coherentPeak", "targetZ",
    "flightLengthKShort", "flightLengthLambda", "rejectSigma1385",
    "selectKSTAR892_wide", "rf", "KShort", "Lambda",
]
ALL_WT_NAMES = ["rf", "KShort", "Lambda"]          # CUTWT(...) sideband weighting

# plotting one of these needs the raw file (cut is baked into the skim)
NEEDS_UNSKIMMED = {"bestCombo", "chi2DOF", "unusedTracks", "coherentPeak", "targetZ"}


def _is_skim(fnd):
    return fnd not in UNSKIMMED_FILES


def all_cuts(exclude=(), mc=False, fnd=None):
    """Full event-selection cut string, minus names in `exclude`.
       mc=True also drops rf (MC has no accidentals).
       fnd = skim file -> baked-in skim cuts are omitted."""
    exclude = {exclude} if isinstance(exclude, str) else set(exclude)
    skim = fnd is not None and _is_skim(fnd)
    if skim and (exclude & NEEDS_UNSKIMMED):
        raise ValueError(f"{sorted(exclude & NEEDS_UNSKIMMED)} are baked into the skim; "
                         f"use fnd_data()/fnd_mc() with that cut name to get the unskimmed file")
    if mc:
        exclude |= {"rf"}
    if skim:
        exclude |= NEEDS_UNSKIMMED
    cut = [c for c in ALL_CUT_NAMES if c not in exclude]
    wt  = [w for w in ALL_WT_NAMES  if w not in exclude]
    s = f"CUT({','.join(cut)})"
    if wt:
        s += f"*CUTWT({','.join(wt)})"
    return s


def _needs_unskimmed(plot_cut):
    if isinstance(plot_cut, (set, list, tuple)):
        return bool(set(plot_cut) & NEEDS_UNSKIMMED)
    return plot_cut in NEEDS_UNSKIMMED


def fnd_data(plot_cut=None):
    return FND_unSkimmed if _needs_unskimmed(plot_cut) else FND_eventSelectionCuts_ALLpols


def fnd_mc(plot_cut=None):
    return FND_unSkimmed_MC if _needs_unskimmed(plot_cut) else FND_eventSelectionCuts_MC_sp18fa18sp20


# =========================================================
# CUTS — imported from the shared module (single source of truth)
# =========================================================
from cuts_kStar import (   # noqa: I001
    DecayingLambda, Proton, PiMinus2, DecayingKShort, PiPlus2, PiMinus1, PiPlus1,
    ALL_T_BINS, EVENT_SELECTION_T_BINS,
    setup, setup_genmc,
    generalCuts_eventSelection, baseCuts, sidebandCuts,
)

T_BINS                = ALL_T_BINS
T_BIN_EVENT_SELECTION = EVENT_SELECTION_T_BINS

setup(T_BINS, T_BIN_EVENT_SELECTION)
setup_genmc(T_BINS, T_BIN_EVENT_SELECTION)
ROOT.FSTree.addFriendTree("HybridChi2Rank")
ROOT.FSTree.defineFourVector("MCGLUEXBEAM", "MCEnPB", "MCPxPB", "MCPyPB", "MCPzPB")

# t-range strings for the tRange display plot
_, TRANGE, TRANGE_THROWN, TRANGE_LO, TRANGE_HI = T_BIN_EVENT_SELECTION[0]


# =========================================================
# "Cuts used" pad helpers -- notes are generated from the
# exact cut strings passed to the histograms
# =========================================================
def _wrap(text, width=105, x0=0.06, x1=0.10):
    """Split a long line at commas into (x, line) tuples for draw_notes_pad."""
    pieces = text.split(",")
    lines, cur = [], ""
    for i, p in enumerate(pieces):
        tok = p + ("," if i < len(pieces) - 1 else "")
        if cur and len(cur) + len(tok) > width:
            lines.append(cur)
            cur = tok
        else:
            cur += tok
    if cur:
        lines.append(cur)
    return [(x0 if i == 0 else x1, ln) for i, ln in enumerate(lines)]


def cut_notes(*items, extra=()):
    """items: (label, file, cut_string) for each histogram on the page."""
    lines = []
    if any(_is_skim(f) for _, f, _ in items):
        lines += _wrap(f"Skim files: {generalCuts_eventSelection} baked in (not repeated below)")
    for label, f, cuts in items:
        tag = "skim" if _is_skim(f) else "unskimmed"
        lines += _wrap(f"{label} [{tag}]: {cuts}")
    for e in extra:
        lines.append(e if isinstance(e, tuple) else (0.06, e))
    return lines


# common layout for the bottom 'Cuts used' pad
NOTES_PAD = dict(
    title="Cuts used",
    title_pos=(0.06, 0.88),
    title_size=0.11,
    notes_start_y=0.76,
    notes_text_size=0.065,
    notes_step=0.085,
)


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
    set_periwinkle_palette,
)


# ============================================================
# Unused shower energy  (no cut on this variable)
# ============================================================
def unusedShowerEnergy(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_unusedE", "c_eventCuts_unusedE", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    F_D, F_M = fnd_data(), fnd_mc()
    C_D = all_cuts(fnd=F_D)
    C_M = all_cuts(mc=True, fnd=F_M)

    h1 = fs_get_th1(F_D, "EnUnusedSh", "(100,0.06,2.5)", C_D)
    h1.SetXTitle("Unused shower energy [GeV]")
    h1.SetYTitle("Combos")
    h1.SetLineColor(ROOT.kBlack)

    h1b = fs_get_th1(F_M, "EnUnusedSh", "(100,0.06,2.5)", C_M)
    h1b.SetXTitle("Unused shower energy [GeV]")
    h1b.SetYTitle("Combos")
    h1b.SetLineColor(ROOT.kBlue)
    h1b.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h1b.SetFillStyle(1001)

    integral_data = integral_between(h1, 0.1, 2.5)
    integral_MC_raw = integral_between(h1b, 0.1, 2.5)
    if integral_MC_raw > 0:
        h1b.Scale(integral_data / integral_MC_raw)
    else:
        print("WARNING: MC integral is zero, not scaling")
    integral_MC_scaled = integral_between(h1b, 0.1, 2.5)

    h1b.Draw("hist")
    h1.Draw("pE same")

    p["plot"].Modified()
    p["plot"].Update()

    draw_info_pad(
        p["info_main"],
        "#bf{No cut on this variable in analysis.}",
        legend_items=[(h1, "Data " "(integral: " f"{integral_data:.0f})", "pE"),
                      (h1b, f"MC scaled (raw: {integral_MC_raw:.0f} -> scaled: {integral_MC_scaled:.0f})", "f"),
                      ],
        notes=["Unused Shower Energy",
               "Integral between (0.1, 2.5)"
               ],
        legend_box=(0.42, 0.18, 0.96, 0.84),
        legend_text_size=0.12,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("Data", F_D, C_D), ("MC", F_M, C_M)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)

# ============================================================
# Unused tracks  (skim cut -> raw files)
# ============================================================
def unusedTracks(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_unusedTracks", "c_eventCuts_unusedTracks", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    F_D, F_M = fnd_data("unusedTracks"), fnd_mc("unusedTracks")
    C_D = all_cuts(exclude="unusedTracks", fnd=F_D)
    C_M = all_cuts(exclude="unusedTracks", mc=True, fnd=F_M)

    h1 = fs_get_th1(F_D, "NumUnusedTracks", "(100,-1.25,1.25)", C_D)
    h1.SetXTitle("Unused tracks")
    h1.SetYTitle("Combos")
    h1.SetLineColor(ROOT.kBlack)

    h2 = fs_get_th1(F_M, "NumUnusedTracks", "(100,-1.25,1.25)", C_M)
    h2.SetXTitle("Unused tracks")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h2.SetFillStyle(1001)

    integral_data = integral_between(h1, -1.25, 1.25)
    integral_MC_raw = integral_between(h2, -1.25, 1.25)
    if integral_MC_raw > 0:
        h2.Scale(integral_data / integral_MC_raw)
    else:
        print("WARNING: MC integral is zero, not scaling")
    integral_MC_scaled = integral_between(h2, -1.25, 1.25)

    h2.Draw("hist")
    h1.Draw("same pE")

    draw_info_pad(
        p["info_main"],
        "#bf{Data and MC.}",
        legend_items=[(h1, f"Data (integral: {integral_data:.0f})", "pE"),
                      (h2, f"MC scaled (raw: {integral_MC_raw:.0f} -> scaled: {integral_MC_scaled:.0f})", "f"),
                      ],
        notes=["Unused Tracks",
               "Cut value: N_{unused} < 1",
               ],
        legend_box=(0.42, 0.18, 0.96, 0.84),
        legend_text_size=0.12,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("Data, all except unusedTracks", F_D, C_D),
                        ("MC, all except unusedTracks", F_M, C_M)),
        **NOTES_PAD,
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

    BINS = "(20,0.0,40.0)"

    F = fnd_data("bestCombo")
    C_noBest = all_cuts(exclude="bestCombo", fnd=F)
    C_best   = all_cuts(fnd=F)

    hData      = fs_get_th1(F, "NumCombos", BINS, C_noBest)
    hData_best = fs_get_th1(F, "NumCombos", BINS, C_best)

    int_data = integral_between(hData, 0.0, 40.0)
    int_data_best = integral_between(hData_best, 0.0, 40.0)

    hData.SetXTitle("Combinations per event")
    hData.SetYTitle("Combinations")
    hData.SetLineColor(ROOT.kBlack)
    hData.SetMarkerColor(ROOT.kBlack)

    hData_best.SetLineColor(ROOT.kBlue)
    hData_best.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hData_best.SetFillStyle(1001)

    hData.SetMinimum(0.0)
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
        legend_box=(0.42, 0.18, 0.96, 0.84),
        legend_text_size=0.13,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.68,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("No bestCombo", F, C_noBest), ("bestCombo", F, C_best)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# ============================================================
# Combos vs. Beam photons  (2D)
# ============================================================
def RFDeltaT_vs_numberOfCombos(pdf_path):
    c = ROOT.TCanvas("c_RFDeltaT_vs_numberOfCombos", "c_RFDeltaT_vs_numberOfCombos", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()
    ROOT.gPad.SetRightMargin(0.16)

    # both plotted axes' cuts removed: rf (timing) and bestCombo (multiplicity)
    F = fnd_data({"rf", "bestCombo"})
    C = all_cuts(exclude={"rf", "bestCombo"}, fnd=F)

    hData_RFDeltaT_vs_bestCombo = fs_get_th2(
        F, "NumCombos:RFDeltaT", "(100,-18.0,18.0,20,0.0,40.0)", C
    )

    hData_RFDeltaT_vs_bestCombo.SetXTitle("RFDeltaT [ns]")
    hData_RFDeltaT_vs_bestCombo.SetYTitle("NumCombos per event")
    hData_RFDeltaT_vs_bestCombo.SetContour(set_periwinkle_palette())
    hData_RFDeltaT_vs_bestCombo.Draw("colz")

    draw_info_pad(
        p["info_main"],
        "#bf{Combos per event vs. RFDeltaT}",
        legend_items=[],
        notes=[
            "All cuts except rf and bestCombo",
        ],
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
        notes=cut_notes(("Data, all except rf & bestCombo", F, C)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)
    gluex_style()        # restore the default palette for later pages

# ============================================================
# RFDeltaT  --  effect of the rf (prompt) cut
#   Four-histogram view: all-cuts-except-rf (full timing),
#   prompt region, rf sideband (unweighted), and MC.
# ============================================================
def RFDeltaT(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_RFDeltaT", "c_eventCuts_RFDeltaT", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    BINS = "(100,-18.0,18.0)"

    F, F_M = fnd_data("rf"), fnd_mc("rf")
    C_nm1 = all_cuts(exclude="rf", fnd=F)            # full timing (prompt + accidentals)
    C_all = all_cuts(fnd=F)                          # prompt region
    C_sb  = C_nm1 + "*CUTSBWT(rf)"                   # rf out of the hard CUT -> sideband survives
    C_mc  = all_cuts(exclude="rf", mc=True, fnd=F_M)

    hNm1 = fs_get_th1(F,   "RFDeltaT", BINS, C_nm1)
    hAll = fs_get_th1(F,   "RFDeltaT", BINS, C_all)
    hSB  = fs_get_th1(F,   "RFDeltaT", BINS, C_sb)
    hMC  = fs_get_th1(F_M, "RFDeltaT", BINS, C_mc)

    int_nm1    = integral_between(hNm1, -18.0, 18.0)
    int_all    = integral_between(hAll, -18.0, 18.0)
    int_sb     = RF_SB_SCALE * integral_between(hSB, -18.0, 18.0)   # unweighted sideband count
    int_mc_raw = integral_between(hMC,  -18.0, 18.0)

    MC_SCALE_FRAC = 0.4                       # "scaled down below data"; tweak to taste
    if int_mc_raw > 0:
        hMC.Scale(MC_SCALE_FRAC * int_all / int_mc_raw)

    # ---- styling ----
    hNm1.SetXTitle("RFDeltaT [ns]")
    hNm1.SetYTitle("Combos")
    hNm1.SetLineColor(ROOT.kGray + 2)

    hAll.SetLineColor(ROOT.kBlue)
    hAll.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hAll.SetFillStyle(1001)

    # hSB.SetLineColor(ROOT.kRed + 1)
    # hSB.SetFillColorAlpha(ROOT.kRed + 1, 0.55)
    hSB.Scale(RF_SB_SCALE)                    # show the unweighted sideband sample
    hSB.SetLineColor(ROOT.kRed)
    hSB.SetFillColorAlpha(ROOT.kRed, 0.40)
    hSB.SetFillStyle(1001)

    hMC.SetLineColor(ROOT.kBlack)
    hMC.SetLineWidth(2)
    hMC.SetFillColorAlpha(ROOT.kBlack, 0.50)
    hMC.SetFillStyle(3004)

    hNm1.SetMinimum(0.0)
    hNm1.SetMaximum(1.3 * hNm1.GetMaximum())

    hNm1.Draw("hist")
    hAll.Draw("hist same")
    hSB.Draw("hist same")
    hMC.Draw("hist same")

    p["plot"].Modified(); p["plot"].Update()

    draw_info_pad(
        p["info_main"],
        "#bf{Data}",
        legend_items=[
            (hNm1, f"Data (int: {int_nm1:.0f})", "f"),
            (hAll, f"Data (prompt region, int: {int_all:.0f})", "f"),
            (hSB,  f"Data (sideband region, int: {int_sb:.0f})", "f"),
            (hMC,  f"Monte Carlo (scaled x{MC_SCALE_FRAC:.2f} below data)", "f"),
        ],
        notes=["Prompt peak: |RFDeltaT| < 2.004 ns",
               "Out of time: |RFDeltaT| > 6.0 ns",
               ],
        legend_box=(0.42, 0.20, 0.96, 0.84),
        legend_text_size=0.10,
        label_pos=(0.06, 0.90),
        label_size=0.14,
        notes_start_y=0.70,
        notes_text_size=0.12,
        notes_step=0.12,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(
            ("All except rf", F, C_nm1),
            ("Prompt", F, C_all),
            ("Sideband", F, C_sb),
            ("MC", F_M, C_mc),
            extra=[f"Sideband shown unweighted (x{RF_SB_SCALE:.0f} = 1/rf sideband weight)"],
        ),
        **NOTES_PAD,
    )

    c.Print(pdf_path)

# ============================================================
# Production vertex z  (targetZ -> skim cut -> raw files)
# ============================================================
def productionVertex(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_targetZ", "c_eventCuts_targetZ", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()
    ROOT.gPad.SetLogy(False)

    F, F_M = fnd_data("targetZ"), fnd_mc("targetZ")
    C_ex  = all_cuts(exclude="targetZ", fnd=F)
    C_all = all_cuts(fnd=F)
    C_mc  = all_cuts(exclude="targetZ", mc=True, fnd=F_M)

    h1 = fs_get_th1(F, "ProdVz", "(100,40.0,90.0)", C_ex)
    h1.SetXTitle("Production vertex z-position [cm]")
    h1.SetYTitle("Combos")

    h2 = fs_get_th1(F, "ProdVz", "(100,40.0,90.0)", C_all)
    h2.SetXTitle("Production vertex z-position [cm]")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h2.SetFillStyle(1001)

    h3 = fs_get_th1(F_M, "ProdVz", "(100,40.0,90.0)", C_mc)
    h3.SetXTitle("Production vertex z-position [cm]")
    h3.SetYTitle("Combos")
    h3.SetLineColor(ROOT.kRed)
    h3.SetFillColorAlpha(ROOT.kRed, 0.40)
    h3.SetFillStyle(1001)

    integral_data = integral_between(h1, 40.0, 90.0)
    integral_MC_raw = integral_between(h3, 40.0, 90.0)
    if integral_MC_raw > 0:
        h3.Scale(integral_data / integral_MC_raw)
    
    h2.Draw("hist")
    h3.Draw("hist same")
    h1.Draw("pE same")

    draw_info_pad(
        p["info_main"],
        file_label(FND_unSkimmed),
        legend_items=[(h1, "Data without targetZ cut", "pE"),
                      (h2, "Data with targetZ cut (all cuts)", "f"),
                      (h3, "MC without targetZ cut", "f")],
        notes=["Cut: 51.2 < V_{z} < 78.8 cm"],
        legend_box=(0.42, 0.18, 0.96, 0.84),
        legend_text_size=0.12,
        label_pos=(0.06, 0.90),
        label_size=0.12,
        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("Data w/o targetZ", F, C_ex),
                        ("Data, all cuts", F, C_all),
                        ("MC w/o targetZ", F_M, C_mc)),
        **NOTES_PAD,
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

    T_VAR        = f"abs(-1*MASS2(GLUEXBEAM,-{DecayingKShort},-{PiPlus1}))"
    T_VAR_THROWN = "abs(-1*MCMASS2(MCGLUEXBEAM,-2,-3))"
    T_BINS_STR   = "(100,0,3.0)"

    _edges = sorted({b[3] for b in T_BINS} | {b[4] for b in T_BINS})
    _subbins = [b for b in T_BINS
                if not any(o is not b and b[3] <= o[3] and o[4] <= b[4]
                           and (b[3] < o[3] or o[4] < b[4]) for o in T_BINS)]
    _tbin_notes = [f" {b[3]:.1f} < -t < {b[4]:.1f}" for b in _subbins]

    F_D = fnd_data()
    F_M = FND_eventSelectionCuts_MC_sp18fa18sp20
    F_T = FND_eventSelectionCuts_MC_sp18fa18sp20_THROWN
    C_D = all_cuts(fnd=F_D)
    C_M = all_cuts(mc=True, fnd=F_M)
    C_T = "CUT(selectKSTAR892THROWN_wide)"     # thrown skim already has CUT(coherentPeakTHROWN)

    hData_raw = fs_get_th1(F_D, T_VAR,        T_BINS_STR, C_D)   # reco data, full selection
    hAccMC    = fs_get_th1(F_M, T_VAR_THROWN, T_BINS_STR, C_M)   # accepted MC, binned in thrown t
    hGenMC    = fs_get_th1(F_T, T_VAR_THROWN, T_BINS_STR, C_T)   # thrown MC, same K* window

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
    hGenMC.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hGenMC.SetFillStyle(1001)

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

    p["plot"].SetLogy(1)
    p["plot"].Modified()
    p["plot"].Update()

    t_fit_lo, t_fit_hi = 0.5, 2.5
    fit_slope = ROOT.TF1("fit_tslope", "[0]*exp([1]*x)", t_fit_lo, t_fit_hi)
    b0 = hData_effCorr.GetBinContent(hData_effCorr.FindBin(t_fit_lo))
    fit_slope.SetParameter(0, b0 / math.exp(-2.3 * t_fit_lo))
    fit_slope.SetParameter(1, -2.3)
    hData_effCorr.Fit(fit_slope, "R0")
    keep(fit_slope)

    fit_slope.SetLineColor(ROOT.kRed)
    fit_slope.SetLineWidth(2)
    fit_slope.Draw("same")

    b_slope1 = fit_slope.GetParameter(1); b_err1 = fit_slope.GetParError(1)

    draw_vertical_lines(hData_effCorr, _edges, color=ROOT.kGray + 1)

    draw_info_pad(
        p["info_main"],
        "#bf{t-bins used in analysis:}",
        legend_items=[
            (hData_effCorr, "Data (acceptance corrected)", "pE1"),
            (hGenMC, "THROWN MC", "f"),
            (fit_slope, f"Data fit: slope = {b_slope1:.2f} #pm {b_err1:.2f}", "l"),
        ],
        notes=_tbin_notes,
        legend_box=(0.42, 0.18, 0.96, 0.84),
        legend_text_size=0.12,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.76,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(
            ("Data (no t cut)", F_D, C_D),
            ("Accepted MC (thrown-t binned)", F_M, C_M),
            extra=[f"Thrown MC: {C_T}  (skim: CUT(coherentPeakTHROWN))"],
        ),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# ============================================================
# Coherent peak / Beam energy  (coherentPeak -> skim cut -> raw files)
# ============================================================
def coherentPeak(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_beamE", "c_eventCuts_beamE", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    F = fnd_data("coherentPeak")
    C_ex  = all_cuts(exclude="coherentPeak", fnd=F)
    C_all = all_cuts(fnd=F)

    h1 = fs_get_th1(F, "EnPB", "(100,5,12)", C_ex)
    h1.SetXTitle("E_{beam} [GeV]")
    h1.SetYTitle("Combos")
    h1.Draw("pE")

    h2 = fs_get_th1(F, "EnPB", "(100,5,12)", C_all)
    h2.SetXTitle("E_{beam} [GeV]")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h2.SetFillStyle(1001)
    h2.Draw("hist same")

    draw_vertical_lines(h1, [8.2, 8.8])
    draw_vertical_lines(h1, [8.0, 8.6], color=ROOT.kRed)

    draw_info_pad(
        p["info_main"],
        file_label(FND_unSkimmed),
        legend_items=[(h1, "Data (all cuts except coherentPeak)", "pE"),
                      (h2, "Data with coherent peak (all cuts)", "f")],
        notes=["Coherent peak",
               "8.2 < E_{beam} < 8.8 GeV (GlueX I, blue lines)",
               "8.0 < E_{beam} < 8.6 GeV (GlueX II, red lines)",
               ],
        legend_box=(0.51, 0.18, 0.96, 0.84),
        legend_text_size=0.12,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("w/o coherentPeak", F, C_ex), ("All cuts", F, C_all)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# ============================================================
# chi2/dof  (chi2DOF -> skim cut -> raw files)
# ============================================================
def chi2DOF(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_chi2", "c_eventCuts_chi2", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    F = fnd_data("chi2DOF")
    C_ex  = all_cuts(exclude="chi2DOF", fnd=F)
    C_all = all_cuts(fnd=F)

    h1 = fs_get_th1(F, "Chi2DOF", "(80,0,20)", C_ex)
    h1.SetXTitle("#chi^{2}/dof")
    h1.SetYTitle("Combos")
    h1.Draw("pE")

    h2 = fs_get_th1(F, "Chi2DOF", "(80,0,20)", C_all)
    h2.SetXTitle("#chi^{2}/dof")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h2.SetFillStyle(1001)
    h2.Draw("hist same")

    draw_vertical_lines(h1, [5.0])

    draw_info_pad(
        p["info_main"],
        file_label(FND_unSkimmed),
        legend_items=[(h1, "Data without chi2DOF cut", "pE"),
                      (h2, "Data with chi2DOF cut (all cuts)", "f")],
        notes=["Cut: #chi^{2}/dof < 5"],
        legend_box=(0.42, 0.18, 0.96, 0.84),
        legend_text_size=0.12,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("w/o chi2DOF", F, C_ex), ("All cuts", F, C_all)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# ============================================================
# Flight length for Lambda  (not a skim cut -> skimmed file)
# ============================================================
def flightLengthLambda(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_lambdaFL", "c_eventCuts_lambdaFL", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    F = fnd_data("flightLengthLambda")
    C_ex  = all_cuts(exclude="flightLengthLambda", fnd=F)
    C_all = all_cuts(fnd=F)

    h1 = fs_get_th1(F, "VeeLP1", "(60,0,10)", C_ex)
    h1.SetXTitle("#Lambda flight length [cm]")
    h1.SetYTitle("Combos")
    h1.Draw("pE")

    h2 = fs_get_th1(F, "VeeLP1", "(60,0,10)", C_all)
    h2.SetXTitle("#Lambda flight length [cm]")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h2.SetFillStyle(1001)
    h2.Draw("hist same")

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[(h1, "Data (all cuts except this)", "pE"),
                      (h2, "Data with flight length cut (all cuts)", "f")],
        notes=["Cut: L_{#Lambda} > 2 cm"],
        legend_box=(0.42, 0.18, 0.96, 0.84),
        legend_text_size=0.12,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("w/o flightLengthLambda", F, C_ex), ("All cuts", F, C_all)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# ============================================================
# Flight length for KShort  (not a skim cut -> skimmed file)
# ============================================================
def flightLengthKShort(pdf_path):
    c = ROOT.TCanvas("c_eventCuts_kshortFL", "c_eventCuts_kshortFL", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    F = fnd_data("flightLengthKShort")
    C_ex  = all_cuts(exclude="flightLengthKShort", fnd=F)
    C_all = all_cuts(fnd=F)

    h1 = fs_get_th1(F, "VeeLP2", "(60,0,10)", C_ex)
    h1.SetXTitle("K_{S} flight length [cm]")
    h1.SetYTitle("Combos")
    h1.Draw("pE")

    h2 = fs_get_th1(F, "VeeLP2", "(60,0,10)", C_all)
    h2.SetXTitle("K_{S} flight length [cm]")
    h2.SetYTitle("Combos")
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h2.SetFillStyle(1001)
    h2.Draw("hist same")

    draw_info_pad(
        p["info_main"],
        file_label(FND_eventSelectionCuts_ALLpols),
        legend_items=[(h1, "Data (all cuts except this)", "pE"),
                      (h2, "Data with flight length cut (all cuts)", "f")],
        notes=["Cut: L_{K_{S}} > 2 cm"],
        legend_box=(0.42, 0.18, 0.96, 0.84),
        legend_text_size=0.12,
        label_pos=(0.06, 0.90),
        label_size=0.10,
        notes_start_y=0.62,
        notes_text_size=0.12,
        notes_step=0.13,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("w/o flightLengthKShort", F, C_ex), ("All cuts", F, C_all)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


if __name__ == "__main__":
    main()