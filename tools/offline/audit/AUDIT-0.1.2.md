# NJH offline 0.1.2 (versionCode 3): overlap audit, map expansion, play-test

Branch `offline/android-apk-20261128` only. Live site, main, Workers: untouched. Ellen's map v2 / assetfix files: untouched
(only `njh-semesta-map-draft1.with-pending-assets.city.json` + `njh-map-meta.json`, which the offline APK loads, changed).

## 1. Overlap audit (measured)

Two independent checks, same rules:
* `tests/njh-overlap-guard.test.cjs` (node, runs in CI): footprints + alpha masks from `tests/fixtures/njh-sprite-masks.json`
  (masks exported from the real renderer by `tools/offline/export-masks.mjs`, 3 camera spots, fullest mask kept).
* `tools/offline/overlap-audit.mjs` (browser, real camera): footprints, sprite bboxes, alpha masks, depth order, art vs footprint.

Rules (each guard error prints error, cause, rule, check):
1. No two footprints intersect.
2. A front sprite may not hide > 0.05 tile² of the back sprite's base band (lowest 35 % = where it stands).
3. Side by side (depth within 1.5 tiles): sprite overlap > 0.05 tile² is an error.
4. Markets (Pasar Barat x −31..−11, z 20..40.9; Pasar Timur x −6..14, z 20..40.9): any overlap > 0.02 tile²; no tree canopy.
5. Depth key (x+z) must agree with footprint order (no wrong-way stacking).
6. Everything inside the map edge.

| | before (0.1.1) | after (0.1.2) |
|---|---|---|
| guard errors | **207** (7 r1 footprint, 155 r2 base, 13 r3 side, 26 r4 market, 6 trees in market) | **0** |
| browser: footprint overlaps | 7 | 0 |
| browser: hard sprite overlaps | 158 | 0 |
| browser: depth errors | 0 | 0 |
| browser: art bigger than footprint (base) | 0 | 0 |
| browser: soft (upper art only, nothing's base covered) | 10 | 20 |

Lists: `guard-before.txt`, `overlap-before-list.txt`, `overlap-after-list.txt`. The 20 soft pairs left are tree canopies
over the upper part of a roof or another canopy (e.g. Beringin|Angsana 7.3 tile², Rumah 17|Asam jawa 2.1) and 0.03–0.25 tile²
edge touches. None hide where an object stands and none are in a market.

Cause: the map was authored on a 1-tile grid, but the art is wider than its footprint (canopies, tent roofs, stall awnings),
and the market packed 4+ stalls per 10 tiles. Fix: `tools/offline/layout/` solver (greedy + simulated annealing on a mask
bitmap + repair pass). Doors, use points, NPC stand points, quest givers, river-edge sites (fishing, dermaga), Kos Noor, NJH Mart,
sajadah stay on their original tiles (pinned, ≤ 8 tiles otherwise). 97 objects moved, list in `moves-final.txt`.
`tools/offline/layout/reach.py`: 0 unreachable door/use points (BFS, 0.5 grid).

## 2. Map expansion (existing bundled assets only)
* +2 blocks east: **Pasar Timur** (x −6..14, z 20..41, terrain copied from the plaza) and **Kampung Timur** (x 20..44).
* worldBounds/presetBounds {minX −57, maxX 45, minZ 14, maxZ 77}; roads 4 wide; culverts 9 → 17.
* 36 objects moved east (houses 03–29, Warung nasi Sunda, 4 market lapak, Tenda biru, Kotak amal, 9 trees).
* New traffic: `vehicle-east-ojol`, `vehicle-east-taxi`, `njh-walker-east`.

## 3. Pin tests changed (only where the pin encoded the old overlap / old map size)
* `njh-map-preview.test.cjs`: worldBounds maxX 45; tent query (−27,36.5) (Pecel Lele tent moved (−26,37.5)→(−28,35.5): it covered the
  sate tent); pole atm-15 x −21.5, bench atm-16 (−23,56.4) + sit tile z+1, papan atm-17 new spot (all three overlapped houses).
* `njh-sync-decisions.test.cjs`: siomay use point follows the cart (−25.5,40.5); six tree pins regenerated from the city JSON.
* `njh-culvert-topology.test.cjs`, `njh-guide-map-guard.test.cjs`: 9 → 17 crossings (new east roads).
* `world-builder-v2.test.cjs`: object count 152 → 155 (+2 cars, +1 walker on the east roads).
* City JSON tree scales 22445/22447/22452 restored (fixes a guide-map-guard failure that already existed at 0.1.1).
Full suite vs 0.1.1 base: same failures only (`mainkan-smoke`, `njh-cp3-live` 7, `njh-cp3-logic` 14, pre-existing, CP3 not folded in).

## 4. Gameplay fixes in 0.1.2
* Lanjutkan restores the outdoor position (`persist()` saves `pos`, `restorePosition`). Play-test: (2.77,47.5) → (2.77,47.5).
* Stall stand points: Pasar Ikan `landing [0,1.8]`, Toko Loak `[0,2.6]` (NPCs were inside the stall art).
* **Mandi Umum always failed** ("Lokasi aksi tidak sesuai"): WC Umum and Mandi Umum are one building, nearest() picked WC.
  Now a required site within the same 2.5 reach is accepted. Play-test: hygiene 7 → 48 after the fix.
* Offline phone CSS `mainkan/njh-offline-phone.css` (only `body.njh-offline`): B1 teal strip gone, B2 compact Profil panel,
  B3 joystick hit zone ≤ 250×230, B4 smaller door tooltip. **Layar**: please port B1–B4 into the real Mainkan UI.

## 5. Play-test (phone 1024×400, 3 game days, AKSI menu only) – `playtest-0.1.2/playtest-phone.json`
* Day loop: scavenge → sell to Babeh Loak → Pak Ogah work → eat warteg → WC → Mandi → sleep until morning: 3 days, 0 softlocks,
  day 1→2→3→4 each via "Tidur sampai pagi" (17–24 s real).
* Money: Rp 15.000 → 13.000 → 18.000 → 24.500 (min Rp 5.500). Sane but tight; a meal costs Rp 12.000 for +8 energy.
* Ibu Pasar (−14.3,36.2), Babeh Loak (−27.3,26.7), Bang Siomay: real bodies, reachable, sell menus appear.
* Doors: 14 of 20 enter and exit, 6 closed by design ("Belum buka": 4 houses, Warung Kopi at that hour, papan).
* Keyboard walk ok, east edge stops at x 38.6 (inside bound 45). 0 page errors, 0 http 4xx, 0 external requests.
* Flicker: 8 still frames × 6 spots, changes only on walkers/NPC idle/sparkles (0.1–1.7 % of pixels), no static art flips.

## 6. For Ellen (art)
* Canopy trees (Beringin, Angsana, Trembesi, Asam jawa) are ~3–4 tiles wide on a 1.25 tile footprint: footprints that match the
  canopy, or smaller canopy variants for streets, would let them stand closer to houses.
* Market stall awnings/tents overhang their footprint by ~1 tile on each side; a 2×2 footprint for the tents would make the
  guard match what you see.
* Pasar Timur / Kampung Timur reuse the west houses and stalls: distinct east-block art (houses, a second market roof,
  a landmark) would stop it looking copy-pasted.
