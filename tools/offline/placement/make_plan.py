"""NJH APK placement pass: build plan.json (asset swaps, new DB objects, moves, gang terrain) by laying
out each area with the visual-bounds slot search. Run: python3 make_plan.py plan.json"""
import json, sys, copy, re, math
from common import *
from geom import Masks
from search import World
import masklib
city, meta = load_base(); doc = city['record']['document']; snap = snapshot()
B = {o['id']: o for o in doc['objects']}
T = {(c['c'], c['r']): c['type'] for c in doc['map']['terrain']['cells']}
plan = {'terrain': [], 'set': {}, 'move': {}, 'add': [], 'meta': {}}
FLATRE = re.compile(r'zebra|marka|jalan_garis|aspal|trotoar_|gorong|manhole|selokan|(?<!loak-v2/)ground/', re.I)
# ---------------------------------------------------------------- terrain: Kampung Timur N-S gang (x 29..30)
for z in range(21, 41):
    for x in (29, 30): plan['terrain'].append([x, z, 'sidewalk'])
for c, r, t in plan['terrain']: T[(c, r)] = t
tile = lambda c, r: T.get((c, r), 'grass')
# ---------------------------------------------------------------- asset swaps (reuse DB variants)
def swap(oid, asset, name=None, rot=None, scale=None):
    f = {'asset': asset}
    if name: f['name'] = name
    if rot is not None: f['rotation'] = rot
    if scale is not None: f['scale'] = scale
    plan['set'][oid] = f; B[oid].update(f); B[oid]['subtype'] = asset.split(':', 1)[1]
# Placeholder fix ported from assetfix d6058321: stall without the baked-in grey seller
swap('njh-lapak-bekas', 'pipeline:lapak_aksesori')
# Kampung Timur: id200 houses facing the new gang/road (se view), shops on the main-road edge
swap('njh-sw3-h4', 'pipeline:id200_bangunan_rumah_kampung_tembok', 'Rumah tembok Timur 18', rot=90)
swap('njh-nw2-h2', 'pipeline:id200_bangunan_rumah_kontrakan_petak', 'Kontrakan petak Timur', rot=90)
swap('ref-infill-extra-168', 'pipeline:id200_bangunan_rumah_subsidi_sederhana', 'Rumah subsidi Timur 09', rot=90)
swap('njh-sw1-h3', 'pipeline:id200_bangunan_rumah_kampung_tembok', 'Rumah tembok Timur 11', rot=90)
swap('njh-sw1-h2', 'pipeline:id200_warung_konter_pulsa_dan_hp', 'Konter pulsa & HP')
swap('njh-sw2-h1', 'pipeline:id200_warung_pangkas_rambut', 'Pangkas rambut')
# South-east block: pertokoan (shop-houses) instead of the copied rumah_kampung rows
swap('njh-sw3-h3', 'pipeline:id200_warung_toko_sembako', 'Toko sembako Timur')
swap('njh-se3-h1', 'pipeline:id200_warung_depot_air_isi_ulang', 'Depot air isi ulang')
swap('njh-se3-h2', 'pipeline:id200_warung_fotokopi_dan_atk', 'Fotokopi & ATK')
swap('njh-se3-h4', 'pipeline:id200_warung_tambal_ban_motor', 'Tambal ban motor')
swap('ref-infill-extra-135', 'pipeline:id200_publik_penjahit_dan_obras', 'Penjahit & obras')
# Pasar Timur: the second bumbu-dapur copy becomes a martabak booth (keeps interactable njh_pasar_2_2)
swap('jakarta-v3-20125', 'pipeline:id200_warung_booth_martabak', 'Booth martabak · Pasar Timur')
# Trees: narrower canopies, scale toward the 2x-LGR minimum (catalog minVisualScale)
def vmin(sp):
    v = veg_catalog()['vegetation:'+sp]; PY = PX*2/math.sqrt(3)
    return max(1, math.ceil(176/(v['pivot'][1]*PY*50)*1.05*100)/100)
