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
allPlots = "plots/plots.pdf"
treeName = "ntFSGlueX_100000000_1100"
bggen = False

# Histogram caching uses FSRoot's built-in cache (FSModeHistogram read/dumpHistogramCache).
#   - Cosmetic edits (axes, colors, legends, fits, scaling) re-run instantly from the cache.
#   - Changing a variable, binning, cut string, or file automatically misses and rescans that histogram.
#   - To force a full rebuild (e.g. after editing a cut DEFINITION in cuts_kStar.py):
#       rm plots/plots.cache.*
#   - Do NOT call FSHistogram.clearHistogramCache() inside the plot functions: the cache is
#     dumped after every page, so clearing would drop earlier pages from the saved cache.
CACHE = "plots/plots"   # FSRoot writes plots/plots.cache.*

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

    # open the multipage PDF
    c_doc = ROOT.TCanvas("c_doc", "", 1000, 1300)
    keep(c_doc)
    c_doc.Print(f"{allPlots}[")

    for plot in (
        massPlots_KShort_flightLength,
        massPlots_KShort_sideBands,
        massPlots_KShort_FINAL_SELECTION,
        massPlots_Lambda_flightLength,
        massPlots_Lambda_sideBands,
        massPlots_Lambda_FINAL_SELECTION,
        massPlots_lambdaPiBackground2D,
        massPlots_lambdaPiBackground1D,
        massPlots_KStar_unusedEnergyStudy,
        massPlots_KStar_flightLength,
        massPlots_KStar_DATA_and_MC_eventSelectionCuts,
        massPlots_KStar_RF_SIDEBANDS,
        massPlots_KStar_KS_LAMB_SIDEBANDS,
        massPlots_KStar_ALL_SIDEBANDS,

        massPlots_KStar_FINAL_SELECTION,
        massPlots_KStar_relROOFIT,

        cosThetaProduction_kStar_eventSelectionSkim,

        cosTheta_vs_lambdaPi_eventSelection,
    ):
        plot(allPlots)
        ROOT.FSModeHistogram.dumpHistogramCache(CACHE)   # save progress after every page

    # close the multipage PDF
    c_doc.Print(f"{allPlots}]")

    dt = time.time() - t0
    print(f"Total execution time: {dt:.1f} s")

# ------------------------------------------------------------
# Files  (everything in this script reads the event-selection skims)
# ------------------------------------------------------------
FND_eventSelectionCuts_ALLpols = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_pol*.root"
FND_eventSelectionCuts_MC_sp18fa18sp20 = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_MC_????.root"
FND_eventSelectionCuts_MC_sp18fa18sp20_THROWN = "/volatile/halld/home/dbarton/pipkslamb/skims/tree_pipkslamb__B4_M16_M18_EVENT_SELECTION_SKIM_THROWN_MC_sp18fa18sp20.root"

DATA   = FND_eventSelectionCuts_ALLpols
MC     = FND_eventSelectionCuts_MC_sp18fa18sp20
THROWN = FND_eventSelectionCuts_MC_sp18fa18sp20_THROWN

# ------ Final signal skims fed into AmpTools (not used by the plots below; kept for reference) ----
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
    DecayingLambda, Proton, PiMinus2, DecayingKShort, PiPlus2, PiMinus1, PiPlus1,
    ALL_T_BINS, EVENT_SELECTION_T_BINS,
    setup, setup_genmc,
    generalCuts_eventSelection, baseCuts, sidebandCuts,
)

T_BINS                = ALL_T_BINS            # subset if only plotting a few t-bins
T_BIN_EVENT_SELECTION = EVENT_SELECTION_T_BINS

setup(T_BINS, T_BIN_EVENT_SELECTION)          # registers all reconstructed cuts
setup_genmc(T_BINS, T_BIN_EVENT_SELECTION)
ROOT.FSTree.addFriendTree("HybridChi2Rank") # pull in friend trees to access 'bestCombo' cut
ROOT.FSTree.defineFourVector("MCGLUEXBEAM", "MCEnPB", "MCPxPB", "MCPyPB", "MCPzPB")

# frequently used variables
KS_MASS    = f"MASS({DecayingKShort})"
LAM_MASS   = f"MASS({DecayingLambda})"
KPI_MASS   = f"MASS({DecayingKShort},{PiPlus1})"
LAMPI_MASS = f"MASS({DecayingLambda},{PiPlus1})"
HEL_KS     = f"HELCOSTHETA({DecayingKShort};{PiPlus1};{DecayingLambda})"


# =========================================================
# Event-selection cut system
#   Principle: every histogram gets ALL cuts, EXCEPT
#     (a) the cut on the variable being plotted (e.g. the KShort mass window
#         when plotting M(pi+pi-)), and
#     (b) the cut being studied on that page (e.g. flightLengthKShort off vs. on).
#
#   all_cuts(exclude=..., sub=..., sb=..., t=..., extra=..., mc=...)
#     exclude : cut name(s) removed entirely
#     sub     : any of "rf","KShort","Lambda" (or "all") to SIDEBAND-SUBTRACT instead of
#               hard-cutting. Those names leave the hard CUT(...) so their sidebands
#               survive, and CUTWT(...) subtracts them.
#               Default (sub empty) = raw signal region, i.e. what AmpTools "data" sees.
#     sb      : True -> CUTSBWT(sub names): the sideband (background) sample itself
#     t       : t-range cut name, e.g. "tRange0103" (default: no t cut)
#     extra   : additional cut name(s) not in the standard list, e.g. "unusedE",
#               "selectKPiSystem"
#     mc      : True -> drop rf (MC has no accidentals)
#
#   The skim cuts (SKIM_CUTS) are already baked into every file this script reads,
#   so they are not repeated in the strings (and they cannot be excluded here).
# =========================================================
SKIM_CUTS     = ["bestCombo", "chi2DOF", "unusedTracks", "coherentPeak", "targetZ"]
ALL_CUT_NAMES = [
    "flightLengthKShort", "flightLengthLambda", "rejectSigma1385",
    "selectKSTAR892_wide", "rf", "KShort", "Lambda",
]
ALL_WT_NAMES  = ["rf", "KShort", "Lambda"]


def _as_list(x):
    if not x:
        return []
    return [x] if isinstance(x, str) else list(x)


def _resolve(exclude, sub, mc):
    ex = set(_as_list(exclude))
    baked = ex & set(SKIM_CUTS)
    if baked:
        raise ValueError(f"{sorted(baked)} are baked into the skim and can't be excluded here "
                         f"(plot those from the unskimmed files, as in plots_globalCuts.py)")
    unknown = ex - set(ALL_CUT_NAMES)
    if unknown:
        raise ValueError(f"unknown cut name(s) in exclude: {sorted(unknown)}")
    if mc:
        ex |= {"rf"}
    wt = [w for w in ALL_WT_NAMES if w not in ex]
    if sub == "all":
        s = set(wt)
    else:
        s = set(_as_list(sub))
        bad = s - set(ALL_WT_NAMES)
        if bad:
            raise ValueError(f"sub only accepts {ALL_WT_NAMES} or 'all', got {sorted(bad)}")
        s &= set(wt)          # e.g. rf silently dropped for MC
    return ex, wt, s


