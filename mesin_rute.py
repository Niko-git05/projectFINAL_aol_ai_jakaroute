import heapq
import itertools
import json
import math
import random
import time
from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

import jadwal

FOLDER_PROYEK = Path(__file__).resolve().parent
FOLDER_DATA = FOLDER_PROYEK / "data"
FOLDER_MODEL = FOLDER_PROYEK / "model"

RADIUS_BUMI_KM = 6371.0088
PENALTI_TRANSIT_MENIT = 10.0
PENALTI_TANGGA_PER_TINGKAT = 12.0
PENALTI_PERON_PADAT_MENIT = 12.0
AMBANG_KEPADATAN_NYAMAN = 0.35
PENGALI_PENALTI_KEPADATAN = 1.2
AMBANG_TERTINGGAL_KERETA = 0.8
BATAS_KEPADATAN = 0.99
BATAS_TITIK_SINGGAH = 6
BATAS_LOG_ITERASI = 400
TARIF_JAKLINGKO_MAKSIMUM = 10000
OPERATOR_JAKLINGKO = ("MRT", "TJ", "LRT_JAKARTA")
LINE_JALAN = "JALAN"
AMBANG_KEPUTUSAN_BAWAAN = 3.0
JUMLAH_HARI_KEYAKINAN = 60
SIMPANGAN_KEMACETAN = {"TOL": 0.22, "TJ": 0.22, "KRL": 0.06, "MRT": 0.04, "LRT": 0.05, "JALAN": 0.05}
PELUANG_GANGGUAN = {"KRL": 0.05, "MRT": 0.02, "LRT": 0.02, "TJ": 0.04, "TOL": 0.05, "JALAN": 0.0}
SIMPANGAN_KEPADATAN = 0.15
JUMLAH_SLOT_PREDIKSI = 48
BATAS_LEVEL_KEPADATAN = ((0.50, "Sepi"), (0.75, "Sedang"), (2.0, "Padat"))
_STATUS_PREDIKSI_ML = {"aktif": True}
_GRAF_KONTEKS = ContextVar("graf_konteks", default=None)
_LALU_LINTAS_LIVE = ContextVar("lalu_lintas_live", default=None)
_JARAK_JALAN = ContextVar("jarak_jalan", default=None)
_PAKAI_JADWAL = ContextVar("pakai_jadwal", default=False)
LINE_OJEK = "OJEK"
BALIK_ARAH = "BALIK_ARAH"
MODA_TANPA_NAIK = (LINE_JALAN, LINE_OJEK)
PREFIKS_LOKASI = "lokasi:"
PREFIKS_OSM = "osm:"
BATAS_JALAN_KAKI_AKSES_KM = 1.2
FAKTOR_JALAN_KAKI = 1.3
KECEPATAN_JALAN_KAKI_KMJ = 4.5
FAKTOR_JALAN_OJEK = 1.6
KECEPATAN_OJEK_KMJ = 24.0
BATAS_OJEK_LANGSUNG_KM = 5.0
PORSI_OJEK_KE_STASIUN = 0.5
RADIUS_AKSES_KM = 10.0
JUMLAH_AKSES_TERDEKAT = 3
PROFIL_JALAN_RAYA = "TJ"
PROFIL_LIVE = ("TJ", "TOL")
TARIF_OJEK_MINIMUM = 11000
TARIF_OJEK_PER_KM = 2700
JARAK_TARIF_MINIMUM_OJEK_KM = 4.0
PENGALI_PENALTI_ALTERNATIF = 1.6
PENGALI_OJEK_ANGKUTAN_UMUM = 2.0
JUMLAH_PERCOBAAN_ALTERNATIF = 5
BATAS_LABEL_RUTE = 2
BATAS_WAKTU_ALTERNATIF = 1.5
DATA_LINE_AKSES = {
    LINE_OJEK: {"nama": "Ojek online", "moda": "OJEK", "warna": "#00880f", "faktor_kepadatan": 0.0, "headway_menit": {"sibuk": 8, "normal": 8, "malam": 10}, "profil_kemacetan": PROFIL_JALAN_RAYA},
}

PRESET_PRIORITAS = {
    "seimbang": {"label": "Seimbang", "pilihan": "Seimbang", "alfa": 1.0, "beta": 1.0, "gamma": 1.0, "keterangan": "Waktu, kenyamanan, dan jumlah pindah kendaraan sama penting."},
    "tercepat": {"label": "Tercepat", "pilihan": "Paling cepat sampai", "alfa": 1.6, "beta": 0.3, "gamma": 0.5, "keterangan": "Sampai secepat mungkin, walau kendaraannya mungkin lebih ramai."},
    "paling_sepi": {"label": "Paling sepi", "pilihan": "Paling sepi, tidak berdesakan", "alfa": 0.8, "beta": 2.5, "gamma": 0.8, "keterangan": "Pilih kereta/bus dan peron yang tidak berdesakan, walau sedikit lebih lama."},
    "minim_transit": {"label": "Sedikit transit", "pilihan": "Paling sedikit pindah kendaraan", "alfa": 0.8, "beta": 0.8, "gamma": 3.0, "keterangan": "Pindah kendaraan sesedikit mungkin."},
}

ALIAS_PRIORITAS = {"terlengang": "paling_sepi"}

JAM_PRESET = [
    {"jam": 7.5, "label": "07:30 Pagi · Jam Sibuk"},
    {"jam": 12.0, "label": "12:00 Siang · Normal"},
    {"jam": 17.5, "label": "17:30 Sore · Jam Sibuk"},
    {"jam": 21.0, "label": "21:00 Malam · Sepi"},
]