TREES = {  # id: (species, scale, label)
 'jakarta-green-v5-22589': ('pohon_mahoni_L', 1.6, 'Mahoni (besar)'),
 'jakarta-green-v5-22413': ('pohon_tabebuya_kuning', 1.45, 'Tabebuya kuning'),
 'jakarta-green-v5-22445': ('pohon_ketapang_kencana', 1.6, 'Ketapang kencana'),
 'jakarta-green-v5-22255': ('pohon_asam_M', 1.6, 'Asam jawa (sedang)'),
 'jakarta-green-v5-22586': ('pohon_angsana_M', 1.6, 'Angsana (sedang)'),
 'jakarta-green-v5-22585': ('pohon_palem_raja', 1.3, 'Palem raja'),
 'jakarta-green-v5-22588': ('pohon_kiara_payung', 1.6, 'Kiara payung'),
 'jakarta-green-v5-22249': ('pohon_bungur', 1.5, 'Bungur'),
 'jakarta-green-v5-22452': ('pohon_mahoni_M', 1.5, 'Mahoni (sedang)'),
 'jakarta-green-v5-22258': ('pohon_asam_S', 1.6, 'Asam jawa (kecil)'),
 'jakarta-green-v5-22447': ('pohon_glodokan_tiang', 1.3, 'Glodokan tiang'),
}
for oid, (sp, sc, lab) in TREES.items():
    sc = max(sc, vmin(sp)); swap(oid, 'vegetation:'+sp, lab+' · Big Canopy', scale=sc)
# ---------------------------------------------------------------- new DB objects (reuse, no new art)
ADD = []
def add(oid, asset, name, rot=0, **kw):
    o = dict(id=oid, name=name, asset=asset, x=0.0, z=0.0, rotation=rot, scale=1, tags=['njh-apk-placement'], **kw)
    ADD.append(o); B[oid] = dict(o, type='sprite'); return oid
# Kampung Timur greenery / house props
for i, a in enumerate(['mangga_rindang', 'rambutan', 'sawo', 'kelapa_pesisir', 'kamboja_bunga', 'mangga_rindang', 'rambutan']):
    add(f'njh-kt-pohon-{i+1}', 'pipeline:id200_tanaman_pohon_'+a, 'Pohon '+a.split('_')[0]+' pekarangan', layer='vegetation')