def all_cuts(exclude=(), sub=(), sb=False, t=None, extra=(), mc=False):
    """Full event-selection cut string (see block comment above)."""
    ex, wt, s = _resolve(exclude, sub, mc)
    hard = ([t] if t else []) + _as_list(extra) + \
           [c for c in ALL_CUT_NAMES if c not in ex and c not in s]
    out = f"CUT({','.join(hard)})"
    if sb:
        if not s:
            raise ValueError("sb=True needs at least one name in sub")
        out += f"*CUTSBWT({','.join(w for w in ALL_WT_NAMES if w in s)})"
    elif wt:
        out += f"*CUTWT({','.join(wt)})"
    return out


def describe_cuts(label, exclude=(), sub=(), sb=False, t=None, extra=(), mc=False):
    """Short human-readable version of all_cuts(...) for the 'Cuts used' pad."""
    ex, wt, s = _resolve(exclude, sub, mc)
    txt = "all cuts"
    if ex:
        txt += " except " + ",".join(c for c in ALL_CUT_NAMES if c in ex)
    adds = ([t] if t else []) + _as_list(extra)
    if adds:
        txt += " + " + ",".join(adds)
    if s:
        names = ",".join(w for w in ALL_WT_NAMES if w in s)
        txt += f"; SB-bkg sample ({names})" if sb else f"; SB-subtracted ({names})"
    return f"{label}: {txt}"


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


def cut_notes(*specs, extra=()):
    """Notes for the 'Cuts used' pad, generated from the same spec dicts used for the histograms."""
    lines = [(0.06, f"Skim (baked in): {generalCuts_eventSelection}")]
    lines += _wrap(f"All cuts = {all_cuts()}")
    for label, spec in specs:
        lines += _wrap(describe_cuts(label, **spec))
    return lines + list(extra)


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

    # Plotted: M(pi+pi-) -> KShort window always off.  Studied: flightLengthKShort.
    OFF = dict(exclude={"KShort", "flightLengthKShort"})
    ON  = dict(exclude={"KShort"})

    hData_FLoff = fs_get_th1(DATA, KS_MASS, "(60,0.35,0.65)", all_cuts(**OFF))
    hData_FLon  = fs_get_th1(DATA, KS_MASS, "(60,0.35,0.65)", all_cuts(**ON))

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
    hData_FLon.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hData_FLon.SetFillStyle(1001)
    hData_FLoff.SetLineColor(ROOT.kBlack)
    hData_FLoff.SetXTitle("M(#pi^{+}#pi^{-}) [GeV/c^{2}]")
    hData_FLoff.SetYTitle("combos / 5 MeV")
    hData_FLoff.Draw("pE")
    hData_FLon.Draw("hist same")
    hData_FLoff.Draw("pE same")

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

    p["plot"].Modified()
    p["plot"].Update()

    # ----- Integration limits for signal and background functions
    xmin, xmax = 0.4976 - 0.03, 0.4976 + 0.03
    bin_width = hData_FLoff.GetXaxis().GetBinWidth(1)

    integral_FLoff = integral_between(hData_FLoff, xmin, xmax)
    integral_FLon  = integral_between(hData_FLon,  xmin, xmax)

    integral_fit_FLoff_voigt = fit_integral_signal(fit_FLoff, xmin, xmax, bin_width=bin_width)
    integral_fit_FLoff_expo2 = fit_integral_background(fit_FLoff, xmin, xmax, bin_width=bin_width)

    S_off, B_off, SB_off, significance_off, purity_off = compute_figureOfMerit(
        fit_FLoff, xmin, xmax, bin_width=bin_width
    )
    S_on, B_on, SB_on, significance_on, purity_on = compute_figureOfMerit(
        fit_FLon, xmin, xmax, bin_width=bin_width
    )

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hData_FLoff, "Ks FL OFF " f"(Integral: {integral_FLoff:.0f})", "pE"),
            (hData_FLon,  "Ks FL ON "  f"(Integral: {integral_FLon:.0f})",  "f"),
            (fit_FLoff,   "Ks FL OFF Fit", "l"),
            (fit_FLon,    "Ks FL ON Fit",  "l"),
        ],
        notes=[
            f"Signal / Background FL_OFF: {SB_off:.2f}",
            f"Signal / Background FL_ON:  {SB_on:.2f}",
            f"Purity [Sig/(Sig+Bkg)] FL_OFF: {purity_off:.2f}",
            f"Purity [Sig/(Sig+Bkg)] FL_ON:  {purity_on:.2f}",
        ],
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
        notes=cut_notes(
            ("FL OFF", OFF), ("FL ON", ON),
            extra=[
                (0.06, "#bf{Figure of merit raw values}"),
                (0.06, f"Sig FL_OFF: {S_off:.0f}, Bkg FL_OFF: {B_off:.0f}. Compare to #rightarrow voigt: {integral_fit_FLoff_voigt:.0f}, exp: {integral_fit_FLoff_expo2:.0f}"),
                (0.06, f"Sig FL_ON:  {S_on:.0f}, Bkg FL_ON:  {B_on:.0f}"),
            ],
        ),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# -------- KSHORT SIDEBAND STUDY -------------
