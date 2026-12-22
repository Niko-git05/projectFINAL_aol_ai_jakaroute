import json
import os
import re
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

import mesin_rute

ALAMAT_NOMINATIM = "https://nominatim.openstreetmap.org/search"
AGEN_PENGGUNA = "JakaRoute/1.0 (proyek edukasi)"
BATAS_WILAYAH = {"lat_min": -6.75, "lat_max": -5.95, "lng_min": 106.35, "lng_max": 107.25}
JEDA_MINIMUM_DETIK = 1.1
BATAS_WAKTU_DETIK = 6.0
PANJANG_MINIMUM_OSM = 3
UKURAN_CACHE_MAKSIMUM = 500
NAMA_KATEGORI = {
    "mall": "Mall", "belanja": "Pusat belanja", "kampus": "Kampus", "rumah_sakit": "Rumah sakit",
    "wisata": "Wisata & tempat umum", "transportasi": "Bandara, terminal & pelabuhan", "kantor": "Perkantoran",
    "perumahan": "Kawasan & perumahan", "osm": "Hasil OpenStreetMap",
}

_KUNCI_OSM = threading.Lock()
_STATUS_OSM = {"terakhir": 0.0}
_CACHE_OSM = {}


def lokasi_berkas_cache():
    folder = Path("/tmp") if os.environ.get("VERCEL") else mesin_rute.FOLDER_DATA
    return folder / "cache_geocode.json"


def normalisasi(teks):
    teks = unicodedata.normalize("NFKD", str(teks).lower())
    teks = "".join(huruf for huruf in teks if not unicodedata.combining(huruf))
    return re.sub(r"[^a-z0-9]+", " ", teks).strip()


def skor_cocok(kata, kandidat):
    if not kata:
        return 0
    terbaik = 0
    for teks in kandidat:
        teks = normalisasi(teks)
        if not teks:
            continue
        if teks == kata:
            terbaik = max(terbaik, 100)
        elif teks.startswith(kata):
            terbaik = max(terbaik, 80)
        elif f" {kata}" in f" {teks}":
            terbaik = max(terbaik, 60)
        elif kata in teks:
            terbaik = max(terbaik, 40)
        elif all(bagian in teks for bagian in kata.split()):
            terbaik = max(terbaik, 30)
    return terbaik


def daftar_tempat_populer():
    return [
        {
            "kode": f"{mesin_rute.PREFIKS_LOKASI}{item['id']}", "nama": item["nama"], "jenis": "tempat", "kategori": item["kategori"],
            "label_kategori": NAMA_KATEGORI.get(item["kategori"], item["kategori"]), "wilayah": item["kota"],
            "lat": item["lat"], "lng": item["lng"], "alias": item.get("alias", []),
        }
        for item in mesin_rute.muat_lokasi_populer().values()
    ]


def cari_lokal(teks, batas=12):
    kata = normalisasi(teks)
    if not kata:
        return []
    graf = mesin_rute.muat_graf_dasar()
    hasil = []
    for kode in graf["urutan_simpul"]:
        simpul = graf["simpul"][kode]
        skor = skor_cocok(kata, [simpul["nama"], f"stasiun {simpul['nama']}", f"halte {simpul['nama']}", simpul.get("wilayah", "")])
        if skor:
            hasil.append((skor + 5, {"kode": kode, "nama": simpul["nama"], "jenis": "simpul", "kategori": simpul["moda"], "wilayah": simpul.get("wilayah", ""), "lat": simpul["lat"], "lng": simpul["lng"]}))
    for item in daftar_tempat_populer():
        skor = skor_cocok(kata, [item["nama"], *item["alias"], item["wilayah"]])
        if skor:
            hasil.append((skor, item))
    hasil.sort(key=lambda pasangan: (-pasangan[0], pasangan[1]["nama"]))
    return [item for _, item in hasil[:batas]]


def muat_cache_berkas():
    if _CACHE_OSM:
        return
    try:
        _CACHE_OSM.update(json.loads(lokasi_berkas_cache().read_text(encoding="utf-8")))
    except (OSError, ValueError):
        pass


