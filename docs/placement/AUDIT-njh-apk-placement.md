# NJH offline APK — placement pass (preview/njh-apk-placement, 1 Dec 2026)

Base: `offline/android-apk-20261128` @ 63954e5 (step-2 live map). Map v2 / assetfix stay frozen; from assetfix d6058321
only the cleaned Pecel/Sate tent PNGs, the traffic lane values and the placeholder/traffic-clip tests were reused (flag for Ichsan).
Data/asset changes only — no engine code changed in this branch, no asset deleted.

## Error → cause → rule → check
- **Error:** on the phone, tree canopies sat on roofs, awnings stuck past their footprint, Ibu Pasar / Babeh Loak stood
  behind stalls, the east blocks were a copy of the west.
- **Cause:** placement was checked on footprints only; iso billboards (canopy, awning, roof) draw far outside the
  footprint, and review was done zoomed out, not at phone scale. The east was filled by copy-paste of the west rows.
- **Rule:** placement checks use VISUAL bounds (real renderer sprite masks), not only footprints; review at phone scale.
  Trees ≥ 2× LGR human height and off roofs; awnings get clearance; NPCs stand in front of their stall; grid snap;
  doors face the road; paths/doors/use points/spawns stay clear. East reuses DB (LFB, no black outline) variants first.
- **Checks:** `tests/njh-overlap-guard.test.cjs` (0), `tools/njh-visual-bounds-check.cjs` + `tests/njh-visual-bounds.test.cjs`
  (V1 canopy-on-roof … V9 reachability), `tools/offline/overlap-audit.mjs --strict` (pixel-accurate, 0 hard),
  `tests/njh-traffic-clip.test.cjs` (T1–T6 moving + parked = 0) + traffic motion frames,
  `tests/njh-placeholder.test.cjs`, full `node --test`.

## Results
- Overlap guard: 0 errors (136 static objects, renderer masks `tests/fixtures/njh-sprite-masks.json`).
- Visual bounds V1–V9: OK (136 objects; NPC cover Ibu Pasar 0 %, Babeh Loak 0 %).
- overlap-audit --strict: footprint 0, hard sprite 0, depth 0 (22 soft = normal roof/canopy occlusion).
- Traffic clip: T1–T6 all 0, moving and parked; motion frames watched at phone scale.
- Placeholder: PASS. Reachability (V9 BFS from spawn 1): all doors/use points/NPC stands/spawns reachable.
- `node --test`: 698 tests, 674 pass, 22 fail — the 22 failures are exactly the pre-existing baseline set
  (63954e5: 685 tests, 661 pass, 22 fail); no new failure.

## Engine items for Baymax (not applied here)
1. `docs/placement/ENGINE-ground-render-order.patch`: flat ground/terrain renderOrder −1e6 so it always draws before iso
   billboards (sprites with x+z<0 were erased by ground drawn after them). Renders `afterfix-*` use it.
2. Traffic: inset vehicle spawn/recycle by half a car length from worldBounds (clip-check warnings W1/W2 on N–S roads;
   that is why the long taxi lane sits east-west).

## Missing art
Nothing truly missing for this pass — every east variant comes from the DB (id200 / LFB pipeline, vegetation catalog);
no image-model bitmaps, no placeholders added. Props left out (etalase, styrofoam, timbangan, gazebo, carport, kanopi,
sangkar, meteran, bambu, extra pagar/pucuk/trees) are NOT missing, they just had no clean slot.
Wish-list (not blocking): LGR sprites for the old placeholder NPCs incl. Ibu Pasar / Babeh Loak (t514, characters → LGR).

## Needs Ichsan's OK
1. Held off the map (backup in `docs/placement/held-objects.json`, assets untouched): Rumah warga 03 (njh-nw1-h3),
   Rumah warga 07 (njh-nw2-h3), Rumah warga 12 (njh-sw2-h1) — no slot without stacking in the east kampung.
2. Rak sandal, papan 8252 and pot 22787 moved out of the Pasar Barat plaza (papan/pot → NW, rak sandal → SW).
3. 20 asset swaps (table below) incl. lapak_barang_bekas → lapak_aksesori and 8 tree species.
4. Reuse of assetfix d6058321 pieces (tent PNGs, lane values, 2 tests) although assetfix is frozen.
5. Charity box interaction now binds to `njh-kotak-amal-anchor`.
6. Kost Cove (njh-kos-noor) keeps its authored off-grid z 68.7 (home spawn + lobby door pins) — exempt from V7 grid snap.