add('njh-kt-gazebo', 'pipeline:id200_publik_gazebo_bambu', 'Gazebo bambu warga', layer='structure')
add('njh-kt-ojek', 'pipeline:id200_publik_pangkalan_ojek', 'Pangkalan ojek')
add('njh-kt-pagar-1', 'pipeline:id200_rumah_pagar_besi_rumah', 'Pagar besi rumah', rot=90)
add('njh-kt-pagar-2', 'pipeline:id200_rumah_pagar_roster', 'Pagar roster', rot=90)
add('njh-kt-pagar-3', 'pipeline:id200_rumah_pagar_besi_rumah', 'Pagar besi rumah', rot=90)
add('njh-kt-carport', 'pipeline:id200_rumah_carport_sederhana', 'Carport sederhana', rot=90)
add('njh-kt-kanopi', 'pipeline:id200_rumah_kanopi_rumah', 'Kanopi rumah', rot=90)
add('njh-kt-parabola', 'pipeline:id200_rumah_parabola_rumah', 'Parabola rumah')
add('njh-kt-sumur', 'pipeline:id200_rumah_sumur_pompa_air', 'Sumur pompa air')
add('njh-kt-sangkar', 'pipeline:id200_rumah_sangkar_burung_gantung', 'Sangkar burung gantung')
add('njh-kt-meteran', 'pipeline:id200_rumah_kotak_meteran_listrik', 'Kotak meteran listrik')
add('njh-kt-bougenville-1', 'pipeline:id200_tanaman_bougenville_berbunga', 'Bougenville')
add('njh-kt-bougenville-2', 'pipeline:id200_tanaman_bougenville_berbunga', 'Bougenville')
add('njh-kt-pucuk-1', 'pipeline:id200_tanaman_pucuk_merah_pekarangan', 'Pucuk merah')
add('njh-kt-bambu', 'pipeline:id200_tanaman_rumpun_bambu', 'Rumpun bambu', layer='vegetation')
# Pasar Timur: kuliner + grosir corner (different set and rhythm from Pasar Barat's lapak rows)
add('njh-pt-gerobak-bakmi', 'pipeline:id200_gerobak_gerobak_bakmi_ayam', 'Gerobak bakmi ayam')
add('njh-pt-gerobak-cendol', 'pipeline:id200_gerobak_gerobak_es_cendol', 'Gerobak es cendol')
add('njh-pt-gerobak-ketoprak', 'pipeline:id200_gerobak_gerobak_ketoprak', 'Gerobak ketoprak')
add('njh-pt-gerobak-bubur', 'pipeline:id200_gerobak_gerobak_bubur_ayam', 'Gerobak bubur ayam')
add('njh-pt-booth-esteh', 'pipeline:id200_warung_booth_es_teh_dan_jus', 'Booth es teh & jus', layer='structure')
add('njh-pt-meja-1', 'pipeline:id200_pasar_meja_makan_warung', 'Meja makan pujasera')
add('njh-pt-meja-2', 'pipeline:id200_pasar_meja_makan_warung', 'Meja makan pujasera')
add('njh-pt-kursi-1', 'pipeline:id200_pasar_kursi_plastik_warung', 'Kursi plastik pujasera')
add('njh-pt-kursi-2', 'pipeline:id200_pasar_kursi_plastik_warung', 'Kursi plastik pujasera')
add('njh-pt-payung-1', 'pipeline:id200_pasar_payung_pedagang_pasar', 'Payung pedagang')
add('njh-pt-payung-2', 'pipeline:id200_pasar_payung_pedagang_pasar', 'Payung pedagang')
add('njh-pt-etalase', 'pipeline:id200_pasar_etalase_jajanan_pasar', 'Etalase jajanan pasar')
add('njh-pt-karung', 'pipeline:id200_pasar_karung_beras_bertumpuk', 'Karung beras grosir')
add('njh-pt-galon', 'pipeline:id200_pasar_galon_air_bertumpuk', 'Galon air grosir')
add('njh-pt-lpg', 'pipeline:id200_pasar_tabung_lpg_bertumpuk', 'Tabung LPG grosir')
add('njh-pt-peti', 'pipeline:id200_pasar_peti_buah_plastik', 'Peti buah plastik')
add('njh-pt-styrofoam', 'pipeline:id200_pasar_kotak_styrofoam_ikan', 'Kotak styrofoam ikan')
add('njh-pt-timbangan', 'pipeline:id200_pasar_timbangan_pasar', 'Timbangan pasar')
# South-east pertokoan greenery
for i, a in enumerate(['sawo', 'kamboja_bunga', 'mangga_rindang', 'pepaya_berbuah']):
    add(f'njh-se-pohon-{i+1}', 'pipeline:id200_tanaman_pohon_'+a, 'Pohon '+a.split('_')[0]+' depan toko', layer='vegetation')
add('njh-se-pucuk-1', 'pipeline:id200_tanaman_pucuk_merah_pekarangan', 'Pucuk merah')
add('njh-se-bougenville-1', 'pipeline:id200_tanaman_bougenville_berbunga', 'Bougenville')
# ---------------------------------------------------------------- masks + world
masks = Masks.__new__(Masks); masks.step = 0.1; masks.by = {}
src = {}
def register(o):
    cells, how = masklib.cells_for(o)
    if not cells: return False
    cat = category(o, snap); fp = footprint(o, cat, snap)
    masks.add_cells(o['id'], {'id': o['id'], 'asset': o.get('asset'), 'cat': cat, 'fp': fp}, cells); src[o['id']] = how
    return True
