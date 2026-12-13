#!/bin/bash
# usage: runall.sh  -- all runs used by README.md (about 11 minutes wall clock)
set -u
cd "$(dirname "$0")"
mkdir -p out
# user files: clean first run, then re-run on own files and on the other side's files
./run.sh fork/opentyrian2000 out/fork-files 0
./run.sh ref/opentyrian2000  out/ref-files  0
F=out/fork-files/xdg/opentyrian2000; R=out/ref-files/xdg/opentyrian2000
./run.sh fork/opentyrian2000 out/fork-files2         0 $F
./run.sh ref/opentyrian2000  out/ref-files2          0 $R
./run.sh ref/opentyrian2000  out/ref-files-from-fork 0 $F
./run.sh fork/opentyrian2000 out/fork-files-from-ref 0 $R
# demos: two runs per side, plus the unmodified-fork (no demo reseed) variant twice
./run.sh fork/opentyrian2000 out/fork-demos-a 5 &
./run.sh fork/opentyrian2000 out/fork-demos-b 5 &
./run.sh ref/opentyrian2000  out/ref-demos-a  5 &
./run.sh ref/opentyrian2000  out/ref-demos-b  5 &
T2K_NO_DEMOSEED=1 ./run.sh fork/opentyrian2000 out/fork-noseed-a 5 &
T2K_NO_DEMOSEED=1 ./run.sh fork/opentyrian2000 out/fork-noseed-b 5 &
wait
./compare.sh