## Tools
`tools/offline/placement/` (make_plan → apply_plan → snapshot_add → merge_manifest → build → export-masks → checks;
`loop.sh`), `traffic-frames.mjs` (motion frames). Renders: `docs/placement/renders/` (selection) and
`/workspace/njh-apk-placement/renders/{before,before-enginefix,after,after-enginefix,traffic,view}` on the box.

### Moved (93)

| id | name | before (x,z) | after (x,z) rot |
|---|---|---|---|
| njh-atm-03 | Jemuran pakaian warga | -50.35,25.45 | -50.75,25.5 r0 |
| njh-atm-01 | Jemuran pakaian warga | -50.35,14.9 | -50.25,15 r0 |
| njh-atm-02 | Jemuran pakaian warga | -48.95,31.9 | -50.25,32 r0 |
| njh-atm-07 | Toren air rumah | -50.15,41.65 | -50.25,42 r0 |
| njh-atm-18 | Rak sandal | -21.85,35.05 | -50.25,62.25 r0 |
| jakarta-green-v5-22715 | Pot Tanaman Trotoar · Dense Plant | -48.8786,16.3526 | -49,16.5 r0 |
| njh-tenda-hobo | Tenda Hobo | -50,62.5 | -48.5,60 r0 |
| njh-nw1-h1 | Rumah warga 01 | -48.5,22.9 | -48.5,23 r0 |
| njh-nw1-h2 | Rumah warga 02 | -48,29.4 | -48,29.5 r0 |
| ref-gas-station | Rumah Ichsan | -48,55.4 | -48,55 r0 |
| njh-bengkel | Bengkel Motor | -48,68.5 | -48,68 r0 |
| ref-north-row-a | Pos Hansip Kali | -48,48 | -47.5,48 r0 |
| jakarta-green-v5-22787 | Pot tanaman depan rumah · Dense Plant | -17.6938,32.2651 | -45,34.75 r0 |
| jakarta-v3-8252 | Papan pengumuman RT RW · Jakarta | -16.5109,37.7137 | -44.5,22.25 r0 |
| jakarta-green-v5-22716 | Pot Tanaman Trotoar · Dense Plant | -44.1073,15.286 | -44,15.25 r0 |
| njh-atm-14 | Tiang kabel listrik | -43.85,54.95 | -43.75,55 r0 |
| njh-atm-04 | Jemuran pakaian warga | -42.85,47.95 | -42.75,48 r0 |
| njh-atm-06 | Jemuran pakaian warga | -42.45,62 | -42,61.25 r0 |
| njh-scavenge-botol-nw-1 | Botol bekas Gang Utara | -41.5,25.5 | -41.5,27 r0 |
| njh-atm-13 | Tiang kabel listrik | -40.85,25.45 | -41.25,25.5 r0 |
| njh-wc-umum | WC Umum / Mandi Umum | -40,69.15 | -40,68.5 r0 |
| njh-sw2-h3 | Rumah warga 13 | -39.5,54.9 | -39.5,55 r0 |
| njh-atm-05 | Jemuran pakaian warga | -39.45,61 | -39.5,61 r0 |
| njh-nw1-h4 | Rumah warga 04 | -39,22.9 | -39,23 r0 |
| njh-nw2-h4 | Rumah warga 08 | -39,30.4 | -39,30 r0 |
| ref-west-center-a | Warung Kopi Pojok Gang | -38.5,49.5 | -38.5,49 r0 |
| njh-scavenge-kardus-nw-1 | Kardus bekas Gang Utara | -37.5,25.5 | -37.25,25.5 r0 |
| njh-atm-08 | Kandang ayam pekarangan | -36.85,66.55 | -36.75,66.25 r0 |
| njh-atm-09 | Pot Tanaman Trotoar | -38,63 | -36.25,64 r0 |
| jakarta-green-v5-22721 | Pot Tanaman Trotoar · Dense Plant | -28.224,14.7088 | -28.25,14.75 r0 |
| njh-scavenge-kardus-pasar-1 | Kardus bekas tepi plaza | -29.5,36.5 | -28.25,33.5 r0 |
| jakarta-green-v5-22589 | Mahoni (besar) · Big Canopy | -47,62 | -28,49 r0 |
| jakarta-v3-5046 | Lapak sayur segar · Jakarta | -27.5,29.9 | -27.5,30.5 r0 |
| njh-mushola | Mushola Kampung | -15.75,23.3 | -26.5,23.5 r0 |
| jakarta-v3-13369 | Lapak buah lokal · Jakarta | -21.5,30.9 | -26.5,37.5 r0 |
| jakarta-green-v5-22413 | Tabebuya kuning · Big Canopy | -45.5,48 | -25,49.5 r0 |
| njh-se1-h3 | Rumah warga 22 | -24.5,62.4 | -24.5,62 r0 |
| sprite-zhf6zq | Tong Sampah Jakarta | -22.6,40.5 | -23.75,40.5 r0 |
| njh-atm-11 | Pot Tanaman Trotoar | -22.5,52.5 | -23,52.25 r0 |
| njh-atm-16 | Bangku Taman | -23,56.4 | -22.75,56.5 r0 |
| njh-tenda-sate-madura-anchor | PENDING Lapak Sate Madura (tenda) | -20.5,38 | -22.5,30 r0 |
| jakarta-green-v5-22740 | Pot Tanaman Trotoar · Dense Plant | -23.3958,21.3262 | -22.5,23.5 r0 |
| njh-tenda-sate-madura | Lapak Sate Madura (tenda) | -20.5,38 | -22.5,30 r0 |
| jakarta-v3-22020 | Tong Sampah Jakarta · Jakarta | -24,22.8 | -22,22.5 r0 |
| njh-se1-h2 | Rumah warga 21 | -21.5,49.9 | -21.5,50 r0 |
| njh-atm-15 | Tiang kabel listrik | -21.5,58.5 | -21.25,59.5 r0 |
| jakarta-green-v5-22722 | Pot Tanaman Trotoar · Dense Plant | -20.84,14.6894 | -20.75,14.75 r0 |
| sedan | Sedan Merah | -20.5,43.5 | -20.5,42.5 r0 |
| njh-penanda-doa-anchor | PENDING Penanda tempat tenang | -11.5,23.5 | -20.5,27 r0 |
| njh-tenda-pecel-lele-anchor | PENDING Warung Pecel Lele (tenda) | -28,35.5 | -20.5,37 r0 |
| njh-penanda-doa | Sajadah / tempat tenang | -11.5,23.5 | -20.5,27 r0 |
| njh-tenda-pecel-lele | Warung Pecel Lele (tenda) | -28,35.5 | -20.5,37 r0 |
| jakarta-green-v5-22588 | Kiara payung · Big Canopy | 10,70 | -20,70 r0 |
| njh-lapak-bekas | Lapak Barang Bekas | -19.5,26.75 | -19.5,23.5 r0 |
| njh-scavenge-botol-pasar-1 | Botol bekas tepi pasar | -13.5,22.5 | -18.25,21.75 r0 |
| jakarta-green-v5-22445 | Palem raja · Big Canopy | -26,49.5 | -18,50 r0 |
| ref-hospital | Pos Ronda Pasar | -13,37 | -17,30.5 r0 |
| jakarta-v3-13541 | Koperasi simpan pinjam · Jakarta | -16,68.15 | -16,68 r0 |
| jakarta-green-v5-22720 | Pot Tanaman Trotoar · Dense Plant | -15.8355,15.012 | -15.75,15 r0 |
| ref-infill-extra-137 | Rumah warga 24 | -15.5,49.9 | -15.5,50 r0 |
| jakarta-green-v5-22819 | Pot Tanaman Trotoar · Dense Plant | -14.8117,40.4044 | -15,40.5 r0 |
| njh-toko-loak | Toko Loak | -28,23.25 | -14,23 r0 |
| njh-atm-17 | Papan pengumuman RT RW | -13.7,63 | -13.75,63 r0 |
| jakarta-v3-4942 | Pasar Ikan (lapak ikan basah) | -13,33.9 | -13.5,37.5 r0 |
| vehicle-luy67o | Bluebird Taxi | -13.5,73.5 | -13.5,74.5 r0 |
| vehicle-jff4pv | Maxim + Penumpang | -12.5,74.5 | -12.5,75.5 r0 |
| njh-lapak-siomay-batagor | Lapak Siomay Batagor | -25.5,40.5 | -12.5,35 r0 |
| jakarta-v3-20125 | Booth martabak · Pasar Timur | -2,28 | -2.5,37.5 r0 |
| jakarta-v3-20101 | Lapak bumbu dapur · Jakarta | 10,31 | -2,24 r0 |
| njh-kotak-amal-anchor | PENDING Kotak amal | 6,33 | 4,31.5 r0 |
| njh-kotak-amal | Kotak amal | 6,33 | 4,31.5 r0 |
| njh-sw3-h2 | Rumah warga 16 | -49.5,74.4 | 7,68 r0 |
| jakarta-green-v5-22255 | Cendana · Big Canopy | 1.5,49 | 8,57 r0 |
| jakarta-green-v5-22249 | Bungur · Big Canopy | 37.5,22 | 10,49 r0 |
| njh-pasar-tenda-biru | Tenda biru pasar | -3,37 | 10.5,23 r0 |
| jakarta-v3-18928 | Lapak ayam potong · Jakarta | 6.5,39 | 11,38.5 r0 |
| jakarta-v3-20110 | Lapak ikan basah · Jakarta | 12.5,36.5 | 11.5,33.5 r0 |
| njh-sw1-h2 | Konter pulsa & HP | 21.5,37 | 22,37.5 r0 |
| jakarta-green-v5-22447 | Glodokan tiang · Big Canopy | 22,62.5 | 22,57 r0 |
| njh-se3-h2 | Fotokopi & ATK | 34,50 | 23,62 r0 |
| njh-se3-h4 | Tambal ban motor | 25.5,62 | 23,69 r0 |
| jakarta-v3-13525 | Warung nasi Sunda · Jakarta | 32,62 | 23,50 r0 |
| jakarta-green-v5-22258 | Asam jawa (kecil) · Big Canopy | 25,57 | 23,55.5 r0 |
| njh-nw2-h2 | Kontrakan petak Timur | 22,31.5 | 24.5,31.5 r90 |
| njh-sw3-h4 | Rumah tembok Timur 18 | 23,24.5 | 26.5,24 r90 |
| njh-sw3-h3 | Toko sembako Timur | 22.5,50 | 29.5,50 r0 |
| ref-infill-extra-135 | Pangkas rambut | 22.5,68 | 30,62 r0 |
| njh-se3-h1 | Depot air isi ulang | 28.5,50 | 30.5,69 r0 |
| vehicle-east-taxi | Bluebird Taxi (Jl. Timur 2) | 41.5,58.5 | 30.5,16.5 r0 |
| jakarta-green-v5-22452 | Mahoni (sedang) · Big Canopy | 22.5,57 | 31,56 r0 |
| njh-nw2-h1 | Rumah warga 05 | 33.5,23.5 | 36,36.5 r90 |
| njh-sw1-h3 | Rumah warga 11 | 28.5,39 | 36,31 r90 |
| ref-infill-extra-168 | Rumah subsidi Timur 09 | 37.5,33 | 36.5,24 r90 |

