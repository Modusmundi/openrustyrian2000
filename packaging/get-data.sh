#!/bin/sh
# Downloads the Tyrian 2000 data (OpenRustyrian2000 does not ship it), checks
# its SHA-256 and installs the game files where OpenRustyrian2000 looks for
# them: $XDG_CONFIG_HOME/openrustyrian2000/data, else
# $HOME/.config/openrustyrian2000/data.
#
# Usage: sh get-data.sh [DIR]    (DIR: install into DIR instead)
# Needs curl, unzip and sha256sum or shasum.
set -eu

URL=https://www.camanis.net/tyrian/tyrian2000.zip
SHA256=348bc76e73514e452279b8730cf217daf0f70a282f07b6b94af653d87e921667

die() {
    echo "get-data.sh: $*" >&2
    exit 1
}

if [ $# -gt 1 ]; then
    echo "usage: sh get-data.sh [DIR]" >&2
    exit 2
elif [ $# -eq 1 ]; then
    dest=$1
elif [ "${XDG_CONFIG_HOME+set}" = set ]; then
    dest=$XDG_CONFIG_HOME/openrustyrian2000/data
elif [ "${HOME+set}" = set ]; then
    dest=$HOME/.config/openrustyrian2000/data
else
    die "neither XDG_CONFIG_HOME nor HOME is set; name the directory: sh get-data.sh DIR"
fi

for tool in curl unzip; do
    command -v "$tool" >/dev/null 2>&1 || die "$tool is required"
done
if command -v sha256sum >/dev/null 2>&1; then
    sha256() { sha256sum "$1" | cut -d ' ' -f 1; }
elif command -v shasum >/dev/null 2>&1; then
    sha256() { shasum -a 256 "$1" | cut -d ' ' -f 1; }
else
    die "sha256sum or shasum is required"
fi

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

echo "Downloading $URL"
curl -fL --retry 3 --progress-bar -o "$tmp/tyrian2000.zip" "$URL" || die "download failed"
got=$(sha256 "$tmp/tyrian2000.zip")
[ "$got" = "$SHA256" ] || die "tyrian2000.zip SHA-256 mismatch: expected $SHA256, got $got"

# Flat, with lowercase names: the game opens its files by lowercase name.
unzip -q -o -j "$tmp/tyrian2000.zip" -d "$tmp/files"
mkdir -p "$dest"
count=0
for f in "$tmp/files"/*; do
    [ -f "$f" ] || continue
    name=$(basename "$f" | tr '[:upper:]' '[:lower:]')
    cp "$f" "$dest/$name"
    count=$((count + 1))
done
[ -f "$dest/tyrian5.lvl" ] || die "tyrian2000.zip did not contain tyrian5.lvl"
echo "Installed $count files into $dest"
