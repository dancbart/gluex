#!/usr/bin/env python3
"""
cuts_kStar.py
------------
Shared cut definitions for the KShort-Pip-Lambda / K*(892) analysis.

Import this module in any script that needs FSRoot cut definitions or
cut strings — skimming scripts, plotting scripts, etc. — to guarantee
identical cuts are applied everywhere.

Usage:
    from pyamptools import atiSetup
    atiSetup.setup(globals(), use_fsroot=True)   # must come first

    from cuts_K892 import (
        ALL_T_BINS, EVENT_SELECTION_T_BINS,
        setup, setup_genmc,
        generalCuts_eventSelection, ...
    )

    T_BINS = ALL_T_BINS          # or a subset
    EVENT_SELECTION_T_BIN = EVENT_SELECTION_T_BINS

    setup(T_BINS, EVENT_SELECTION_T_BINS)
    setup_genmc(T_BINS, EVENT_SELECTION_T_BINS)
"""

import ROOT


# =========================================================
# PARTICLE DEFINITIONS
# (from 'flatten' for FSRoot)
# =========================================================
DecayingLambda = "1"
Proton         = "1a"
PiMinus2       = "1b"
DecayingKShort = "2"
PiPlus2        = "2a"
PiMinus1       = "2b"
PiPlus1        = "3"

GLUEXBEAM = "GLUEXBEAM"


# =========================================================
# MASTER T-BIN LISTS
# (label, reco_t_cut_name, thrown_t_cut_name, t_lo, t_hi)
#
# Scripts import these and assign to their own T_BINS /
# T_BIN_EVENT_SELECTION — using all bins, a subset, or a
# custom list — then pass them into setup() / setup_genmc().
#
# The cut *expressions* are always generated from the bins
# the calling script provides, so they are guaranteed correct
# regardless of which bins are selected.
# =========================================================

EVENT_SELECTION_T_BINS = [
    ("tEvSel_0125", "tRange_evSel_0125", "tRangeTHROWN_evSel_0125", 0.1, 2.5),
    ("tEvSel_0110", "tRange_evSel_0110", "tRangeTHROWN_evSel_0110", 0.1, 1.0),
]

ALL_T_BINS = [
    ("t0125", "tRange0125", "tRangeTHROWN0125", 0.1, 2.5),
    ("t0110", "tRange0110", "tRangeTHROWN0110", 0.1, 1.0),
    ("t0103", "tRange0103", "tRangeTHROWN0103", 0.1, 0.3),
    ("t0305", "tRange0305", "tRangeTHROWN0305", 0.3, 0.5),
    ("t0507", "tRange0507", "tRangeTHROWN0507", 0.5, 0.7),
    ("t0710", "tRange0710", "tRangeTHROWN0710", 0.7, 1.0),
    ("t1015", "tRange1015", "tRangeTHROWN1015", 1.0, 1.5),
    ("t1525", "tRange1525", "tRangeTHROWN1525", 1.5, 2.5),
]

COS_THETA_T_BINS = [
    ("t0110", "tRange0110", "tRangeTHROWN0110", 0.1, 1.0),
    ("t0125", "tRange0125", "tRangeTHROWN0125", 0.1, 2.5),
]

ALL_COS_THETA_BINS = [
    ("cosTheta_n100p100", "cosThetaRange_n100p100", "cosThetaRangeTHROWN_n100p100", -1.00,  1.00),
    ("cosTheta_n100n075", "cosThetaRange_n100n075", "cosThetaRangeTHROWN_n100n075", -1.00, -0.75),
    ("cosTheta_n075n050", "cosThetaRange_n075n050", "cosThetaRangeTHROWN_n075n050", -0.75, -0.50),
    ("cosTheta_n050n025", "cosThetaRange_n050n025", "cosThetaRangeTHROWN_n050n025", -0.50, -0.25),
    ("cosTheta_n025p000", "cosThetaRange_n025p000", "cosThetaRangeTHROWN_n025p000", -0.25,  0.00),
    ("cosTheta_p000p025", "cosThetaRange_p000p025", "cosThetaRangeTHROWN_p000p025",  0.00,  0.25),
    ("cosTheta_p025p050", "cosThetaRange_p025p050", "cosThetaRangeTHROWN_p025p050",  0.25,  0.50),
    ("cosTheta_p050p075", "cosThetaRange_p050p075", "cosThetaRangeTHROWN_p050p075",  0.50,  0.75),
    ("cosTheta_p075p100", "cosThetaRange_p075p100", "cosThetaRangeTHROWN_p075p100",  0.75,  1.00),
]


