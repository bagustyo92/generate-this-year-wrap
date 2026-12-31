#!/bin/sh
# Zip the skill for apps that take an upload. The folder itself is the root entry.
set -e
cd "$(dirname "$0")/.."
mkdir -p dist
rm -f dist/generate-this-year-wrap.zip
cd skills
zip -qr ../dist/generate-this-year-wrap.zip generate-this-year-wrap -x '*/__pycache__/*' '*.DS_Store'
echo "dist/generate-this-year-wrap.zip"