### Asset swaps (20, all DB/LFB reuse)

| id | name | before | after |
|---|---|---|---|
| njh-nw2-h2 | Kontrakan petak Timur | pipeline:rumah_kampung_a | pipeline:id200_bangunan_rumah_kontrakan_petak |
| ref-infill-extra-168 | Rumah subsidi Timur 09 | pipeline:rumah_kampung_c | pipeline:id200_bangunan_rumah_subsidi_sederhana |
| njh-sw1-h2 | Konter pulsa & HP | pipeline:rumah_kampung_b | pipeline:id200_warung_konter_pulsa_dan_hp |
| njh-sw3-h3 | Toko sembako Timur | pipeline:rumah_kampung_b | pipeline:id200_warung_toko_sembako |
| njh-sw3-h4 | Rumah tembok Timur 18 | pipeline:rumah_kampung_d | pipeline:id200_bangunan_rumah_kampung_tembok |
| ref-infill-extra-135 | Pangkas rambut | pipeline:rumah_kampung_c | pipeline:id200_warung_pangkas_rambut |
| njh-se3-h1 | Depot air isi ulang | pipeline:rumah_kampung_e | pipeline:id200_warung_depot_air_isi_ulang |
| njh-se3-h2 | Fotokopi & ATK | pipeline:rumah_kampung_c | pipeline:id200_warung_fotokopi_dan_atk |
| njh-se3-h4 | Tambal ban motor | pipeline:rumah_kampung_b | pipeline:id200_warung_tambal_ban_motor |
| njh-se3-h5 | Rumah warga 29 | pipeline:rumah_kampung_c | pipeline:rumah_kampung_e |
| njh-lapak-bekas | Lapak Barang Bekas | pipeline:lapak_barang_bekas | pipeline:lapak_aksesori |
| jakarta-v3-20125 | Booth martabak · Pasar Timur | pipeline:id200_pasar_lapak_bumbu_dapur | pipeline:id200_warung_booth_martabak |
| jakarta-green-v5-22249 | Bungur · Big Canopy | vegetation:pohon_trembesi_M | vegetation:pohon_bungur |
| jakarta-green-v5-22255 | Cendana · Big Canopy | vegetation:pohon_asam_M | vegetation:pohon_cendana |
| jakarta-green-v5-22258 | Asam jawa (kecil) · Big Canopy | vegetation:pohon_asam_L | vegetation:pohon_asam_S |
| jakarta-green-v5-22413 | Tabebuya kuning · Big Canopy | vegetation:pohon_trembesi_M | vegetation:pohon_tabebuya_kuning |
| jakarta-green-v5-22445 | Palem raja · Big Canopy | vegetation:pohon_ketapang_kencana | vegetation:pohon_palem_raja |
| jakarta-green-v5-22447 | Glodokan tiang · Big Canopy | vegetation:pohon_trembesi_M | vegetation:pohon_glodokan_tiang |
| jakarta-green-v5-22452 | Mahoni (sedang) · Big Canopy | vegetation:pohon_beringin | vegetation:pohon_mahoni_M |
| jakarta-green-v5-22585 | Palem raja · Big Canopy | vegetation:pohon_beringin | vegetation:pohon_palem_raja |

