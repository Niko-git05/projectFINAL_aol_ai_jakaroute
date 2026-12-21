import json
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mesin_rute
import rute_jalan

BATAS_RASIO_WAJAR = 1.8
KELONGGARAN_KM = 0.4
TOLERANSI_DERAJAT = 0.0001


def buat_garis():
    graf = mesin_rute.muat_graf_dasar()
    resmi = json.loads((mesin_rute.FOLDER_DATA / "sumber_resmi.json").read_text(encoding="utf-8"))
    garis = {kunci: rute_jalan.sederhanakan_garis(isi["koordinat"], TOLERANSI_DERAJAT) for kunci, isi in resmi["ruas_bus"].items()}
    lurus = []
    daftar = [jalur for jalur in graf["jalur"] if jalur["moda"] == "JALAN"]
    for jalur in daftar:
        kunci = f"{jalur['line']}|{jalur['asal']}|{jalur['tujuan']}"
        asal, tujuan = ((graf["simpul"][kode]["lat"], graf["simpul"][kode]["lng"]) for kode in (jalur["asal"], jalur["tujuan"]))
        jarak_lurus = mesin_rute.hitung_jarak_haversine_km(*asal, *tujuan)
        hasil = None
        for titik_a, titik_b in ((asal, tujuan), (tujuan, asal)):
            time.sleep(rute_jalan.JEDA_MINIMUM_DETIK)
            try:
                calon = rute_jalan.susun_garis(rute_jalan.minta_valhalla("route", rute_jalan.isi_permintaan_garis(titik_a, titik_b, jalur["moda"]), 30), titik_a, titik_b, TOLERANSI_DERAJAT)
            except Exception as galat:
                print(f"  gagal {kunci}: {galat}")
                continue
            if titik_a == tujuan:
                calon["koordinat"].reverse()
            if hasil is None or calon["jarak_km"] < hasil["jarak_km"]:
                hasil = calon
            if hasil["jarak_km"] <= jarak_lurus * 1.3 + KELONGGARAN_KM / 2:
                break
        if hasil and hasil["jarak_km"] <= jarak_lurus * BATAS_RASIO_WAJAR + KELONGGARAN_KM:
            garis[kunci] = hasil["koordinat"]
        else:
            lurus.append(f"{kunci} (lurus {jarak_lurus:.2f} km, jalan {hasil['jarak_km'] if hasil else '-'} km)")
    return garis, lurus, len(daftar)


if __name__ == "__main__":
    garis, lurus, jumlah = buat_garis()
    isi = {"sumber": "GTFS Transjakarta untuk bus, Valhalla (FOSSGIS) dari data © OpenStreetMap contributors untuk jalan kaki", "dibuat": date.today().isoformat(), "garis": garis}
    lokasi = mesin_rute.FOLDER_DATA / "garis_jalan.json"
    lokasi.write_text(json.dumps(isi, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"{len(garis)} dari {jumlah} ruas mengikuti jalan, {lokasi.stat().st_size / 1024:.0f} KB, {sum(len(item) for item in garis.values())} titik")
    for baris in lurus:
        print("  tetap lurus:", baris)
