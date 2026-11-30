# NJH offline 0.1.3 (versionCode 5) – checks on the APK's own bundle

Base: Ellen's placement 7793da1 (fast-forward from 63954e5) + engine: ground/terrain renderOrder -1e6 (her patch),
car spawn/recycle ends pulled in by half a car from the world bound (`insetVehicleRouteFromEdge`, builder.js).
Same signing cert as 0.1.2 / 0.1.2.1 (a0a891b1…), same app id, higher versionCode → installs over, save kept
(Lanjutkan over a 0.1.1 save verified by creator-touch `continue`).

| check | result |
|---|---|
| node --test | 674/698 pass, 22 fail = same list as 7793da1 |
| overlap guard (node) | 136 objects, 0 footprint/sprite/depth errors |
| visual bounds / traffic clip / placeholder tests | 4/4, 5/5, 4/4 |
| browser overlap audit (--strict) | 158 objects, 0 footprint, 0 hard, 22 soft (≤0.24 tile², upper art), 0 depth, 0 art>footprint |
| traffic edge check (300 s sim) | 0 car-body samples outside bounds (0.1.2.1: 39) |
| creator-touch-all (1024x400 + 844x390 × fresh / Karakter Baru over 0.1.1 / Lanjutkan over 0.1.1) | 6/6, 0 problems, 0 page errors |
| verify-offline (desk + land) | 0 external, 0 http 4xx, 0 page errors; doors 14/20 (6 closed by design), mart, work (+5000/+5500), sleep until morning, save + reload |
| play-test 3 days, phone | day 1→4, 0 problems, money 15.000→21.500→44.500→56.500 (min 14.500), kopi bought, 14 doors in/out, Lanjutkan same spot |
| flicker 8 frames × 6 spots | only cars/walkers/NPC idle change (0.4–3.4 % pixels), no static art flips |

Remaining (not engine/sort bugs, left for Ellen / Ichsan):
* Ibu Pasar (−12.8,40.2) stands 0.7 tiles from Kerja Manusia Silver (−13.5,40.5) and 0.9 from Pasar Ikan (−13.5,39.5):
  tapping AKSI next to her offers "Kerja Manusia Silver", not "Jual Ikan" (Jual Ikan works one step north, on the stall).
* 22 soft touches, e.g. Pohon kamboja | Konter pulsa & Kontrakan petak Timur, Pohon rambutan | Bougenville/Parabola,
  Pohon kelapa | Rumah tembok Timur 18, Tabebuya | Mahoni (tree/tree), Palem raja | Rumah 24.
* Taxi (z 74.5) and Maxim (z 75.5) drive in adjacent lanes at the same speed: side by side 23 % of the time, the bike
  sprite overlaps the taxi in iso view (east-se / kampung-timur shots). Cross-traffic at intersections passes through
  for a frame or two (no traffic-light stop on the east roads).
