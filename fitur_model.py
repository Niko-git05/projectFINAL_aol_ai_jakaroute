import csv
import gzip
import json
import math
from collections import defaultdict
from functools import lru_cache

import numpy as np
from scipy.spatial import cKDTree

import mesin_rute

FOLDER_NYATA = mesin_rute.FOLDER_DATA / "nyata"
PERIODE = {
    "night": (0, 6), "morning_peak": (6, 9), "morning_offpeak": (9, 12), "lunch_hours": (12, 14),
    "afternoon_offpeak": (14, 16), "evening_peak": (16, 19), "evening_offpeak": (19, 22), "late_night": (22, 24),
}
PERIODE_ACUAN = "night"
PERIODE_DIPELAJARI = [nama for nama in PERIODE if nama != PERIODE_ACUAN]
HARI_KERJA = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat")
HARI_AKHIR_PEKAN = ("Sabtu", "Minggu")
BATAS_FAKTOR_NYATA = (0.85, 4.0)
BATAS_FAKTOR_JAM = 4.0
KM_PER_LINTANG, KM_PER_BUJUR = 110.6, 110.5
JARAK_COCOK_KM = 0.04
JARAK_TERDEKAT_KM = 0.4
SELISIH_ARAH_COS = 0.7
CAKUPAN_MINIMUM = 0.5
LANGKAH_TITIK_KM = 0.1
LANGKAH_RUAS_KM = 0.03

FITUR_WAKTU = ["jam", "macet_kota", "lat", "lng", "jarak_pusat_km", "arah_masuk", "kecepatan_malam_kmj", "panjang_m"]
FITUR_KEPADATAN = ["jam", "jam_sin", "jam_cos", "arah_masuk", "jarak_pusat_km"]
LABEL_FITUR = {
    "jam": "Jam keberangkatan",
    "macet_kota": "Tingkat macet kota pada jam itu",
    "lat": "Lokasi utara–selatan",
    "lng": "Lokasi barat–timur",
    "jarak_pusat_km": "Jarak ke pusat Jakarta",
    "arah_masuk": "Arah menuju atau menjauhi pusat",
    "kecepatan_malam_kmj": "Kecepatan jalan saat lengang",
    "panjang_m": "Panjang ruas jalan",
    "jam_sin": "Jam (siklus sinus)",
    "jam_cos": "Jam (siklus kosinus)",
}


def baca_csv(nama):
    lokasi = FOLDER_NYATA / nama
    pembuka = gzip.open if nama.endswith(".gz") else open
    with pembuka(lokasi, "rt", encoding="utf-8-sig", newline="") as berkas:
        return list(csv.DictReader(berkas))


@lru_cache(maxsize=1)
def macet_kota_per_jam():
    jumlah = defaultdict(list)
    for baris in baca_csv("tomtom_jakarta_2025.csv"):
        if baris["cakupan"] == "metro":
            jumlah[(baris["hari"], int(baris["jam"]))].append(float(baris["kemacetan_persen"]))
    rata = lambda daftar_hari: [float(np.mean([jumlah[(hari, jam)] for hari in daftar_hari])) for jam in range(24)]
    return {"hari_kerja": rata(HARI_KERJA), "akhir_pekan": rata(HARI_AKHIR_PEKAN), "seminggu": rata(HARI_KERJA + HARI_AKHIR_PEKAN)}


def macet_kota_periode(periode):
    awal, akhir = PERIODE[periode]
    return float(np.mean(macet_kota_per_jam()["seminggu"][awal:akhir]))


def periode_dari_jam(jam):
    return next(nama for nama, (awal, akhir) in PERIODE.items() if awal <= jam % 24 < akhir)


def jarak_pusat(lat, lng):
    pusat = mesin_rute.muat_graf()["profil"]["pusat_kota"]
    return math.hypot((lat - pusat["lat"]) * KM_PER_LINTANG, (lng - pusat["lng"]) * KM_PER_BUJUR)


def nilai_arah_masuk(lat, lng, arah_radian):
    pusat = mesin_rute.muat_graf()["profil"]["pusat_kota"]
    ke_pusat = math.atan2((pusat["lng"] - lng) * KM_PER_BUJUR, (pusat["lat"] - lat) * KM_PER_LINTANG)
    return math.cos(arah_radian - ke_pusat)