SKENARIO_EVALUASI = [
    {"kode": "S01", "asal": "bogor", "tujuan": "blok_m_mrt", "jam": 7.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Bus tol vs rel saat jam sibuk pagi"},
    {"kode": "S02", "asal": "bekasi", "tujuan": "blok_m_mrt", "jam": 7.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Pekerja dari Bekasi ke Jakarta Selatan"},
    {"kode": "S03", "asal": "depok", "tujuan": "tanah_abang", "jam": 7.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Mengurangi transit"},
    {"kode": "S04", "asal": "tebet", "tujuan": "sudirman", "jam": 7.5, "prioritas": "paling_sepi", "ramah_disabilitas": False, "fokus": "Menghindari Manggarai (prioritas kenyamanan)"},
    {"kode": "S05", "asal": "bogor", "tujuan": "blok_m_mrt", "jam": 12.0, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Rute S01 pada jam normal"},
    {"kode": "S06", "asal": "depok", "tujuan": "jakarta_kota", "jam": 12.0, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Rute langsung satu lin"},
    {"kode": "S07", "asal": "jatinegara", "tujuan": "harmoni_tj", "jam": 17.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Jakarta Timur ke pusat kota saat jam pulang"},
    {"kode": "S08", "asal": "blok_m_mrt", "tujuan": "bekasi", "jam": 17.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Pulang kerja ke Bekasi"},
    {"kode": "S09", "asal": "pasar_senen", "tujuan": "sudirman", "jam": 17.5, "prioritas": "seimbang", "ramah_disabilitas": True, "fokus": "Mode ramah disabilitas"},
    {"kode": "S10", "asal": "bogor", "tujuan": "blok_m_mrt", "jam": 21.0, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Rute S01 pada malam hari"},
    {"kode": "S11", "asal": "serpong", "tujuan": "bundaran_hi_mrt", "jam": 7.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Tangerang Selatan ke pusat Jakarta"},
    {"kode": "S12", "asal": "cibinong", "tujuan": "dukuh_atas_mrt", "jam": 7.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Kabupaten Bogor (cabang Nambo)"},
    {"kode": "S13", "asal": "kuningan_lrt", "tujuan": "cikarang", "jam": 17.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Pulang kerja ke Kabupaten Bekasi"},
    {"kode": "S14", "asal": "tangerang", "tujuan": "harmoni_tj", "jam": 7.5, "prioritas": "seimbang", "ramah_disabilitas": False, "fokus": "Kota Tangerang ke Jakarta Pusat"},
    {"kode": "S15", "asal": "tanjung_priok", "tujuan": "lebak_bulus", "jam": 12.0, "prioritas": "seimbang", "ramah_disabilitas": False, "akhir_pekan": True, "fokus": "Jakarta Utara ke Selatan saat akhir pekan"},
]

NAMA_MODA = {"KRL": "KRL Commuter Line", "MRT": "MRT Jakarta", "LRT": "LRT Jabodebek & LRT Jakarta", "TJ": "TransJakarta & Transjabodetabek", "JALAN": "Jalan kaki"}


def hitung_jarak_haversine_km(lat_1, lng_1, lat_2, lng_2):
    phi_1 = math.radians(lat_1)
    phi_2 = math.radians(lat_2)
    delta_phi = math.radians(lat_2 - lat_1)
    delta_lambda = math.radians(lng_2 - lng_1)
    nilai_a = math.sin(delta_phi / 2) ** 2 + math.cos(phi_1) * math.cos(phi_2) * math.sin(delta_lambda / 2) ** 2
    return 2 * RADIUS_BUMI_KM * math.asin(math.sqrt(nilai_a))


def format_durasi(menit):
    total = int(round(max(0.0, float(menit))))
    jam, sisa = divmod(total, 60)
    if jam == 0:
        return f"{sisa} menit"
    if sisa == 0:
        return f"{jam} jam"
    return f"{jam} jam {sisa} menit"


def level_kepadatan(nilai):
    for batas, label in BATAS_LEVEL_KEPADATAN:
        if nilai < batas:
            return label
    return BATAS_LEVEL_KEPADATAN[-1][1]


def format_jam(jam):
    total_menit = int(round((jam % 24) * 60)) % (24 * 60)
    return f"{total_menit // 60:02d}:{total_menit % 60:02d}"


def format_menit(menit):
    return format_jam(menit / 60)


def baca_json(nama_file):
    return json.loads((FOLDER_DATA / nama_file).read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def muat_graf_dasar():
    daftar_simpul = baca_json("simpul.json")["simpul"]
    data_jalur = baca_json("jalur.json")
    profil = baca_json("profil_kepadatan.json")
    peta_simpul = {simpul["id"]: simpul for simpul in daftar_simpul}
    pusat = profil["pusat_kota"]
    for simpul in daftar_simpul:
        simpul["jarak_pusat_km"] = hitung_jarak_haversine_km(simpul["lat"], simpul["lng"], pusat["lat"], pusat["lng"])
    tetangga = {kode: [] for kode in peta_simpul}
    kecepatan_tertinggi = 0.0
    for jalur in data_jalur["jalur"]:
        kecepatan_tertinggi = max(kecepatan_tertinggi, jalur["jarak_km"] / (jalur["waktu_dasar_menit"] / 60))
        for asal, tujuan in ((jalur["asal"], jalur["tujuan"]), (jalur["tujuan"], jalur["asal"])):
            tetangga[asal].append({
                "asal": asal,
                "tujuan": tujuan,
                "line": jalur["line"],
                "moda": jalur["moda"],
                "jarak_km": jalur["jarak_km"],
                "waktu_dasar_menit": jalur["waktu_dasar_menit"],
                "tingkat_tangga": jalur["tingkat_tangga"],
                "profil_kemacetan": data_jalur["line"][jalur["line"]].get("profil_kemacetan", jalur["moda"]),
                "arah_masuk_kota": peta_simpul[tujuan]["jarak_pusat_km"] < peta_simpul[asal]["jarak_pusat_km"],
            })
    return {
        "simpul": peta_simpul,
        "urutan_simpul": [simpul["id"] for simpul in daftar_simpul],
        "line": data_jalur["line"],
        "tarif": data_jalur["tarif"],
        "jalur": data_jalur["jalur"],
        "tetangga": tetangga,
        "profil": profil,
        "kecepatan_maksimum_kmj": kecepatan_tertinggi,
    }


def muat_graf():
    return _GRAF_KONTEKS.get() or muat_graf_dasar()


def adalah_titik_tempat(kode):
    return isinstance(kode, str) and (kode.startswith(PREFIKS_LOKASI) or kode.startswith(PREFIKS_OSM))


@lru_cache(maxsize=1)
def muat_lokasi_populer():
    lokasi = FOLDER_DATA / "lokasi_populer.json"
    if not lokasi.exists():
        return {}
    return {item["id"]: item for item in json.loads(lokasi.read_text(encoding="utf-8"))["lokasi"]}


@lru_cache(maxsize=1)
def muat_garis_jaringan():
    garis = {}
    for nama in ("garis_jalan.json", "garis_rel.json"):
        lokasi = FOLDER_DATA / nama
        if lokasi.exists():
            garis.update(json.loads(lokasi.read_text(encoding="utf-8"))["garis"])
    return garis


def koordinat_jalur(jalur, asal, tujuan):
    garis = muat_garis_jaringan()
    if jalur["moda"] in ("TJ", "JALAN", "KRL", "MRT", "LRT"):
        searah = garis.get(f"{jalur['line']}|{jalur['asal']}|{jalur['tujuan']}")
        berlawanan = garis.get(f"{jalur['line']}|{jalur['tujuan']}|{jalur['asal']}")
        if searah or berlawanan:
            return searah or berlawanan[::-1]
    return [[asal["lat"], asal["lng"]], [tujuan["lat"], tujuan["lng"]]]


def di_dalam_jabodetabek(lat, lng):
    return -6.9 <= lat <= -5.8 and 106.2 <= lng <= 107.4


def kode_osm(lat, lng, nama):
    return f"{PREFIKS_OSM}{float(lat):.6f},{float(lng):.6f}:{nama}"


def urai_titik_tempat(kode):
    if kode.startswith(PREFIKS_LOKASI):
        data = muat_lokasi_populer().get(kode[len(PREFIKS_LOKASI):])
        if not data:
            raise ValueError(f"Lokasi '{kode}' tidak ditemukan")
        return {"id": kode, "nama": data["nama"], "lat": data["lat"], "lng": data["lng"], "kota": data["kota"], "kategori": data["kategori"]}
    isi = kode[len(PREFIKS_OSM):]
    koordinat, _, nama = isi.partition(":")
    try:
        lat_teks, lng_teks = koordinat.split(",")
        lat, lng = float(lat_teks), float(lng_teks)
    except ValueError:
        raise ValueError(f"Koordinat '{kode}' tidak valid") from None
    if not di_dalam_jabodetabek(lat, lng):
        raise ValueError("Lokasi berada di luar wilayah Jabodetabek")
    return {"id": kode, "nama": nama.strip()[:120] or f"Titik {lat:.4f}, {lng:.4f}", "lat": lat, "lng": lng, "kota": "", "kategori": "osm"}


def info_titik(kode):
    graf = muat_graf()
    if kode in graf["simpul"]:
        simpul = graf["simpul"][kode]
        return {"kode": kode, "nama": simpul["nama"], "lat": simpul["lat"], "lng": simpul["lng"], "jenis": "tempat" if simpul.get("virtual") else "simpul"}
    if adalah_titik_tempat(kode):
        data = urai_titik_tempat(kode)
        return {"kode": kode, "nama": data["nama"], "lat": data["lat"], "lng": data["lng"], "jenis": "tempat"}
    raise ValueError(f"Simpul '{kode}' tidak ditemukan")


def validasi_titik(kode):
    if adalah_titik_tempat(kode):
        urai_titik_tempat(kode)
    else:
        validasi_simpul(kode)


def buat_simpul_virtual(data, pusat):
    return {
        "id": data["id"], "nama": data["nama"], "moda": "TEMPAT", "lat": data["lat"], "lng": data["lng"],
        "wilayah": data["kota"], "kota": data["kota"], "kategori": data["kategori"], "faktor_hub": 1.0,
        "ramah_disabilitas": True, "waktu_transfer_internal_menit": 0.0, "tingkat_tangga_internal": 0,
        "jarak_pusat_km": hitung_jarak_haversine_km(data["lat"], data["lng"], pusat["lat"], pusat["lng"]), "virtual": True,
    }


def pilih_simpul_akses(lat, lng, graf):
    jarak = []
    for kode in graf["urutan_simpul"]:
        simpul = graf["simpul"][kode]
        jarak.append((hitung_jarak_haversine_km(lat, lng, simpul["lat"], simpul["lng"]), kode, simpul["moda"]))
    jarak.sort()
    dalam_radius = [item for item in jarak if item[0] <= RADIUS_AKSES_KM] or jarak[:2]
    terpilih = {kode: km for km, kode, _ in dalam_radius[:JUMLAH_AKSES_TERDEKAT]}
    for moda in ("KRL", "MRT", "LRT", "TJ"):
        terdekat = next((item for item in dalam_radius if item[2] == moda), None)
        if terdekat:
            terpilih.setdefault(terdekat[1], terdekat[0])
    for km, kode, _ in dalam_radius:
        if km <= BATAS_JALAN_KAKI_AKSES_KM:
            terpilih.setdefault(kode, km)
    return terpilih


def buat_jalur_akses(asal, tujuan, jarak_garis_km, arah_masuk_kota):
    if jarak_garis_km <= BATAS_JALAN_KAKI_AKSES_KM:
        jarak = max(0.05, jarak_garis_km * FAKTOR_JALAN_KAKI)
        line, moda, kecepatan = LINE_JALAN, "JALAN", KECEPATAN_JALAN_KAKI_KMJ
    else:
        jarak_nyata = (_JARAK_JALAN.get() or {}).get((asal, tujuan))
        jarak = max(jarak_garis_km, jarak_nyata) if jarak_nyata else jarak_garis_km * FAKTOR_JALAN_OJEK
        line, moda, kecepatan = LINE_OJEK, "OJEK", KECEPATAN_OJEK_KMJ
    return {
        "asal": asal, "tujuan": tujuan, "line": line, "moda": moda,
        "jarak_km": round(jarak, 3), "waktu_dasar_menit": round(jarak / kecepatan * 60, 3), "tingkat_tangga": 0,
        "profil_kemacetan": PROFIL_JALAN_RAYA if line == LINE_OJEK else "JALAN", "arah_masuk_kota": arah_masuk_kota, "akses": True,
    }


def saring_akses(akses, jarak_perjalanan_km):
    terdekat = min(akses.values())
    batas = max(BATAS_JALAN_KAKI_AKSES_KM, terdekat, jarak_perjalanan_km * PORSI_OJEK_KE_STASIUN)
    return {kode: km for kode, km in akses.items() if km <= batas}


def tambah_akses_langsung(graf, asal, tujuan, akses_asal, akses_tujuan):
    if asal == tujuan or asal not in graf["simpul"] or tujuan not in graf["simpul"] or tujuan in akses_asal or asal in akses_tujuan:
        return
    awal, akhir = graf["simpul"][asal], graf["simpul"][tujuan]
    km = hitung_jarak_haversine_km(awal["lat"], awal["lng"], akhir["lat"], akhir["lng"])
    jarak_ke_stasiun = min(akses_asal.values(), default=0.0) + min(akses_tujuan.values(), default=0.0)
    if km <= BATAS_OJEK_LANGSUNG_KM or km <= jarak_ke_stasiun:
        graf["tetangga"][asal] = graf["tetangga"][asal] + [buat_jalur_akses(asal, tujuan, km, akhir["jarak_pusat_km"] < awal["jarak_pusat_km"])]


def rute_memuat_tempat(graf, asal, tujuan):
    return any(graf["simpul"][kode].get("virtual") for kode in (asal, tujuan))


def langkah_sia_sia(jalur, tujuan, di_titik_awal, sudah_naik):
    if di_titik_awal or sudah_naik or naik_kendaraan(jalur):
        return False
    return jalur["line"] == LINE_OJEK or jalur["tujuan"] == tujuan


@contextmanager
def graf_dengan_titik(asal, tujuan):
    tempat = [kode for kode in (asal, tujuan) if adalah_titik_tempat(kode)]
    if not tempat:
        token = _GRAF_KONTEKS.set(None)
        try:
            yield muat_graf_dasar()
        finally:
            _GRAF_KONTEKS.reset(token)
        return
    dasar = muat_graf_dasar()
    pusat = dasar["profil"]["pusat_kota"]
    graf = {**dasar, "simpul": dict(dasar["simpul"]), "tetangga": dict(dasar["tetangga"]), "line": {**dasar["line"], **DATA_LINE_AKSES}}
    akses_asal = {}
    akses_tujuan = {}
    awal, akhir = info_titik(asal), info_titik(tujuan)
    jarak_perjalanan = hitung_jarak_haversine_km(awal["lat"], awal["lng"], akhir["lat"], akhir["lng"])
    if adalah_titik_tempat(asal):
        data = urai_titik_tempat(asal)
        virtual = buat_simpul_virtual(data, pusat)
        graf["simpul"][asal] = virtual
        akses_asal = saring_akses(pilih_simpul_akses(data["lat"], data["lng"], dasar), jarak_perjalanan)
        graf["tetangga"][asal] = [
            buat_jalur_akses(asal, kode, km, graf["simpul"][kode]["jarak_pusat_km"] < virtual["jarak_pusat_km"])
            for kode, km in akses_asal.items()
        ]
    if adalah_titik_tempat(tujuan):
        data = urai_titik_tempat(tujuan)
        virtual = buat_simpul_virtual(data, pusat)
        graf["simpul"][tujuan] = virtual
        graf["tetangga"].setdefault(tujuan, [])
        akses_tujuan = saring_akses(pilih_simpul_akses(data["lat"], data["lng"], dasar), jarak_perjalanan)
        for kode, km in akses_tujuan.items():
            graf["tetangga"][kode] = graf["tetangga"][kode] + [buat_jalur_akses(kode, tujuan, km, virtual["jarak_pusat_km"] < graf["simpul"][kode]["jarak_pusat_km"])]
    tambah_akses_langsung(graf, asal, tujuan, akses_asal, akses_tujuan)
    token = _GRAF_KONTEKS.set(graf)
    try:
        yield graf
    finally:
        _GRAF_KONTEKS.reset(token)


@contextmanager
def pakai_lalu_lintas_live(data_live):
    token = _LALU_LINTAS_LIVE.set(data_live)
    try:
        yield
    finally:
        _LALU_LINTAS_LIVE.reset(token)


@contextmanager
def pakai_jarak_jalan(jarak_jalan):
    token = _JARAK_JALAN.set(jarak_jalan)
    try:
        yield
    finally:
        _JARAK_JALAN.reset(token)


def info_lalu_lintas_live():
    data = _LALU_LINTAS_LIVE.get()
    if not data:
        return {"aktif": False}
    return {"aktif": True, "sumber": data.get("sumber"), "diperbarui": data.get("diperbarui"), "jumlah_koridor": len(data.get("faktor", {}))}


def naik_kendaraan(jalur):
    return jalur["line"] not in MODA_TANPA_NAIK


def interpolasi_kurva(kurva, jam):
    jam = jam % 24
    indeks = int(math.floor(jam))
    pecahan = jam - indeks
    return kurva[indeks] * (1 - pecahan) + kurva[(indeks + 1) % 24] * pecahan


def kunci_profil(nama, akhir_pekan):
    return f"{nama}_akhir_pekan" if akhir_pekan else nama


def ambil_headway(kode_line, jam, akhir_pekan=False):
    graf = muat_graf()
    kategori = graf["profil"][kunci_profil("kategori_headway_per_jam", akhir_pekan)][int(math.floor(jam % 24))]
    info = graf["line"][kode_line]
    return float(info.get(kunci_profil("headway_menit", akhir_pekan), info["headway_menit"])[kategori])


def ambil_faktor_kemacetan(moda, jam, akhir_pekan=False):
    return max(1.0, interpolasi_kurva(muat_graf()["profil"][kunci_profil("faktor_kemacetan_moda", akhir_pekan)][moda], jam))


@lru_cache(maxsize=1)
def muat_kemacetan_terukur():
    return baca_json("kemacetan_terukur.json")["segmen"]


def ambil_faktor_jalur(jalur, jam, akhir_pekan=False):
    terukur = muat_kemacetan_terukur().get(kunci_segmen(jalur))
    if terukur:
        return max(1.0, interpolasi_kurva(terukur[1 if akhir_pekan else 0], jam))
    return ambil_faktor_kemacetan(jalur["profil_kemacetan"], jam, akhir_pekan)


def interpolasi_posisi(titik, jarak):
    if jarak <= titik[0][0]:
        return titik[0][1]
    for (jarak_awal, nilai_awal), (jarak_akhir, nilai_akhir) in zip(titik[:-1], titik[1:]):
        if jarak <= jarak_akhir:
            return nilai_awal + (nilai_akhir - nilai_awal) * (jarak - jarak_awal) / (jarak_akhir - jarak_awal)
    return titik[-1][1]


def ambil_kurva_kepadatan(moda, line_jakarta, akhir_pekan):
    return muat_graf()["profil"][kunci_profil("kurva_kepadatan_moda", akhir_pekan)]["LRT_JAKARTA" if line_jakarta else moda]


def hitung_kepadatan_simpul(kode_simpul, jam, akhir_pekan=False):
    graf = muat_graf()
    simpul = graf["simpul"][kode_simpul]
    kurva = ambil_kurva_kepadatan(simpul["moda"], kode_simpul.endswith("_lrtj"), akhir_pekan)
    return min(BATAS_KEPADATAN, interpolasi_kurva(kurva, jam) * simpul["faktor_hub"])


def hitung_kepadatan_jalur(jalur, jam, akhir_pekan=False):
    graf = muat_graf()
    if jalur["moda"] == "KRL":
        terukur = graf["profil"]["keterisian_krl"]
        kurva = terukur["akhir_pekan" if akhir_pekan else "masuk" if jalur["arah_masuk_kota"] else "keluar"]
        jarak = (graf["simpul"][jalur["asal"]]["jarak_pusat_km"] + graf["simpul"][jalur["tujuan"]]["jarak_pusat_km"]) / 2
        return min(BATAS_KEPADATAN, interpolasi_kurva(kurva, jam) * interpolasi_posisi(terukur["posisi"], jarak))
    return min(BATAS_KEPADATAN, interpolasi_kurva(ambil_kurva_kepadatan(jalur["moda"], jalur["line"] == "LRT_JAKARTA", akhir_pekan), jam))


def kunci_segmen(jalur):
    return f"{jalur['line']}|{jalur['asal']}|{jalur['tujuan']}"


@lru_cache(maxsize=1)
def muat_prediksi_ml():
    lokasi = FOLDER_MODEL / "prediksi_segmen.json"
    if not lokasi.exists():
        return None
    with lokasi.open(encoding="utf-8") as berkas:
        return json.load(berkas)


def aktifkan_prediksi_ml(aktif=True):
    _STATUS_PREDIKSI_ML["aktif"] = bool(aktif)


def prediksi_ml_tersedia():
    return _STATUS_PREDIKSI_ML["aktif"] and muat_prediksi_ml() is not None


def interpolasi_slot(deret, jam):
    posisi = (jam % 24) * len(deret) / 24
    indeks = int(math.floor(posisi))
    pecahan = posisi - indeks
    return deret[indeks % len(deret)] * (1 - pecahan) + deret[(indeks + 1) % len(deret)] * pecahan


@contextmanager
def pakai_jadwal(aktif=True):
    penanda = _PAKAI_JADWAL.set(bool(aktif))
    try:
        yield
    finally:
        _PAKAI_JADWAL.reset(penanda)


def faktor_live_untuk(jalur):
    data = _LALU_LINTAS_LIVE.get()
    if not data:
        return None
    if jalur["line"] == LINE_OJEK:
        return data.get("faktor_jalan_raya")
    if jalur["profil_kemacetan"] in PROFIL_LIVE:
        return data.get("faktor", {}).get(jalur["line"])
    return None


def perkiraan_segmen(jalur, jam, akhir_pekan=False):
    if jalur["line"] == LINE_OJEK:
        live = faktor_live_untuk(jalur)
        if live:
            return {"faktor": max(1.0, live), "kepadatan": 0.0, "sumber": "live"}
        return {"faktor": ambil_faktor_kemacetan(PROFIL_JALAN_RAYA, jam, akhir_pekan), "kepadatan": 0.0, "sumber": "profil"}
    prediksi = muat_prediksi_ml() if _STATUS_PREDIKSI_ML["aktif"] else None
    data = prediksi["segmen"].get(kunci_segmen(jalur)) if prediksi else None
    if data:
        indeks_hari = 1 if akhir_pekan else 0
        faktor = interpolasi_slot(data["faktor"][indeks_hari], jam)
        kepadatan = interpolasi_slot(data["kepadatan"][indeks_hari], jam)
        live = faktor_live_untuk(jalur)
        if live:
            return {"faktor": max(1.0, live), "kepadatan": min(BATAS_KEPADATAN, max(0.0, kepadatan)), "sumber": "live"}
        return {"faktor": max(1.0, faktor), "kepadatan": min(BATAS_KEPADATAN, max(0.0, kepadatan)), "sumber": "ml"}
    live = faktor_live_untuk(jalur)
    if live:
        return {"faktor": max(1.0, live), "kepadatan": hitung_kepadatan_jalur(jalur, jam, akhir_pekan), "sumber": "live"}
    return {
        "faktor": ambil_faktor_jalur(jalur, jam, akhir_pekan),
        "kepadatan": hitung_kepadatan_jalur(jalur, jam, akhir_pekan),
        "sumber": "profil",
    }


def buat_bobot(prioritas="seimbang", alfa=None, beta=None, gamma=None, ramah_disabilitas=False, akhir_pekan=False):
    prioritas = ALIAS_PRIORITAS.get(prioritas, prioritas)
    if prioritas not in PRESET_PRIORITAS:
        raise ValueError(f"Prioritas '{prioritas}' tidak dikenal")
    preset = PRESET_PRIORITAS[prioritas]
    return {
        "prioritas": prioritas,
        "alfa": float(preset["alfa"] if alfa is None else alfa),
        "beta": float(preset["beta"] if beta is None else beta),
        "gamma": float(preset["gamma"] if gamma is None else gamma),
        "delta": PENALTI_TANGGA_PER_TINGKAT if ramah_disabilitas else 0.0,
        "ramah_disabilitas": bool(ramah_disabilitas),
        "akhir_pekan": bool(akhir_pekan),
    }


def buat_kondisi_hari(benih, skala=1.0):
    graf = muat_graf()
    pengacak = random.Random(benih)

    def lognormal(simpangan):
        simpangan *= skala
        return math.exp(pengacak.gauss(-simpangan * simpangan / 2, simpangan))

    kemacetan = {}
    kepadatan_line = {}
    for kode, line in graf["line"].items():
        profil = line.get("profil_kemacetan", line["moda"])
        faktor = lognormal(SIMPANGAN_KEMACETAN.get(profil, 0.05))
        if pengacak.random() < min(0.5, PELUANG_GANGGUAN.get(profil, 0.0) * skala):
            faktor *= pengacak.uniform(1.25, 1.7)
        kemacetan[kode] = faktor
        kepadatan_line[kode] = lognormal(SIMPANGAN_KEPADATAN)
    kepadatan_simpul = {kode: lognormal(SIMPANGAN_KEPADATAN) for kode in graf["urutan_simpul"]}
    tunggu = {}
    tertinggal = {}
    for kode in graf["urutan_simpul"]:
        for jalur in graf["tetangga"][kode]:
            kunci = (jalur["line"], kode)
            if kunci not in tunggu:
                tunggu[kunci] = pengacak.random()
                tertinggal[kunci] = pengacak.random()
    return {"benih": benih, "skala": skala, "kemacetan": kemacetan, "kepadatan_line": kepadatan_line, "kepadatan_simpul": kepadatan_simpul, "tunggu": tunggu, "tertinggal": tertinggal}


KONDISI_STATIS = {"statis": True}


def waktu_pindah_peron(line_sebelumnya, sudah_naik, jalur):
    if sudah_naik and line_sebelumnya not in MODA_TANPA_NAIK:
        return muat_graf()["simpul"][jalur["asal"]]["waktu_transfer_internal_menit"]
    return 0.0


def hitung_rincian_langkah(line_sebelumnya, sudah_naik, jalur, jam, bobot, kondisi=None, tunggu_jadwal=None):
    graf = muat_graf()
    simpul_asal = graf["simpul"][jalur["asal"]]
    statis = bool(kondisi and kondisi.get("statis"))
    acak = bool(kondisi and not statis)
    akhir_pekan = bool(bobot.get("akhir_pekan"))
    perkiraan = None
    if statis:
        faktor_kemacetan = 1.0
    elif acak:
        faktor_kemacetan = max(0.85, ambil_faktor_jalur(jalur, jam, akhir_pekan) * kondisi["kemacetan"].get(jalur["line"], 1.0))
    else:
        perkiraan = perkiraan_segmen(jalur, jam, akhir_pekan)
        faktor_kemacetan = perkiraan["faktor"]
    waktu_tempuh = jalur["waktu_dasar_menit"] * faktor_kemacetan
    waktu_tunggu = 0.0
    waktu_tertinggal = 0.0
    waktu_transfer = 0.0
    transit = 0
    tangga = jalur["tingkat_tangga"]
    kepadatan_peron = 0.0
    naik_baru = jalur["line"] != LINE_JALAN and jalur["line"] != line_sebelumnya
    if naik_baru and jalur["line"] == LINE_OJEK:
        headway = float(graf["line"][LINE_OJEK]["headway_menit"]["normal"]) if statis else ambil_headway(LINE_OJEK, jam, akhir_pekan)
        waktu_tunggu = headway * 0.5
    elif naik_baru:
        headway = float(graf["line"][jalur["line"]]["headway_menit"]["normal"]) if statis else ambil_headway(jalur["line"], jam, akhir_pekan)
        if statis:
            kepadatan_peron = 0.0
        elif acak:
            kepadatan_peron = min(BATAS_KEPADATAN, hitung_kepadatan_simpul(jalur["asal"], jam, akhir_pekan) * kondisi["kepadatan_simpul"].get(jalur["asal"], 1.0))
        else:
            kepadatan_peron = hitung_kepadatan_simpul(jalur["asal"], jam, akhir_pekan)
        kunci = (jalur["line"], jalur["asal"])
        waktu_tunggu = headway * (kondisi["tunggu"].get(kunci, 0.5) if acak else 0.5)
        waktu_tertinggal = headway * max(0.0, kepadatan_peron - AMBANG_TERTINGGAL_KERETA) / (1 - AMBANG_TERTINGGAL_KERETA) * 0.8
        if acak:
            waktu_tertinggal *= 2 * kondisi["tertinggal"].get(kunci, 0.5)
        if sudah_naik and line_sebelumnya != LINE_OJEK:
            transit = 1
            waktu_transfer = waktu_pindah_peron(line_sebelumnya, sudah_naik, jalur)
            if line_sebelumnya != LINE_JALAN:
                tangga += simpul_asal["tingkat_tangga_internal"]
    if statis or jalur["line"] == LINE_OJEK:
        kepadatan = 0.0
    elif acak:
        kepadatan = min(BATAS_KEPADATAN, hitung_kepadatan_jalur(jalur, jam, akhir_pekan) * kondisi["kepadatan_line"].get(jalur["line"], 1.0))
    else:
        kepadatan = perkiraan["kepadatan"]
    penalti_kepadatan = waktu_tempuh * max(0.0, kepadatan - AMBANG_KEPADATAN_NYAMAN) / (1 - AMBANG_KEPADATAN_NYAMAN) * PENGALI_PENALTI_KEPADATAN
    if transit:
        penalti_kepadatan += PENALTI_PERON_PADAT_MENIT * kepadatan_peron
    if tunggu_jadwal is not None:
        waktu_tunggu = tunggu_jadwal
    waktu_total = waktu_tempuh + waktu_tunggu + waktu_tertinggal + waktu_transfer
    komponen_waktu = bobot["alfa"] * waktu_total
    if tunggu_jadwal is not None:
        waktu_total -= waktu_tertinggal
    komponen_kepadatan = bobot["beta"] * penalti_kepadatan
    komponen_transit = bobot["gamma"] * PENALTI_TRANSIT_MENIT * transit
    komponen_aksesibilitas = bobot["delta"] * tangga
    return {
        "waktu_tempuh": waktu_tempuh,
        "waktu_tunggu": waktu_tunggu,
        "waktu_tertinggal": waktu_tertinggal,
        "waktu_transfer": waktu_transfer,
        "waktu_total": waktu_total,
        "kepadatan": kepadatan,
        "kepadatan_peron": kepadatan_peron,
        "faktor_kemacetan": faktor_kemacetan,
        "sumber_perkiraan": perkiraan["sumber"] if perkiraan else ("statis" if statis else "realisasi"),
        "penalti_kepadatan": penalti_kepadatan,
        "transit": transit,
        "naik_baru": naik_baru,
        "tangga": tangga,
        "komponen_waktu": komponen_waktu,
        "komponen_kepadatan": komponen_kepadatan,
        "komponen_transit": komponen_transit,
        "komponen_aksesibilitas": komponen_aksesibilitas,
        "biaya": komponen_waktu + komponen_kepadatan + komponen_transit + komponen_aksesibilitas,
    }


def hitung_heuristik(kode_simpul, kode_tujuan, bobot):
    graf = muat_graf()
    simpul = graf["simpul"][kode_simpul]
    tujuan = graf["simpul"][kode_tujuan]
    jarak = hitung_jarak_haversine_km(simpul["lat"], simpul["lng"], tujuan["lat"], tujuan["lng"])
    return bobot["alfa"] * jarak / graf["kecepatan_maksimum_kmj"] * 60


def validasi_simpul(kode_simpul):
    if kode_simpul not in muat_graf()["simpul"]:
        raise ValueError(f"Simpul '{kode_simpul}' tidak ditemukan")


def validasi_jam(jam):
    jam = float(jam)
    if not 0 <= jam < 24:
        raise ValueError("Jam keberangkatan harus di antara 0 dan 23.99")
    return jam


def langkah_berjadwal(jalur, keadaan, menit, jam, bobot, cache_rincian):
    _, line_sekarang, sudah_naik, batas = keadaan
    line = jalur["line"]
    naik_baru = naik_kendaraan(jalur)
    if naik_baru and line == line_sekarang:
        if jadwal.masih_terjangkau(line, jalur["asal"], jalur["tujuan"], batas):
            naik_baru = False
        elif jadwal.boleh_balik_arah(line, jalur["asal"], jalur["tujuan"], batas):
            line_sekarang = BALIK_ARAH
        else:
            return
    kunci = (id(jalur), line_sekarang, sudah_naik)
    if kunci not in cache_rincian:
        rincian = hitung_rincian_langkah(line_sekarang, sudah_naik, jalur, jam, bobot, tunggu_jadwal=0.0 if naik_baru else None)
        cache_rincian[kunci] = (rincian["waktu_total"], rincian["biaya"])
    waktu, biaya = cache_rincian[kunci]
    if not naik_baru:
        yield waktu, biaya, batas if naik_kendaraan(jalur) else None
        return
    menit_siap = menit + waktu_pindah_peron(line_sekarang, sudah_naik, jalur)
    for berangkat, akhir in jadwal.calon_keberangkatan(line, jalur["asal"], jalur["tujuan"], menit_siap + jadwal.MENIT_MASUK_PERON, bool(bobot.get("akhir_pekan"))):
        tunggu = berangkat - menit_siap
        yield waktu + tunggu, biaya + bobot["alfa"] * tunggu, akhir


def cari_rute_berjadwal(asal, tujuan, jam, bobot, bobot_heuristik=1.0, pakai_heuristik=True, simpan_log=True, pengali_jalur=None):
    graf = muat_graf()
    waktu_mulai = time.perf_counter()
    pencacah = itertools.count()
    ada_tempat = rute_memuat_tempat(graf, asal, tujuan)
    alfa = bobot["alfa"]
    menit_awal = jam * 60
    cache_h = {}
    cache_rincian = {}

    def nilai_h(kode):
        if kode not in cache_h:
            cache_h[kode] = hitung_heuristik(kode, tujuan, bobot) if pakai_heuristik else 0.0
        return cache_h[kode]

    label_awal = {"keadaan": (asal, None, False, None), "menit": menit_awal, "lain": 0.0, "g": 0.0, "induk": None, "jalur": None, "aktif": True}
    label_per_keadaan = {label_awal["keadaan"]: [label_awal]}
    antrean = [(bobot_heuristik * nilai_h(asal), next(pencacah), label_awal)]
    simpul_unik = set()
    log_iterasi = []
    jumlah_ekspansi = 0
    label_akhir = None
    while antrean:
        _, _, label = heapq.heappop(antrean)
        if not label["aktif"]:
            continue
        jumlah_ekspansi += 1
        kode_simpul, line_sekarang, sudah_naik, batas = label["keadaan"]
        simpul_unik.add(kode_simpul)
        boleh_turun = batas is None or jadwal.bisa_turun(line_sekarang, kode_simpul, batas)
        selesai = kode_simpul == tujuan and boleh_turun
        if simpan_log and len(log_iterasi) < BATAS_LOG_ITERASI:
            log_iterasi.append({
                "langkah": jumlah_ekspansi,
                "simpul": kode_simpul,
                "nama": graf["simpul"][kode_simpul]["nama"],
                "line": line_sekarang or "-",
                "g": round(label["g"], 3),
                "h": round(nilai_h(kode_simpul), 3),
                "f": round(label["g"] + bobot_heuristik * nilai_h(kode_simpul), 3),
                "ukuran_open_set": len(antrean),
                "tujuan_tercapai": selesai,
            })
        if selesai:
            label_akhir = label
            break
        for jalur in graf["tetangga"][kode_simpul]:
            if jalur["line"] == LINE_JALAN and line_sekarang == LINE_JALAN:
                continue
            if not boleh_turun and jalur["line"] != line_sekarang:
                continue
            if ada_tempat and langkah_sia_sia(jalur, tujuan, line_sekarang is None, sudah_naik):
                continue
            pengali = pengali_jalur.get((jalur["asal"], jalur["tujuan"], jalur["line"]), 1.0) if pengali_jalur else 1.0
            if math.isinf(pengali):
                continue
            for waktu, biaya, batas_baru in langkah_berjadwal(jalur, label["keadaan"], label["menit"], jam, bobot, cache_rincian):
                keadaan_baru = (jalur["tujuan"], jalur["line"], sudah_naik or naik_kendaraan(jalur), batas_baru)
                menit_baru = label["menit"] + waktu
                nilai_g_baru = label["g"] + biaya * pengali
                biaya_lain = nilai_g_baru - alfa * (menit_baru - menit_awal)
                setara = label_per_keadaan.setdefault(keadaan_baru, [])
                if any(item["menit"] <= menit_baru + 1e-9 and item["lain"] <= biaya_lain + 1e-9 for item in setara):
                    continue
                tersisa = []
                for item in setara:
                    if menit_baru <= item["menit"] + 1e-9 and biaya_lain <= item["lain"] + 1e-9:
                        item["aktif"] = False
                    else:
                        tersisa.append(item)
                label_baru = {"keadaan": keadaan_baru, "menit": menit_baru, "lain": biaya_lain, "g": nilai_g_baru, "induk": label, "jalur": jalur, "aktif": True}
                label_per_keadaan[keadaan_baru] = tersisa + [label_baru]
                heapq.heappush(antrean, (nilai_g_baru + bobot_heuristik * nilai_h(jalur["tujuan"]), next(pencacah), label_baru))
    if label_akhir is None:
        raise ValueError("Rute tidak ditemukan")
    daftar_jalur = []
    label = label_akhir
    while label["induk"] is not None:
        daftar_jalur.append(label["jalur"])
        label = label["induk"]
    daftar_jalur.reverse()
    return {
        "jalur": daftar_jalur,
        "biaya": label_akhir["g"],
        "jumlah_ekspansi": jumlah_ekspansi,
        "jumlah_simpul_unik": len(simpul_unik),
        "jumlah_dibangkitkan": next(pencacah),
        "durasi_ms": (time.perf_counter() - waktu_mulai) * 1000,
        "log_iterasi": log_iterasi,
    }


def cari_rute_informasi(asal, tujuan, jam, bobot, bobot_heuristik=1.0, pakai_heuristik=True, simpan_log=True, kondisi=None, serakah=False, pengali_jalur=None):
    validasi_simpul(asal)
    validasi_simpul(tujuan)
    if _PAKAI_JADWAL.get() and kondisi is None and not serakah:
        return cari_rute_berjadwal(asal, tujuan, jam, bobot, bobot_heuristik, pakai_heuristik, simpan_log, pengali_jalur)
    graf = muat_graf()
    waktu_mulai = time.perf_counter()
    pencacah = itertools.count()
    ada_tempat = rute_memuat_tempat(graf, asal, tujuan)
    keadaan_awal = (asal, None, False)
    nilai_h_awal = hitung_heuristik(asal, tujuan, bobot) if pakai_heuristik else 0.0
    antrean = [(bobot_heuristik * nilai_h_awal, next(pencacah), 0.0, keadaan_awal)]
    biaya_terbaik = {keadaan_awal: 0.0}
    induk = {keadaan_awal: (None, None)}
    sudah_diperluas = set()
    simpul_unik = set()
    log_iterasi = []
    jumlah_ekspansi = 0
    keadaan_akhir = None
    cache_h = {}
    while antrean:
        nilai_f, _, nilai_g, keadaan = heapq.heappop(antrean)
        if keadaan in sudah_diperluas:
            continue
        sudah_diperluas.add(keadaan)
        jumlah_ekspansi += 1
        kode_simpul, line_sekarang, sudah_naik = keadaan
        simpul_unik.add(kode_simpul)
        if kode_simpul not in cache_h:
            cache_h[kode_simpul] = hitung_heuristik(kode_simpul, tujuan, bobot) if pakai_heuristik else 0.0
        if simpan_log and len(log_iterasi) < BATAS_LOG_ITERASI:
            log_iterasi.append({
                "langkah": jumlah_ekspansi,
                "simpul": kode_simpul,
                "nama": graf["simpul"][kode_simpul]["nama"],
                "line": line_sekarang or "-",
                "g": round(nilai_g, 3),
                "h": round(cache_h[kode_simpul], 3),
                "f": round(nilai_g + bobot_heuristik * cache_h[kode_simpul], 3),
                "ukuran_open_set": len(antrean),
                "tujuan_tercapai": kode_simpul == tujuan,
            })
        if kode_simpul == tujuan:
            keadaan_akhir = keadaan
            break
        for jalur in graf["tetangga"][kode_simpul]:
            if jalur["line"] == LINE_JALAN and line_sekarang == LINE_JALAN:
                continue
            if ada_tempat and langkah_sia_sia(jalur, tujuan, line_sekarang is None, sudah_naik):
                continue
            rincian = hitung_rincian_langkah(line_sekarang, sudah_naik, jalur, jam, bobot, kondisi)
            keadaan_baru = (jalur["tujuan"], jalur["line"], sudah_naik or naik_kendaraan(jalur))
            nilai_g_baru = nilai_g + rincian["biaya"] * (pengali_jalur.get((jalur["asal"], jalur["tujuan"], jalur["line"]), 1.0) if pengali_jalur else 1.0)
            if nilai_g_baru + 1e-12 < biaya_terbaik.get(keadaan_baru, math.inf):
                biaya_terbaik[keadaan_baru] = nilai_g_baru
                induk[keadaan_baru] = (keadaan, jalur)
                if jalur["tujuan"] not in cache_h:
                    cache_h[jalur["tujuan"]] = hitung_heuristik(jalur["tujuan"], tujuan, bobot) if pakai_heuristik else 0.0
                prioritas_baru = bobot_heuristik * cache_h[jalur["tujuan"]] + (0.0 if serakah else nilai_g_baru)
                heapq.heappush(antrean, (prioritas_baru, next(pencacah), nilai_g_baru, keadaan_baru))
    durasi_ms = (time.perf_counter() - waktu_mulai) * 1000
    if keadaan_akhir is None:
        raise ValueError("Rute tidak ditemukan")
    daftar_jalur = []
    keadaan = keadaan_akhir
    while induk[keadaan][0] is not None:
        keadaan_induk, jalur = induk[keadaan]
        daftar_jalur.append(jalur)
        keadaan = keadaan_induk
    daftar_jalur.reverse()
    return {
        "jalur": daftar_jalur,
        "biaya": biaya_terbaik[keadaan_akhir],
        "jumlah_ekspansi": jumlah_ekspansi,
        "jumlah_simpul_unik": len(simpul_unik),
        "jumlah_dibangkitkan": next(pencacah),
        "durasi_ms": durasi_ms,
        "log_iterasi": log_iterasi,
    }


def cari_rute_jarak_terpendek(asal, tujuan):
    validasi_simpul(asal)
    validasi_simpul(tujuan)
    graf = muat_graf()
    waktu_mulai = time.perf_counter()
    pencacah = itertools.count()
    ada_tempat = rute_memuat_tempat(graf, asal, tujuan)
    keadaan_awal = (asal, False, False)
    antrean = [(0.0, next(pencacah), keadaan_awal)]
    jarak_terbaik = {keadaan_awal: 0.0}
    induk = {keadaan_awal: None}
    keadaan_akhir = None
    sudah_diperluas = set()
    log_iterasi = []
    while antrean:
        jarak, _, keadaan = heapq.heappop(antrean)
        if keadaan in sudah_diperluas:
            continue
        sudah_diperluas.add(keadaan)
        kode_simpul, sudah_naik, habis_jalan = keadaan
        if len(log_iterasi) < BATAS_LOG_ITERASI:
            log_iterasi.append({
                "langkah": len(sudah_diperluas),
                "simpul": kode_simpul,
                "nama": graf["simpul"][kode_simpul]["nama"],
                "line": "-",
                "g": round(jarak, 3),
                "h": 0.0,
                "f": round(jarak, 3),
                "ukuran_open_set": len(antrean),
                "tujuan_tercapai": kode_simpul == tujuan,
            })
        if kode_simpul == tujuan:
            keadaan_akhir = keadaan
            break
        for jalur in graf["tetangga"][kode_simpul]:
            if habis_jalan and jalur["line"] == LINE_JALAN:
                continue
            if ada_tempat and langkah_sia_sia(jalur, tujuan, keadaan == keadaan_awal, sudah_naik):
                continue
            jarak_baru = jarak + jalur["jarak_km"]
            keadaan_baru = (jalur["tujuan"], ada_tempat and (sudah_naik or naik_kendaraan(jalur)), jalur["line"] == LINE_JALAN)
            if jarak_baru + 1e-12 < jarak_terbaik.get(keadaan_baru, math.inf):
                jarak_terbaik[keadaan_baru] = jarak_baru
                induk[keadaan_baru] = keadaan
                heapq.heappush(antrean, (jarak_baru, next(pencacah), keadaan_baru))
    durasi_ms = (time.perf_counter() - waktu_mulai) * 1000
    if keadaan_akhir is None:
        raise ValueError("Rute tidak ditemukan")
    urutan = [keadaan_akhir]
    while induk[urutan[-1]] is not None:
        urutan.append(induk[urutan[-1]])
    daftar_jalur = susun_jalur_dari_urutan([kode for kode, *_ in reversed(urutan)])
    return {
        "jalur": daftar_jalur,
        "jarak_km": jarak_terbaik[keadaan_akhir],
        "jumlah_ekspansi": len(sudah_diperluas),
        "jumlah_simpul_unik": len({kode for kode, *_ in sudah_diperluas}),
        "jumlah_dibangkitkan": next(pencacah),
        "durasi_ms": durasi_ms,
        "log_iterasi": log_iterasi,
    }


def susun_jalur_dari_urutan(urutan):
    graf = muat_graf()
    daftar_jalur = []
    line_sebelumnya = None
    for asal_langkah, tujuan_langkah in zip(urutan, urutan[1:]):
        kandidat = [jalur for jalur in graf["tetangga"][asal_langkah] if jalur["tujuan"] == tujuan_langkah]
        jarak_minimum = min(jalur["jarak_km"] for jalur in kandidat)
        kandidat = [jalur for jalur in kandidat if jalur["jarak_km"] == jarak_minimum]
        terpilih = next((jalur for jalur in kandidat if jalur["line"] == line_sebelumnya), kandidat[0])
        daftar_jalur.append(terpilih)
        line_sebelumnya = terpilih["line"]
    return daftar_jalur


def cari_rute_jumlah_halte(asal, tujuan):
    validasi_simpul(asal)
    validasi_simpul(tujuan)
    graf = muat_graf()
    waktu_mulai = time.perf_counter()
    induk = {(asal, False): None}
    antrean = [(asal, False)]
    indeks = 0
    keadaan_akhir = None
    while indeks < len(antrean):
        keadaan = antrean[indeks]
        indeks += 1
        kode, habis_jalan = keadaan
        if kode == tujuan:
            keadaan_akhir = keadaan
            break
        for jalur in graf["tetangga"][kode]:
            jalan = jalur["line"] == LINE_JALAN
            if habis_jalan and jalan:
                continue
            if (jalur["tujuan"], jalan) not in induk:
                induk[(jalur["tujuan"], jalan)] = keadaan
                antrean.append((jalur["tujuan"], jalan))
    if keadaan_akhir is None:
        raise ValueError("Rute tidak ditemukan")
    urutan = [keadaan_akhir]
    while induk[urutan[-1]] is not None:
        urutan.append(induk[urutan[-1]])
    urutan.reverse()
    return {"jalur": susun_jalur_dari_urutan([kode for kode, _ in urutan]), "jumlah_ekspansi": indeks, "durasi_ms": (time.perf_counter() - waktu_mulai) * 1000}


def hitung_biaya_realisasi(daftar_jalur, jam, bobot, kondisi=None):
    line_sekarang = None
    sudah_naik = False
    biaya = 0.0
    waktu = 0.0
    for jalur in daftar_jalur:
        rincian = hitung_rincian_langkah(line_sekarang, sudah_naik, jalur, jam, bobot, kondisi)
        biaya += rincian["biaya"]
        waktu += rincian["waktu_total"]
        line_sekarang = jalur["line"]
        sudah_naik = sudah_naik or naik_kendaraan(jalur)
    return biaya, waktu


def kunci_rute(daftar_jalur):
    return tuple((jalur["asal"], jalur["tujuan"], jalur["line"]) for jalur in daftar_jalur)


@lru_cache(maxsize=1)
def muat_laporan_model():
    lokasi = FOLDER_PROYEK / "model" / "laporan_model.json"
    if not lokasi.exists():
        return None
    with lokasi.open(encoding="utf-8") as berkas:
        return json.load(berkas)


def ambil_ambang_keputusan():
    laporan = muat_laporan_model()
    if laporan and "ambang_keputusan_menit" in laporan:
        return float(laporan["ambang_keputusan_menit"])
    return AMBANG_KEPUTUSAN_BAWAAN


def putuskan_rekomendasi(biaya_baseline, biaya_ai, rute_sama, ambang=None):
    ambang = ambil_ambang_keputusan() if ambang is None else ambang
    selisih = biaya_baseline - biaya_ai
    if rute_sama:
        status = "sama"
    elif selisih >= ambang:
        status = "pindah"
    else:
        status = "setara"
    return {"status": status, "prediksi_hemat_biaya": round(selisih, 2), "ambang_menit": ambang}


def hitung_keyakinan(jalur_baseline, jalur_ai, jam, bobot, jumlah_hari=JUMLAH_HARI_KEYAKINAN):
    menang = 0
    selisih_waktu = []
    for hari in range(jumlah_hari):
        kondisi = buat_kondisi_hari(900000 + hari * 97 + int(jam * 4))
        biaya_b, waktu_b = hitung_biaya_realisasi(jalur_baseline, jam, bobot, kondisi)
        biaya_a, waktu_a = hitung_biaya_realisasi(jalur_ai, jam, bobot, kondisi)
        if biaya_a <= biaya_b + 1e-9:
            menang += 1
        selisih_waktu.append(waktu_b - waktu_a)
    selisih_waktu.sort()
    return {
        "jumlah_hari": jumlah_hari,
        "peluang_lebih_baik_persen": round(menang / jumlah_hari * 100, 1),
        "hemat_waktu_median_menit": round(selisih_waktu[len(selisih_waktu) // 2], 1),
        "hemat_waktu_p10_menit": round(selisih_waktu[int(len(selisih_waktu) * 0.1)], 1),
        "hemat_waktu_p90_menit": round(selisih_waktu[int(len(selisih_waktu) * 0.9) - 1], 1),
    }


def operator_tarif(jalur):
    return jalur["line"] if jalur["line"] == "LRT_JAKARTA" else jalur["moda"]


def jam_sibuk_lrt(jam, akhir_pekan):
    return not akhir_pekan and any(mulai <= jam % 24 < selesai for mulai, selesai in muat_graf()["tarif"]["JAM_SIBUK_LRT"])


def hitung_tarif_kelompok(kelompok, jam, akhir_pekan=False):
    tarif = muat_graf()["tarif"]
    operator, jarak_km = kelompok["operator"], kelompok["jarak_km"]
    pasangan = f"{kelompok['asal']}|{kelompok['tujuan']}"
    if kelompok["asal"] == kelompok["tujuan"]:
        return 0
    if operator == "KRL":
        return 3000 + math.ceil(max(0.0, jarak_km - 25) / 10) * 1000
    if operator == "MRT":
        return tarif["MRT"][pasangan]
    if operator == "LRT":
        return tarif["LRT"]["sibuk" if jam_sibuk_lrt(jam, akhir_pekan) else "biasa"][pasangan]
    if operator == "LRT_JAKARTA":
        return tarif["LRT_JAKARTA"]
    if operator == "TJ":
        mulai, selesai = tarif["JAM_TJ_PAGI"]
        return tarif["TJ_PAGI"] if mulai <= jam < selesai else tarif["TJ"]
    if operator == "OJEK":
        return int(round((TARIF_OJEK_MINIMUM + max(0.0, jarak_km - JARAK_TARIF_MINIMUM_OJEK_KM) * TARIF_OJEK_PER_KM) / 500) * 500)
    return 0


def hitung_tarif(daftar_jalur, jam, akhir_pekan=False):
    kelompok = []
    sebelumnya = None
    for jalur in daftar_jalur:
        if jalur["moda"] == "JALAN":
            sebelumnya = None
            continue
        operator = operator_tarif(jalur)
        if sebelumnya and sebelumnya["operator"] == operator and operator != "OJEK":
            sebelumnya["jarak_km"] += jalur["jarak_km"]
            sebelumnya["tujuan"] = jalur["tujuan"]
        else:
            sebelumnya = {"operator": operator, "moda": jalur["moda"], "asal": jalur["asal"], "tujuan": jalur["tujuan"], "jarak_km": jalur["jarak_km"]}
            kelompok.append(sebelumnya)
    for item in kelompok:
        item["tarif"] = hitung_tarif_kelompok(item, jam, akhir_pekan)
    terintegrasi = [item for item in kelompok if item["operator"] in OPERATOR_JAKLINGKO]
    potongan = 0
    if len({item["operator"] for item in terintegrasi}) > 1:
        potongan = max(0, sum(item["tarif"] for item in terintegrasi) - TARIF_JAKLINGKO_MAKSIMUM)
    rincian = [{"moda": item["moda"], "jarak_km": round(item["jarak_km"], 2), "tarif": item["tarif"]} for item in kelompok]
    return {"total": int(sum(item["tarif"] for item in kelompok) - potongan), "rincian": rincian, "potongan_jaklingko": int(potongan)}


def cari_turun(daftar_jalur, indeks):
    awal = daftar_jalur[indeks]
    turun = awal["tujuan"]
    arah = jadwal.arah_perjalanan(awal["line"], awal["asal"], awal["tujuan"])
    for jalur in daftar_jalur[indeks + 1:]:
        if jalur["line"] != awal["line"] or jadwal.arah_perjalanan(jalur["line"], jalur["asal"], jalur["tujuan"]) != arah:
            break
        turun = jalur["tujuan"]
    return turun


def rincian_berjadwal(daftar_jalur, indeks, line_sebelumnya, sudah_naik, menit, jam, bobot):
    jalur = daftar_jalur[indeks]
    waktu = {"menit_tiba": menit, "berikutnya": [], "jadwal": None}
    tunggu = None
    if jalur["line"] == line_sebelumnya and naik_kendaraan(jalur):
        sebelumnya = daftar_jalur[indeks - 1]
        if jadwal.arah_perjalanan(jalur["line"], sebelumnya["asal"], sebelumnya["tujuan"]) != jadwal.arah_perjalanan(jalur["line"], jalur["asal"], jalur["tujuan"]):
            line_sebelumnya = BALIK_ARAH
    if naik_kendaraan(jalur) and jalur["line"] != line_sebelumnya:
        menit_siap = menit + waktu_pindah_peron(line_sebelumnya, sudah_naik, jalur)
        pilihan = jadwal.keberangkatan_sampai(jalur["line"], jalur["asal"], jalur["tujuan"], cari_turun(daftar_jalur, indeks), menit_siap + jadwal.MENIT_MASUK_PERON, bool(bobot.get("akhir_pekan")))
        tunggu = pilihan["berangkat"][0] - menit_siap
        waktu.update({"jadwal": pilihan["sumber"], "berikutnya": pilihan["berangkat"][1:]})
    rincian = hitung_rincian_langkah(line_sebelumnya, sudah_naik, jalur, jam, bobot, tunggu_jadwal=tunggu)
    waktu["menit_turun"] = menit + rincian["waktu_total"]
    waktu["menit_berangkat"] = waktu["menit_turun"] - rincian["waktu_tempuh"]
    return rincian, waktu


def evaluasi_rute(daftar_jalur, jam, bobot):
    graf = muat_graf()
    berjadwal = _PAKAI_JADWAL.get()
    menit_berjalan = jam * 60
    line_sekarang = None
    sudah_naik = False
    total = {
        "waktu_tempuh": 0.0, "waktu_tunggu": 0.0, "waktu_tertinggal": 0.0, "waktu_transfer": 0.0, "waktu_total": 0.0,
        "penalti_kepadatan": 0.0, "komponen_waktu": 0.0, "komponen_kepadatan": 0.0, "komponen_transit": 0.0,
        "komponen_aksesibilitas": 0.0, "biaya": 0.0, "transit": 0, "tangga": 0, "jarak_km": 0.0,
    }
    jumlah_kepadatan_berbobot = 0.0
    waktu_berkepadatan = 0.0
    titik_terpadat = None
    langkah_detail = []
    tunda_per_line = {}
    titik_tangga = []
    for indeks, jalur in enumerate(daftar_jalur):
        waktu = None
        if berjadwal:
            rincian, waktu = rincian_berjadwal(daftar_jalur, indeks, line_sekarang, sudah_naik, menit_berjalan, jam, bobot)
            menit_berjalan = waktu["menit_turun"]
        else:
            rincian = hitung_rincian_langkah(line_sekarang, sudah_naik, jalur, jam, bobot)
        tunda = rincian["waktu_tempuh"] - jalur["waktu_dasar_menit"]
        if tunda > 1e-9 and naik_kendaraan(jalur):
            tunda_lama, dasar_lama = tunda_per_line.get(jalur["line"], (0.0, 0.0))
            tunda_per_line[jalur["line"]] = (tunda_lama + tunda, dasar_lama + jalur["waktu_dasar_menit"])
        if rincian["tangga"] > 0:
            titik_tangga.append({"simpul": jalur["asal"], "nama": graf["simpul"][jalur["asal"]]["nama"], "tingkat": rincian["tangga"], "jalan_kaki": jalur["line"] == LINE_JALAN})
        for kunci in ("waktu_tempuh", "waktu_tunggu", "waktu_tertinggal", "waktu_transfer", "waktu_total", "penalti_kepadatan", "komponen_waktu", "komponen_kepadatan", "komponen_transit", "komponen_aksesibilitas", "biaya"):
            total[kunci] += rincian[kunci]
        total["transit"] += rincian["transit"]
        total["tangga"] += rincian["tangga"]
        total["jarak_km"] += jalur["jarak_km"]
        if jalur["line"] != LINE_OJEK:
            jumlah_kepadatan_berbobot += rincian["kepadatan"] * rincian["waktu_tempuh"]
            waktu_berkepadatan += rincian["waktu_tempuh"]
        kandidat_padat = [(rincian["kepadatan"], jalur["asal"], "perjalanan")] if naik_kendaraan(jalur) else []
        if rincian["naik_baru"] and naik_kendaraan(jalur):
            kandidat_padat.append((rincian["kepadatan_peron"], jalur["asal"], "transit" if rincian["transit"] else "naik"))
        for nilai, kode, jenis in kandidat_padat:
            if titik_terpadat is None or nilai > titik_terpadat["kepadatan"]:
                titik_terpadat = {"kepadatan": nilai, "simpul": kode, "nama": graf["simpul"][kode]["nama"], "jenis": jenis}
        langkah_detail.append({"jalur": jalur, "rincian": rincian, "waktu": waktu})
        line_sekarang = jalur["line"]
        sudah_naik = sudah_naik or naik_kendaraan(jalur)
    kepadatan_rata = jumlah_kepadatan_berbobot / waktu_berkepadatan if waktu_berkepadatan > 0 else 0.0
    kepadatan_segmen = [item["rincian"]["kepadatan"] for item in langkah_detail if naik_kendaraan(item["jalur"])] or [0.0]
    sumber_perkiraan = {item["rincian"]["sumber_perkiraan"] for item in langkah_detail if naik_kendaraan(item["jalur"])}
    tarif = hitung_tarif(daftar_jalur, jam, bool(bobot.get("akhir_pekan")))
    daftar_simpul = [daftar_jalur[0]["asal"]] + [jalur["tujuan"] for jalur in daftar_jalur] if daftar_jalur else []
    titik_transit = []
    for item in langkah_detail:
        if item["rincian"]["transit"]:
            kode = item["jalur"]["asal"]
            titik_transit.append({"simpul": kode, "nama": graf["simpul"][kode]["nama"], "kepadatan": round(item["rincian"]["kepadatan_peron"] * 100), "ke_line": item["jalur"]["line"]})
    return {
        "simpul": daftar_simpul,
        "koordinat": [[graf["simpul"][kode]["lat"], graf["simpul"][kode]["lng"]] for kode in daftar_simpul],
        "tunggu_lama": cari_tunggu_lama(langkah_detail, jam),
        "segmen_peta": susun_segmen_peta(langkah_detail),
        "langkah": susun_langkah_perjalanan(langkah_detail, jam),
        "titik_transit": titik_transit,
        "titik_terpadat": {**titik_terpadat, "kepadatan": round(titik_terpadat["kepadatan"] * 100)} if titik_terpadat else None,
        "waktu_total_menit": round(total["waktu_total"], 1),
        "waktu_tempuh_menit": round(total["waktu_tempuh"], 1),
        "waktu_tunggu_menit": round(total["waktu_tunggu"] + (0.0 if berjadwal else total["waktu_tertinggal"]), 1),
        "waktu_tunggu_jadwal_menit": round(total["waktu_tunggu"], 1),
        "tunda_kemacetan_menit": round(sum(tunda for tunda, _ in tunda_per_line.values()), 1),
        "line_termacet": susun_line_termacet(tunda_per_line),
        "titik_tangga": titik_tangga,
        "waktu_tertinggal_menit": round(total["waktu_tertinggal"], 1),
        "waktu_transfer_menit": round(total["waktu_transfer"], 1),
        "jarak_km": round(total["jarak_km"], 2),
        "jumlah_transit": total["transit"],
        "tingkat_tangga": total["tangga"],
        "kepadatan_rata_persen": round(kepadatan_rata * 100, 1),
        "indeks_kenyamanan": round(100 * (1 - kepadatan_rata), 1),
        "status_kepadatan": {
            "persen": round(kepadatan_rata * 100),
            "puncak_persen": round(max(kepadatan_segmen) * 100),
            "level": level_kepadatan(kepadatan_rata),
            "level_puncak": level_kepadatan(max(kepadatan_segmen)),
            "sumber": "live" if "live" in sumber_perkiraan else "ml" if "ml" in sumber_perkiraan else next(iter(sumber_perkiraan), "profil"),
        },
        "tarif": tarif,
        "biaya_ai": round(total["biaya"], 3),
        "komponen_biaya": {
            "waktu": round(total["komponen_waktu"], 2),
            "kepadatan": round(total["komponen_kepadatan"], 2),
            "transit": round(total["komponen_transit"], 2),
            "aksesibilitas": round(total["komponen_aksesibilitas"], 2),
        },
        "waktu_tiba": format_jam(jam + total["waktu_total"] / 60),
    }


BATAS_TUNGGU_LAMA_MENIT = 60
MENIT_PER_HARI = 24 * 60
JAM_MULAI_PAGI = 6


def berangkat_besok(menit_berangkat, jam):
    return menit_berangkat // MENIT_PER_HARI > (jam * 60) // MENIT_PER_HARI


def cari_tunggu_lama(langkah_detail, jam):
    graf = muat_graf()
    for item in langkah_detail:
        waktu = item["waktu"]
        if not waktu or not waktu["jadwal"] or item["rincian"]["waktu_tunggu"] < BATAS_TUNGGU_LAMA_MENIT:
            continue
        jalur = item["jalur"]
        besok = berangkat_besok(waktu["menit_berangkat"], jam)
        return {
            "nama_line": graf["line"][jalur["line"]]["nama"],
            "naik_di": graf["simpul"][jalur["asal"]]["nama"],
            "jam_berangkat": format_menit(waktu["menit_berangkat"]),
            "besok": besok,
            "sampai_pagi": besok or (waktu["menit_berangkat"] % MENIT_PER_HARI) < JAM_MULAI_PAGI * 60,
            "tunggu_menit": round(item["rincian"]["waktu_tunggu"], 1),
        }
    return None


def teks_kapan(info):
    return f"{'besok ' if info['besok'] else ''}pukul {info['jam_berangkat']}"


def sebab_tunggu_lama(info):
    if info["besok"]:
        return "sudah tidak beroperasi malam ini"
    if info["sampai_pagi"]:
        return "belum beroperasi"
    return "jarang datang pada jam ini"


def susun_line_termacet(tunda_per_line):
    if not tunda_per_line:
        return None
    graf = muat_graf()
    kode_line = max(tunda_per_line, key=lambda kode: tunda_per_line[kode][0])
    tunda, dasar = tunda_per_line[kode_line]
    data_line = graf["line"][kode_line]
    profil = data_line.get("profil_kemacetan", data_line["moda"])
    return {
        "line": kode_line,
        "nama": data_line["nama"],
        "tunda_menit": round(tunda, 1),
        "faktor": round((dasar + tunda) / dasar, 2) if dasar > 0 else 1.0,
        "jalan_tol": profil == "TOL",
    }


def susun_segmen_peta(langkah_detail):
    graf = muat_graf()
    segmen = []
    for item in langkah_detail:
        jalur = item["jalur"]
        asal = graf["simpul"][jalur["asal"]]
        tujuan = graf["simpul"][jalur["tujuan"]]
        koordinat = koordinat_jalur(jalur, asal, tujuan)
        segmen.append({
            "asal": jalur["asal"],
            "tujuan": jalur["tujuan"],
            "line": jalur["line"],
            "moda": jalur["moda"],
            "warna": graf["line"][jalur["line"]]["warna"],
            "koordinat": koordinat,
            "cari_garis": bool(jalur.get("akses")),
            "kepadatan": round(item["rincian"]["kepadatan"] * 100),
            "level": level_kepadatan(item["rincian"]["kepadatan"]),
        })
    return segmen


def susun_langkah_perjalanan(langkah_detail, jam):
    graf = muat_graf()
    hasil = []
    for item in langkah_detail:
        jalur = item["jalur"]
        rincian = item["rincian"]
        if hasil and hasil[-1]["line"] == jalur["line"] and not rincian["naik_baru"] and jalur["line"] != LINE_JALAN:
            terakhir = hasil[-1]
            terakhir["turun_di"] = graf["simpul"][jalur["tujuan"]]["nama"]
            terakhir["kode_turun"] = jalur["tujuan"]
            terakhir["jumlah_segmen"] += 1
            terakhir["durasi_menit"] = round(terakhir["durasi_menit"] + rincian["waktu_tempuh"], 1)
            terakhir["jarak_km"] = round(terakhir["jarak_km"] + jalur["jarak_km"], 2)
            terakhir["kepadatan_maks"] = max(terakhir["kepadatan_maks"], round(rincian["kepadatan"] * 100))
            if item["waktu"]:
                terakhir["jam_turun"] = format_menit(item["waktu"]["menit_turun"])
            continue
        akses = bool(jalur.get("akses"))
        hasil.append({
            "line": jalur["line"],
            "nama_line": "Jalan kaki" if akses and jalur["line"] == LINE_JALAN else graf["line"][jalur["line"]]["nama"],
            "akses": akses,
            "moda": jalur["moda"],
            "warna": graf["line"][jalur["line"]]["warna"],
            "naik_di": graf["simpul"][jalur["asal"]]["nama"],
            "kode_naik": jalur["asal"],
            "turun_di": graf["simpul"][jalur["tujuan"]]["nama"],
            "kode_turun": jalur["tujuan"],
            "jumlah_segmen": 1,
            "durasi_menit": round(rincian["waktu_tempuh"], 1),
            "tunggu_menit": round(rincian["waktu_tunggu"] + rincian["waktu_tertinggal"], 1),
            "transfer_menit": round(rincian["waktu_transfer"], 1),
            "jarak_km": round(jalur["jarak_km"], 2),
            "kepadatan_maks": round(rincian["kepadatan"] * 100),
            "kepadatan_peron": round(rincian["kepadatan_peron"] * 100),
            "tangga": rincian["tangga"],
            "transit": bool(rincian["transit"]),
        })
        if item["waktu"]:
            waktu = item["waktu"]
            hasil[-1].update({
                "tunggu_menit": round(rincian["waktu_tunggu"], 1),
                "jam_tiba_di_titik": format_menit(waktu["menit_tiba"]),
                "jam_berangkat": format_menit(waktu["menit_berangkat"]),
                "berangkat_besok": berangkat_besok(waktu["menit_berangkat"], jam),
                "jam_turun": format_menit(waktu["menit_turun"]),
                "jadwal": waktu["jadwal"],
                "berikutnya": [format_menit(menit) for menit in waktu["berikutnya"]],
            })
    return hasil


def sama_rute(rute_a, rute_b):
    return [(jalur["asal"], jalur["tujuan"], jalur["line"]) for jalur in rute_a] == [(jalur["asal"], jalur["tujuan"], jalur["line"]) for jalur in rute_b]


def label_periode(jam):
    if 6 <= jam <= 9.5:
        return "jam sibuk pagi"
    if 16.25 <= jam <= 19.75:
        return "jam sibuk sore"
    if 21 <= jam or jam < 5:
        return "malam hari yang sepi"
    return "jam normal"


def format_rupiah(nilai):
    return "Rp" + f"{int(nilai):,}".replace(",", ".")


def pilih_titik_padat_dihindari(hasil_baseline, hasil_ai, jam, akhir_pekan=False):
    graf = muat_graf()
    transit_ai = {item["simpul"] for item in hasil_ai["titik_transit"]}
    simpul_ai = set(hasil_ai["simpul"])
    kandidat = [(titik["kepadatan"], titik["simpul"], "transit") for titik in hasil_baseline["titik_transit"] if titik["simpul"] not in transit_ai]
    if not kandidat:
        kandidat = [(round(hitung_kepadatan_simpul(kode, jam, akhir_pekan) * 100), kode, "melintas") for kode in hasil_baseline["simpul"] if kode not in simpul_ai]
    if not kandidat and hasil_baseline["titik_terpadat"]:
        titik = hasil_baseline["titik_terpadat"]
        kandidat = [(titik["kepadatan"], titik["simpul"], "transit" if titik["jenis"] == "transit" else "melintas")]
    if not kandidat:
        return None
    nilai, kode, jenis = max(kandidat)
    return {"kepadatan": nilai, "simpul": kode, "nama": graf["simpul"][kode]["nama"], "jenis": jenis}


def susun_jalur_alternatif(hasil_baseline, hasil_ai):
    line_ai = [langkah["nama_line"] for langkah in hasil_ai["langkah"] if langkah["line"] != LINE_JALAN]
    line_baseline = {langkah["nama_line"] for langkah in hasil_baseline["langkah"]}
    line_baru = [nama for nama in line_ai if nama not in line_baseline] or line_ai
    teks = ", ".join(dict.fromkeys(line_baru))
    titik_lewat = [titik["nama"] for titik in hasil_ai["titik_transit"]]
    if titik_lewat:
        teks += f" (transit di {', '.join(dict.fromkeys(titik_lewat))})"
    return teks


def hitung_kontribusi_faktor(hasil_baseline, hasil_ai, bobot):
    def selisih(kunci):
        return hasil_baseline[kunci] - hasil_ai[kunci]
    waktu_inti_baseline = hasil_baseline["waktu_tempuh_menit"] - hasil_baseline["tunda_kemacetan_menit"] + hasil_baseline["waktu_transfer_menit"]
    waktu_inti_ai = hasil_ai["waktu_tempuh_menit"] - hasil_ai["tunda_kemacetan_menit"] + hasil_ai["waktu_transfer_menit"]
    return {
        "kemacetan": bobot["alfa"] * selisih("tunda_kemacetan_menit"),
        "peron_padat": bobot["alfa"] * selisih("waktu_tertinggal_menit") + (hasil_baseline["komponen_biaya"]["kepadatan"] - hasil_ai["komponen_biaya"]["kepadatan"]),
        "jadwal": bobot["alfa"] * selisih("waktu_tunggu_jadwal_menit"),
        "lintasan": bobot["alfa"] * (waktu_inti_baseline - waktu_inti_ai),
        "transit": hasil_baseline["komponen_biaya"]["transit"] - hasil_ai["komponen_biaya"]["transit"],
        "aksesibilitas": hasil_baseline["komponen_biaya"]["aksesibilitas"] - hasil_ai["komponen_biaya"]["aksesibilitas"],
    }


def susun_alasan_jadwal(langkah, langsung_naik):
    tanda = "" if langkah["jadwal"] == "resmi" else "sekitar "
    hari = "besok " if langkah.get("berangkat_besok") else ""
    tunggu = format_durasi(langkah["tunggu_menit"])
    return f"Naik {langkah['nama_line']} di {langkah['naik_di']}, berangkat {hari}{tanda}pukul {langkah['jam_berangkat']} (tunggu {tunggu})."


def persen_lebih_lambat(faktor):
    return max(1, round((faktor - 1) * 100))


def format_km(nilai):
    return f"{nilai:.1f}".replace(".", ",")


def buat_inti_xai(faktor_utama, hasil_baseline, hasil_ai, line_macet, titik_padat):
    if faktor_utama == "kemacetan" and line_macet:
        jenis_jalan = "jalan tol" if line_macet["jalan_tol"] else "jalan raya"
        return f"Menghindari macet di {line_macet['nama']}. Di {jenis_jalan} jam ini perjalanan {persen_lebih_lambat(line_macet['faktor'])}% lebih lambat dari biasanya."
    if faktor_utama == "peron_padat" and titik_padat:
        aksi = "pindah kendaraan" if titik_padat["jenis"] == "transit" else "lewat"
        keadaan = "padat" if titik_padat["kepadatan"] >= 75 else "cukup ramai"
        return f"Menghindari {aksi} di {titik_padat['nama']}, yang jam ini {keadaan} ({titik_padat['kepadatan']}% dari kapasitas)."
    if faktor_utama == "transit":
        return f"Lebih sedikit pindah kendaraan ({hasil_baseline['jumlah_transit']} jadi {hasil_ai['jumlah_transit']} kali)."
    if faktor_utama == "aksesibilitas":
        return "Menghindari tangga dan jembatan penyeberangan (JPO)."
    if faktor_utama == "jadwal":
        return "Jadwal kendaraannya lebih pas, jadi menunggu lebih sebentar."
    return "Jalur ini lebih cepat ditempuh pada jam ini."


def buat_penjelasan_xai(hasil_baseline, hasil_ai, jam, bobot, rute_sama):
    jam_teks = format_jam(jam)
    periode = label_periode(jam)
    selisih_waktu = round(hasil_baseline["waktu_total_menit"] - hasil_ai["waktu_total_menit"], 1)
    selisih_transit = hasil_baseline["jumlah_transit"] - hasil_ai["jumlah_transit"]
    selisih_tarif = hasil_ai["tarif"]["total"] - hasil_baseline["tarif"]["total"]
    padat_baseline = round(hasil_baseline["kepadatan_rata_persen"])
    padat_ai = round(hasil_ai["kepadatan_rata_persen"])
    alasan = []
    naik_pertama = next((langkah for langkah in hasil_ai["langkah"] if langkah.get("jadwal")), None)
    if naik_pertama:
        alasan.append(susun_alasan_jadwal(naik_pertama, hasil_ai["langkah"][0] is naik_pertama))
    faktor_utama = "tidak_ada"
    kontribusi = {kunci: 0.0 for kunci in ("kemacetan", "peron_padat", "jadwal", "lintasan", "transit", "aksesibilitas")}
    if rute_sama:
        inti = "Rute terpendek sudah yang terbaik untuk jam ini."
        ringkasan = f"Pada pukul {jam_teks} ({periode}), rute terpendek juga rute terbaik, jadi JakaRoute tetap memakainya."
        if hasil_ai["langkah"] and all(langkah["line"] == LINE_OJEK for langkah in hasil_ai["langkah"]):
            inti = f"Naik ojek langsung paling praktis, karena jaraknya hanya {format_km(hasil_ai['jarak_km'])} km."
            ringkasan = f"Naik ojek langsung ({format_km(hasil_ai['jarak_km'])} km) adalah pilihan terbaik pada pukul {jam_teks}, karena tidak perlu memutar ke stasiun atau halte dulu."
        alasan.append(f"JakaRoute sudah memeriksa {hasil_ai.get('jumlah_ekspansi', 0)} kemungkinan dan tidak menemukan rute yang lebih cepat, lebih sepi, atau lebih sedikit pindah kendaraan.")
        if hasil_ai["titik_terpadat"] and hasil_ai["titik_terpadat"]["kepadatan"] >= 75:
            alasan.append(f"Titik terpadat di rute ini {hasil_ai['titik_terpadat']['nama']} ({hasil_ai['titik_terpadat']['kepadatan']}% dari kapasitas). Kalau bisa, berangkat di luar jam sibuk.")
    else:
        kontribusi = hitung_kontribusi_faktor(hasil_baseline, hasil_ai, bobot)
        faktor_utama = max(kontribusi, key=kontribusi.get)
        jalur_alternatif = susun_jalur_alternatif(hasil_baseline, hasil_ai)
        line_macet = hasil_baseline["line_termacet"]
        titik_padat = pilih_titik_padat_dihindari(hasil_baseline, hasil_ai, jam, bobot.get("akhir_pekan", False))
        inti = buat_inti_xai(faktor_utama, hasil_baseline, hasil_ai, line_macet, titik_padat)
        if selisih_waktu <= -0.5:
            lama = format_durasi(abs(selisih_waktu))
            if padat_ai < padat_baseline:
                inti = f"Sedikit lebih lama ({lama}), tetapi lebih sepi. Rata-rata kepadatan {padat_baseline}% jadi {padat_ai}%."
            elif selisih_transit > 0:
                inti = f"Sedikit lebih lama ({lama}), tetapi pindah kendaraan lebih sedikit ({hasil_baseline['jumlah_transit']} jadi {hasil_ai['jumlah_transit']} kali)."
            elif selisih_tarif < 0:
                inti = f"Sedikit lebih lama ({lama}), tetapi ongkosnya {format_rupiah(-selisih_tarif)} lebih murah."
        tunda_baseline = hasil_baseline.get("tunggu_lama")
        tunda_ai = hasil_ai.get("tunggu_lama")
        standar_tertunda = bool(tunda_baseline and tunda_baseline["sampai_pagi"])
        if standar_tertunda and not (tunda_ai and tunda_ai["sampai_pagi"]):
            inti = f"Rute standar baru bisa berangkat {teks_kapan(tunda_baseline)}, karena {tunda_baseline['nama_line']} {sebab_tunggu_lama(tunda_baseline)}. Rute ini tidak perlu menunggu selama itu."
        if selisih_waktu > 0:
            efek = f"hemat {format_durasi(selisih_waktu)}"
        elif selisih_waktu < 0:
            efek = f"{format_durasi(abs(selisih_waktu))} lebih lama"
        else:
            efek = "sama cepat"
        if standar_tertunda:
            ringkasan = f"{inti} Rute dialihkan lewat {jalur_alternatif}."
        else:
            ringkasan = f"{inti} Rute dialihkan lewat {jalur_alternatif}, {efek} dibanding rute standar."
        if line_macet and line_macet["tunda_menit"] >= 3 and faktor_utama != "kemacetan":
            alasan.append(f"{line_macet['nama']} di rute standar terlambat ±{format_durasi(line_macet['tunda_menit'])} karena macet.")
        if hasil_baseline["waktu_tertinggal_menit"] > hasil_ai["waktu_tertinggal_menit"] + 0.5:
            alasan.append(f"Di rute standar, peron atau halte sangat padat sehingga kamu bisa tertinggal kendaraan dan menunggu lagi ±{format_durasi(hasil_baseline['waktu_tertinggal_menit'])}.")
        if titik_padat and faktor_utama != "peron_padat" and titik_padat["kepadatan"] >= 70:
            alasan.append(f"Rute standar juga {('pindah kendaraan' if titik_padat['jenis'] == 'transit' else 'lewat')} di {titik_padat['nama']} yang kepadatannya {titik_padat['kepadatan']}% dari kapasitas.")
        if selisih_transit > 0 and faktor_utama != "transit":
            alasan.append(f"Pindah kendaraan berkurang {selisih_transit} kali ({hasil_baseline['jumlah_transit']} jadi {hasil_ai['jumlah_transit']}).")
        elif selisih_transit < 0:
            alasan.append(f"Pindah kendaraan bertambah {abs(selisih_transit)} kali, tetapi hasilnya tetap lebih cepat atau lebih sepi.")
        if padat_ai < padat_baseline:
            alasan.append(f"Rata-rata kepadatan turun dari {padat_baseline}% ke {padat_ai}% dari kapasitas kendaraan.")
        elif padat_ai > padat_baseline:
            alasan.append(f"Rata-rata kepadatan naik dari {padat_baseline}% ke {padat_ai}%, karena kendaraan yang lebih cepat juga lebih ramai. Pilih \"Paling sepi\" kalau ingin lebih lega.")
    if selisih_tarif > 0:
        alasan.append(f"Ongkos bertambah {format_rupiah(selisih_tarif)} ({format_rupiah(hasil_baseline['tarif']['total'])} jadi {format_rupiah(hasil_ai['tarif']['total'])}).")
    elif selisih_tarif < 0:
        alasan.append(f"Ongkos lebih murah {format_rupiah(-selisih_tarif)} ({format_rupiah(hasil_baseline['tarif']['total'])} jadi {format_rupiah(hasil_ai['tarif']['total'])}).")
    if bobot["ramah_disabilitas"]:
        alasan.append(f"Tangga dan JPO dihindari sebisa mungkin. Rute ini melewati {hasil_ai['tingkat_tangga']}, rute standar {hasil_baseline['tingkat_tangga']}.")
    status = hasil_ai.get("status_kepadatan")
    if status and status["puncak_persen"] >= 75 and status["puncak_persen"] - status["persen"] >= 15:
        alasan.append(f"Bagian paling penuh di rute ini diperkirakan {status['puncak_persen']}% dari kapasitas.")
    return {
        "inti": inti,
        "ringkasan": ringkasan,
        "alasan": alasan,
        "periode": periode,
        "faktor_utama": faktor_utama,
        "kontribusi_faktor": {kunci: round(nilai, 2) for kunci, nilai in kontribusi.items()},
        "selisih_waktu_menit": selisih_waktu,
    }


def hitung_persen(nilai_lama, nilai_baru):
    if nilai_lama == 0:
        return 0.0
    return round((nilai_lama - nilai_baru) / nilai_lama * 100, 1)


def ringkas_moda(langkah):
    nama = [item["nama_line"] for item in langkah if item["line"] != LINE_JALAN or item.get("akses")]
    return " → ".join(nama) if nama else "Jalan kaki"


def ringkas_tahap(nomor, hasil_ai, nama_asal, nama_tujuan, jam):
    return {
        "nomor": nomor,
        "asal": nama_asal,
        "tujuan": nama_tujuan,
        "berangkat": format_jam(jam),
        "tiba": hasil_ai["waktu_tiba"],
        "moda": ringkas_moda(hasil_ai["langkah"]),
        "waktu_menit": hasil_ai["waktu_total_menit"],
        "durasi_teks": format_durasi(hasil_ai["waktu_total_menit"]),
        "jarak_km": hasil_ai["jarak_km"],
        "transit": hasil_ai["jumlah_transit"],
        "tarif": hasil_ai["tarif"]["total"],
        "kepadatan": hasil_ai["status_kepadatan"],
    }


@lru_cache(maxsize=1)
def muat_laporan_ml():
    lokasi = FOLDER_MODEL / "laporan_ml.json"
    if not lokasi.exists():
        return None
    with lokasi.open(encoding="utf-8") as berkas:
        return json.load(berkas)


def info_prediksi_ml():
    ml = muat_laporan_ml() or {}
    terbaik = ml.get("kepadatan", {}).get("uji", {})
    return {
        "aktif": prediksi_ml_tersedia(),
        "model_waktu": ml.get("waktu", {}).get("model_terpilih"),
        "model_kepadatan": ml.get("kepadatan", {}).get("model_terpilih"),
        "akurasi_level_persen": round(terbaik["akurasi_level"] * 100, 1) if "akurasi_level" in terbaik else None,
        "mape_waktu_persen": ml.get("waktu", {}).get("uji", {}).get("mape_waktu_persen"),
    }


def rencanakan_rute(asal, tujuan, jam, prioritas="seimbang", ramah_disabilitas=False, bobot_heuristik=1.0, alfa=None, beta=None, gamma=None, akhir_pekan=False, dengan_keyakinan=True):
    validasi_titik(asal)
    validasi_titik(tujuan)
    if asal == tujuan:
        raise ValueError("Asal dan tujuan tidak boleh sama")
    with graf_dengan_titik(asal, tujuan):
        return _rencanakan_rute_inti(asal, tujuan, jam, prioritas, ramah_disabilitas, bobot_heuristik, alfa, beta, gamma, akhir_pekan, dengan_keyakinan)


def _rencanakan_rute_inti(asal, tujuan, jam, prioritas, ramah_disabilitas, bobot_heuristik, alfa, beta, gamma, akhir_pekan, dengan_keyakinan):
    validasi_simpul(asal)
    validasi_simpul(tujuan)
    if asal == tujuan:
        raise ValueError("Asal dan tujuan tidak boleh sama")
    jam = validasi_jam(jam)
    bobot_heuristik = float(bobot_heuristik)
    if not 1.0 <= bobot_heuristik <= 5.0:
        raise ValueError("Bobot heuristik w harus di antara 1 dan 5")
    bobot = buat_bobot(prioritas, alfa, beta, gamma, ramah_disabilitas, akhir_pekan)
    hasil_baseline_cari = cari_rute_jarak_terpendek(asal, tujuan)
    hasil_ai_cari = cari_rute_informasi(asal, tujuan, jam, bobot, bobot_heuristik=bobot_heuristik, pakai_heuristik=True)
    hasil_optimal_cari = cari_rute_informasi(asal, tujuan, jam, bobot, pakai_heuristik=False, simpan_log=False)
    hasil_baseline = evaluasi_rute(hasil_baseline_cari["jalur"], jam, bobot)
    hasil_ai = evaluasi_rute(hasil_ai_cari["jalur"], jam, bobot)
    hasil_optimal = evaluasi_rute(hasil_optimal_cari["jalur"], jam, bobot)
    for hasil, pencarian in ((hasil_baseline, hasil_baseline_cari), (hasil_ai, hasil_ai_cari), (hasil_optimal, hasil_optimal_cari)):
        hasil["jumlah_ekspansi"] = pencarian["jumlah_ekspansi"]
        hasil["jumlah_simpul_unik"] = pencarian["jumlah_simpul_unik"]
        hasil["jumlah_dibangkitkan"] = pencarian["jumlah_dibangkitkan"]
        hasil["durasi_ms"] = round(pencarian["durasi_ms"], 3)
    rute_sama = sama_rute(hasil_baseline_cari["jalur"], hasil_ai_cari["jalur"])
    rasio_optimal = round(hasil_optimal["biaya_ai"] / hasil_ai["biaya_ai"] * 100, 2) if hasil_ai["biaya_ai"] > 0 else 100.0
    graf = muat_graf()
    prioritas = bobot["prioritas"]
    return {
        "permintaan": {
            "asal": asal, "nama_asal": graf["simpul"][asal]["nama"],
            "tujuan": tujuan, "nama_tujuan": graf["simpul"][tujuan]["nama"],
            "jam": jam, "jam_teks": format_jam(jam), "periode": label_periode(jam),
            "prioritas": prioritas, "label_prioritas": PRESET_PRIORITAS[prioritas]["label"],
            "ramah_disabilitas": bool(ramah_disabilitas), "bobot_heuristik": bobot_heuristik,
            "akhir_pekan": bool(akhir_pekan), "kategori_hari": "Akhir pekan" if akhir_pekan else "Hari kerja",
        },
        "bobot": bobot,
        "baseline": hasil_baseline,
        "ai": hasil_ai,
        "optimal_ucs": hasil_optimal,
        "rute_sama": rute_sama,
        "perbandingan": {
            "hemat_waktu_menit": round(hasil_baseline["waktu_total_menit"] - hasil_ai["waktu_total_menit"], 1),
            "hemat_waktu_persen": hitung_persen(hasil_baseline["waktu_total_menit"], hasil_ai["waktu_total_menit"]),
            "selisih_tarif": hasil_ai["tarif"]["total"] - hasil_baseline["tarif"]["total"],
            "selisih_transit": hasil_ai["jumlah_transit"] - hasil_baseline["jumlah_transit"],
            "turun_kepadatan_persen": hitung_persen(hasil_baseline["kepadatan_rata_persen"], hasil_ai["kepadatan_rata_persen"]),
            "naik_kenyamanan_poin": round(hasil_ai["indeks_kenyamanan"] - hasil_baseline["indeks_kenyamanan"], 1),
            "efisiensi_biaya_persen": hitung_persen(hasil_baseline["biaya_ai"], hasil_ai["biaya_ai"]),
            "rasio_optimalitas_persen": rasio_optimal,
            "batas_suboptimal": f"≤ {bobot_heuristik:g} × optimal",
            "hemat_ekspansi_vs_ucs_persen": hitung_persen(hasil_optimal["jumlah_ekspansi"], hasil_ai["jumlah_ekspansi"]),
        },
        "keputusan": putuskan_rekomendasi(hasil_baseline["biaya_ai"], hasil_ai["biaya_ai"], rute_sama),
        "keyakinan": None if rute_sama or not dengan_keyakinan else hitung_keyakinan(hasil_baseline_cari["jalur"], hasil_ai_cari["jalur"], jam, bobot),
        "xai": buat_penjelasan_xai(hasil_baseline, hasil_ai, jam, bobot, rute_sama),
        "log_iterasi": {
            "ai": hasil_ai_cari["log_iterasi"],
            "baseline": hasil_baseline_cari["log_iterasi"],
            "dipotong": hasil_ai_cari["jumlah_ekspansi"] > BATAS_LOG_ITERASI,
        },
        "prediksi_ml": info_prediksi_ml(),
        "lalu_lintas_live": info_lalu_lintas_live(),
    }


def jumlahkan_tahapan(tahapan):
    waktu = round(sum(item["waktu_menit"] for item in tahapan), 1)
    level = [item["kepadatan"]["persen"] for item in tahapan]
    return {
        "waktu_menit": waktu,
        "durasi_teks": format_durasi(waktu),
        "jarak_km": round(sum(item["jarak_km"] for item in tahapan), 2),
        "transit": sum(item["transit"] for item in tahapan),
        "tarif": sum(item["tarif"] for item in tahapan),
        "jumlah_tahap": len(tahapan),
        "kepadatan_level": level_kepadatan(max(level) / 100) if level else "Sepi",
    }


def rencanakan_rute_berantai(daftar_titik, jam, prioritas="seimbang", ramah_disabilitas=False, akhir_pekan=False, bobot_heuristik=1.0):
    daftar_titik = [kode for kode in daftar_titik if kode]
    if len(daftar_titik) < 2:
        raise ValueError("Minimal butuh titik asal dan tujuan")
    if len(daftar_titik) - 2 > BATAS_TITIK_SINGGAH:
        raise ValueError(f"Maksimal {BATAS_TITIK_SINGGAH} tujuan tambahan")
    for kode in daftar_titik:
        validasi_titik(kode)
    for kode_a, kode_b in zip(daftar_titik, daftar_titik[1:]):
        if kode_a == kode_b:
            raise ValueError("Dua titik berurutan tidak boleh sama")
    jam = validasi_jam(jam)
    bobot = buat_bobot(prioritas, ramah_disabilitas=ramah_disabilitas, akhir_pekan=akhir_pekan)
    info = {kode: info_titik(kode) for kode in daftar_titik}
    tahapan = []
    hasil_tahap = []
    jam_berjalan = jam
    for nomor, (kode_a, kode_b) in enumerate(zip(daftar_titik, daftar_titik[1:]), start=1):
        hasil = rencanakan_rute(kode_a, kode_b, jam_berjalan % 24, prioritas, ramah_disabilitas, bobot_heuristik=bobot_heuristik, akhir_pekan=akhir_pekan, dengan_keyakinan=len(daftar_titik) == 2)
        hasil_tahap.append(hasil)
        tahapan.append(ringkas_tahap(nomor, hasil["ai"], info[kode_a]["nama"], info[kode_b]["nama"], jam_berjalan % 24))
        jam_berjalan += hasil["ai"]["waktu_total_menit"] / 60
    if len(hasil_tahap) == 1:
        hasil = hasil_tahap[0]
    else:
        hasil = {
            "permintaan": {
                "asal": daftar_titik[0], "nama_asal": info[daftar_titik[0]]["nama"],
                "tujuan": daftar_titik[-1], "nama_tujuan": info[daftar_titik[-1]]["nama"],
                "jam": jam, "jam_teks": format_jam(jam), "periode": label_periode(jam),
                "prioritas": bobot["prioritas"], "label_prioritas": PRESET_PRIORITAS[bobot["prioritas"]]["label"],
                "ramah_disabilitas": bool(ramah_disabilitas),
                "akhir_pekan": bool(akhir_pekan), "kategori_hari": "Akhir pekan" if akhir_pekan else "Hari kerja",
            },
            "prediksi_ml": info_prediksi_ml(),
            "lalu_lintas_live": info_lalu_lintas_live(),
            "detail_tahap": [{"permintaan": item["permintaan"], "ai": item["ai"], "baseline": item["baseline"], "keputusan": item["keputusan"], "keyakinan": item["keyakinan"], "xai": item["xai"], "perbandingan": item["perbandingan"], "rute_sama": item["rute_sama"]} for item in hasil_tahap],
        }
    hasil["titik"] = [info[kode] for kode in daftar_titik]
    hasil["tahapan"] = tahapan
    hasil["total"] = {**jumlahkan_tahapan(tahapan), "waktu_tiba": format_jam(jam_berjalan)}
    return hasil


def rute_alternatif(asal, tujuan, jam, prioritas_aktif="seimbang", ramah_disabilitas=False, akhir_pekan=False, batas=3):
    validasi_titik(asal)
    validasi_titik(tujuan)
    if asal == tujuan:
        raise ValueError("Asal dan tujuan tidak boleh sama")
    jam = validasi_jam(jam)
    prioritas_aktif = ALIAS_PRIORITAS.get(prioritas_aktif, prioritas_aktif)
    daftar = []
    dilihat = {}
    pengali = {}

    def tambah(jalur, kode, bobot, wajib=False):
        kunci = kunci_rute(jalur)
        for langkah in kunci:
            pengali[langkah] = pengali.get(langkah, 1.0) * PENGALI_PENALTI_ALTERNATIF
        if kunci in dilihat:
            if kode:
                dilihat[kunci]["prioritas"].append(kode)
            return
        hasil = evaluasi_rute(jalur, jam, bobot)
        item = {
            "prioritas": [kode] if kode else [],
            "moda": ringkas_moda(hasil["langkah"]),
            "langkah": hasil["langkah"],
            "titik_transit": hasil["titik_transit"],
            "waktu_menit": hasil["waktu_total_menit"],
            "durasi_teks": format_durasi(hasil["waktu_total_menit"]),
            "waktu_tiba": hasil["waktu_tiba"],
            "tarif": hasil["tarif"]["total"],
            "transit": hasil["jumlah_transit"],
            "jarak_km": hasil["jarak_km"],
            "kepadatan": hasil["status_kepadatan"],
            "segmen_peta": hasil["segmen_peta"],
        }
        item["wajib"] = wajib
        dilihat[kunci] = item
        daftar.append(item)

    with graf_dengan_titik(asal, tujuan) as graf:
        for kode in PRESET_PRIORITAS:
            bobot = buat_bobot(kode, ramah_disabilitas=ramah_disabilitas, akhir_pekan=akhir_pekan)
            tambah(cari_rute_informasi(asal, tujuan, jam, bobot, simpan_log=False)["jalur"], kode, bobot)
        bobot = buat_bobot(prioritas_aktif, ramah_disabilitas=ramah_disabilitas, akhir_pekan=akhir_pekan)
        ojek_langsung = (asal, tujuan, LINE_OJEK)
        if (ojek_langsung,) in dilihat:
            hindari_ojek = {(jalur["asal"], jalur["tujuan"], LINE_OJEK): PENGALI_OJEK_ANGKUTAN_UMUM for daftar_jalur in graf["tetangga"].values() for jalur in daftar_jalur if jalur["line"] == LINE_OJEK}
            hindari_ojek[ojek_langsung] = math.inf
            try:
                tambah(cari_rute_informasi(asal, tujuan, jam, bobot, simpan_log=False, pengali_jalur=hindari_ojek)["jalur"], None, bobot, wajib=True)
            except ValueError:
                pass
        for _ in range(JUMLAH_PERCOBAAN_ALTERNATIF):
            if len(daftar) >= batas + 1:
                break
            tambah(cari_rute_informasi(asal, tujuan, jam, bobot, simpan_log=False, pengali_jalur=pengali)["jalur"], None, bobot)
    tercepat = min(item["waktu_menit"] for item in daftar)
    daftar = [item for item in daftar if item["prioritas"] or item["wajib"] or item["waktu_menit"] <= tercepat * BATAS_WAKTU_ALTERNATIF]
    ukuran = {
        "Tercepat": lambda item: item["waktu_menit"],
        "Termurah": lambda item: item["tarif"],
        "Paling sepi": lambda item: item["kepadatan"]["persen"],
        "Sedikit transit": lambda item: item["transit"],
    }
    angkutan_umum = None
    for item in daftar:
        wajib = item.pop("wajib")
        item["label"] = ["Angkutan umum"] if wajib else []
        if wajib:
            angkutan_umum = item
    daftar.sort(key=lambda item: item["waktu_menit"])
    aktif = next((item for item in daftar if prioritas_aktif in item["prioritas"]), None)
    terpilih = daftar[:batas]
    penting = [item for item in (aktif, angkutan_umum) if item]
    if any(item not in terpilih for item in penting):
        lainnya = [item for item in daftar if item not in penting][:max(0, batas - len(penting))]
        terpilih = [item for item in daftar if item in penting or item in lainnya]
    if len(terpilih) > 1:
        for label, fungsi in ukuran.items():
            nilai_terbaik = min(fungsi(item) for item in terpilih)
            terbaik = [item for item in terpilih if fungsi(item) == nilai_terbaik]
            if len(terbaik) == 1 and len(terbaik[0]["label"]) < BATAS_LABEL_RUTE:
                terbaik[0]["label"].append(label)
    for item in terpilih:
        item["aktif"] = item is aktif
        item["label_prioritas"] = [PRESET_PRIORITAS[kode]["label"] for kode in item["prioritas"]]
    return terpilih


def normalisasi_akhir(akhir):
    if akhir is True:
        return 0
    if akhir is False or akhir is None:
        return None
    return int(akhir)


def hitung_biaya_urutan(urutan, matriks, akhir):
    indeks_akhir = normalisasi_akhir(akhir)
    biaya = matriks[0][urutan[0]]
    for indeks_a, indeks_b in zip(urutan, urutan[1:]):
        biaya += matriks[indeks_a][indeks_b]
    if indeks_akhir is not None:
        biaya += matriks[urutan[-1]][indeks_akhir]
    return biaya


def daftar_tetangga_urutan(urutan):
    hasil = []
    panjang = len(urutan)
    for i in range(panjang):
        for j in range(i + 1, panjang):
            tukar = list(urutan)
            tukar[i], tukar[j] = tukar[j], tukar[i]
            hasil.append(("tukar", tuple(tukar)))
            if j - i >= 2:
                balik = list(urutan[:i]) + list(reversed(urutan[i:j + 1])) + list(urutan[j + 1:])
                hasil.append(("2-opt", tuple(balik)))
    return hasil


def jalankan_hill_climbing(urutan_awal, matriks, akhir):
    urutan = tuple(urutan_awal)
    biaya = hitung_biaya_urutan(urutan, matriks, akhir)
    evaluasi = 1
    riwayat = [{"evaluasi": evaluasi, "biaya": round(biaya, 3)}]
    while True:
        terbaik = None
        for _, kandidat in daftar_tetangga_urutan(urutan):
            nilai = hitung_biaya_urutan(kandidat, matriks, akhir)
            evaluasi += 1
            if nilai + 1e-9 < biaya and (terbaik is None or nilai < terbaik[0]):
                terbaik = (nilai, kandidat)
        if terbaik is None:
            break
        biaya, urutan = terbaik
        riwayat.append({"evaluasi": evaluasi, "biaya": round(biaya, 3)})
    return {"urutan": list(urutan), "biaya": biaya, "riwayat": riwayat, "jumlah_evaluasi": evaluasi}


def jalankan_simulated_annealing(urutan_awal, matriks, akhir, benih=42, suhu_awal=None, laju_pendinginan=0.95, iterasi_per_suhu=25, suhu_akhir=0.05, batas_iterasi=4000):
    pengacak = random.Random(benih)
    urutan = list(urutan_awal)
    biaya = hitung_biaya_urutan(urutan, matriks, akhir)
    terbaik_urutan, terbaik_biaya = list(urutan), biaya
    suhu = suhu_awal if suhu_awal is not None else max(1.0, 0.3 * biaya)
    suhu_mula = suhu
    riwayat = []
    iterasi = 0
    diterima_memburuk = 0
    while suhu > suhu_akhir and iterasi < batas_iterasi and len(urutan) > 1:
        for _ in range(iterasi_per_suhu):
            iterasi += 1
            i, j = sorted(pengacak.sample(range(len(urutan)), 2))
            if pengacak.random() < 0.5:
                kandidat = list(urutan)
                kandidat[i], kandidat[j] = kandidat[j], kandidat[i]
            else:
                kandidat = urutan[:i] + list(reversed(urutan[i:j + 1])) + urutan[j + 1:]
            nilai = hitung_biaya_urutan(kandidat, matriks, akhir)
            selisih = nilai - biaya
            if selisih < 0 or pengacak.random() < math.exp(-selisih / suhu):
                if selisih > 0:
                    diterima_memburuk += 1
                urutan, biaya = kandidat, nilai
                if biaya < terbaik_biaya - 1e-9:
                    terbaik_urutan, terbaik_biaya = list(urutan), biaya
            if iterasi <= 20 or iterasi % 5 == 0:
                riwayat.append({"iterasi": iterasi, "sekarang": round(biaya, 3), "terbaik": round(terbaik_biaya, 3), "suhu": round(suhu, 4)})
        suhu *= laju_pendinginan
    return {
        "urutan": terbaik_urutan, "biaya": terbaik_biaya, "riwayat": riwayat, "jumlah_evaluasi": iterasi,
        "parameter": {"benih": benih, "suhu_awal": round(suhu_mula, 3), "laju_pendinginan": laju_pendinginan, "iterasi_per_suhu": iterasi_per_suhu, "suhu_akhir": suhu_akhir},
        "diterima_memburuk": diterima_memburuk,
    }


def jalankan_brute_force(jumlah_titik, matriks, akhir):
    terbaik = None
    jumlah = 0
    for urutan in itertools.permutations(range(1, jumlah_titik + 1)):
        jumlah += 1
        nilai = hitung_biaya_urutan(urutan, matriks, akhir)
        if terbaik is None or nilai < terbaik[0] - 1e-9:
            terbaik = (nilai, list(urutan))
    return {"urutan": terbaik[1], "biaya": terbaik[0], "jumlah_evaluasi": jumlah}


def cari_biaya_pasangan(asal, tujuan, jam, bobot):
    with pakai_jadwal(False), graf_dengan_titik(asal, tujuan):
        hasil = cari_rute_informasi(asal, tujuan, jam, bobot, simpan_log=False)
        ringkasan = evaluasi_rute(hasil["jalur"], jam, bobot)
    return hasil["biaya"], ringkasan["waktu_total_menit"]


def optimasi_multi_tujuan(asal, daftar_singgah, jam, prioritas="seimbang", ramah_disabilitas=False, kembali_ke_asal=False, benih=42, akhir_pekan=False, tujuan=None):
    validasi_titik(asal)
    jam = validasi_jam(jam)
    daftar_singgah = list(dict.fromkeys(daftar_singgah))
    for kode in daftar_singgah:
        validasi_titik(kode)
    if asal in daftar_singgah:
        raise ValueError("Tujuan tambahan tidak boleh sama dengan titik asal")
    if tujuan is not None:
        validasi_titik(tujuan)
        if tujuan in daftar_singgah:
            raise ValueError("Tujuan tambahan tidak boleh sama dengan tujuan akhir")
    if not 2 <= len(daftar_singgah) <= BATAS_TITIK_SINGGAH:
        raise ValueError(f"Jumlah tujuan tambahan harus 2 sampai {BATAS_TITIK_SINGGAH}")
    bobot = buat_bobot(prioritas, ramah_disabilitas=ramah_disabilitas, akhir_pekan=akhir_pekan)
    titik = [asal] + daftar_singgah
    if tujuan is not None and tujuan != asal:
        titik.append(tujuan)
        akhir = len(titik) - 1
    elif tujuan == asal or kembali_ke_asal:
        akhir = 0
    else:
        akhir = None
    jumlah = len(titik)
    matriks = [[0.0] * jumlah for _ in range(jumlah)]
    matriks_waktu = [[0.0] * jumlah for _ in range(jumlah)]
    waktu_mulai = time.perf_counter()
    for i in range(jumlah):
        for j in range(jumlah):
            if i == j or j == 0 and akhir != 0 or akhir not in (None, 0) and i == akhir:
                continue
            matriks[i][j], matriks_waktu[i][j] = cari_biaya_pasangan(titik[i], titik[j], jam, bobot)
    durasi_matriks = (time.perf_counter() - waktu_mulai) * 1000
    urutan_input = list(range(1, len(daftar_singgah) + 1))
    biaya_input = hitung_biaya_urutan(urutan_input, matriks, akhir)
    waktu_mulai = time.perf_counter()
    hasil_hc = jalankan_hill_climbing(urutan_input, matriks, akhir)
    durasi_hc = (time.perf_counter() - waktu_mulai) * 1000
    waktu_mulai = time.perf_counter()
    hasil_sa = jalankan_simulated_annealing(urutan_input, matriks, akhir, benih=benih)
    durasi_sa = (time.perf_counter() - waktu_mulai) * 1000
    waktu_mulai = time.perf_counter()
    hasil_bf = jalankan_brute_force(len(daftar_singgah), matriks, akhir)
    durasi_bf = (time.perf_counter() - waktu_mulai) * 1000

    def kunjungan(urutan):
        return [0] + list(urutan) + ([akhir] if akhir is not None else [])

    def ringkas(urutan, biaya):
        indeks = kunjungan(urutan)
        return {
            "biaya": round(biaya, 3),
            "urutan_kode": [titik[i] for i in indeks],
            "perkiraan_waktu_menit": round(sum(matriks_waktu[a][b] for a, b in zip(indeks, indeks[1:])), 1),
        }

    def rasio(biaya):
        return round(hasil_bf["biaya"] / biaya * 100, 2) if biaya > 0 else 100.0

    return {
        "permintaan": {"asal": asal, "singgah": daftar_singgah, "tujuan": tujuan, "jam": jam, "jam_teks": format_jam(jam), "prioritas": bobot["prioritas"], "ramah_disabilitas": bool(ramah_disabilitas), "kembali_ke_asal": akhir == 0},
        "titik": [info_titik(kode) for kode in titik],
        "matriks_biaya": [[round(nilai, 2) for nilai in baris] for baris in matriks],
        "durasi_matriks_ms": round(durasi_matriks, 2),
        "urutan_input": ringkas(urutan_input, biaya_input),
        "hill_climbing": {**ringkas(hasil_hc["urutan"], hasil_hc["biaya"]), "jumlah_evaluasi": hasil_hc["jumlah_evaluasi"], "durasi_ms": round(durasi_hc, 3), "rasio_optimalitas_persen": rasio(hasil_hc["biaya"])},
        "simulated_annealing": {**ringkas(hasil_sa["urutan"], hasil_sa["biaya"]), "jumlah_evaluasi": hasil_sa["jumlah_evaluasi"], "durasi_ms": round(durasi_sa, 3), "parameter": hasil_sa["parameter"], "diterima_memburuk": hasil_sa["diterima_memburuk"], "rasio_optimalitas_persen": rasio(hasil_sa["biaya"])},
        "brute_force": {**ringkas(hasil_bf["urutan"], hasil_bf["biaya"]), "jumlah_evaluasi": hasil_bf["jumlah_evaluasi"], "durasi_ms": round(durasi_bf, 3)},
        "hemat_vs_input_persen": hitung_persen(biaya_input, hasil_sa["biaya"]),
        "prediksi_ml": info_prediksi_ml(),
    }


def rencanakan_perjalanan(asal, tujuan, jam, singgah=None, prioritas="seimbang", ramah_disabilitas=False, akhir_pekan=False, atur_urutan=False, bobot_heuristik=1.0):
    singgah = [kode for kode in (singgah or []) if kode]
    if atur_urutan and len(singgah) >= 2:
        optimasi = optimasi_multi_tujuan(asal, singgah, jam, prioritas, ramah_disabilitas, akhir_pekan=akhir_pekan, tujuan=tujuan)
        urutan_terbaik = optimasi["simulated_annealing"]["urutan_kode"]
        if urutan_terbaik[-1] != tujuan:
            urutan_terbaik = urutan_terbaik + [tujuan]
        urutan_awal = [asal] + singgah + [tujuan]
        hasil = rencanakan_rute_berantai(urutan_terbaik, jam, prioritas, ramah_disabilitas, akhir_pekan, bobot_heuristik)
        if urutan_terbaik == urutan_awal:
            waktu_awal = hasil["total"]["waktu_menit"]
        else:
            awal = rencanakan_rute_berantai(urutan_awal, jam, prioritas, ramah_disabilitas, akhir_pekan, bobot_heuristik)
            waktu_awal = awal["total"]["waktu_menit"]
            if _PAKAI_JADWAL.get() and waktu_awal < hasil["total"]["waktu_menit"]:
                hasil, urutan_terbaik = awal, urutan_awal
        hemat = round(max(0.0, waktu_awal - hasil["total"]["waktu_menit"]), 1)
        hasil["optimasi_urutan"] = {
            "algoritma": "Simulated Annealing",
            "urutan_awal": [info_titik(kode)["nama"] for kode in urutan_awal],
            "urutan_terbaik": [item["nama"] for item in hasil["titik"]],
            "urutan_berubah": urutan_terbaik != urutan_awal,
            "waktu_awal_menit": waktu_awal,
            "waktu_awal_teks": format_durasi(waktu_awal),
            "waktu_terbaik_menit": hasil["total"]["waktu_menit"],
            "waktu_terbaik_teks": hasil["total"]["durasi_teks"],
            "hemat_menit": hemat,
            "hemat_teks": format_durasi(hemat),
            "hemat_persen": hitung_persen(waktu_awal, waktu_awal - hemat) if waktu_awal > 0 else 0.0,
            "sama_dengan_brute_force": abs(optimasi["simulated_annealing"]["biaya"] - optimasi["brute_force"]["biaya"]) < 1e-6,
            "jumlah_urutan_dicek_brute_force": optimasi["brute_force"]["jumlah_evaluasi"],
            "jumlah_iterasi_sa": optimasi["simulated_annealing"]["jumlah_evaluasi"],
        }
    else:
        hasil = rencanakan_rute_berantai([asal] + singgah + [tujuan], jam, prioritas, ramah_disabilitas, akhir_pekan, bobot_heuristik)
        hasil["optimasi_urutan"] = None
    hasil["alternatif"] = rute_alternatif(asal, tujuan, jam, prioritas, ramah_disabilitas, akhir_pekan) if not singgah else []
    return hasil


def ringkas_hasil_skenario(skenario, hasil):
    baseline = hasil["baseline"]
    ai = hasil["ai"]
    optimal = hasil["optimal_ucs"]
    return {
        "kode": skenario["kode"],
        "fokus": skenario.get("fokus", ""),
        "asal": hasil["permintaan"]["nama_asal"],
        "tujuan": hasil["permintaan"]["nama_tujuan"],
        "jam": hasil["permintaan"]["jam_teks"],
        "periode": hasil["permintaan"]["periode"],
        "jam_sibuk": hasil["permintaan"]["periode"].startswith("jam sibuk"),
        "prioritas": skenario["prioritas"],
        "ramah_disabilitas": skenario["ramah_disabilitas"],
        "baseline_waktu": baseline["waktu_total_menit"],
        "ai_waktu": ai["waktu_total_menit"],
        "hemat_waktu_menit": hasil["perbandingan"]["hemat_waktu_menit"],
        "hemat_waktu_persen": hasil["perbandingan"]["hemat_waktu_persen"],
        "baseline_tarif": baseline["tarif"]["total"],
        "ai_tarif": ai["tarif"]["total"],
        "baseline_transit": baseline["jumlah_transit"],
        "ai_transit": ai["jumlah_transit"],
        "baseline_kepadatan": baseline["kepadatan_rata_persen"],
        "ai_kepadatan": ai["kepadatan_rata_persen"],
        "turun_kepadatan_persen": hasil["perbandingan"]["turun_kepadatan_persen"],
        "baseline_kenyamanan": baseline["indeks_kenyamanan"],
        "ai_kenyamanan": ai["indeks_kenyamanan"],
        "baseline_tangga": baseline["tingkat_tangga"],
        "ai_tangga": ai["tingkat_tangga"],
        "baseline_biaya": baseline["biaya_ai"],
        "ai_biaya": ai["biaya_ai"],
        "optimal_biaya": optimal["biaya_ai"],
        "efisiensi_biaya_persen": hasil["perbandingan"]["efisiensi_biaya_persen"],
        "rasio_optimalitas_persen": hasil["perbandingan"]["rasio_optimalitas_persen"],
        "ekspansi_baseline": baseline["jumlah_ekspansi"],
        "ekspansi_ai": ai["jumlah_ekspansi"],
        "ekspansi_ucs": optimal["jumlah_ekspansi"],
        "ms_baseline": baseline["durasi_ms"],
        "ms_ai": ai["durasi_ms"],
        "ms_ucs": optimal["durasi_ms"],
        "kategori_hari": hasil["permintaan"]["kategori_hari"],
        "moda_baseline": ringkas_moda(baseline["langkah"]),
        "moda_ai": ringkas_moda(ai["langkah"]),
        "baseline_durasi_teks": format_durasi(baseline["waktu_total_menit"]),
        "ai_durasi_teks": format_durasi(ai["waktu_total_menit"]),
        "hemat_durasi_teks": format_durasi(max(0.0, hasil["perbandingan"]["hemat_waktu_menit"])),
        "rute_baseline": " → ".join(f"{langkah['naik_di']} ({langkah['nama_line']})" for langkah in baseline["langkah"]) + f" → {baseline['langkah'][-1]['turun_di']}",
        "rute_ai": " → ".join(f"{langkah['naik_di']} ({langkah['nama_line']})" for langkah in ai["langkah"]) + f" → {ai['langkah'][-1]['turun_di']}",
        "rute_sama": hasil["rute_sama"],
        "xai": hasil["xai"]["ringkasan"],
    }


def rata_rata(daftar):
    return round(sum(daftar) / len(daftar), 2) if daftar else 0.0


def ringkas_kelompok(baris):
    return {
        "jumlah_skenario": len(baris),
        "rata_hemat_waktu_menit": rata_rata([item["hemat_waktu_menit"] for item in baris]),
        "rata_hemat_waktu_persen": rata_rata([item["hemat_waktu_persen"] for item in baris]),
        "rata_turun_kepadatan_persen": rata_rata([item["turun_kepadatan_persen"] for item in baris]),
        "rata_efisiensi_biaya_persen": rata_rata([item["efisiensi_biaya_persen"] for item in baris]),
        "rata_selisih_tarif": rata_rata([item["ai_tarif"] - item["baseline_tarif"] for item in baris]),
        "rata_selisih_transit": rata_rata([item["ai_transit"] - item["baseline_transit"] for item in baris]),
        "rata_rasio_optimalitas_persen": rata_rata([item["rasio_optimalitas_persen"] for item in baris]),
        "minimum_rasio_optimalitas_persen": min((item["rasio_optimalitas_persen"] for item in baris), default=0.0),
        "rata_ekspansi_ai": rata_rata([item["ekspansi_ai"] for item in baris]),
        "rata_ekspansi_ucs": rata_rata([item["ekspansi_ucs"] for item in baris]),
        "rata_ms_ai": rata_rata([item["ms_ai"] for item in baris]),
        "rata_ms_ucs": rata_rata([item["ms_ucs"] for item in baris]),
        "persen_ai_tidak_lebih_buruk": round(sum(1 for item in baris if item["ai_biaya"] <= item["baseline_biaya"] + 1e-6) / len(baris) * 100, 1) if baris else 0.0,
        "jumlah_rute_berbeda": sum(1 for item in baris if not item["rute_sama"]),
    }


def jalankan_evaluasi(daftar_skenario=None, bobot_heuristik=1.0):
    daftar_skenario = daftar_skenario or SKENARIO_EVALUASI
    baris = []
    for skenario in daftar_skenario:
        with pakai_jadwal():
            hasil = rencanakan_rute(skenario["asal"], skenario["tujuan"], skenario["jam"], skenario["prioritas"], skenario["ramah_disabilitas"], bobot_heuristik=bobot_heuristik, akhir_pekan=skenario.get("akhir_pekan", False))
        baris.append(ringkas_hasil_skenario(skenario, hasil))
    return {
        "bobot_heuristik": bobot_heuristik,
        "skenario": baris,
        "ringkasan": {
            "semua": ringkas_kelompok(baris),
            "jam_sibuk": ringkas_kelompok([item for item in baris if item["jam_sibuk"]]),
            "di_luar_jam_sibuk": ringkas_kelompok([item for item in baris if not item["jam_sibuk"]]),
        },
    }


def jalankan_analisis_sensitivitas_w(daftar_w=(1.0, 1.25, 1.5, 2.0, 3.0)):
    hasil = []
    for nilai_w in daftar_w:
        evaluasi = jalankan_evaluasi(bobot_heuristik=nilai_w)
        ringkasan = evaluasi["ringkasan"]["semua"]
        hasil.append({
            "w": nilai_w,
            "rata_ekspansi_ai": ringkasan["rata_ekspansi_ai"],
            "rata_ekspansi_ucs": ringkasan["rata_ekspansi_ucs"],
            "rata_rasio_optimalitas_persen": ringkasan["rata_rasio_optimalitas_persen"],
            "minimum_rasio_optimalitas_persen": ringkasan["minimum_rasio_optimalitas_persen"],
            "rata_ms_ai": ringkasan["rata_ms_ai"],
        })
    return hasil


def ambil_kepadatan_jaringan(jam, akhir_pekan=False):
    jam = validasi_jam(jam)
    graf = muat_graf()
    return {
        "jam": jam,
        "jam_teks": format_jam(jam),
        "periode": label_periode(jam),
        "akhir_pekan": bool(akhir_pekan),
        "simpul": {kode: round(hitung_kepadatan_simpul(kode, jam, akhir_pekan) * 100) for kode in graf["urutan_simpul"]},
        "kemacetan": hitung_kemacetan_koridor(jam, akhir_pekan),
    }


def hitung_kemacetan_koridor(jam, akhir_pekan=False):
    koridor = {}
    for daftar in muat_graf()["tetangga"].values():
        for jalur in daftar:
            if jalur["moda"] != "TJ":
                continue
            kunci = "|".join([jalur["line"], *sorted((jalur["asal"], jalur["tujuan"]))])
            koridor[kunci] = max(koridor.get(kunci, 1.0), round(perkiraan_segmen(jalur, jam, akhir_pekan)["faktor"], 2))
    return koridor


def ringkas_kpi_evaluasi(evaluasi):
    graf = muat_graf()
    baris = evaluasi["skenario"]
    ml = info_prediksi_ml()
    hemat = [item["hemat_waktu_persen"] for item in baris]
    akurasi_keputusan = (muat_laporan_model() or {}).get("evaluasi_uji", {}).get("akurasi")
    return {
        "akurasi_keputusan_persen": None if akurasi_keputusan is None else round(akurasi_keputusan * 100, 1),
        "akurasi_ml_persen": ml["akurasi_level_persen"],
        "model_ml": ml["model_kepadatan"],
        "rata_efisiensi_waktu_persen": rata_rata(hemat),
        "rata_hemat_menit": rata_rata([item["hemat_waktu_menit"] for item in baris]),
        "jumlah_skenario_lebih_cepat": sum(1 for item in baris if item["hemat_waktu_menit"] > 0.05),
        "jumlah_skenario_lebih_lama": sum(1 for item in baris if item["hemat_waktu_menit"] < -0.05),
        "jumlah_skenario": len(baris),
        "rata_ms_komputasi": rata_rata([item["ms_ai"] for item in baris]),
        "maks_ms_komputasi": round(max((item["ms_ai"] for item in baris), default=0.0), 2),
        "jumlah_simpul": len(graf["simpul"]),
        "jumlah_lin": len([kode for kode in graf["line"] if kode != LINE_JALAN]),
        "jumlah_wilayah": len({simpul.get("wilayah") for simpul in graf["simpul"].values() if simpul.get("wilayah")}),
    }


def ambil_data_jaringan():
    graf = muat_graf()
    daftar_simpul = [graf["simpul"][kode] for kode in graf["urutan_simpul"]]
    jalur_peta = []
    for jalur in graf["jalur"]:
        asal = graf["simpul"][jalur["asal"]]
        tujuan = graf["simpul"][jalur["tujuan"]]
        jalur_peta.append({**jalur, "warna": graf["line"][jalur["line"]]["warna"], "koordinat": koordinat_jalur(jalur, asal, tujuan)})
    return {
        "simpul": [{key: nilai for key, nilai in simpul.items() if key != "jarak_pusat_km"} for simpul in daftar_simpul],
        "line": graf["line"],
        "jalur": jalur_peta,
        "nama_moda": NAMA_MODA,
        "preset_prioritas": PRESET_PRIORITAS,
        "jam_preset": JAM_PRESET,
        "kecepatan_maksimum_kmj": round(graf["kecepatan_maksimum_kmj"], 2),
        "batas_titik_singgah": BATAS_TITIK_SINGGAH,
        "jumlah_wilayah": len({simpul.get("wilayah") for simpul in daftar_simpul if simpul.get("wilayah")}),
        "prediksi_ml": info_prediksi_ml(),
    }