# =========================================================
# CUT DEFINITIONS
# Call setup() for reconstructed data/MC scripts.
# Call setup_genmc() for thrown-MC scripts.
# Both must be called AFTER atiSetup.setup(globals(), use_fsroot=True).
# =========================================================

def setup(t_bins, event_selection_t_bins):
    """Define all FSRoot cuts for reconstructed data and MC.

    Args:
        t_bins: list of (label, t_cut_name, thrown_t_cut_name, lo, hi)
        event_selection_t_bins: list of tuples of the same format for the
                               event-selection t-range cut
    """
    # Guard: skip if cuts are already registered (e.g. setup() called twice)
    if ROOT.FSModeCollection.modeVector().size() != 0:
        return

    ROOT.FSModeCollection.addModeInfo("100000000_1100").addCategory("m100000000_1100")

    # --- Best Combo cut ---
    ROOT.FSCut.defineCut("bestCombo", "HybridChi2Rank==1")

    # --- t-prime cuts (KShort) ---
    ROOT.FSCut.defineCut("tprimeKsLow",  "TPRIMEKS > 0.0 && TPRIMEKS < 0.2")
    ROOT.FSCut.defineCut("tprimeKsMid",  "TPRIMEKS > 0.2 && TPRIMEKS < 0.6")
    ROOT.FSCut.defineCut("tprimeKsHigh", "TPRIMEKS > 0.6 && TPRIMEKS < 1.0")

    # --- t-range cuts: generated from t_bins + event_selection_t_bins ---
    for (label, t_cut_name, _, lo, hi) in t_bins + event_selection_t_bins:
        ROOT.FSCut.defineCut(t_cut_name,
            f"abs(-1*MASS2(GLUEXTARGET,-{DecayingLambda}))>{lo} && "
            f"abs(-1*MASS2(GLUEXTARGET,-{DecayingLambda}))<{hi}")

    # --- Production angle cut (between upper vertex (K*) and beam) ---
    for (label, cosTheta_cut_name, _, lo, hi) in ALL_COS_THETA_BINS:
        ROOT.FSCut.defineCut(cosTheta_cut_name,
            f"PRODCOSTHETA({DecayingKShort},{PiPlus1};{DecayingLambda};GLUEXBEAM)>{lo} && "
            f"PRODCOSTHETA({DecayingKShort},{PiPlus1};{DecayingLambda};GLUEXBEAM)<{hi}")

    # --- all other cuts ---
    ROOT.FSCut.defineCut("rf", "abs(RFDeltaT)<2.004", "abs(RFDeltaT)>6.0&&abs(RFDeltaT)<18.0", 1.0/6.0)
    ROOT.FSCut.defineCut("chi2DOF", "Chi2DOF<5.0")
    ROOT.FSCut.defineCut("unusedE", "EnUnusedSh<0.1")
    ROOT.FSCut.defineCut("unusedTracks", "NumUnusedTracks < 1")
    # Spring 2017 - Fall 2018: runs 30,000 - 59,999.  Spring 2020 - Spring 2023: runs 70,000 - 122,000. Spring 2025: runs 130,000 - 139,999
    ROOT.FSCut.defineCut(
        "coherentPeak",
        "("
        "(Run>=30000 && Run<70000 && EnPB>8.2 && EnPB<8.8) ||"
        "(Run>=70000 && Run<=122000 && EnPB>8.0 && EnPB<8.6) ||"
        "(Run>=130000 && Run<=139999 && EnPB>8.3 && EnPB<8.9)"
        ")")
    ROOT.FSCut.defineCut("flightLengthLambda", "VeeLP1>2.0")
    ROOT.FSCut.defineCut("flightLengthKShort", "VeeLP2>2.0")
    ROOT.FSCut.defineCut("targetZ", "ProdVz>51.2 && ProdVz<78.8")
    ROOT.FSCut.defineCut("KShort",
        f"abs(MASS({DecayingKShort})-0.4976)<0.03",
        f"(abs(MASS({DecayingKShort})-0.4976+0.0974)<0.015 || abs(MASS({DecayingKShort})-0.4976-0.1226)<0.015)",
        1.0)
    ROOT.FSCut.defineCut("Lambda",
        f"abs(MASS({DecayingLambda})-1.115) < 0.010",
        f"(abs(MASS({DecayingLambda})-1.115 + 0.032875)<0.006875 || abs(MASS({DecayingLambda})-1.115 - 0.032125)<0.006875)",
        1.0)
    ROOT.FSCut.defineCut("selectKSTAR892",
        f"MASS({DecayingKShort},{PiPlus1})>0.80 && MASS({DecayingKShort},{PiPlus1})<1.00")
    ROOT.FSCut.defineCut("selectKSTAR892_wide",
        f"MASS({DecayingKShort},{PiPlus1})>0.64 && MASS({DecayingKShort},{PiPlus1})<1.18")
    ROOT.FSCut.defineCut("rejectSigma1385",
        f"MASS({DecayingLambda},{PiPlus1})>2.00")
    # Outside Lambda window — used to check for non-Lambda K*'s and understand K* background
    ROOT.FSCut.defineCut("nonLambda", "MASS(1a,1b)>1.14 && MASS(1a,1b)<1.675")