def massPlots_KShort_sideBands(pdf_path):
    c = ROOT.TCanvas("c_mass_ks", "c_mass_ks", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.38)
    p = panels[0]
    p["plot"].cd()

    # Plotted: M(pi+pi-).  Studied: KShort sideband subtraction.
    FULL = dict(exclude="KShort")        # full M(pi+pi-) spectrum
    SIG  = dict(sub="KShort")            # K_S sideband-subtracted
    # BKG = dict(sub="KShort", sb=True)  # the K_S sideband sample itself

    hData = fs_get_th1(DATA, KS_MASS, "(60,0.35,0.65)", all_cuts(**FULL))
    hSig  = fs_get_th1(DATA, KS_MASS, "(60,0.35,0.65)", all_cuts(**SIG))

    hData.SetXTitle("M(#pi^{+}#pi^{-}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 5 MeV")
    hData.SetLineColor(ROOT.kBlack)
    hSig.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig.SetFillStyle(1001)
    hSig.SetLineColor(ROOT.kBlue)

    hData.Draw("pE")
    hSig.Draw("hist same")
    hData.Draw("pE same")

    xmin, xmax = 0.4976 - 0.03, 0.4976 + 0.03
    integral_ks    = integral_between(hData, xmin, xmax)
    integral_ksSig = integral_between(hSig,  xmin, xmax)

    draw_vertical_lines(hData, [xmin, xmax])
    draw_vertical_lines(hData, [0.4976 - 0.0974 - 0.015, 0.4976 - 0.0974 + 0.015], color=ROOT.kRed)
    draw_vertical_lines(hData, [0.4976 + 0.1226 - 0.015, 0.4976 + 0.1226 + 0.015], color=ROOT.kRed)

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hData, "M(#pi^{+} #pi^{-}) " "(Integral: " f"{integral_ks:.0f})", "pE"),
            (hSig, "K_{s} Signal " "(Integral: " f"{integral_ksSig:.0f})", "f"),
        ],
        notes=["K_{S} Sideband study"],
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
        notes=cut_notes(("M(#pi^{+}#pi^{-})", FULL), ("Signal", SIG)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# -------- KSHORT FINAL SELECTION -------------
def massPlots_KShort_FINAL_SELECTION(pdf_path):
    c = ROOT.TCanvas("c_mass_ks", "c_mass_ks", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.38)
    p = panels[0]
    p["plot"].cd()

    FULL = dict(exclude="KShort")   # everything except the K_S window
    SIG  = dict()                   # all cuts: what survives the K_S window

    hData = fs_get_th1(DATA, KS_MASS, "(60,0.35,0.65)", all_cuts(**FULL))
    hSig  = fs_get_th1(DATA, KS_MASS, "(60,0.35,0.65)", all_cuts(**SIG))

    hData.SetXTitle("M(#pi^{+}#pi^{-}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 5 MeV")
    hData.SetLineColor(ROOT.kBlack)
    hSig.SetLineColor(ROOT.kBlue)
    hSig.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig.SetFillStyle(1001)

    hData.Draw("pE")
    hSig.Draw("hist same")
    hData.Draw("pE same")

    xmin, xmax = 0.4976 - 0.03, 0.4976 + 0.03   # K_S mass 0.4976 +/- 0.03
    integral_ks    = integral_between(hData, xmin, xmax)
    integral_ksSig = integral_between(hSig,  xmin, xmax)

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hData, "M(#pi^{+} #pi^{-}) " "(Integral: " f"{integral_ks:.0f})", "pE"),
            (hSig, "K_{s} Signal " "(Integral: " f"{integral_ksSig:.0f})", "f"),
        ],
        notes=["K_{S} final selection"],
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
        notes=cut_notes(("M(#pi^{+}#pi^{-})", FULL), ("Signal", SIG)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# -------- LAMBDA FLIGHTLENGTH STUDY -------------
def massPlots_Lambda_flightLength(pdf_path):
    c = ROOT.TCanvas("c_mass_lambda", "c_mass_lambda", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    # Plotted: M(p pi-) -> Lambda window always off.  Studied: flightLengthLambda.
    OFF = dict(exclude={"Lambda", "flightLengthLambda"})
    ON  = dict(exclude={"Lambda"})

    hData_FLoff = fs_get_th1(DATA, LAM_MASS, "(60,1.08,1.20)", all_cuts(**OFF))
    hData_FLon  = fs_get_th1(DATA, LAM_MASS, "(60,1.08,1.20)", all_cuts(**ON))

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

    fit_FLoff.SetParLimits(2, 0.0001, 0.01)
    fit_FLoff.SetParLimits(3, 0.0001, 0.01)

    hData_FLon.SetLineColor(ROOT.kBlue)
    hData_FLon.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hData_FLon.SetFillStyle(1001)
    
    hData_FLoff.SetLineColor(ROOT.kBlack)
    hData_FLoff.SetXTitle("M(p #pi^{-}) [GeV/c^{2}]")
    hData_FLoff.SetYTitle("combos / 2 MeV")
    hData_FLoff.Draw("pE")
    hData_FLon.Draw("hist same")
    hData_FLoff.Draw("pE same")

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

    p["plot"].Modified()
    p["plot"].Update()

    # ----- Integration limits for signal and background functions
    xmin, xmax = 1.115 - 0.010, 1.115 + 0.010
    bin_width = hData_FLoff.GetXaxis().GetBinWidth(1)
    integral_FLoff = integral_between(hData_FLoff, xmin, xmax)
    integral_FLon  = integral_between(hData_FLon,  xmin, xmax)

    integral_fit_FLoff_voigt = fit_integral_signal(fit_FLoff,     xmin, xmax, bin_width=bin_width)
    integral_fit_FLoff_expo2 = fit_integral_background(fit_FLoff, xmin, xmax, bin_width=bin_width)

    S_off, B_off, SB_off, significance_off, purity_off = compute_figureOfMerit(
        fit_FLoff, xmin, xmax, bin_width=bin_width
    )
    S_on, B_on, SB_on, significance_on, purity_on = compute_figureOfMerit(
        fit_FLon, xmin, xmax, bin_width=bin_width
    )

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hData_FLoff, "Lamb FL OFF " "(Integral: " f"{integral_FLoff:.0f})", "pE"),
            (hData_FLon,  "Lamb FL ON " "(Integral: " f"{integral_FLon:.0f})", "f"),
            (fit_FLoff,   "Lamb FL OFF Fit", "l"),
            (fit_FLon,    "Lamb FL ON Fit", "l"),
        ],
        notes=[
            f"Signal / Background FL_OFF: {SB_off:.2f}",
            f"Signal / Background FL_ON:  {SB_on:.2f}",
            f"Purity [Sig/(Sig+Bkg)] FL_OFF: {purity_off:.2f}",
            f"Purity [Sig/(Sig+Bkg)] FL_ON:  {purity_on:.2f}",
        ],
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
        notes=cut_notes(
            ("FL OFF", OFF), ("FL ON", ON),
            extra=[
                (0.06, "#bf{Figure of merit raw values}"),
                (0.06, f"Sig FL_OFF: {S_off:.0f}, Bkg FL_OFF: {B_off:.0f}. Compare to #rightarrow voigt: {integral_fit_FLoff_voigt:.0f}, exp: {integral_fit_FLoff_expo2:.0f}"),
                (0.06, f"Sig FL_ON:  {S_on:.0f}, Bkg FL_ON:  {B_on:.0f}"),
            ],
        ),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# -------- LAMBDA SIDEBAND STUDY -------------