### Added from the DB (30)

| id | name | asset | x,z |
|---|---|---|---|
| njh-kt-pohon-1 | Pohon mangga pekarangan | pipeline:id200_tanaman_pohon_mangga_rindang | 21.5,23 |
| njh-kt-pohon-2 | Pohon rambutan pekarangan | pipeline:id200_tanaman_pohon_rambutan | 34.5,39.5 |
| njh-kt-pohon-4 | Pohon kelapa pekarangan | pipeline:id200_tanaman_pohon_kelapa_pesisir | 32.5,25 |
| njh-kt-pohon-5 | Pohon kamboja pekarangan | pipeline:id200_tanaman_pohon_kamboja_bunga | 25,37.5 |
| njh-kt-ojek | Pangkalan ojek | pipeline:id200_publik_pangkalan_ojek | 31.5,40 |
| njh-kt-pagar-1 | Pagar besi rumah | pipeline:id200_rumah_pagar_besi_rumah | 27.5,39.25 |
| njh-kt-parabola | Parabola rumah | pipeline:id200_rumah_parabola_rumah | 32.5,36.25 |
| njh-kt-sumur | Sumur pompa air | pipeline:id200_rumah_sumur_pompa_air | 22,25.25 |
| njh-kt-bougenville-1 | Bougenville | pipeline:id200_tanaman_bougenville_berbunga | 31.75,38 |
| njh-kt-bougenville-2 | Bougenville | pipeline:id200_tanaman_bougenville_berbunga | 21.25,33.75 |
| njh-pt-gerobak-bakmi | Gerobak bakmi ayam | pipeline:id200_gerobak_gerobak_bakmi_ayam | -3,30.5 |
| njh-pt-gerobak-cendol | Gerobak es cendol | pipeline:id200_gerobak_gerobak_es_cendol | 0.5,29.5 |
| njh-pt-gerobak-ketoprak | Gerobak ketoprak | pipeline:id200_gerobak_gerobak_ketoprak | 8,27 |
| njh-pt-gerobak-bubur | Gerobak bubur ayam | pipeline:id200_gerobak_gerobak_bubur_ayam | 5,22 |
| njh-pt-booth-esteh | Booth es teh & jus | pipeline:id200_warung_booth_es_teh_dan_jus | 4,37 |
| njh-pt-meja-1 | Meja makan pujasera | pipeline:id200_pasar_meja_makan_warung | -1.5,33 |
| njh-pt-meja-2 | Meja makan pujasera | pipeline:id200_pasar_meja_makan_warung | 11,26 |
| njh-pt-kursi-1 | Kursi plastik pujasera | pipeline:id200_pasar_kursi_plastik_warung | 12.5,30.5 |
| njh-pt-kursi-2 | Kursi plastik pujasera | pipeline:id200_pasar_kursi_plastik_warung | 1.5,23.5 |
| njh-pt-payung-1 | Payung pedagang | pipeline:id200_pasar_payung_pedagang_pasar | 3.5,29 |
| njh-pt-payung-2 | Payung pedagang | pipeline:id200_pasar_payung_pedagang_pasar | 8,33.5 |
| njh-pt-karung | Karung beras grosir | pipeline:id200_pasar_karung_beras_bertumpuk | 3.5,25.5 |
| njh-pt-galon | Galon air grosir | pipeline:id200_pasar_galon_air_bertumpuk | 2,31.5 |
| njh-pt-lpg | Tabung LPG grosir | pipeline:id200_pasar_tabung_lpg_bertumpuk | 11.5,35.5 |
| njh-pt-peti | Peti buah plastik | pipeline:id200_pasar_peti_buah_plastik | 3,40 |
| njh-se-pohon-1 | Pohon sawo depan toko | pipeline:id200_tanaman_pohon_sawo | 34.5,50.5 |
| njh-se-pohon-2 | Pohon kamboja depan toko | pipeline:id200_tanaman_pohon_kamboja_bunga | 33.5,61.5 |
| njh-se-pohon-4 | Pohon pepaya depan toko | pipeline:id200_tanaman_pohon_pepaya_berbuah | 35,69.5 |
| njh-se-pucuk-1 | Pucuk merah | pipeline:id200_tanaman_pucuk_merah_pekarangan | 27.75,56 |
| njh-se-bougenville-1 | Bougenville | pipeline:id200_tanaman_bougenville_berbunga | 35,55.5 |