def simpan_cache_berkas():
    try:
        isi = dict(list(_CACHE_OSM.items())[-UKURAN_CACHE_MAKSIMUM:])
        lokasi_berkas_cache().write_text(json.dumps(isi, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def minta_nominatim(teks, terbatas=True):
    isian = {"q": teks, "format": "jsonv2", "limit": 5, "countrycodes": "id", "addressdetails": 1, "accept-language": "id"}
    if terbatas:
        isian["viewbox"] = f"{BATAS_WILAYAH['lng_min']},{BATAS_WILAYAH['lat_max']},{BATAS_WILAYAH['lng_max']},{BATAS_WILAYAH['lat_min']}"
        isian["bounded"] = 1
    parameter = urllib.parse.urlencode(isian)
    permintaan = urllib.request.Request(f"{ALAMAT_NOMINATIM}?{parameter}", headers={"User-Agent": AGEN_PENGGUNA})
    with urllib.request.urlopen(permintaan, timeout=BATAS_WAKTU_DETIK) as respons:
        return json.loads(respons.read().decode("utf-8"))


def ringkas_hasil_osm(item):
    lat, lng = float(item["lat"]), float(item["lon"])
    alamat = item.get("address", {})
    nama = item.get("name") or item.get("display_name", "").split(",")[0]
    wilayah = alamat.get("city") or alamat.get("town") or alamat.get("county") or alamat.get("state") or ""
    return {
        "kode": mesin_rute.kode_osm(lat, lng, nama), "nama": nama, "jenis": "osm", "kategori": "osm",
        "label_kategori": NAMA_KATEGORI["osm"], "wilayah": wilayah, "alamat": item.get("display_name", ""), "lat": lat, "lng": lng,
    }


def di_dalam_wilayah(lat, lng):
    return BATAS_WILAYAH["lat_min"] <= lat <= BATAS_WILAYAH["lat_max"] and BATAS_WILAYAH["lng_min"] <= lng <= BATAS_WILAYAH["lng_max"]


def minta_dengan_jeda(peminta, *argumen):
    jeda = JEDA_MINIMUM_DETIK - (time.time() - _STATUS_OSM["terakhir"])
    if jeda > 0:
        time.sleep(jeda)
    _STATUS_OSM["terakhir"] = time.time()
    return peminta(*argumen)


def cari_osm(teks, peminta=minta_nominatim):
    kata = normalisasi(teks)
    if len(kata) < PANJANG_MINIMUM_OSM:
        return []
    with _KUNCI_OSM:
        muat_cache_berkas()
        if kata in _CACHE_OSM:
            return _CACHE_OSM[kata]
        try:
            mentah = minta_dengan_jeda(peminta, teks)
        except Exception:
            return []
        hasil = [ringkas for ringkas in map(ringkas_hasil_osm, mentah) if di_dalam_wilayah(ringkas["lat"], ringkas["lng"])]
        _CACHE_OSM[kata] = hasil
        simpan_cache_berkas()
        return hasil


def cek_di_luar_wilayah(teks, peminta=minta_nominatim):
    kata = normalisasi(teks)
    if len(kata) < PANJANG_MINIMUM_OSM:
        return False
    kunci = f"luar:{kata}"
    with _KUNCI_OSM:
        muat_cache_berkas()
        if kunci in _CACHE_OSM:
            return _CACHE_OSM[kunci]
        try:
            mentah = minta_dengan_jeda(peminta, teks, False)
        except Exception:
            return False
        luar = any(not di_dalam_wilayah(float(item["lat"]), float(item["lon"])) for item in mentah)
        _CACHE_OSM[kunci] = luar
        simpan_cache_berkas()
        return luar


def cari_lokasi(teks, pakai_osm=True, peminta=minta_nominatim):
    lokal = cari_lokal(teks)
    osm = cari_osm(teks, peminta) if pakai_osm and len(lokal) < 3 else []
    nama_lokal = {normalisasi(item["nama"]) for item in lokal}
    osm = [item for item in osm if normalisasi(item["nama"]) not in nama_lokal]
    hasil = lokal + osm
    di_luar = pakai_osm and not hasil and cek_di_luar_wilayah(teks, peminta)
    return {"kata": teks, "hasil": hasil, "dari_osm": bool(osm), "di_luar_wilayah": bool(di_luar)}