SKIP = ('avatar', 'npc', 'pedestrian', 'crowd', 'quest_npc', 'vehicle', 'marker')
W = World(masks, tile, [(-31, -11, 20, 40.9), (-6, 14, 20, 40.9)])
def entry(oid):
    o = B[oid]; m = masks.by[oid]['m']
    s = catent(o.get('asset'), snap) or {}
    solid = o.get('collision', s.get('collision', True)) is not False and o.get('blocking') != 'no' and s.get('collision') is not False
    return dict(id=oid, name=o.get('name'), asset=o.get('asset', ''), fp=m['fp'], rot=int(o.get('rotation', 0) or 0), solid=solid)
for oid, o in B.items():
    if o.get('type') in SKIP or FLATRE.search((o.get('asset') or '')+' '+(o.get('name') or '')): continue
    if not o.get('asset') or not register(o): continue
for o in ADD: register(B[o['id']])
LAYOUT = set()
def placed_init():
    for oid, o in B.items():
        if oid in masks.by and oid not in LAYOUT and not oid.startswith(('njh-kt-', 'njh-pt-', 'njh-se-')):
            e = entry(oid); W.placed.append(dict(e, x=o['x'], z=o['z'], kind=W.kind(e)))
PL = {'plaza', 'grass'}; G = {'grass'}; GS = {'grass', 'sidewalk'}; PLS = {'plaza', 'grass', 'sidewalk'}
def it(oid, target, rect, ground=G, **kw):
    LAYOUT.add(oid); d = entry(oid); d.update(target=target, rect=rect, ground=ground); d.update(kw); return d
def front(oid, depth=1.0):
    """reserve the strip in front of a building (door side)"""
    m = masks.by[oid]['m']; w, d = m['fp']; rot = int(B[oid].get('rotation', 0) or 0)
    return [(w/2, w/2+depth, -1.0, 1.0)] if rot == 90 else [(-1.0, 1.0, d/2, d/2+depth)]