### Held off the map (backup docs/placement/held-objects.json)

- njh-nw1-h3 — Rumah warga 03 (pipeline:rumah_kampung_e) at 28,23.5
- njh-nw2-h3 — Rumah warga 07 (pipeline:rumah_kampung_b) at 28.5,31
- njh-sw2-h1 — Rumah warga 12 (pipeline:rumah_kampung_a) at 33.5,38.5

## 4-view self-check (1 Dec 2026, on 7c9dccb)
- **Asset facings (LFB "four views"):** all 91 assets on the map were sheeted in sw/se/ne/nw (`docs/placement/renders/FOUR-VIEWS-ASSETS.jpg`, red = facing used; `tools/offline/placement/fourview_assets.py`). Every facing used on the map has real art. The 8 rotated objects (5 × rot 90 houses/fence, 2 rot-90 zebra, 7 selokan grills, dock rot 270) use their real `se`/`nw` PNG. Scale is consistent between views and there is no mirrored sign text (the id200 houses carry no text). Found: nothing to fix.
- **Camera rotations:** the game camera is fixed at direction (+1,+1); there is no in-game camera rotation. The test-only bundle patch (`setDir`, not committed to the engine) shows that at (−1,+1) and (+1,−1) most building sprites vanish (one-sided billboards), and at (−1,−1) the sprites draw mirrored. Rotated cameras are therefore not a player state, so hidden-NPC, tree-on-roof and awning checks apply to the in-game view (+1,+1), where the mask-based checks pass. Pixel-checked closeups: Hansip, Siomay, Ibu Pasar and Babeh Loak are visible. Contact sheet: `docs/placement/renders/FOUR-VIEWS-AFTER.jpg`. Note for Baymax: if camera rotation is ever wanted, the engine needs view-dependent variants and double-sided or re-picked sprites.
- Tool: `tools/offline/placement/four-views.mjs` (needs the test-only `setDir`/`probe4v` patch in the bundle copy).
