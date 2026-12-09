#!/bin/bash
# publish_all.sh — usage: bash publish_all.sh
# Publishes tdc_timewalk.txt for every run directory in OUTPUT/, valid for that run only.

PublishScript=/work/halld/home/dbarton/gluex/calibrations/publish.sh
CalibDir=/volatile/halld/home/dbarton/pipkslamb/calibrations
cd "$CalibDir" || exit 1

for RunDir in OUTPUT/*/; do
    RunNo=$(basename "$RunDir")
    [[ "$RunNo" =~ ^[0-9]+$ ]] || continue
    [[ -f "OUTPUT/${RunNo}/tdc_timewalk.txt" ]] || { echo "no txt for $RunNo, skipping"; continue; }
    echo "=== publishing run $RunNo ==="
    bash "$PublishScript" "$RunNo" "$RunNo" "$RunNo"
done

echo "=== all publishes done ==="