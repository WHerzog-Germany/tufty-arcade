#!/bin/sh
# Builds dist/astro_alien.zip and dist/bit_jumper.zip. Each holds the app
# folder, ready to unzip into the badge's apps folder.
set -e
cd "$(dirname "$0")/.."
rm -rf dist
mkdir -p dist
cd apps
for app in astro_alien bit_jumper; do
    zip -q -r -X "../dist/$app.zip" "$app" -x '*/__pycache__/*' '*/.DS_Store' '*/._*'
    echo "dist/$app.zip"
done
