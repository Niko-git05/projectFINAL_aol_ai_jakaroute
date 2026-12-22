import argparse
import heapq
import json
import math
import sys
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mesin_rute
import rute_jalan

ALAMAT_OVERPASS = "https://overpass-api.de/api/interpreter"
PERMINTAAN = '[out:json][timeout:120];way["railway"~"^(rail|light_rail|subway)$"](-6.75,106.20,-6.05,107.25);out geom;'
JENIS_REL = {"KRL": {"rail"}, "MRT": {"subway"}, "LRT": {"light_rail"}}
JARAK_TITIK_KM = 0.04
JARAK_REL_SEJAJAR_KM = 0.02
BATAS_STASIUN_KM = 0.4
BATAS_RASIO_WAJAR = 1.5
KELONGGARAN_KM = 0.3
PENGALI_REL_SAMPING = 3.0
PENGALI_PINDAH_REL = 4.0
TOLERANSI_DERAJAT = 0.00005


def unduh_rel():
    data = urllib.parse.urlencode({"data": PERMINTAAN}).encode()
    permintaan = urllib.request.Request(ALAMAT_OVERPASS, data=data, headers={"User-Agent": rute_jalan.AGEN_PENGGUNA})
    with urllib.request.urlopen(permintaan, timeout=150) as jawaban:
        return json.loads(jawaban.read().decode("utf-8"))


def jarak_km(a, b):
    return mesin_rute.hitung_jarak_haversine_km(*a, *b)


def sel_titik(titik):
    return int(titik[0] // 0.0005), int(titik[1] // 0.0005)


def susun_graf_rel(isi, moda):
    graf = defaultdict(dict)
    for jalan in isi["elements"]:
        tag = jalan.get("tags", {})
        if tag.get("railway") not in JENIS_REL[moda] or tag.get("highspeed") == "yes":
            continue
        pengali = PENGALI_REL_SAMPING if tag.get("service") else 1.0
        titik = [(round(t["lat"], 6), round(t["lon"], 6)) for t in jalan["geometry"]]
        for a, b in zip(titik, titik[1:]):
            jumlah = max(1, math.ceil(jarak_km(a, b) / JARAK_TITIK_KM))
            rantai = [a, *(tuple(round(a[i] + (b[i] - a[i]) * n / jumlah, 6) for i in (0, 1)) for n in range(1, jumlah)), b]
            for c, d in zip(rantai, rantai[1:]):
                biaya = jarak_km(c, d) * pengali
                graf[c][d] = graf[d][c] = min(biaya, graf[c].get(d, math.inf))
    sel = defaultdict(list)
    for titik in graf:
        sel[sel_titik(titik)].append(titik)
    for titik in list(graf):
        x, y = sel_titik(titik)
        for lain in (t for dx in (-1, 0, 1) for dy in (-1, 0, 1) for t in sel[(x + dx, y + dy)]):
            jarak = jarak_km(titik, lain)
            if lain != titik and jarak <= JARAK_REL_SEJAJAR_KM and lain not in graf[titik]:
                graf[titik][lain] = graf[lain][titik] = jarak * PENGALI_PINDAH_REL
    return graf


def cari_jalur_rel(graf, asal, tujuan):
    terbaik, sebelum, antrean = {asal: 0.0}, {}, [(0.0, asal)]
    while antrean:
        biaya, titik = heapq.heappop(antrean)
        if titik == tujuan:
            jalur = [titik]
            while jalur[-1] in sebelum:
                jalur.append(sebelum[jalur[-1]])
            return jalur[::-1]
        if biaya > terbaik[titik]:
            continue
        for lain, tambahan in graf[titik].items():
            if biaya + tambahan < terbaik.get(lain, math.inf):
                terbaik[lain] = biaya + tambahan
                sebelum[lain] = titik
                heapq.heappush(antrean, (biaya + tambahan, lain))
    return None


def buat_garis_rel(isi):
    dasar = mesin_rute.muat_graf_dasar()
    graf_rel = {moda: susun_graf_rel(isi, moda) for moda in JENIS_REL}
    garis, gagal, titik_rel = {}, [], {}
    for jalur in (jalur for jalur in dasar["jalur"] if jalur["moda"] in JENIS_REL):
        graf = graf_rel[jalur["moda"]]
        ujung = []
        for kode in (jalur["asal"], jalur["tujuan"]):
            stasiun = (dasar["simpul"][kode]["lat"], dasar["simpul"][kode]["lng"])
            kunci_titik = (jalur["moda"], kode)
            if kunci_titik not in titik_rel:
                titik_rel[kunci_titik] = min(graf, key=lambda titik: jarak_km(titik, stasiun))
            ujung.append((stasiun, titik_rel[kunci_titik]))
        kunci = f"{jalur['line']}|{jalur['asal']}|{jalur['tujuan']}"
        jauh = max(jarak_km(*pasangan) for pasangan in ujung)
        rel = cari_jalur_rel(graf, ujung[0][1], ujung[1][1]) if jauh <= BATAS_STASIUN_KM else None
        panjang = sum(jarak_km(a, b) for a, b in zip(rel, rel[1:])) if rel else math.inf
        lurus = jarak_km(ujung[0][0], ujung[1][0])
        if panjang > lurus * BATAS_RASIO_WAJAR + KELONGGARAN_KM:
            gagal.append(f"{kunci} (lurus {lurus:.2f} km, rel {panjang:.2f} km, stasiun ke rel {jauh:.2f} km)")
            continue
        titik = [ujung[0][0], *rute_jalan.sederhanakan_garis(rel, TOLERANSI_DERAJAT)[1:-1], ujung[1][0]]
        garis[kunci] = [[round(lat, 5), round(lng, 5)] for lat, lng in titik]
    return garis, gagal, titik_rel


if __name__ == "__main__":
    pengurai = argparse.ArgumentParser()
    pengurai.add_argument("--berkas", type=Path, help="Hasil unduhan Overpass yang sudah ada")
    pilihan = pengurai.parse_args()
    if pilihan.berkas and pilihan.berkas.exists():
        isi_rel = json.loads(pilihan.berkas.read_text(encoding="utf-8"))
    else:
        isi_rel = unduh_rel()
        if pilihan.berkas:
            pilihan.berkas.write_text(json.dumps(isi_rel), encoding="utf-8")
    garis, gagal, titik_rel = buat_garis_rel(isi_rel)
    keluaran = {"sumber": "OpenStreetMap lewat Overpass API, © OpenStreetMap contributors (ODbL)", "dibuat": date.today().isoformat(), "garis": garis}
    lokasi = mesin_rute.FOLDER_DATA / "garis_rel.json"
    lokasi.write_text(json.dumps(keluaran, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(garis)} ruas mengikuti rel, {len(gagal)} tetap lurus, {lokasi.stat().st_size / 1024:.0f} KB")
    for baris in gagal:
        print("  tetap lurus:", baris)
    simpul = mesin_rute.muat_graf_dasar()["simpul"]
    jarak = sorted(((jarak_km((simpul[k]["lat"], simpul[k]["lng"]), t), m, k) for (m, k), t in titik_rel.items()), reverse=True)
    print("stasiun terjauh dari rel (km):", [(round(j, 2), m, k) for j, m, k in jarak[:8]])