REGIONS = []
# ---------------------------------------------------------------- Pasar Barat (plaza x -30..-11, z 21..40)
PBR = (-30, -11, 21, 40.5)
REGIONS.append(('pasar-barat', [
 it('njh-toko-loak', (-14.0, 23.0), PBR, PL, npc=(0, 2.6), reserve=[(-1, 1, 1.75, 3.0)]),
 it('njh-mushola', (-26.5, 23.5), PBR, PL, reserve=[(-1, 1, 2.3, 3.6)]),
 it('jakarta-v3-4942', (-13.5, 37.5), PBR, PL, npc=(0, 1.8)),
 it('njh-lapak-bekas', (-19.5, 23.5), PBR, PL),
 it('jakarta-v3-5046', (-27.5, 30.5), PBR, PL),
 it('njh-tenda-sate-madura', (-22.5, 30.5), PBR, PL),
 it('ref-hospital', (-17.0, 30.5), PBR, PL),
 it('jakarta-v3-13369', (-26.5, 37.5), PBR, PL),
 it('njh-tenda-pecel-lele', (-20.5, 37.0), PBR, PL),
 it('njh-lapak-siomay-batagor', (-16.5, 38.5), (-30, -11, 21, 39.5), PL, npc=(0, 1), prefer=[(-16.0, 39.5), (-15.5, 39.5), (-17.0, 39.5)]),
 it('njh-penanda-doa', (-21.0, 27.0), PBR, PL, prefer=[(-20.5, 27.0)]),
 it('jakarta-v3-22020', (-23.0, 21.75), PBR, PL, grid=0.25),
 it('sprite-zhf6zq', (-23.75, 40.5), PBR, PLS, grid=0.25),
 it('jakarta-green-v5-22740', (-22.5, 23.0), PBR, PL, grid=0.25),
 it('jakarta-green-v5-22819', (-15.0, 40.5), PBR, PLS, grid=0.25),
 it('njh-scavenge-botol-pasar-1', (-18.25, 21.75), PBR, PL, grid=0.25),
 it('njh-scavenge-kardus-pasar-1', (-28.25, 33.5), PBR, PL, grid=0.25),
]))
# ---------------------------------------------------------------- NW kampung (grass x -50..-37)
NW = (-50, -37, 21, 41)
REGIONS.append(('nw-kampung', [
 it('jakarta-v3-13634', (-48.5, 38.0), NW, G, reserve=front('jakarta-v3-13634')),
 it('ref-north-row-b', (-42.0, 39.5), NW, G, reserve=front('ref-north-row-b')),
 it('jakarta-v3-18446', (-38.5, 37.5), NW, G, reserve=front('jakarta-v3-18446')),
 it('njh-nw1-h1', (-48.5, 23.0), NW, G, reserve=front('njh-nw1-h1')),
 it('njh-nw1-h4', (-39.0, 23.0), NW, G, reserve=front('njh-nw1-h4')),
 it('njh-nw1-h2', (-48.0, 29.5), NW, G, reserve=front('njh-nw1-h2')),
 it('njh-nw2-h4', (-39.0, 30.0), NW, G, reserve=front('njh-nw2-h4')),
 it('njh-nw1-h3', (-43.5, 23.0), NW, G, reserve=front('njh-nw1-h3')),
 it('njh-nw2-h1', (-43.5, 29.5), NW, G, reserve=front('njh-nw2-h1')),
 it('njh-nw2-h3', (-45.0, 35.5), NW, G, reserve=front('njh-nw2-h3')),
 it('njh-scavenge-tong-nw-1', (-44.5, 24.0), (-51, -36, 21, 41), GS, grid=0.25),
 it('njh-atm-13', (-41.0, 25.5), (-51, -36, 21, 41), GS, grid=0.25),
 it('njh-scavenge-botol-nw-1', (-41.5, 25.5), (-51, -36, 21, 41), GS, grid=0.25),
 it('njh-scavenge-kardus-nw-1', (-37.5, 25.5), (-51, -36, 21, 41), GS, grid=0.25),
 it('njh-atm-03', (-50.25, 25.5), (-51, -36, 21, 41), GS, grid=0.25),
 it('njh-atm-02', (-49.0, 32.0), (-51, -36, 21, 41), GS, grid=0.25),
 it('njh-atm-07', (-50.25, 41.5), (-51, -36, 21, 42), GS, grid=0.25),
 it('njh-scavenge-tong-kali-1', (-45.0, 28.0), (-51, -36, 21, 41), GS, grid=0.25),
 it('jakarta-v3-8252', (-43.5, 32.5), (-51, -36, 21, 41), GS, grid=0.25),
 it('jakarta-green-v5-22787', (-46.0, 25.0), (-51, -36, 21, 41), GS, grid=0.25),
 it('njh-atm-18', (-41.0, 33.0), (-51, -36, 21, 41), GS, grid=0.25),
]))
# ---------------------------------------------------------------- Pasar Timur (plaza x -5..13)
PTR = (-5, 13.5, 21, 40.5)
REGIONS.append(('pasar-timur', [
 it('njh-kotak-amal', (4.0, 31.5), PTR, PL),
 it('jakarta-v3-20101', (-2.0, 24.0), PTR, PL),
 it('jakarta-v3-20110', (11.5, 33.5), PTR, PL),
 it('jakarta-v3-18928', (11.0, 38.5), PTR, PL),
 it('njh-pasar-tenda-biru', (10.5, 23.0), PTR, PL),
 it('jakarta-v3-20125', (-2.5, 37.5), PTR, PL),
 it('njh-pt-booth-esteh', (4.0, 38.0), PTR, PL),
 it('njh-pt-gerobak-bakmi', (-3.0, 30.5), PTR, PL),
 it('njh-pt-gerobak-cendol', (0.5, 27.0), PTR, PL),
 it('njh-pt-gerobak-ketoprak', (8.0, 27.0), PTR, PL),
 it('njh-pt-gerobak-bubur', (5.0, 24.0), PTR, PL),
 it('njh-pt-payung-1', (2.5, 33.0), PTR, PL),
 it('njh-pt-meja-1', (2.0, 30.5), PTR, PL),
 it('njh-pt-kursi-1', (4.5, 34.5), PTR, PL),
 it('njh-pt-meja-2', (7.0, 33.0), PTR, PL),
 it('njh-pt-kursi-2', (7.5, 30.0), PTR, PL),
 it('njh-pt-payung-2', (8.5, 35.5), PTR, PL),
 it('njh-pt-etalase', (-3.5, 34.0), PTR, PL),
 it('njh-pt-karung', (1.0, 22.0), PTR, PL),
 it('njh-pt-galon', (3.5, 22.0), PTR, PL),
 it('njh-pt-lpg', (7.5, 22.0), PTR, PL),
 it('njh-pt-peti', (12.0, 26.5), PTR, PL),
 it('njh-pt-styrofoam', (12.0, 30.5), PTR, PL),
 it('njh-pt-timbangan', (9.5, 31.0), PTR, PL),
]))
# ---------------------------------------------------------------- Kampung Timur (grass x 20..38, gang x 29-30)
KT = (20, 39, 21, 41)
REGIONS.append(('kampung-timur', [
 it('njh-sw3-h4', (24.0, 24.5), KT, G, reserve=front('njh-sw3-h4')),
 it('ref-infill-extra-168', (35.0, 24.5), KT, G, reserve=front('ref-infill-extra-168')),
 it('njh-nw2-h2', (24.0, 34.5), KT, G, reserve=front('njh-nw2-h2')),
 it('njh-sw1-h3', (35.0, 33.5), KT, G, reserve=front('njh-sw1-h3')),
 it('njh-sw1-h2', (22.5, 39.0), KT, G, reserve=front('njh-sw1-h2')),
 it('njh-sw2-h1', (33.5, 39.0), KT, G, reserve=front('njh-sw2-h1')),
 it('njh-kt-gazebo', (26.0, 29.5), KT, G),
 it('njh-kt-ojek', (37.5, 39.5), KT, GS),
 it('njh-kt-pohon-1', (21.0, 29.0), KT, G),
 it('njh-kt-pohon-2', (32.0, 29.0), KT, G),
 it('njh-kt-pohon-3', (21.5, 22.0), KT, G),
 it('njh-kt-pohon-4', (38.0, 29.5), KT, G),
 it('njh-kt-pohon-5', (31.5, 37.0), KT, G),
 it('njh-kt-pohon-6', (37.0, 22.0), KT, G),
 it('njh-kt-pohon-7', (21.5, 36.0), KT, G),
 it('njh-kt-bambu', (20.5, 25.5), KT, G),
 it('njh-kt-pagar-1', (27.5, 23.0), KT, G, grid=0.25),
 it('njh-kt-pagar-2', (27.5, 36.0), KT, G, grid=0.25),
 it('njh-kt-pagar-3', (38.25, 25.0), KT, G, grid=0.25),
 it('njh-kt-carport', (38.0, 33.0), KT, G, grid=0.25),
 it('njh-kt-kanopi', (28.0, 32.0), KT, G, grid=0.25),
 it('njh-kt-parabola', (32.0, 22.5), KT, G, grid=0.25),
 it('njh-kt-sumur', (21.5, 32.5), KT, G, grid=0.25),
 it('njh-kt-sangkar', (28.0, 27.5), KT, G, grid=0.25),
 it('njh-kt-meteran', (31.5, 26.0), KT, G, grid=0.25),
 it('njh-kt-bougenville-1', (28.25, 38.5), KT, G, grid=0.25),
 it('njh-kt-bougenville-2', (38.25, 37.0), KT, G, grid=0.25),
 it('njh-kt-pucuk-1', (31.5, 32.5), KT, G, grid=0.25),
]))
# ---------------------------------------------------------------- South-east pertokoan (x 21..35 strips)
SE = (21, 38.5, 47, 71)
REGIONS.append(('se-pertokoan', [
 it('jakarta-v3-13525', (32.0, 62.0), SE, G, reserve=front('jakarta-v3-13525')),
 it('njh-sw3-h3', (23.5, 49.5), SE, G, reserve=front('njh-sw3-h3')),
 it('njh-se3-h2', (32.5, 49.5), SE, G, reserve=front('njh-se3-h2')),
 it('njh-se3-h1', (28.0, 55.5), SE, G, reserve=front('njh-se3-h1')),
 it('njh-se3-h4', (23.5, 61.5), SE, G, reserve=front('njh-se3-h4')),
 it('ref-infill-extra-135', (27.5, 68.0), SE, G, reserve=front('ref-infill-extra-135')),
 it('njh-se-pohon-1', (35.0, 55.5), SE, G),
 it('njh-se-pohon-2', (21.5, 55.5), SE, G),
 it('njh-se-pohon-3', (35.0, 67.5), SE, G),
 it('njh-se-pohon-4', (21.5, 67.0), SE, G),
 it('njh-se-pucuk-1', (27.5, 61.5), SE, G, grid=0.25),
 it('njh-se-bougenville-1', (31.5, 67.0), SE, G, grid=0.25),
]))
# ---------------------------------------------------------------- SW + south-centre + SC2 (snap, fixes)
SWR = (-51, -36, 43, 77); SC1 = (-30, -12, 47, 71); SC2 = (-5, 13, 47, 71)
REGIONS.append(('south', [
 it('ref-north-row-a', (-48.0, 48.0), SWR, G),
 it('ref-west-center-a', (-38.5, 49.5), SWR, G, reserve=front('ref-west-center-a')),
 it('ref-gas-station', (-48.0, 55.5), SWR, G, reserve=front('ref-gas-station')),
 it('njh-sw2-h3', (-39.5, 55.0), SWR, G, reserve=front('njh-sw2-h3')),
 it('njh-bengkel', (-48.0, 68.5), SWR, G, reserve=front('njh-bengkel')),
 it('njh-wc-umum', (-40.0, 69.0), SWR, G, reserve=front('njh-wc-umum')),
 it('njh-sw3-h2', (-44.0, 61.0), SWR, G, reserve=front('njh-sw3-h2')),
 it('njh-tenda-hobo', (-50.0, 61.5), SWR, G),
 it('njh-atm-04', (-43.0, 48.0), SWR, GS, grid=0.25),
 it('njh-atm-05', (-39.5, 61.0), SWR, GS, grid=0.25),
 it('njh-atm-06', (-42.5, 62.0), SWR, GS, grid=0.25),
 it('njh-atm-08', (-36.75, 66.5), SWR, GS, grid=0.25),
 it('njh-atm-14', (-43.75, 55.0), SWR, GS, grid=0.25),
 it('njh-atm-09', (-38.0, 63.0), SWR, GS, grid=0.25),
 it('njh-atm-10', (-48.0, 63.5), SWR, GS, grid=0.25),
 it('njh-se1-h2', (-21.5, 50.0), SC1, G, reserve=front('njh-se1-h2')),
 it('ref-infill-extra-137', (-16.0, 50.0), SC1, G, reserve=front('ref-infill-extra-137')),
 it('njh-minimarket', (-26.5, 56.0), SC1, G, reserve=front('njh-minimarket')),
 it('ref-infill-extra-136', (-20.5, 56.0), SC1, G),
 it('njh-atm-16', (-23.0, 56.5), SC1, G, grid=0.25),
 it('njh-atm-15', (-21.5, 58.5), SC1, GS, grid=0.25),
 it('njh-se1-h3', (-24.5, 62.5), SC1, G, reserve=front('njh-se1-h3')),
 it('njh-atm-17', (-13.75, 63.0), SC1, GS, grid=0.25),
 it('jakarta-v3-13541', (-16.0, 68.0), SC1, G, reserve=front('jakarta-v3-13541')),
 it('njh-kos-noor', (-26.25, 68.75), SC1, G, grid=0.25),
 it('njh-atm-11', (-22.5, 52.5), SC1, GS, grid=0.25),
 it('njh-sw2-h4', (-1.0, 50.0), SC2, G, reserve=front('njh-sw2-h4')),
 it('njh-sw3-h1', (6.0, 50.0), SC2, G, reserve=front('njh-sw3-h1')),
 it('njh-se3-h3', (-1.0, 56.0), SC2, G, reserve=front('njh-se3-h3')),
 it('njh-se3-h5', (0.0, 62.0), SC2, G, reserve=front('njh-se3-h5')),
 it('ref-infill-extra-169', (8.5, 62.0), SC2, G, reserve=front('ref-infill-extra-169')),
 it('njh-se1-h4', (2.0, 68.5), SC2, G, reserve=front('njh-se1-h4')),
]))
# ---------------------------------------------------------------- trees last (yards / open grass, never on roofs)
TR = (-51, 44, 21, 76)
REGIONS.append(('trees', [
 it('jakarta-green-v5-22589', (-46.0, 65.5), SWR, G),
 it('jakarta-green-v5-22413', (-45.5, 49.0), SWR, G),
 it('jakarta-green-v5-22445', (-28.0, 49.5), SC1, G),
 it('jakarta-green-v5-22255', (2.5, 49.5), SC2, G),
 it('jakarta-green-v5-22586', (-3.0, 67.5), SC2, G),
 it('jakarta-green-v5-22585', (6.5, 56.5), SC2, G),
 it('jakarta-green-v5-22588', (9.5, 68.5), SC2, G),
 it('jakarta-green-v5-22249', (26.0, 22.0), KT, G),
 it('jakarta-green-v5-22452', (35.0, 61.5), SE, G),
 it('jakarta-green-v5-22258', (30.0, 55.5), SE, G),
 it('jakarta-green-v5-22447', (-44.0, 35.0), NW, G),
]))
# ---------------------------------------------------------------- run
placed_init()
for s in [(-14.5, 30.5), (-12.5, 30.5), (-14.5, 32.5), (-12.5, 32.5)]:
    W.reserved.append(('spawn', (s[0]-.6, s[0]+.6, s[1]-.6, s[1]+.6)))
