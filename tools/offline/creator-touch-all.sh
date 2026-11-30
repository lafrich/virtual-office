#!/usr/bin/env bash
# Touch-only character creator regression at both phone viewports and all three entry paths:
#   guest    = fresh install, Mulai Main
#   new      = install over a 0.1.1 save, Karakter Baru
#   continue = install over a 0.1.1 save, Lanjutkan (old character kept)
# usage: bash tools/offline/creator-touch-all.sh [www-dir] [out-dir]
set -u
WWW=${1:-offline-www}; OUT=${2:-/workspace/njh-apk/creator}
export NODE_PATH=${NODE_PATH:-/usr/local/lib/pnpm/5/.pnpm/playwright-core@1.59.1/node_modules}
fail=0
for size in phone land; do for flow in guest new continue; do
  timeout 400 node "$(dirname "$0")/creator-touch.mjs" --www "$WWW" --out "$OUT" --size $size --path $flow | tail -1 || fail=1
done; done
exit $fail
