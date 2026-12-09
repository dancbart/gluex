#!/bin/bash

env

time flatten \
                              -in INFILE \
                              -out OUTFILE \
                              -usePolarization 1 \
                              -dirc 1 \
                              -mctag 0_100000000_1100 \
                              -chi2 50 \
			                  -numUnusedTracks 1 \
                              -numUnusedNeutrals 1 \
                              -addPID 1 \