def setup_genmc(t_bins, event_selection_t_bins):
    """Define all FSRoot cuts for thrown MC trees.

    Args:
        t_bins: list of (label, t_cut_name, thrown_t_cut_name, lo, hi)
        event_selection_t_bins: list of tuples of the same format for the
                               event-selection t-range cut
    """
    # --- t-range cuts: generated from t_bins + event_selection_t_bins ---
    for (label, _, thrown_t_cut_name, lo, hi) in t_bins + event_selection_t_bins:
        ROOT.FSCut.defineCut(thrown_t_cut_name,
            f"abs(-1*MCMASS2(GLUEXTARGET,-1))>{lo} && "
            f"abs(-1*MCMASS2(GLUEXTARGET,-1))<{hi}")            

    # --- Production angle cut (between upper vertex (K*) and beam) ---
    ROOT.FSTree.defineFourVector("MCGLUEXBEAM", "MCEnPB", "MCPxPB", "MCPyPB", "MCPzPB")
    MCGLUEXBEAM = "MCGLUEXBEAM"
    for (label, _, cosTheta_cut_name_THROWN, lo, hi) in ALL_COS_THETA_BINS:
        ROOT.FSCut.defineCut(cosTheta_cut_name_THROWN,
            f"MCPRODCOSTHETA({DecayingKShort},{PiPlus1};{DecayingLambda};{MCGLUEXBEAM})>{lo} && "
            f"MCPRODCOSTHETA({DecayingKShort},{PiPlus1};{DecayingLambda};{MCGLUEXBEAM})<{hi}")

    # --- all other cuts ---
    ROOT.FSCut.defineCut("KShortTHROWN",
        "abs(MCMASS(2)-0.4976)<0.03",
        "(abs(MCMASS(2)-0.4976+0.0974)<0.015 || abs(MCMASS(2)-0.4976-0.1226)<0.015)",
        1.0)
    ROOT.FSCut.defineCut("LambdaTHROWN",
        "abs(MCMASS(1)-1.119)<0.01375",
        "(abs(MCMASS(1)-1.119+0.032875)<0.006875 || abs(MCMASS(1)-1.119-0.032125)<0.006875)",
        1.0)
    ROOT.FSCut.defineCut("coherentPeakTHROWN", "MCEnPB>8.2 && MCEnPB<8.6")
    ROOT.FSCut.defineCut("selectKSTAR892THROWN", "MCMASS(2,3)>0.80 && MCMASS(2,3)<1.00")
    ROOT.FSCut.defineCut("selectKSTAR892THROWN_wide", "MCMASS(2,3)>0.64 && MCMASS(2,3)<1.18")
    ROOT.FSCut.defineCut("rejectSigma1385THROWN", "MCMASS(1,3)>2.00 && MCMASS(1,3)<4.0")


# =========================================================
# CUT STRINGS
#
# Static cut strings are defined here. t-dependent cut strings
# are built dynamically inside loops using .format(t_cut_name=...).
#
# Context: FSRoot expects strings passed to macros like "CUT()".
# FSRoot-->ROOT-->Python: FSRoot lives inside ROOT, ROOT inside
# Python. Cut strings defined once here ensure identical cuts
# are applied across all scripts that import this module.
#
# Event-selection and RooFit cut strings include a t-range placeholder
# because EVENT_SELECTION_T_BINS now has two entries. Build them per
# bin in the calling script:
#   for (label, t_cut_name, thrown_t_cut_name, lo, hi) in EVENT_SELECTION_T_BINS:
#       generalCuts_eventSelection_t = generalCuts_eventSelection.format(t_cut_name=t_cut_name)
# =========================================================

