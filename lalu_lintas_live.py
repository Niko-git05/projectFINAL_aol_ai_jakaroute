import json
import os
import statistics
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import kalender
import mesin_rute

NAMA_VARIABEL_KUNCI = "TOMTOM_API_KEY"
ALAMAT_TOMTOM = "https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json"
UMUR_CACHE_DETIK = 15 * 60
BATAS_WAKTU_PERMINTAAN_DETIK = 4.0
JUMLAH_PEKERJA = 8
BATAS_FAKTOR = (1.0, 4.0)
ZONA_WIB = timezone(timedelta(hours=7))
SELISIH_MAKSIMUM_SEKARANG_JAM = 0.75

_KUNCI_CACHE = threading.Lock()
_CACHE = {"data": None, "waktu": 0.0, "gagal_terakhir": 0.0}


def kunci_api():
    return os.environ.get(NAMA_VARIABEL_KUNCI, "").strip()


def tersedia():
    return bool(kunci_api())


def waktu_sekarang_wib():
    return datetime.now(ZONA_WIB)


def jam_sekarang_wib():
    sekarang = waktu_sekarang_wib()
    return sekarang.hour + sekarang.minute / 60


def akhir_pekan_sekarang():
    return kalender.pola_akhir_pekan(waktu_sekarang_wib().date())


def berangkat_sekarang(jam, akhir_pekan):
    selisih = abs((jam - jam_sekarang_wib() + 12) % 24 - 12)
    return selisih <= SELISIH_MAKSIMUM_SEKARANG_JAM and bool(akhir_pekan) == akhir_pekan_sekarang()


def titik_sampel_koridor():
    graf = mesin_rute.muat_graf_dasar()
    jalur_per_line = {}
    for jalur in graf["jalur"]:
        data_line = graf["line"][jalur["line"]]
        if data_line.get("profil_kemacetan", data_line["moda"]) in mesin_rute.PROFIL_LIVE:
            jalur_per_line.setdefault(jalur["line"], []).append(jalur)
    titik = {}
    for kode_line, daftar in jalur_per_line.items():
        tengah = daftar[len(daftar) // 2]
        asal = graf["simpul"][tengah["asal"]]
        tujuan = graf["simpul"][tengah["tujuan"]]
        titik[kode_line] = ((asal["lat"] + tujuan["lat"]) / 2, (asal["lng"] + tujuan["lng"]) / 2)
    return titik


def ambil_aliran(lat, lng, kunci):
    parameter = urllib.parse.urlencode({"point": f"{lat:.6f},{lng:.6f}", "unit": "KMPH", "key": kunci})
    permintaan = urllib.request.Request(f"{ALAMAT_TOMTOM}?{parameter}", headers={"User-Agent": "JakaRoute/1.0 (proyek edukasi)"})
    with urllib.request.urlopen(permintaan, timeout=BATAS_WAKTU_PERMINTAAN_DETIK) as respons:
        data = json.loads(respons.read().decode("utf-8"))["flowSegmentData"]
    if data.get("roadClosure"):
        return BATAS_FAKTOR[1]
    waktu_sekarang = float(data.get("currentTravelTime") or 0)
    waktu_lancar = float(data.get("freeFlowTravelTime") or 0)
    if waktu_sekarang > 0 and waktu_lancar > 0:
        faktor = waktu_sekarang / waktu_lancar
    else:
        faktor = float(data["freeFlowSpeed"]) / max(1.0, float(data["currentSpeed"]))
    return min(BATAS_FAKTOR[1], max(BATAS_FAKTOR[0], faktor))


def muat_data_live(paksa=False, pengambil=ambil_aliran):
    kunci = kunci_api()
    if not kunci:
        return None
    with _KUNCI_CACHE:
        sekarang = time.time()
        if not paksa and _CACHE["data"] and sekarang - _CACHE["waktu"] < UMUR_CACHE_DETIK:
            return _CACHE["data"]
        if not paksa and sekarang - _CACHE["gagal_terakhir"] < 60:
            return _CACHE["data"]
        titik = titik_sampel_koridor()
        faktor = {}
        with ThreadPoolExecutor(max_workers=JUMLAH_PEKERJA) as pelaksana:
            hasil = {kode: pelaksana.submit(pengambil, lat, lng, kunci) for kode, (lat, lng) in titik.items()}
            for kode, tugas in hasil.items():
                try:
                    faktor[kode] = round(tugas.result(), 3)
                except Exception:
                    continue
        if not faktor:
            _CACHE["gagal_terakhir"] = sekarang
            return _CACHE["data"]
        data = {
            "sumber": "TomTom Traffic Flow",
            "diperbarui": waktu_sekarang_wib().strftime("%H:%M"),
            "faktor": faktor,
            "faktor_jalan_raya": round(statistics.median(faktor.values()), 3),
            "jumlah_titik_diminta": len(titik),
        }
        _CACHE.update({"data": data, "waktu": sekarang})
        return data


def status_live():
    data = _CACHE["data"]
    return {
        "dikonfigurasi": tersedia(),
        "sumber": "TomTom Traffic Flow",
        "diperbarui": data["diperbarui"] if data else None,
        "jumlah_koridor": len(data["faktor"]) if data else 0,
        "umur_cache_menit": UMUR_CACHE_DETIK // 60,
    }
