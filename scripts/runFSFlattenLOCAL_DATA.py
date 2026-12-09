#!/usr/bin/python3

import os
import glob
import re
import os.path
import subprocess
from subprocess import call

FILES_PER_JOB = 5

baseDir = "/work/halld/home/dbarton/gluex/scripts"

#====================================================================================
# Comment / un-comment run period below
#====================================================================================

# # -------------- Spring 2018 DATA ---------------
# template = baseDir + "/runFSFlattenSWIF2_TEMPLATE.sh"
# dataDir = "/volatile/halld/home/dbarton/pipkslamb/data/spring2018/"
# baseOutputDir = "/volatile/halld/home/dbarton/pipkslamb/data/spring2018/flatten/"
# fileBaseName = "tree_pipkslamb__B4_M16_M18"
# fileList = glob.glob(dataDir + f"{fileBaseName}_04????.root")

# -------------- Fall 2018 DATA ---------------
template = baseDir + "/runFSFlattenSWIF2_TEMPLATE.sh"
dataDir = "/volatile/halld/home/dbarton/pipkslamb/data/fall2018/"
baseOutputDir = "/volatile/halld/home/dbarton/pipkslamb/data/fall2018/flatten/"
fileBaseName = "tree_pipkslamb__B4_M16_M18"
fileList = glob.glob(dataDir + f"{fileBaseName}_05????.root")

# # -------------- Spring 2020 DATA ---------------
# template = baseDir + "/runFSFlattenSWIF2_TEMPLATE.sh"
# dataDir = "/volatile/halld/home/dbarton/pipkslamb/data/spring2020/"
# baseOutputDir = "/volatile/halld/home/dbarton/pipkslamb/data/spring2020/flatten/"
# fileBaseName = "tree_pipkslamb__B4_M16_M18"
# fileList = glob.glob(dataDir + f"{fileBaseName}_07????.root")



#====================================================================================
# ------------- Same for all periods ----------------
#====================================================================================
scriptDir = baseOutputDir + "scripts"

PARALLEL_JOBS = 32  # <-- number of chunks to run simultaneously on ifarm

if not os.path.exists(scriptDir): os.makedirs(scriptDir)

# Filter to valid files first
validFiles = []
for f in fileList:
    if re.search(fileBaseName + r'_(\d+)', f):
        validFiles.append(f)

# Chunk into groups of FILES_PER_JOB
chunks = [validFiles[i:i+FILES_PER_JOB] for i in range(0, len(validFiles), FILES_PER_JOB)]
print(f"Total files: {len(validFiles)}  →  {len(chunks)} chunks (up to {FILES_PER_JOB} files each)")

# Generate all chunk scripts first
for chunkIdx, chunk in enumerate(chunks):

    outputDir = baseOutputDir
    if not os.path.exists(outputDir): os.makedirs(outputDir)

    outScript = scriptDir + "/FSFlat_chunk%04d.sh" % chunkIdx

    with open(template, 'r') as TEMP:
        templateData = TEMP.read()

    scriptLines = ["#!/bin/bash", ""]

    for f in chunk:
        match = re.search(fileBaseName + r'_(\d+)', f)
        if match is None:
            continue
        runNumber  = match.group(1)
        outFile = outputDir + fileBaseName + "_FSflat_" + runNumber + ".root"

        jobData = templateData
        jobLines = jobData.splitlines()
        bodyLines = [l for l in jobLines if not l.startswith('#!')]
        body = "\n".join(bodyLines)
        body = body.replace('INFILE',  f)
        body = body.replace('OUTFILE', outFile)

        scriptLines.append("# --- %s ---" % (runNumber))
        scriptLines.append(body)
        scriptLines.append("")

    with open(outScript, 'w') as OUT:
        OUT.write("\n".join(scriptLines))

    subprocess.call(["chmod", "777", outScript])

print(f"Generated {len(chunks)} chunk scripts in {scriptDir}")
print(f"Running {PARALLEL_JOBS} chunks at a time...")

# Run chunks in parallel, PARALLEL_JOBS at a time
for i in range(0, len(chunks), PARALLEL_JOBS):
    batch = chunks[i:i+PARALLEL_JOBS]
    procs = []
    for j, _ in enumerate(batch):
        chunkIdx = i + j
        outScript = scriptDir + "/FSFlat_chunk%04d.sh" % chunkIdx
        logFile   = scriptDir + "/FSFlat_chunk%04d.log" % chunkIdx
        print(f"  Starting chunk {chunkIdx}...")
        with open(logFile, 'w') as log:
            p = subprocess.Popen(["bash", outScript], stdout=log, stderr=log)
            procs.append((chunkIdx, p))

    # Wait for this batch to finish before starting the next
    for chunkIdx, p in procs:
        p.wait()
        print(f"  Chunk {chunkIdx} done (exit code {p.returncode})")

print("\nAll chunks complete.")