# ------ USE FOR EVENT SELECTION PLOTS ONLY ------- #
generalCuts_eventSelection = "CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ)"
thrownCuts_eventSelection  = "CUT(coherentPeakTHROWN)"

# ---------- USE FOR ROOFIT FITTING ONLY ---------- #
# Usage: KPiSystemCuts.format(t_cut_name=t_cut_name)
KPiSystemCuts         = "CUT({t_cut_name},flightLengthKShort,flightLengthLambda,rejectSigma1385,rf,KShort,Lambda)"
KPiSystemCuts_weights = "CUTWT(rf,KShort,Lambda)"

# ----------- USE FOR AMPTOOLS FITTING ------------ #

# General skim: no t-bin cut. One file per polarization / MC period.
# These are intermediate files to speed up iteration on signal cuts.
# Toggle off skim_K892_data_GENERAL_SKIMS() and skim_K892_accmc_GENERAL_SKIMS()
# safely — t-bin cuts are applied downstream in the signal/sideband loop.
# --- selectKSTAR892 Mass(0.8, 1.0) GeV cut --- #
# generalCuts_noT = "CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ,flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892)"
# --- selectKSTAR892_wide Mass(0.64, 1.18) GeV cut --- #
generalCuts_noT = "CUT(bestCombo,chi2DOF,unusedTracks,coherentPeak,targetZ,flightLengthKShort,flightLengthLambda,rejectSigma1385,selectKSTAR892_wide)"

# Signal / sideband skims: t-bin cut strings built dynamically per bin inside loops.
# Usage:  signalCuts_t = signalCuts.format(t_cut_name=t_cut_name)
signalCuts                    = "CUT({t_cut_name},rf,KShort,Lambda)"
signalCuts_cosThetaBins       = "CUT({t_cut_name},{cosTheta_cut_name},rf,KShort,Lambda)"
sidebandWeights               = "CUT({t_cut_name})*CUTSBWT(rf,KShort,Lambda)"
sidebandWeights_cosThetaBins  = "CUT({t_cut_name},{cosTheta_cut_name})*CUTSBWT(rf,KShort,Lambda)"
sidebandWeights_friendTree    = "CUTSBWT(rf,KShort,Lambda)"  # no t_cut_name needed here

# MC signal skim.
# Usage:  MC_signalCuts_t = MC_signalCuts.format(t_cut_name=t_cut_name)
MC_signalCuts                 = "CUT({t_cut_name},KShort,Lambda)"
MC_signalCuts_cosThetaBins    = "CUT({t_cut_name},{cosTheta_cut_name},KShort,Lambda)"
# MC background skim not used — MC sideband weights applied to signal file via friend tree instead.
MC_signalWeights_friendTree   = "CUTWT(KShort,Lambda)"  # no t_cut_name needed here

# MC thrown skim (no RF cut, no signal-cleaning cuts — preserves full phase space for acceptance corrections).
# Usage:  MC_thrownCuts_t = MC_thrownCuts.format(thrown_t_cut_name=thrown_t_cut_name)
MC_thrownCuts                 = "CUT({thrown_t_cut_name},coherentPeakTHROWN,selectKSTAR892THROWN_wide)"
MC_thrownCuts_cosThetaBins    = "CUT({thrown_t_cut_name},{cosTheta_cut_name},coherentPeakTHROWN,selectKSTAR892THROWN_wide)"

# ----------- USE FOR EVENT SELECTION PLOTS ------------ #
# Like signalCuts / MC_signalCuts but with selectKSTAR892 included,
# since event-selection skims are not pre-filtered by the general skim's selectKSTAR892 cut.
# t-bin cut built dynamically: signalCuts_eventSelection.format(t_cut_name=t_cut_name)
signalCuts_eventSelection    = "CUT({t_cut_name},rf,KShort,Lambda,selectKSTAR892)"
MC_signalCuts_eventSelection = "CUT({t_cut_name},rf,KShort,Lambda,selectKSTAR892)"

# ----------- FOR CUT-COMPARISON PLOTS ------------ #
signalCuts_weights = "CUTWT(rf,KShort,Lambda)"
baseCuts           = "flightLengthKShort,flightLengthLambda,rejectSigma1385"
sidebandCuts       = "rf,KShort,Lambda"