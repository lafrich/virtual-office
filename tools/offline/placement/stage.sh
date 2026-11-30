#!/bin/bash
# render all candidate new objects once (see stage_masks.py); leaves the working city untouched
set -e
cd "$(dirname "$0")"; R=$(cd ../../.. && pwd); W=/workspace/njh-apk-placement; C=$R/world-builder/njh-map-preview/city/njh-semesta-map-draft1.with-pending-assets.city.json
python3 stage_masks.py /tmp/plan.json $W/work/stage.city.json
cp $C $W/work/work.city.backup.json
trap 'cp $W/work/work.city.backup.json $C' EXIT
cp $W/work/stage.city.json $C
python3 merge_manifest.py
cd $R; node tools/offline/build-offline.mjs --out $W/www-stage --mirror /workspace/njh-offline-mirror | grep missing
cp $W/work/work.city.backup.json $C
node tools/offline/export-masks.mjs --www $W/www-stage --out $W/work/stage-masks.json | tail -1
