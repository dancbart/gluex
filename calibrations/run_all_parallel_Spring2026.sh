#!/bin/bash
# run_all_parallel.sh
# Run from the directory that holds run.sh, gaussian_fits.C, timewalk_fits.C:
#   bash run_all_parallel.sh runlist.txt [max_parallel_jobs]

RunListFile=$1
MaxJobs=${2:-4}

RootDir=/work/halld/data_monitoring/RunPeriod-2026-03/mon_ver08/rootfiles
ScratchBase=/volatile/halld/home/dbarton/pipkslamb/calibrations/scratch
MacroDir=$PWD   # where run.sh and the .C macros live

process_run() {
    RunNo=$1
    InputFile=${RootDir}/hd_root_${RunNo}.root
    Scratch=${ScratchBase}/run_${RunNo}

    if [[ ! -f "$InputFile" ]]; then
        echo "WARNING: missing $InputFile — skipping run $RunNo"
        return
    fi

    rm -rf "$Scratch"
    mkdir -p "$Scratch"
    cp -p "${MacroDir}/gaussian_fits_Spring2026.C" "${MacroDir}/timewalk_fits_Spring2026.C" "$Scratch"/

    cd "$Scratch" || return
    bash "${MacroDir}/run_Spring2026.sh" "$RunNo" "$InputFile"
    cd "$MacroDir"

    rm -rf "$Scratch"
    echo "=== done run $RunNo ==="
}

while read -r RunNo; do
    [[ -z "$RunNo" || "$RunNo" == \#* ]] && continue
    while (( $(jobs -rp | wc -l) >= MaxJobs )); do
        wait -n
    done
    process_run "$RunNo" &
done < "$RunListFile"

wait
echo "=== all runs done ==="
