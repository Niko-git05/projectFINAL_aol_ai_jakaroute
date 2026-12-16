import json
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import mesin_rute
import rute_jalan

TOLERANSI_DERAJAT = 0.0001
JUMLAH_PERCOBAAN = 3
SIMPAN_SETIAP = 50
LOKASI_HASIL = mesin_rute.FOLDER_DATA / "garis_akses.json"


def daftar_pasangan():
    graf = mesin_rute.muat_graf_dasar()
    hasil = {}
    for tempat in mesin_rute.muat_lokasi_populer().values():
        titik = (tempat["lat"], tempat["lng"])
        for kode, km in mesin_rute.pilih_simpul_akses(*titik, graf).items():
            simpul = (graf["simpul"][kode]["lat"], graf["simpul"][kode]["lng"])
            moda = "JALAN" if km <= mesin_rute.BATAS_JALAN_KAKI_AKSES_KM else "OJEK"
            for asal, tujuan in ((titik, simpul), (simpul, titik)):
                hasil[rute_jalan.kunci_pasangan(asal, tujuan, moda)] = (asal, tujuan, moda)
    return hasil


def minta_garis(asal, tujuan, moda):
    for percobaan in range(JUMLAH_PERCOBAAN):
        time.sleep(rute_jalan.JEDA_MINIMUM_DETIK * (1 + 3 * percobaan))
        try:
            jawaban = rute_jalan.minta_valhalla("route", rute_jalan.isi_permintaan_garis(asal, tujuan, moda), 30)
            return rute_jalan.susun_garis(jawaban, asal, tujuan, TOLERANSI_DERAJAT)["koordinat"]
        except Exception as galat:
            pesan = galat
            if getattr(galat, "code", None) == 400:
                break
    for alamat in rute_jalan.ALAMAT_OSRM[moda]:
        time.sleep(rute_jalan.JEDA_MINIMUM_DETIK)
        try:
            return rute_jalan.minta_osrm_garis(asal, tujuan, alamat)["koordinat"]
        except Exception as galat:
            pesan = galat
    print(f"  gagal {moda} {asal} {tujuan}: {pesan}", flush=True)
    return None


def simpan(garis):
    isi = {"sumber": "Valhalla (FOSSGIS) dari data © OpenStreetMap contributors", "dibuat": date.today().isoformat(), "garis": garis}
    LOKASI_HASIL.write_text(json.dumps(isi, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    pasangan = daftar_pasangan()
    lama = rute_jalan.muat_garis_akses()
    garis = {kunci: lama[kunci] for kunci in pasangan if kunci in lama}
    print(f"{len(pasangan)} garis dibutuhkan, {len(garis)} sudah ada", flush=True)
    for kunci, isi in pasangan.items():
        if kunci in garis:
            continue
        koordinat = minta_garis(*isi)
        if koordinat:
            garis[kunci] = koordinat
            if len(garis) % SIMPAN_SETIAP == 0:
                simpan(garis)
                print(f"  {len(garis)}/{len(pasangan)}", flush=True)
    simpan(garis)
    print(f"{len(garis)} dari {len(pasangan)} garis tersimpan, {LOKASI_HASIL.stat().st_size / 1024:.0f} KB", flush=True)