def massPlots_Lambda_sideBands(pdf_path):
    c = ROOT.TCanvas("c_mass_ks_lambda", "c_mass_ks_lambda", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    # Plotted: M(p pi-).  Studied: Lambda sideband subtraction.
    FULL = dict(exclude="Lambda")        # full M(p pi-) spectrum
    SIG  = dict(sub="Lambda")           # Lambda sideband-subtracted
    # BKG = dict(sub="Lambda", sb=True)  # the Lambda sideband sample itself

    hData = fs_get_th1(DATA, LAM_MASS, "(90,1.07,1.16)", all_cuts(**FULL))
    hSig  = fs_get_th1(DATA, LAM_MASS, "(90,1.07,1.16)", all_cuts(**SIG))

    hData.SetXTitle("M(p#pi^{-}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 1 MeV")
    hData.SetLineColor(ROOT.kBlack)
    hSig.SetLineColor(ROOT.kBlue)
    hSig.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig.SetFillStyle(1001)

    hData.Draw("pE")
    hSig.Draw("hist same")
    hData.Draw("pE same")

    xmin, xmax = 1.115 - 0.010, 1.115 + 0.010   # Lambda mass 1.115 +/- 0.01
    integral_Lamb    = integral_between(hData, xmin, xmax)
    integral_LambSig = integral_between(hSig,  xmin, xmax)

    draw_vertical_lines(hData, [1.115], style=2)  # Lambda cut centre (PDG nominal Lambda mass -- slightly to left of this "GlueX reconstructed" Lambda)
    draw_vertical_lines(hData, [1.115 - 0.010, 1.115 + 0.010]) # signal window
    draw_vertical_lines(hData, [1.115 - 0.032875 - 0.005, 1.115 - 0.032875 + 0.005], color=ROOT.kRed)  # left sideband
    draw_vertical_lines(hData, [1.115 + 0.032125 - 0.005, 1.115 + 0.032125 + 0.005], color=ROOT.kRed)  # right sideband

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hData, "M(p #pi^{-}) " "(Integral: " f"{integral_Lamb:.0f})", "pE"),
            (hSig, "Lambda Signal " "(Integral: " f"{integral_LambSig:.0f})", "f"),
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
        notes=cut_notes(("M(p#pi^{-})", FULL), ("Signal", SIG)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# -------- LAMBDA FINAL SELECTION -------------
def massPlots_Lambda_FINAL_SELECTION(pdf_path):
    c = ROOT.TCanvas("c_mass_lambda", "c_mass_lambda", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    FULL = dict(exclude="Lambda")   # everything except the Lambda window
    SIG  = dict()                   # all cuts: what survives the Lambda window

    hData = fs_get_th1(DATA, LAM_MASS, "(90,1.07,1.16)", all_cuts(**FULL))
    hSig  = fs_get_th1(DATA, LAM_MASS, "(90,1.07,1.16)", all_cuts(**SIG))

    hData.SetXTitle("M(p #pi^{-}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 1 MeV")
    hData.SetLineColor(ROOT.kBlack)
    hSig.SetLineColor(ROOT.kBlue)
    hSig.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig.SetFillStyle(1001)

    hData.Draw("pE")
    hSig.Draw("hist same")
    hData.Draw("pE same")

    xmin, xmax = 1.115 - 0.010, 1.115 + 0.010
    integral_lam    = integral_between(hData, xmin, xmax)
    integral_lamSig = integral_between(hSig,  xmin, xmax)

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hData, "M(p #pi^{-}) " "(Integral: " f"{integral_lam:.0f})", "pE"),
            (hSig, "Lambda Signal " "(Integral: " f"{integral_lamSig:.0f})", "f"),
        ],
        notes=["Lambda final selection"],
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
        notes=cut_notes(("M(p#pi^{-})", FULL), ("Signal", SIG)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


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

    # Plotted: M(Lambda pi+) (veto variable) vs M(K_S pi+) (K* window variable).
    SPEC = dict(exclude={"rejectSigma1385", "selectKSTAR892_wide"}, t="tRange0125", sub="all")

    h2 = fs_get_th2(
        DATA,
        f"{KPI_MASS}:{LAMPI_MASS}",
        "(80,1.20,3.6,80,0.6,2.5)",
        all_cuts(**SPEC)
    )
    h2.SetXTitle("M(#Lambda#pi^{+}) [GeV/c^{2}]")
    h2.SetYTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    h2.SetContour(set_periwinkle_palette())
    h2.SetMinimum(0.0)          # sub="all" can leave negative bins; keep them white
    h2.Draw("colz")

    # vertical line at x = 1.5: the Sigma(1385) veto
    ylo = h2.GetYaxis().GetXmin()
    yhi = h2.GetYaxis().GetXmax()
    cutLine = ROOT.TLine(1.5, ylo, 1.5, yhi)
    cutLine.SetLineColor(ROOT.kRed)
    cutLine.SetLineWidth(2)
    cutLine.Draw("same")
    keep(cutLine)

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[],
        notes=["Baryon background study (correlation plot)"],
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
        notes=cut_notes(("Map", SPEC)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)
    gluex_style()


# ------------------------------------------------------------
# BACKGROUND PLOT: LAMBDA-PI+  (1D projection)
# ------------------------------------------------------------
def massPlots_lambdaPiBackground1D(pdf_path):
    c = ROOT.TCanvas("c_baryon_bkg_1d", "c_baryon_bkg_1d", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.30)
    p = panels[0]
    p["plot"].cd()

    # Plotted/studied: M(Lambda pi+) -> Sigma(1385) veto off.
    SPEC = dict(exclude="rejectSigma1385", t="tRange0125", sub="all")
    h1 = fs_get_th1(DATA, LAMPI_MASS, "(80,1.20,3.60)", all_cuts(**SPEC))
    h1.SetXTitle("M(#Lambda#pi^{+}) [GeV/c^{2}]")
    h1.SetYTitle("combos")
    h1.SetMinimum(0.0)
    h1.SetLineColor(ROOT.kBlack)

    SPEC_sigmaCut = dict(t="tRange0125", sub="all")
    h2 = fs_get_th1(DATA, LAMPI_MASS, "(80,1.20,3.60)", all_cuts(**SPEC_sigmaCut))
    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30)
    h2.SetFillStyle(1001)

    h1.Draw("pE")
    h2.Draw("hist same")
    h1.Draw("pE same")

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (h1, "Data", "pE"),
            (h2, "Data w/#Sigma(1385) veto", "f"),
            ],
        notes=["#Sigma(1385) veto: 1.5 < M(#Lambda#pi^{+})"],
        legend_box=(0.48, 0.22, 0.96, 0.84),
        legend_text_size=0.14,
        label_pos=(0.06, 0.90),
        label_size=0.12,
        notes_start_y=0.68,
        notes_text_size=0.18,
        notes_step=0.12,
    )
    draw_notes_pad(
        p["info_notes"],
        notes=cut_notes(("Data", SPEC), ("Data w/ veto", SPEC_sigmaCut)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# ------------------------------------------------------------
# helper: standard 2-Voigt + Bernstein K* fit used by the K* study pages
# ------------------------------------------------------------
def _fit_kstar_2voigt(hist, amp2):
    f = make_two_voigtians_plus_bernstein(
        name=f"fit_kstar_2voigt_bern_{hist.GetName()}",
        xmin=0.6,
        xmax=2.0,
        bern_degree=3,
        amp1=500.0, mean1=0.892, sigma1=0.003, width1=0.050,   # K*(892)
        amp2=amp2,  mean2=1.43,  sigma2=0.003, width2=0.100,   # K*(1430)
        coeffs=[100.0, 100.0, 100.0, 100.0],
    )
    f.SetParLimits(2, 0.0001, 0.02)   # voigt1 sigma
    f.SetParLimits(3, 0.010,  0.150)  # voigt1 width
    f.SetParLimits(6, 0.0001, 0.02)   # voigt2 sigma
    f.SetParLimits(7, 0.050,  0.300)  # voigt2 width
    for i in range(4):                # Bernstein coeffs >= 0
        f.SetParLimits(8 + i, 0.0, 1e6)
    hist.Fit(f, "R0")
    keep(f)
    return f



# ------------------------------------------------------------
# KSTAR MASS PLOTS -- UNUSED ENERGY STUDY
# ------------------------------------------------------------
def massPlots_KStar_unusedEnergyStudy(pdf_path):
    c = ROOT.TCanvas("c_kstar_sidebands", "c_kstar_sidebands", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    BINS = "(60,0.5,2.0)"

    # Plotted: M(K_S pi+) -> K* window off.  Studied: an extra unused-shower-energy cut.
    S1 = dict(exclude="selectKSTAR892_wide", t="tRange0125", sub="all")
    S2 = dict(exclude="selectKSTAR892_wide", t="tRange0125", sub="all", extra="unusedE")

    hSig1 = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**S1))
    hSig2 = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**S2))

    hSig1.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hSig1.SetYTitle("combos / 25 MeV")
    hSig1.SetLineColor(ROOT.kBlue)
    hSig1.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig1.SetFillStyle(1001)
    hSig2.SetLineColor(ROOT.kBlack)

    hSig1.SetMinimum(0.0)
    hSig1.Draw("hist")
    hSig2.Draw("pE same")

    integral_kStarSig1 = integral_between(hSig1, 0.5, 2.00)
    integral_kStarSig2 = integral_between(hSig2, 0.5, 2.00)

    fit1_kstar = _fit_kstar_2voigt(hSig1, amp2=200.0)
    fit2_kstar = _fit_kstar_2voigt(hSig2, amp2=400.0)

    p["plot"].Modified()
    p["plot"].Update()

    xmin, xmax = 0.64, 1.18
    bin_width = hSig1.GetXaxis().GetBinWidth(1)

    S1_h1, S2_h1, S_h1, B_h1, SB_h1, significance_h1, purity_h1 = compute_figureOfMerit_kstar(
        fit1_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3)
    S1_h2, S2_h2, S_h2, B_h2, SB_h2, significance_h2, purity_h2 = compute_figureOfMerit_kstar(
        fit2_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3)

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hSig1, "M(Ks #pi^{+}) Sig1 (no unused shower Int: " f"{integral_kStarSig1:.0f})", "f"),
            (hSig2, "M(Ks #pi^{+}) Sig2 (w/unused shower Int: " f"{integral_kStarSig2:.0f})", "pE"),
        ],
        notes=[
            (0.08, "Unused Shower Energy Study"),
            (0.08, "K*(892) yield, Sig/Bkg, purity [S/(S+B)]"),
            (0.08, f"Sig1 yld: {S1_h1:.0f} S/B: {SB_h1:.2f} Purty: {purity_h1:.2f}"),
            (0.08, f"Sig2 yld: {S1_h2:.0f} S/B: {SB_h2:.2f} Purty: {purity_h2:.2f}"),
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
        notes=cut_notes(
            ("Sig1", S1), ("Sig2", S2),
            extra=[(0.06, f"Sig1: Sig {S1_h1:.0f}, Bkg {B_h1:.0f}   |   Sig2: Sig {S1_h2:.0f}, Bkg {B_h2:.0f}")],
        ),
        **NOTES_PAD,
    )

    c.Print(pdf_path)