def potong_garis(garis, langkah_km):
    titik = []
    for awal, akhir in zip(garis[:-1], garis[1:]):
        dy, dx = (akhir[0] - awal[0]) * KM_PER_LINTANG, (akhir[1] - awal[1]) * KM_PER_BUJUR
        panjang = math.hypot(dy, dx)
        jumlah = int(panjang // langkah_km) + 1
        for nomor in range(jumlah):
            bagian = (nomor + 0.5) / jumlah
            titik.append((awal[0] + (akhir[0] - awal[0]) * bagian, awal[1] + (akhir[1] - awal[1]) * bagian, math.atan2(dx, dy), panjang / jumlah))
    return [item for item in titik if item[3] > 0]


@lru_cache(maxsize=1)
def muat_ruas_here():
    ruas = {}
    for baris in baca_csv("here_ruas.csv.gz"):
        garis = [tuple(map(float, titik.split())) for titik in baris["garis_lat_lng"].split(";")]
        potongan = potong_garis(garis, LANGKAH_RUAS_KM)
        if not potongan:
            continue
        panjang = sum(item[3] for item in potongan)
        lat, lng, arah, _ = potongan[len(potongan) // 2]
        ruas[baris["nomor"]] = {"lat": lat, "lng": lng, "arah": arah, "panjang_m": panjang * 1000, "potongan": potongan, "kecepatan": {}, "variasi": {}}
    for baris in baca_csv("here_kecepatan.csv.gz"):
        data = ruas.get(baris["nomor"])
        if data:
            kecepatan = float(baris["kecepatan_kmj"])
            data["kecepatan"][baris["periode"]] = kecepatan
            data["variasi"][baris["periode"]] = float(baris["simpangan_kmj"]) / kecepatan
    return [data for data in ruas.values() if PERIODE_ACUAN in data["kecepatan"]]


def faktor_ruas(ruas, periode):
    if periode not in ruas["kecepatan"]:
        return None
    return min(BATAS_FAKTOR_NYATA[1], max(BATAS_FAKTOR_NYATA[0], ruas["kecepatan"][PERIODE_ACUAN] / ruas["kecepatan"][periode]))


def fitur_waktu(lat, lng, arah, kecepatan_malam, panjang_m, periode):
    awal, akhir = PERIODE[periode]
    return [(awal + akhir) / 2, macet_kota_periode(periode), lat, lng, jarak_pusat(lat, lng), nilai_arah_masuk(lat, lng, arah), kecepatan_malam, panjang_m]


def data_waktu_nyata():
    fitur, faktor, petak, periode_baris, kecepatan = [], [], [], [], []
    for ruas in muat_ruas_here():
        kode_petak = f"{int(ruas['lat'] * KM_PER_LINTANG // 2)}|{int(ruas['lng'] * KM_PER_BUJUR // 2)}"
        for periode in PERIODE_DIPELAJARI:
            nilai = faktor_ruas(ruas, periode)
            if nilai is None:
                continue
            fitur.append(fitur_waktu(ruas["lat"], ruas["lng"], ruas["arah"], ruas["kecepatan"][PERIODE_ACUAN], ruas["panjang_m"], periode))
            faktor.append(nilai)
            petak.append(kode_petak)
            periode_baris.append(periode)
            kecepatan.append(ruas["kecepatan"][PERIODE_ACUAN])
    return {"X": np.array(fitur), "y": np.array(faktor), "grup": np.array(petak), "periode": np.array(periode_baris), "menit_10km": 600 / np.array(kecepatan)}


def daftar_segmen_berarah():
    graf = mesin_rute.muat_graf()
    return [jalur for kode in graf["urutan_simpul"] for jalur in graf["tetangga"][kode] if jalur["line"] != mesin_rute.LINE_JALAN]


def segmen_lewat_jalan(jalur):
    return jalur["profil_kemacetan"] in mesin_rute.PROFIL_LIVE


@lru_cache(maxsize=1)
def muat_garis_jalan():
    return json.loads((mesin_rute.FOLDER_DATA / "garis_jalan.json").read_text(encoding="utf-8"))["garis"]


def titik_segmen(jalur):
    garis = muat_garis_jalan().get(f"{jalur['line']}|{jalur['asal']}|{jalur['tujuan']}")
    if garis is None:
        balik = muat_garis_jalan().get(f"{jalur['line']}|{jalur['tujuan']}|{jalur['asal']}")
        garis = balik[::-1] if balik else None
    if garis is None:
        simpul = mesin_rute.muat_graf()["simpul"]
        garis = [[simpul[kode]["lat"], simpul[kode]["lng"]] for kode in (jalur["asal"], jalur["tujuan"])]
    return potong_garis(garis, LANGKAH_TITIK_KM)


@lru_cache(maxsize=1)
def pohon_ruas():
    ruas = muat_ruas_here()
    posisi, pemilik = [], []
    for nomor, data in enumerate(ruas):
        for lat, lng, arah, _ in data["potongan"]:
            posisi.append((lat * KM_PER_LINTANG, lng * KM_PER_BUJUR))
            pemilik.append((nomor, arah))
    return cKDTree(posisi), pemilik


def ruas_di_titik(lat, lng, arah, radius_km):
    pohon, pemilik = pohon_ruas()
    ruas = muat_ruas_here()
    pusat = (lat * KM_PER_LINTANG, lng * KM_PER_BUJUR)
    calon = [(math.dist(pohon.data[indeks], pusat), pemilik[indeks][0]) for indeks in pohon.query_ball_point(pusat, radius_km) if math.cos(pemilik[indeks][1] - arah) > SELISIH_ARAH_COS]
    return ruas[min(calon)[1]] if calon else None


def ubah_ke_per_jam(faktor_periode):
    kota = macet_kota_per_jam()
    hasil = []
    for nama in ("hari_kerja", "akhir_pekan"):
        deret = []
        for jam in range(24):
            periode = periode_dari_jam(jam)
            if periode == PERIODE_ACUAN:
                deret.append(1.0)
                continue
            skala = kota[nama][jam] / max(1.0, macet_kota_periode(periode))
            deret.append(round(min(BATAS_FAKTOR_JAM, 1 + max(0.0, faktor_periode[periode] - 1) * skala), 4))
        hasil.append(deret)
    return hasil


def faktor_terukur_segmen(jalur):
    jumlah, total = defaultdict(lambda: [0.0, 0.0]), 0.0
    for lat, lng, arah, panjang in titik_segmen(jalur):
        total += panjang
        ruas = ruas_di_titik(lat, lng, arah, JARAK_COCOK_KM)
        for periode in PERIODE_DIPELAJARI if ruas else []:
            nilai = faktor_ruas(ruas, periode)
            if nilai is not None:
                jumlah[periode][0] += nilai * panjang
                jumlah[periode][1] += panjang
    cakupan = min((jumlah[periode][1] for periode in PERIODE_DIPELAJARI), default=0.0) / max(total, 1e-9)
    if cakupan < CAKUPAN_MINIMUM:
        return None, cakupan
    return {periode: jumlah[periode][0] / jumlah[periode][1] for periode in PERIODE_DIPELAJARI}, cakupan


def faktor_prediksi_segmen(jalur, model, kecepatan_cadangan):
    titik = []
    for lat, lng, arah, panjang in titik_segmen(jalur):
        ruas = ruas_di_titik(lat, lng, arah, JARAK_COCOK_KM) or ruas_di_titik(lat, lng, arah, JARAK_TERDEKAT_KM)
        kecepatan, panjang_ruas = (ruas["kecepatan"][PERIODE_ACUAN], ruas["panjang_m"]) if ruas else kecepatan_cadangan[jalur["profil_kemacetan"]]
        titik.append((lat, lng, arah, panjang, kecepatan, panjang_ruas))
    bobot = np.array([item[3] for item in titik])
    hasil = {}
    for periode in PERIODE_DIPELAJARI:
        X = np.array([fitur_waktu(lat, lng, arah, kecepatan, panjang_ruas, periode) for lat, lng, arah, _, kecepatan, panjang_ruas in titik])
        hasil[periode] = float(np.average(model.predict(X), weights=bobot))
    return hasil


def vektor_kepadatan(jam, arah_masuk, jarak_pusat_km):
    sudut = 2 * math.pi * (jam % 24) / 24
    return [jam % 24, math.sin(sudut), math.cos(sudut), arah_masuk, jarak_pusat_km]


def baca_pengamatan_bus():
    baris_csv = (FOLDER_NYATA / "bus_transjakarta_2026.csv").read_text(encoding="utf-8-sig").splitlines()[2:]
    hasil = []
    for baris in baris_csv:
        kolom = [isi.strip() for isi in baris.split(";")]
        try:
            jam, menit = kolom[10].split(":")[:2]
            hasil.append({"halte": kolom[1].lower(), "rute": kolom[2].upper(), "jam": int(jam) + int(menit) / 60, "kepadatan": float(kolom[5].replace(",", "."))})
        except (ValueError, IndexError):
            continue
    return hasil


def data_kepadatan_nyata():
    graf = mesin_rute.muat_graf()
    fitur, nilai, grup, sumber = [], [], [], []
    for baris in baca_csv("keterisian_krl.csv"):
        asal, tujuan = graf["simpul"][baris["asal"]], graf["simpul"][baris["tujuan"]]
        masuk = 1.0 if tujuan["jarak_pusat_km"] < asal["jarak_pusat_km"] else -1.0
        fitur.append(vektor_kepadatan(int(baris["jam_mulai"]) + 0.5, masuk, (asal["jarak_pusat_km"] + tujuan["jarak_pusat_km"]) / 2))
        nilai.append(min(mesin_rute.BATAS_KEPADATAN, float(baris["keterisian_persen"]) / 100))
        grup.append("|".join(sorted((baris["asal"], baris["tujuan"]))))
        sumber.append(f"krl_{baris['lintas']}")
    for pengamatan in baca_pengamatan_bus():
        fitur.append(vektor_kepadatan(pengamatan["jam"], 0.0, 0.0))
        nilai.append(min(mesin_rute.BATAS_KEPADATAN, pengamatan["kepadatan"]))
        grup.append(pengamatan["halte"])
        sumber.append("bus")
    return {"X": np.array(fitur), "y": np.array(nilai), "grup": np.array(grup), "sumber": np.array(sumber)}


def kelas_level(nilai):
    batas = [batas for batas, _ in mesin_rute.BATAS_LEVEL_KEPADATAN[:-1]]
    return np.digitize(np.asarray(nilai), batas)


def nama_level():
    return [label for _, label in mesin_rute.BATAS_LEVEL_KEPADATAN]
