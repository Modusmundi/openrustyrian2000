#!/bin/bash
# usage: build.sh   -- (re)build the instrumented fork and ref binaries (SDL2_net absent: no networking)
set -eu
cd "$(dirname "$0")"
mkdir -p out
for side in fork ref; do
	make -C "$side" WITH_NETWORK=false -j8 >"out/build-$side.log" 2>&1
	echo "built $side/opentyrian2000"
done
