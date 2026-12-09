#!/usr/bin/python3

import os
import os.path
import subprocess
from subprocess import call

baseDir = "/work/halld/home/dbarton/gluex/scripts"
haddScript = baseDir + "/runHADD_MC.sh"  # the bash hadd script above

#====================================================================================
# Comment / un-comment run period below
#====================================================================================

# -------------- Spring 2018 RECONSTRUCTED ---------------
# workflow = "MC_pipkslamb_2018-01_phaseSpace_100M_HADD"
# flatDir = "/volatile/halld/home/dbarton/pipkslamb/mc/spring2018/PS10092026/root/trees/flatten/"
# fileBaseName = "tree_pipkslamb__B4_M16_M18_gen_amp_V2_FSflat"

# -------------- Spring 2018 THROWN ---------------
# workflow = "MC_pipkslamb_2018-01_phaseSpace_100M_HADD_THROWN"
# flatDir = "/volatile/halld/home/dbarton/pipkslamb/mc/spring2018/PS10092026/root/thrown/flatten/"
# fileBaseName = "tree_thrown_gen_amp_V2_FSflat"

# -------------- Fall 2018 RECONSTRUCTED ---------------
# workflow = "MC_pipkslamb_2018-08_phaseSpace_75M_HADD"
# flatDir = "/volatile/halld/home/dbarton/pipkslamb/mc/fall2018/PS10092026/root/trees/flatten/"
# fileBaseName = "tree_pipkslamb__B4_M16_M18_gen_amp_V2_FSflat"

# -------------- Fall 2018 THROWN ---------------
# workflow = "MC_pipkslamb_2018-08_phaseSpace_75M_HADD_THROWN"
# flatDir = "/volatile/halld/home/dbarton/pipkslamb/mc/fall2018/PS10092026/root/thrown/flatten/"
# fileBaseName = "tree_thrown_gen_amp_V2_FSflat"

# -------------- Spring 2020 RECONSTRUCTED ---------------
# workflow = "MC_pipkslamb_2020-01_phaseSpace_200M_HADD"
# flatDir = "/volatile/halld/home/dbarton/pipkslamb/mc/spring2020/PS10092026/root/trees/flatten/"
# fileBaseName = "tree_pipkslamb__B4_M16_M18_gen_amp_V2_FSflat"

# -------------- Spring 2020 THROWN ---------------
workflow = "MC_pipkslamb_2020-01_phaseSpace_200M_HADD_THROWN"
flatDir = "/volatile/halld/home/dbarton/pipkslamb/mc/spring2020/PS10092026/root/thrown/flatten/"
fileBaseName = "tree_thrown_gen_amp_V2_FSflat"

#====================================================================================
# ------------- Same for all periods ----------------
#====================================================================================
account = "halld"
partition = "production"
disk_space = 2
mem_requested = 4
time_limit = 4
NCORES = "1"

# Create the swif2 workflow
print("Creating workflow: %s" % workflow)
call("swif2 create %s" % workflow, shell=True)
print("")

# One job per workflow — hadd handles its own chunking internally
outScript = flatDir + "runHADD_MC_swif2.sh"

# Write a wrapper that calls the hadd script
with open(outScript, 'w') as OUT:
    OUT.write("#!/bin/bash\n")
    OUT.write("bash %s %s %s\n" % (haddScript, flatDir, fileBaseName))

subprocess.call(["chmod", "777", outScript])

cmd  = "swif2 add-job -workflow %s -account %s -partition %s" % (workflow, account, partition)
cmd += " -name %s" % workflow
cmd += " -constraint el9"
cmd += " -stdout /farm_out/dbarton/log_%s.log" % workflow
cmd += " -stderr /farm_out/dbarton/err_%s.err" % workflow
cmd += " -create -cores " + NCORES
cmd += " -disk %dGB"  % int(disk_space)
cmd += " -ram %dGB"   % int(mem_requested)
cmd += " -time %dhours" % int(time_limit)
cmd += " " + outScript
call(cmd, shell=True)

print("Submitted hadd job for %s" % flatDir)

# Start the workflow
print("\nStarting workflow...")
call("swif2 run %s" % workflow, shell=True)
print("Workflow %s started." % workflow)