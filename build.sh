#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
app=Install/Studio5/Subtitles.app
for path in Install Install/Studio5 "$app" "$app/Contents" "$app/Contents/MacOS"; do
    if [[ -L "$path" ]]; then echo "Refusing a symlink in the build path" >&2; exit 1; fi
done
scratch=$(mktemp -d "${TMPDIR:-/tmp}/vlc-build.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
out="$scratch/Subtitles.app"
mkdir -p "$out/Contents/MacOS"
cp Info.plist "$out/Contents/Info.plist"
swiftc -parse-as-library -swift-version 5 -target arm64-apple-macos14.0 -module-cache-path "$scratch/cache" -O Subtitles.swift -o "$out/Contents/MacOS/Subtitles"
codesign --force --sign - "$out"
codesign --verify --strict "$out"
if [[ -e "$app" ]]; then
    [[ -d "$app" && -f "$app/Contents/Info.plist" ]] || exit 1
    mv "$app" "$scratch/previous.app"
fi
mv "$out" "$app" || { if [[ -d "$scratch/previous.app" ]]; then mv "$scratch/previous.app" "$app"; fi; exit 1; }