# ------------------------------------------------------------
# KSTAR MASS PLOTS -- DATA FLIGHT LENGTH STUDY
# ------------------------------------------------------------
def massPlots_KStar_flightLength(pdf_path):
    c = ROOT.TCanvas("c_kstar_sidebands", "c_kstar_sidebands", 1000, 1300)
    keep(c)

    BINS = "(60,0.5,2.0)"

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    # Plotted: M(K_S pi+) -> K* window always off.  Studied: the two flight-length cuts.
    S1 = dict(exclude={"selectKSTAR892_wide", "flightLengthKShort", "flightLengthLambda"}, t="tRange0125", sub="all")  # no FL
    S2 = dict(exclude={"selectKSTAR892_wide", "flightLengthLambda"}, t="tRange0125", sub="all")                        # Ks FL only
    S3 = dict(exclude={"selectKSTAR892_wide", "flightLengthKShort"}, t="tRange0125", sub="all")                        # Lambda FL only
    S4 = dict(exclude={"selectKSTAR892_wide"}, t="tRange0125", sub="all")                                              # both FL

    hSig1 = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**S1))
    hSig2 = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**S2))
    hSig3 = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**S3))
    hSig4 = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**S4))

    hSig1.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hSig1.SetYTitle("combos / 25 MeV")
    hSig1.SetMinimum(0.0)

    hSig1.SetLineColor(ROOT.kBlack)
    hSig2.SetLineColor(ROOT.kMagenta)
    hSig3.SetLineColor(ROOT.kGreen - 2)
    hSig4.SetLineColor(ROOT.kBlue)
    hSig4.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig4.SetFillStyle(1001)

    hSig1.Draw("hist")
    hSig2.Draw("hist same")
    hSig3.Draw("hist same")
    hSig4.Draw("hist same")

    integral_kStarSig1 = integral_between(hSig1, 0.5, 2.00)
    integral_kStarSig2 = integral_between(hSig2, 0.5, 2.00)
    integral_kStarSig3 = integral_between(hSig3, 0.5, 2.00)
    integral_kStarSig4 = integral_between(hSig4, 0.5, 2.00)

    # ----- Fitting (fits are computed for the FOM numbers; not drawn)
    fit1_kstar = _fit_kstar_2voigt(hSig1, amp2=200.0)
    fit2_kstar = _fit_kstar_2voigt(hSig2, amp2=400.0)
    fit3_kstar = _fit_kstar_2voigt(hSig3, amp2=400.0)
    fit4_kstar = _fit_kstar_2voigt(hSig4, amp2=400.0)

    p["plot"].Modified()
    p["plot"].Update()

    xmin, xmax = 0.64, 1.18
    bin_width = hSig1.GetXaxis().GetBinWidth(1)

    S1_h1, S2_h1, S_h1, B_h1, SB_h1, significance_h1, purity_h1 = compute_figureOfMerit_kstar(
        fit1_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3)
    S1_h2, S2_h2, S_h2, B_h2, SB_h2, significance_h2, purity_h2 = compute_figureOfMerit_kstar(
        fit2_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3)
    S1_h3, S2_h3, S_h3, B_h3, SB_h3, significance_h3, purity_h3 = compute_figureOfMerit_kstar(
        fit3_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3)
    S1_h4, S2_h4, S_h4, B_h4, SB_h4, significance_h4, purity_h4 = compute_figureOfMerit_kstar(
        fit4_kstar, xmin, xmax, bin_width=bin_width, bern_degree=3)

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hSig1, "M(Ks #pi^{+}) (no FL. Int: " f"{integral_kStarSig1:.0f})", "l"),
            (hSig2, "M(Ks #pi^{+}) (Ks FL. Int: " f"{integral_kStarSig2:.0f})", "l"),
            (hSig3, "M(Ks #pi^{+}) (Lam FL. Int: " f"{integral_kStarSig3:.0f})", "l"),
            (hSig4, "M(Ks #pi^{+}) Signal (Ks & Lamb FL. Int: " f"{integral_kStarSig4:.0f})", "f"),
        ],
        notes=[
            (0.08, "K*(892) yield, Sig/Bkg, purity [S/(S+B)]"),
            (0.08, f"Sig1 yld: {S1_h1:.0f} S/B: {SB_h1:.2f} Purty: {purity_h1:.2f}"),
            (0.08, f"Sig2 yld: {S1_h2:.0f} S/B: {SB_h2:.2f} Purty: {purity_h2:.2f}"),
            (0.08, f"Sig3 yld: {S1_h3:.0f} S/B: {SB_h3:.2f} Purty: {purity_h3:.2f}"),
            (0.08, f"Sig4 yld: {S1_h4:.0f} S/B: {SB_h4:.2f} Purty: {purity_h4:.2f}"),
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
        notes=cut_notes(
            ("Sig1", S1), ("Sig2", S2), ("Sig3", S3), ("Sig4", S4),
            extra=[(0.06, f"Bkg (0.64-1.18) Sig1/2/3/4: {B_h1:.0f} / {B_h2:.0f} / {B_h3:.0f} / {B_h4:.0f}")],
        ),
        **NOTES_PAD,
    )

    c.Print(pdf_path)

