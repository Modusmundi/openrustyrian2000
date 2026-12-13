#!/bin/bash
# usage: run.sh BINARY OUTDIR [NDEMOS [SEED_USERDIR]]
#   NDEMOS=5 (default): play demo.1..demo.5 from the title screen, dump state, halt.
#   NDEMOS=0: halt at the first title-screen idle (captures user files written by JE_tyrianHalt).
#   NDEMOS=-: no automatic demos (scripted sessions: set T2K_SCRIPT).
#   SEED_USERDIR: copy these user files in first (default: clean first run).
# Passed through when set: T2K_SCRIPT, T2K_DEMO_DIFF, T2K_DEMO_INVUL, T2K_NO_DEMOSEED, T2K_TIMEOUT.
#   T2K_DATA: the Tyrian 2000 data directory (default: the repository's data/).
set -u
data=${T2K_DATA:-$(cd "$(dirname "$0")/../.." && pwd)/data}
bin=$1; out=$2; n=${3:-5}; seed=${4:-}
[ "$n" = - ] && n=
rm -rf "$out"; mkdir -p "$out/xdg/opentyrian2000" "$out/files" "$out/shots"
[ -n "$seed" ] && cp "$seed"/* "$out/xdg/opentyrian2000/"
mkdir -p "$out/before" && cp -R "$out/xdg/opentyrian2000/." "$out/before/"
start=$(date +%s)
env -i PATH="$PATH" HOME="$out/xdg" XDG_CONFIG_HOME="$out/xdg" TZ=UTC \
    SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy \
    T2K_TIME=946684800 T2K_AUTODEMO="$n" T2K_STATEDUMP="$out/state.txt" \
    T2K_NO_DEMOSEED="${T2K_NO_DEMOSEED:-}" T2K_DEMO_DIFF="${T2K_DEMO_DIFF:-}" T2K_DEMO_INVUL="${T2K_DEMO_INVUL:-}" \
    T2K_SCRIPT="${T2K_SCRIPT:-}" T2K_FILEDIR="$out/files" T2K_SHOTDIR="$out/shots" \
    timeout "${T2K_TIMEOUT:-3600}" "$bin" -t "$data" >"$out/stdout.txt" 2>&1
echo "exit=$? seconds=$(( $(date +%s) - start ))" | tee "$out/exit.txt"