# home spawn + door use points stay clear
for d in meta['doors']:
    x, z = d['usePoint']; W.reserved.append(('door '+d['doorId'], (x-.4, x+.4, z-.4, z+.4)))
only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
for name, items in REGIONS:
    print('==', name)
    ids = {i['id'] for i in items}
    W.placed = [p for p in W.placed if p['id'] not in ids]
    # door reservations of objects in this region move with them -> drop the stale ones
    mine = {d['doorId'] for d in meta['doors'] if d['objectId'] in ids}
    W.reserved = [r for r in W.reserved if not (r[0].startswith('door ') and r[0][5:] in mine)]
    if only and name not in only:
        for i in items: W.place(i, B[i['id']]['x'], B[i['id']]['z'])
        continue
    res = W.solve(items)
    for oid, p in res.items():
        if p is None: continue
        if oid.startswith(('njh-kt-', 'njh-pt-', 'njh-se-')):
            for a in ADD:
                if a['id'] == oid: a['x'], a['z'] = p
        elif [B[oid]['x'], B[oid]['z']] != p: plan['move'][oid] = p
    for d in meta['doors']:
        if d['objectId'] in ids and d['objectId'] in res and res[d['objectId']]:
            o = B[d['objectId']]; p = res[d['objectId']]; x, z = d['usePoint'][0]+p[0]-o['x'], d['usePoint'][1]+p[1]-o['z']
            W.reserved.append(('door '+d['doorId'], (x-.4, x+.4, z-.4, z+.4)))
plan['add'] = [a for a in ADD if (a['x'], a['z']) != (0.0, 0.0)]
missing = [a['id'] for a in ADD if (a['x'], a['z']) == (0.0, 0.0)]
if missing: print('NOT PLACED (left out):', missing)
plan['npcs'] = W.npcs
json.dump(plan, open(sys.argv[1], 'w'), indent=1)
print('plan:', {k: len(v) for k, v in plan.items()})
print('mask sources:', {k: sum(1 for v in src.values() if v == k) for k in ('fixture', 'png')})
