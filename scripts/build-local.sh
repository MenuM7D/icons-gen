#!/bin/bash
# Build a pack from the current glyphs and run every ship gate.
# Needs an Android SDK: export ANDROID_HOME=/path/to/sdk
set -e
cd "$(dirname "$0")/.."
: "${ANDROID_HOME:?set ANDROID_HOME to an Android SDK with build-tools and a platform}"
KS=${KS:-/tmp/iconsgen-test.jks}
if [ ! -f "$KS" ]; then
  keytool -genkeypair -keystore "$KS" -alias iconsgen -storepass testpass \
    -keypass testpass -dname "CN=icons-gen" -keyalg RSA -keysize 2048 -validity 1000
fi
python3 -m iconsgen.cli pack /tmp/iconsgen-pack.apk --package dev.iconsgen.sample \
  --label "icons-gen" --keystore "$KS" --ks-pass testpass --key-alias iconsgen
python3 -m iconsgen.cli gate /tmp/iconsgen-pack.apk --package dev.iconsgen.sample
