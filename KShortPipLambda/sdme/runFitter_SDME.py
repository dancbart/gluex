#!/usr/bin/python3

import os
from subprocess import call
from datetime import datetime

timestamp  = datetime.today().strftime("%Y%m%d_%H%M%S")

baseDir    = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/"
configDir  = "/work/halld/home/dbarton/gluex/KShortPipLambda/sdme/config_K892_M064118/"
fitFolder = "fits/K892_M064118"
configFiles = sorted([f for f in os.listdir(configDir) if f.endswith(".cfg")])

num_fits      = 30
account       = "halld"
partition     = "production"
disk_space    = 6
mem_requested = 10
time_limit    = 8
NCORES        = "1"

for configFile in configFiles:

    cfgName    = os.path.splitext(configFile)[0]
    workflow   = "%s_%s" % (cfgName, timestamp)
    configPath = os.path.join(configDir, configFile)
    outputDir  = os.path.join(baseDir, fitFolder, workflow)
    farmoutDir = "/farm_out/dbarton/%s" % workflow

    os.makedirs(outputDir,  exist_ok=True)
    os.makedirs(farmoutDir, exist_ok=True)

    jobName    = "%s_allfits" % workflow
    scriptPath = os.path.join(outputDir, "run_all_fits.sh")
    logFile    = os.path.join(farmoutDir, "allfits_stdout.out")
    errFile    = os.path.join(farmoutDir, "allfits_stderr.err")

    with open(scriptPath, "w") as f:
        f.write("#!/bin/bash\n\n")
        f.write("echo \"=== Running %d fits ===\"\n" % num_fits)
        f.write('echo "Start time: $(date +\'%Y-%m-%d %H:%M:%S\')"\n')
        f.write("echo \"\"\n\n")
        f.write("cd %s\n\n" % outputDir)
        f.write("fit -r %d -c %s\n\n" % (num_fits, configPath))
        f.write("echo \"\"\n")
        f.write('echo "End time:   $(date +\'%Y-%m-%d %H:%M:%S\')"\n')
        f.write("echo \"=== All fits complete ===\"\n")

    os.chmod(scriptPath, 0o755)

    cmd  = "swif2 add-job -workflow %s -account %s -partition %s" % (workflow, account, partition)
    cmd += " -name %s"      % jobName
    cmd += " -constraint el9"
    cmd += " -stdout %s"    % logFile
    cmd += " -stderr %s"    % errFile
    cmd += " -create -cores " + NCORES
    cmd += " -disk %dGB"    % int(disk_space)
    cmd += " -ram %dGB"     % int(mem_requested)
    cmd += " -time %dhours" % int(time_limit)
    cmd += " " + scriptPath

    print("Submitting: %s -> %s" % (jobName, scriptPath))
    call(cmd, shell=True, stdout=None)

    print("\nDone. Submitted %d jobs under workflow: %s" % (num_fits, workflow))
    print("Output directory: %s" % outputDir)

    run_cmd = "swif2 run %s" % workflow
    print("Starting workflow: %s\n" % workflow)
    call(run_cmd, shell=True, stdout=None)