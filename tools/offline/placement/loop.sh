#!/bin/bash
# full placement loop: plan -> apply -> manifest -> build -> renderer masks -> all checks
set -e
cd "$(dirname "$0")"; R=$(cd ../../.. && pwd); W=/workspace/njh-apk-placement
export NJH_REAL_MASKS=${NJH_REAL_MASKS:-$W/work/real-masks.json} NJH_STAGE_MASKS=$W/work/stage-masks.json NJH_STAGE_CITY=$W/work/stage.city.json
python3 make_plan.py /tmp/plan.json ${1:-} | grep -E "STUCK|plan:|NOT|!!" || true
python3 apply_plan.py /tmp/plan.json; python3 snapshot_add.py >/dev/null; python3 merge_manifest.py
cd $R; node tools/offline/build-offline.mjs --out $W/www-after --mirror /workspace/njh-offline-mirror | grep -E '"missing"'
node tools/offline/export-masks.mjs --www $W/www-after --out $W/work/real-masks.json | tail -1
NJH_MASKS=$W/work/real-masks.json node tests/njh-overlap-guard.test.cjs 2>&1 | grep -E "^rule|guard ok|without an exported" || true
node tools/njh-visual-bounds-check.cjs --masks $W/work/real-masks.json 2>&1 | grep -E "FAIL|^OK" || true
node tools/njh-traffic-clip-check.cjs | grep -E "FAIL|PASS" || true
node tools/njh-placeholder-check.cjs | tail -1