# ------------------------------------------------------------
# KSTAR MASS PLOTS  -- DATA and MONTE CARLO EVENT SELECTION CUTS
# ------------------------------------------------------------
def massPlots_KStar_DATA_and_MC_eventSelectionCuts(pdf_path):
    c = ROOT.TCanvas("c_kstar_data_mc", "c_kstar_data_mc", 1150, 1400)
    keep(c)

    BINS = "(60,0.5,2.0)"

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    D = dict(exclude="selectKSTAR892_wide", t="tRange0125", sub="all")
    M = dict(D, mc=True)

    hData = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**D))
    hMC   = fs_get_th1(MC,   KPI_MASS, BINS, all_cuts(**M))

    integral_data = integral_between(hData, 0.5, 2.0)
    integral_MC   = integral_between(hMC,   0.5, 2.0)

    hData.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 25 MeV")
    hData.SetLineColor(ROOT.kBlack)
    hData.SetMinimum(0.0)

    hMC.SetLineColor(ROOT.kBlue)
    hMC.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hMC.SetFillStyle(1001)
    hMC.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hMC.SetYTitle("Combos")
    # scale MC to the data integral, then down for visual comparison
    if integral_MC > 0:
        hMC.Scale(integral_data / integral_MC)
    hMC.Scale(1.0)

    hData.Draw("pE")
    hMC.Draw("hist E same")
    hData.Draw("pE same")

    # draw_vertical_lines(hData, [0.50, 2.00])

    draw_info_pad(
        p["info_main"],
        "Data, MC",
        legend_items=[
            (hData, "Data " "(Int: " f"{integral_data:.0f})", "pE"),
            (hMC,   "MC - scaled " "(Int - unscaled: " f"{integral_MC:.0f})",   "f"),
        ],
        notes=[
            "MC normalized to Data",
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
        notes=cut_notes(("Data", D), ("MC", M)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)

# ------------------------------------------------------------
# KSTAR MASS PLOTS -- ACCIDENTAL BEAM PHOTON SIDEBANDS
# ------------------------------------------------------------
def massPlots_KStar_RF_SIDEBANDS(pdf_path):
    c = ROOT.TCanvas("c_kstar_sidebands", "c_kstar_sidebands", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()
    BINS = "(60,0.5,2.0)"
    INTEGRAL_LOW = 0.5
    INTEGRAL_HIGH = 2.0

    # Plotted: M(K_S pi+) -> K* window off.
    # Plotted: M(K_S pi+) -> K* window off.  Studied: RF (accidental) sideband only.
    COMMON = dict(exclude={"selectKSTAR892_wide", "flightLengthKShort", "flightLengthLambda"},
                  t="tRange0125")
    RAW = dict(COMMON)                       # prompt RF window, raw
    SIG = dict(COMMON, sub="rf")             # accidental-subtracted
    BKG = dict(COMMON, sub="rf", sb=True)    # accidental sample itself

    hData = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**RAW))
    hSig  = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**SIG))
    hBkg  = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**BKG))

    hData.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 25 MeV")

    hData.SetLineColor(ROOT.kBlack)
    
    hSig_totalFit = hSig.Clone("hSig_totalFit"); keep(hSig_totalFit)
    hSig_totalFit.Add(hBkg)
    hSig_totalFit.SetLineColor(ROOT.kBlue)
    hSig_totalFit.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig_totalFit.SetFillStyle(1001)
    
    hBkg.SetLineColor(ROOT.kRed)
    hBkg.SetFillColorAlpha(ROOT.kRed, 0.40)
    hBkg.SetFillStyle(3004)

    hData.Draw("pE")
    hSig_totalFit.Draw("hist same")
    hBkg.Draw("hist same")
    hData.Draw("pE same") # draw data again so points show up

    integral_hData = integral_between(hData, INTEGRAL_LOW, INTEGRAL_HIGH)
    integral_hSig = integral_between(hSig, INTEGRAL_LOW, INTEGRAL_HIGH)
    integral_hBkg = integral_between(hBkg, INTEGRAL_LOW, INTEGRAL_HIGH)

    p["plot"].Modified()
    p["plot"].Update()

    draw_info_pad(
        p["info_main"],
        file_label(DATA) + " #bf{#it{minus}} Accidental beam photon study",
        legend_items=[
            (hData, f"M(Ks #pi^{{+}}) Data {integral_hData:.0f}", "pE"),
            (hSig_totalFit, f"M(Ks #pi^{{+}}) Signal {integral_hSig:.0f}", "f"),
            (hBkg, f"M(Ks #pi^{{+}}) RF sidebands {integral_hBkg:.0f}", "f"),
        ],
        notes=[
            (0.08, "#bf{Stacked histograms}"),
            (0.10, "Accidental beam photons ="),
            (0.12, "RF sidebands"),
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
        notes=cut_notes(("Data", RAW), ("Signal", SIG), ("Bkg", BKG)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)

# ------------------------------------------------------------
# KSTAR MASS PLOTS -- K_S AND LAMBDA SIDEBANDS
# ------------------------------------------------------------
def massPlots_KStar_KS_LAMB_SIDEBANDS(pdf_path):
    c = ROOT.TCanvas("c_kstar_v0_sidebands", "c_kstar_v0_sidebands", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()
    BINS = "(60,0.5,2.0)"
    INTEGRAL_LOW = 0.5
    INTEGRAL_HIGH = 2.0

    # Plotted: M(K_S pi+) -> K* window off.  Studied: K_S and Lambda sidebands only (rf stays a hard prompt cut).
    COMMON = dict(exclude={"selectKSTAR892_wide", "flightLengthKShort", "flightLengthLambda"},
                  t="tRange0125")
    V0  = ("KShort", "Lambda")
    RAW = dict(COMMON)                      # K_S & Lambda signal windows, raw
    SIG = dict(COMMON, sub=V0)              # K_S & Lambda sideband-subtracted
    BKG = dict(COMMON, sub=V0, sb=True)     # K_S x Lambda sideband sample itself

    hData = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**RAW))
    hSig  = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**SIG))
    hBkg  = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**BKG))

    hData.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 25 MeV")
    hData.SetLineColor(ROOT.kBlack)

    hSig_totalFit = hSig.Clone("hSig_totalFit_v0"); keep(hSig_totalFit)
    hSig_totalFit.Add(hBkg)
    hSig_totalFit.SetLineColor(ROOT.kBlue)
    hSig_totalFit.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig_totalFit.SetFillStyle(1001)

    hBkg.SetLineColor(ROOT.kRed)
    hBkg.SetFillColorAlpha(ROOT.kRed, 0.40)
    hBkg.SetFillStyle(3004)

    hData.Draw("pE")
    hSig_totalFit.Draw("hist same")
    hBkg.Draw("hist same")
    hData.Draw("pE same")  # draw data again so points show up

    integral_hData = integral_between(hData, INTEGRAL_LOW, INTEGRAL_HIGH)
    integral_hSig  = integral_between(hSig,  INTEGRAL_LOW, INTEGRAL_HIGH)
    integral_hBkg  = integral_between(hBkg,  INTEGRAL_LOW, INTEGRAL_HIGH)

    p["plot"].Modified()
    p["plot"].Update()

    draw_info_pad(
        p["info_main"],
        file_label(DATA) + " #bf{#it{minus}} K_{S} & #Lambda sideband study",
        legend_items=[
            (hData,         f"M(Ks #pi^{{+}}) Data {integral_hData:.0f}", "pE"),
            (hSig_totalFit, f"M(Ks #pi^{{+}}) Signal {integral_hSig:.0f}", "f"),
            (hBkg,          f"M(Ks #pi^{{+}}) K_{{S}} & #Lambda sidebands {integral_hBkg:.0f}", "f"),
        ],
        notes=[
            (0.08, "#bf{Stacked histograms}"),
            (0.12, "K_{S} #times #Lambda mass sidebands"),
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
        notes=cut_notes(("Data", RAW), ("Signal", SIG), ("Bkg", BKG)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)

# ------------------------------------------------------------
# KSTAR MASS PLOTS -- ALL SIDEBANDS!!!
# ------------------------------------------------------------
def massPlots_KStar_ALL_SIDEBANDS(pdf_path):
    c = ROOT.TCanvas("c_kstar_sidebands", "c_kstar_sidebands", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()
    BINS = "(60,0.5,2.0)"
    INTEGRAL_LOW = 0.5
    INTEGRAL_HIGH = 2.0

    # Plotted: M(K_S pi+) -> K* window off.
    RAW = dict(exclude="selectKSTAR892_wide", t="tRange0125")                       # signal region, raw
    SIG = dict(exclude="selectKSTAR892_wide", t="tRange0125", sub="all")            # 3D sideband-subtracted
    BKG = dict(exclude="selectKSTAR892_wide", t="tRange0125", sub="all", sb=True)   # 3D sideband sample

    hData = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**RAW))
    hSig  = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**SIG))
    hBkg  = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**BKG))

    hData.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hData.SetYTitle("combos / 25 MeV")

    hData.SetLineColor(ROOT.kBlack)
    
    hSig_totalFit = hSig.Clone("hSig_totalFit"); keep(hSig_totalFit)
    hSig_totalFit.Add(hBkg)
    hSig_totalFit.SetLineColor(ROOT.kBlue)
    hSig_totalFit.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig_totalFit.SetFillStyle(1001)
    
    hBkg.SetLineColor(ROOT.kRed)
    hBkg.SetFillColorAlpha(ROOT.kRed, 0.40)
    hBkg.SetFillStyle(1001)

    hData.Draw("pE")
    hSig_totalFit.Draw("hist same")
    hBkg.Draw("hist same")
    hData.Draw("pE same") # draw data again so points show up

    integral_hData = integral_between(hData, INTEGRAL_LOW, INTEGRAL_HIGH)
    integral_hSig = integral_between(hSig, INTEGRAL_LOW, INTEGRAL_HIGH)
    integral_hBkg = integral_between(hBkg, INTEGRAL_LOW, INTEGRAL_HIGH)

    p["plot"].Modified()
    p["plot"].Update()

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hData, f"M(Ks #pi^{{+}}) Data {integral_hData:.0f}", "pE"),
            (hSig_totalFit, f"M(Ks #pi^{{+}}) Signal {integral_hSig:.0f}", "f"),
            (hBkg, f"M(Ks #pi^{{+}}) 3D_SB Background {integral_hBkg:.0f}", "f"),
        ],
        notes=[
            (0.08, "K* #minus sidebands"),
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
        notes=cut_notes(("Data", RAW), ("Signal", SIG), ("Bkg", BKG)),
        **NOTES_PAD,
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
    BINS = "(60,0.5,2.0)"
    INTEGRAL_LOW = 0.5
    INTEGRAL_HIGH = 2.0

        # Plotted: M(K_S pi+).
    SIG       = dict(exclude="selectKSTAR892_wide", t="tRange0125", sub="all")  # full K pi spectrum, SB-subtracted
    SIG_KSTAR = dict(t="tRange0125", sub="all")                                 # + wide K* window (final selection)

    hSig       = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**SIG))
    hSig_kStar = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**SIG_KSTAR))

    hSig.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
    hSig.SetYTitle("combos / 25 MeV")
    hSig.SetLineColor(ROOT.kBlack)

    hSig_kStar.SetLineColor(ROOT.kBlue)
    hSig_kStar.SetFillColorAlpha(ROOT.kBlue, 0.30)
    hSig_kStar.SetFillStyle(1001)

    hSig.Draw("pE")
    hSig_kStar.Draw("hist same")
    hSig.Draw("pE same")

    integral_hSig       = integral_between(hSig,       INTEGRAL_LOW, INTEGRAL_HIGH)
    integral_hSig_kStar = integral_between(hSig_kStar, INTEGRAL_LOW, INTEGRAL_HIGH)

    p["plot"].Modified()
    p["plot"].Update()

    draw_info_pad(
        p["info_main"],
        file_label(DATA),
        legend_items=[
            (hSig,       f"M(Ks #pi^{{+}}) Overall Signal {integral_hSig:.0f}", "pE"),
            (hSig_kStar, f"M(Ks #pi^{{+}}) K*(892) selection {integral_hSig_kStar:.0f}", "f"),
        ],
        notes=[(0.08, "Final K* Selection")],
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
        notes=cut_notes(("Overall", SIG), ("K* selection", SIG_KSTAR)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# ------------------------------------------------------------
# KSTAR MASS PLOTS -- relativistic 2 Breit-Wigners (Roo2BW port) + Bernstein(q), in-plotter TF1 fit
# one page per t-bin
# ------------------------------------------------------------
def massPlots_KStar_relROOFIT(pdf_path):

    BINS = "(27,0.64,1.18)"
    FIT_LO, FIT_HI = 0.64, 1.18        # fit range; FIT_LO must be above K_S pi+ threshold (0.6372)
    FOM_LO, FOM_HI = 0.64, 1.18        # FOM integration window
    BERN_DEGREE = 2
    SPIN2 = 2                          # 2 = K2*(1430); 0 = K0*(1430) (then start width2 ~0.27)
    FIX_INTERFERENCE = True            # True -> phi = rInt = 0 (incoherent sum)
    EFF_MIN = 0.001                    # efficiency guard: below this, bin is dropped
    PLOT_T_BINS = [
        ("t0125", "tRange0125", "tRangeTHROWN0125", 0.1, 2.5),
        # ("t0103", "tRange0103", "tRangeTHROWN0103", 0.1, 0.3),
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

        # Plotted: M(K_S pi+) -> all cuts incl. wide K* window (= fit range).
        RAW = dict(t=trange)                  # all cuts incl. wide K* window (= fit range)
        BKG = dict(RAW, sub="all", sb=True)                                           # 3D sideband sample

        hData_raw = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**RAW))
        hBkg      = fs_get_th1(DATA, KPI_MASS, BINS, all_cuts(**BKG))
        keep(hBkg)

        # ---- background-subtracted data ----
        hData_sbSub = hData_raw.Clone(f"hData_sbSub_{label}"); keep(hData_sbSub)
        hData_sbSub.Add(hBkg, -1.0)          # data - sideband
        hData_sbSub.SetXTitle("M(K_{S}#pi^{+}) [GeV/c^{2}]")
        hData_sbSub.SetYTitle("candidates / 20 MeV")
        hData_sbSub.SetLineColor(ROOT.kBlack)
        hData_sbSub.SetMarkerStyle(20)
        hData_sbSub.SetMarkerSize(0.7)
        b_lo, b_hi = hData_sbSub.FindBin(FIT_LO), hData_sbSub.FindBin(FIT_HI)
        ymax = max(hData_sbSub.GetBinContent(i) for i in range(b_lo, b_hi + 1))
        hData_sbSub.SetMinimum(0.0)
        hData_sbSub.SetMaximum(1.2 * ymax)
        hData_sbSub.Draw("pE")

        integral_kStarSig = integral_between(hData_sbSub, FIT_LO, FIT_HI)

        # ----- Fit: 2 relativistic BWs + Bernstein(q)
        fitSig_kstar = make_two_breitwigners_plus_bernstein(
            name=f"fitSig_kstar_2bw_bern_{label}", xmin=FIT_LO, xmax=FIT_HI, bern_degree=BERN_DEGREE,
            mass1=0.89167, width1=0.0514, spin1=1,
            mass2=1.4273,  width2=0.100,  spin2=SPIN2,
            scale=0.2, use_q=True,
            hist=hData_sbSub,                # guesses amp + Bernstein starting values
            fix_interference=FIX_INTERFERENCE,
        )
        fitSig_kstar.SetParLimits(2, 0.030, 0.200)       # K*(892) width, PDG ~51 MeV
        for i in range(BERN_DEGREE + 1):
            fitSig_kstar.SetParLimits(8 + i, 0.0, 1e9)   # background >= 0
        fitSig_kstar.SetParameter(5, 0.0)                # bw2_frac -> 0  (turn off 2nd BW)
        fitSig_kstar.FixParameter(5, 0.0)

        bern_init = [fitSig_kstar.GetParameter(8 + i) for i in range(BERN_DEGREE + 1)]

        hData_sbSub.Fit(fitSig_kstar, "R0")
        log_fit_results(fitSig_kstar,
                        hist_name=f"hData_sbSub_{label}",
                        cut_string=f"raw: {all_cuts(**RAW)}  minus  bkg: {all_cuts(**BKG)}",
                        xmin=FIT_LO, xmax=FIT_HI,
                        logFile=logFile,
                        notes=[f"t-bin {label}: {t_lo} < -t < {t_hi}",
                               f"FOM integration range: ({FOM_LO:.2f}, {FOM_HI:.2f})",
                               f"Relativistic 2BW (spin1=1, spin2={SPIN2}) + Bernstein(q) deg {BERN_DEGREE}"])
        fitSig_kstar.SetLineColor(ROOT.kMagenta + 2)
        fitSig_kstar.SetLineWidth(3)
        fitSig_kstar.Draw("same")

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
        fit_bern.Draw("same")
        hData_sbSub.Draw("pE same")          # data points on top

        p["plot"].Modified()
        p["plot"].Update()

        bin_width = hData_sbSub.GetXaxis().GetBinWidth(1)

        c0_fit = fitSig_kstar.GetParameter(8)
        bern_ratio_str = ", ".join(
            f"c_{{{i}}} = {fitSig_kstar.GetParameter(8 + i) / c0_fit:.4f}"
            for i in range(BERN_DEGREE + 1)
        ) if c0_fit > 0 else "n/a"

        S1_h2, S2_h2, Sint_h2, S_h2, B_h2, SB_h2, significance_h2, purity_h2 = compute_figureOfMerit_kstar_2bw(
            fitSig_kstar, FOM_LO, FOM_HI, bin_width=bin_width
        )
        S1_full, S2_full, Sint_full, S_full, B_full, *_ = compute_figureOfMerit_kstar_2bw(
            fitSig_kstar, FIT_LO, FIT_HI, bin_width=bin_width
        )
        fit_total_full = S_full + B_full

        legend_items = [
            (hData_sbSub,  f"M(Ks #pi^{{+}}) SB-subtracted int {integral_kStarSig:.0f}", "pE"),
            (fitSig_kstar, f"Total Fit: 1 BW + Bernstein(q), int {fit_total_full:.0f}", "l"),
            (fit_bw1,      f"Fit: Breit-Wigner, int {S1_full:.0f}", "l"),
            (fit_bern,     f"Fit: Bernstein(q), int {B_full:.0f}", "l"),
        ]

        draw_info_pad(
            p["info_main"],
            f"{file_label(DATA)}   {t_lo} < -t < {t_hi} GeV^{{2}}",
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
            notes=cut_notes(
                ("Raw", RAW), ("Bkg (subtracted)", BKG),
                extra=[
                    (0.06, f"Sig: {S1_h2:.0f}, Bkg: {B_h2:.0f}"),
                    (0.06, f"Bernstein(q) c_{{i}}/c_{{0}} (for AmpTools): {bern_ratio_str}"),
                ],
            ),
            **NOTES_PAD,
        )

        c.Print(pdf_path)



# ------------------------------------------------------------
# ANGULAR PLOTS
# ------------------------------------------------------------


# ------- cosThetaProduction Event Selection plot --------
# (production angle of K* in gamma-p CM frame)
def cosThetaProduction_kStar_eventSelectionSkim(pdf_path):

    BINS = "(36,-1.0,1.0)"

    c = ROOT.TCanvas("c_costheta_prod_data", "c_costheta_prod_data", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    COSTHETA_PROD        = f"PRODCOSTHETA({DecayingKShort},{PiPlus1};{DecayingLambda};GLUEXBEAM)"
    COSTHETA_PROD_THROWN = f"MCPRODCOSTHETA({DecayingKShort},{PiPlus1};{DecayingLambda};MCGLUEXBEAM)"

    D = dict(exclude="selectKSTAR892_wide", t="tRange0125", sub="all")
    M = dict(D, mc=True)
    THROWN_CUTS = "CUT(tRangeTHROWN0125)"

    h1 = fs_get_th1(DATA,   COSTHETA_PROD,        BINS, all_cuts(**D))
    h2 = fs_get_th1(MC,     COSTHETA_PROD,        BINS, all_cuts(**M))
    h3 = fs_get_th1(THROWN, COSTHETA_PROD_THROWN, BINS, THROWN_CUTS)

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

    h2.SetLineColor(ROOT.kBlue)
    h2.SetFillColorAlpha(ROOT.kBlue, 0.30); h2.SetFillStyle(1001)
    if integral_MC > 0:
        h2.Scale(integral_data / integral_MC)

    h3.SetLineColor(ROOT.kGreen - 6)
    h3.SetFillColorAlpha(ROOT.kGreen - 2, 0.30); h3.SetFillStyle(1001)
    if integral_MC_THROWN > 0:
        h3.Scale(integral_data / integral_MC_THROWN)

    h2.SetMinimum(0.0)
    h2.Draw("hist E")
    h3.Draw("hist E same")
    h1.Draw("pE same")

    draw_info_pad(
        p["info_main"],
        "#bf{Not acceptance-corrected}",
        legend_items=[(h1, "Data", "pE"),
                      (h2, "Accepted MC (scaled)", "f"),
                      (h3, "THROWN MC (scaled)", "f")],
        notes=[
            "#bf{K* production angle #theta} (in: #gamma p CM frame)",
            "Data int. (-1.0, 1.0): "   f"{integral_data:.0f}",
            "MC int. (-1.0, 1.0): "     f"{integral_MC:.0f}",
            "THROWN int. (-1.0, 1.0): " f"{integral_MC_THROWN:.0f}",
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
        notes=cut_notes(("Data", D), ("MC", M),
                        extra=[(0.06, f"THROWN: {THROWN_CUTS}"),
                               (0.06, "Variable: PRODCOSTHETA(K*;#Lambda;beam), boosted to #gamma p CM")]),
        **NOTES_PAD,
    )

    c.Print(pdf_path)


# ------- cosTheta vs Lambda Pi EVENT SELECTION SKIM --------
def cosTheta_vs_lambdaPi_eventSelection(pdf_path):

    c = ROOT.TCanvas("c_costheta_vs_lampi", "c_costheta_vs_lampi", 1000, 1300)
    keep(c)

    panels = make_panel_grid(c, ncols=1, nrows=1, info_frac=0.36)
    p = panels[0]
    p["plot"].cd()

    # Plotted: M(Lambda pi+) on x -> Sigma(1385) veto off.
    SPEC = dict(exclude="rejectSigma1385")

    h = fs_get_th2(
        DATA,
        f"{HEL_KS}:{LAMPI_MASS}",
        "(36,0.6,2.5,36,-1.0,1.0)",
        all_cuts(**SPEC)
    )

    h.SetXTitle("M(#Lambda#pi^{+}) [GeV/c^{2}]")
    h.SetYTitle("cos#theta_{Helicity}(K_{S})")
    h.GetXaxis().SetNdivisions(505)
    h.SetMinimum(0.0)
    h.SetContour(set_periwinkle_palette())
    h.Draw("colz")

    draw_info_pad(
        p["info_main"],
        file_label(DATA) + "#bf{ (Not acceptance-corrected)}",
        # legend_items=[(h, "Event Selection skim", "f")],
        legend_items=[],
        notes=[],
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
        notes=cut_notes(("Map", SPEC)),
        **NOTES_PAD,
    )

    c.Print(pdf_path)

if __name__ == "__main__":
    main()