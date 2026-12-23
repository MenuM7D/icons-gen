#!/bin/bash
set -e
cd /workspace/icons-gen
export ANDROID_HOME=/workspace/icons-gen/.sdk
export LD_LIBRARY_PATH=/downloads/work/bt30/lib64

echo "=== batch: engrave 200 pack icons ==="
time python3 -m iconsgen.cli batch /downloads/work/apk/res/drawable-nodpi-v4 /tmp/batchtest \
  --limit 200 --workers 4

echo "=== update-pack: add two icons to the sample pack ==="
python3 -m iconsgen.cli update-pack /tmp/iconsgen-pack.apk /tmp/pack2.apk \
  --icon clock2=/tmp/engraved/a01k7vg0.png \
  --icon clock3=/tmp/engraved/c07mhpbj.png \
  --component com.example.one/com.example.one.MainActivity=clock2 \
  --component com.example.two/com.example.two.MainActivity=clock3 \
  --keystore /tmp/iconsgen-test.jks --ks-pass testpass --key-alias iconsgen

echo "=== gates on the updated pack ==="
python3 -m iconsgen.cli gate /tmp/pack2.apk --package dev.iconsgen.sample || true

echo "=== rebuild comparison against the pack it came from ==="
python3 -m iconsgen.cli verify-rebuild /tmp/iconsgen-pack.apk /tmp/pack2.apk || true
