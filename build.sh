#!/bin/bash
set -eu
cd "$(dirname "$0")"
app=Install/Studio5/Subtitles.app
mkdir -p "$app/Contents/MacOS"
cp Info.plist "$app/Contents/Info.plist"
swiftc -parse-as-library -swift-version 5 -target arm64-apple-macos14.0 -module-cache-path "${TMPDIR:-/tmp}/vlcswift05-cache" -O Subtitles.swift -o "$app/Contents/MacOS/Subtitles"
codesign --force --sign - "$app"
codesign --verify --strict "$app"
