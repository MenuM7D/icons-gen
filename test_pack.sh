#!/bin/bash
set -e
cd /workspace/icons-gen
export ANDROID_HOME=/workspace/icons-gen/.sdk
export LD_LIBRARY_PATH=/downloads/work/bt30/lib64
keytool -genkeypair -keystore /tmp/iconsgen-test.jks -alias iconsgen -storepass testpass \
  -keypass testpass -dname "CN=icons-gen test" -keyalg RSA -keysize 2048 -validity 1000 >/dev/null 2>&1 || true
ls -l /tmp/iconsgen-test.jks
python3 -m iconsgen.cli pack /tmp/iconsgen-pack.apk --package dev.iconsgen.sample \
  --label "icons-gen sample" --keystore /tmp/iconsgen-test.jks --ks-pass testpass \
  --key-alias iconsgen
echo "=== gates ==="
python3 -m iconsgen.cli gate /tmp/iconsgen-pack.apk --package dev.iconsgen.sample
