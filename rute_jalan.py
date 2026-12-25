import json
import os
import threading
import time
import urllib.request
from functools import lru_cache
from pathlib import Path

import mesin_rute

ALAMAT_VALHALLA = "https://valhalla1.openstreetmap.de"
ALAMAT_OSRM = {
    "OJEK": ("https://routing.openstreetmap.de/routed-bike", "https://router.project-osrm.org"),
    "JALAN": ("https://routing.openstreetmap.de/routed-foot",),
}
AGEN_PENGGUNA = "JakaRoute/1.0 (proyek edukasi)"
JEDA_MINIMUM_DETIK = 1.1
ANTREAN_MAKSIMUM_DETIK = 3.5
BATAS_WAKTU_MATRIKS_DETIK = 4.0
BATAS_WAKTU_GARIS_DETIK = 8.0
JEDA_SETELAH_GAGAL_DETIK = {"matriks": 60}
JEDA_GAGAL_BAWAAN_DETIK = 10
BATAS_SEL_MATRIKS = 100
UKURAN_CACHE_MAKSIMUM = 3000
TOLERANSI_GARIS_DERAJAT = 0.00005
BATAS_GARIS_KM = {"OJEK": 60.0, "JALAN": 3.0}
PROFIL_MODA = {"OJEK": "motor_scooter", "JALAN": "pedestrian", "TJ": "bus"}
BATAS_JAUH_DARI_JALAN_M = 300
KODE_TANPA_JALAN = {171, 442}
PROFIL_CEK_TERSAMBUNG = "auto"

_KUNCI = threading.Lock()
_STATUS = {"berikutnya": {}, "gagal_terakhir": {}, "cache_dimuat": False}
_CACHE = {"jarak": {}, "garis": {}}
_CACHE_TITIK = {}


def lokasi_berkas_cache():
    folder = Path("/tmp") if os.environ.get("VERCEL") else mesin_rute.FOLDER_DATA
    return folder / "cache_jalan.json"


def muat_cache_berkas():
    with _KUNCI:
        if _STATUS["cache_dimuat"]:
            return
        _STATUS["cache_dimuat"] = True
        try:
            isi = json.loads(lokasi_berkas_cache().read_text(encoding="utf-8"))
            _CACHE["jarak"].update(isi.get("jarak", {}))
            _CACHE["garis"].update(isi.get("garis", {}))
        except (OSError, ValueError, AttributeError):
            pass


def simpan_cache(bagian, isi):
    with _KUNCI:
        _CACHE[bagian].update(isi)
        for kunci in list(_CACHE[bagian])[:-UKURAN_CACHE_MAKSIMUM]:
            del _CACHE[bagian][kunci]
        try:
            lokasi_berkas_cache().write_text(json.dumps(_CACHE, separators=(",", ":")), encoding="utf-8")
        except OSError:
            pass


def sedang_gagal(bagian):
    gagal = _STATUS["gagal_terakhir"].get(bagian)
    return gagal is not None and time.monotonic() - gagal < JEDA_SETELAH_GAGAL_DETIK.get(bagian, JEDA_GAGAL_BAWAAN_DETIK)


def catat_gagal(bagian):
    _STATUS["gagal_terakhir"][bagian] = time.monotonic()


def tunggu_giliran(host):
    with _KUNCI:
        sekarang = time.monotonic()
        mulai = max(sekarang, _STATUS["berikutnya"].get(host, 0.0))
        if mulai - sekarang > ANTREAN_MAKSIMUM_DETIK:
            return False
        _STATUS["berikutnya"][host] = mulai + JEDA_MINIMUM_DETIK
    if mulai > sekarang:
        time.sleep(mulai - sekarang)
    return True


def minta_valhalla(layanan, isi, batas_waktu):
    permintaan = urllib.request.Request(
        f"{ALAMAT_VALHALLA}/{layanan}", data=json.dumps(isi).encode("utf-8"),
        headers={"User-Agent": AGEN_PENGGUNA, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(permintaan, timeout=batas_waktu) as respons:
        return json.loads(respons.read().decode("utf-8"))


def titik_valhalla(titik):
    return {"lat": round(titik[0], 6), "lon": round(titik[1], 6)}


def kunci_pasangan(asal, tujuan, moda="OJEK"):
    return f"{moda}|{asal[0]:.5f},{asal[1]:.5f}|{tujuan[0]:.5f},{tujuan[1]:.5f}"


def susun_permintaan_matriks(daftar_titik, searah):
    graf = mesin_rute.muat_graf_dasar()
    koordinat = {}
    for kode in daftar_titik:
        info = mesin_rute.info_titik(kode)
        koordinat[kode] = (info["lat"], info["lng"])
    tempat = [kode for kode in koordinat if mesin_rute.adalah_titik_tempat(kode)]
    akses = {}
    for kode in tempat:
        dekat = mesin_rute.pilih_simpul_akses(*koordinat[kode], graf)
        akses[kode] = sorted((km, simpul) for simpul, km in dekat.items() if km > mesin_rute.BATAS_JALAN_KAKI_AKSES_KM)
        for _, simpul in akses[kode]:
            koordinat[simpul] = (graf["simpul"][simpul]["lat"], graf["simpul"][simpul]["lng"])
    if searah:
        asal, tujuan = daftar_titik
        sumber = [asal] + [simpul for _, simpul in akses.get(tujuan, []) if simpul != asal]
        sasaran = [tujuan] + [simpul for _, simpul in akses.get(asal, []) if simpul != tujuan]
        return koordinat, sumber[:10], sasaran[:10], False
    simpul_terdekat = [simpul for _, simpul in sorted(item for daftar in akses.values() for item in daftar)]
    sasaran = list(dict.fromkeys([*daftar_titik, *simpul_terdekat]))
    return koordinat, tempat, sasaran[:BATAS_SEL_MATRIKS // max(1, len(tempat))], True


def muat_jarak_jalan(daftar_titik, peminta=None):
    searah = len(daftar_titik) == 2
    daftar_titik = list(dict.fromkeys(kode for kode in daftar_titik if kode))
    if len(daftar_titik) < 2 or not any(mesin_rute.adalah_titik_tempat(kode) for kode in daftar_titik):
        return None
    muat_cache_berkas()
    koordinat, sumber, sasaran, dua_arah = susun_permintaan_matriks(daftar_titik, searah)
    pasangan = [(a, b) for a in sumber for b in sasaran if a != b]
    kunci = {(a, b): kunci_pasangan(koordinat[a], koordinat[b]) for a, b in pasangan}
    if any(nilai not in _CACHE["jarak"] for nilai in kunci.values()):
        minta_matriks(koordinat, sumber, sasaran, peminta or minta_valhalla)
    hasil = {}
    for (a, b), nilai in kunci.items():
        km = _CACHE["jarak"].get(nilai)
        if km:
            hasil[(a, b)] = km
            if dua_arah:
                hasil.setdefault((b, a), km)
    return hasil or None


def minta_matriks(koordinat, sumber, sasaran, peminta):
    if sedang_gagal("matriks") or not tunggu_giliran("valhalla"):
        return
    isi = {
        "sources": [titik_valhalla(koordinat[kode]) for kode in sumber],
        "targets": [titik_valhalla(koordinat[kode]) for kode in sasaran],
        "costing": PROFIL_MODA["OJEK"], "units": "kilometers", "verbose": False,
    }
    try:
        baris_jarak = peminta("sources_to_targets", isi, BATAS_WAKTU_MATRIKS_DETIK)["sources_to_targets"]["distances"]
        baru = {
            kunci_pasangan(koordinat[a], koordinat[b]): round(float(km), 3) if km else None
            for a, baris in zip(sumber, baris_jarak) for b, km in zip(sasaran, baris) if a != b
        }
    except Exception:
        catat_gagal("matriks")
        return
    simpan_cache("jarak", baru)


def urai_polyline(teks, presisi=6):
    titik = []
    nilai = [0, 0]
    posisi = 0
    while posisi < len(teks):
        for sumbu in (0, 1):
            hasil = geser = 0
            while True:
                bita = ord(teks[posisi]) - 63
                posisi += 1
                hasil |= (bita & 0x1F) << geser
                geser += 5
                if bita < 0x20:
                    break
            nilai[sumbu] += ~(hasil >> 1) if hasil & 1 else hasil >> 1
        titik.append((nilai[0] / 10 ** presisi, nilai[1] / 10 ** presisi))
    return titik


def jarak_ke_ruas(titik, awal, akhir):
    dx, dy = akhir[1] - awal[1], akhir[0] - awal[0]
    panjang = dx * dx + dy * dy
    t = 0.0 if panjang == 0 else max(0.0, min(1.0, ((titik[1] - awal[1]) * dx + (titik[0] - awal[0]) * dy) / panjang))
    return ((titik[1] - awal[1] - t * dx) ** 2 + (titik[0] - awal[0] - t * dy) ** 2) ** 0.5


def sederhanakan_garis(titik, toleransi=TOLERANSI_GARIS_DERAJAT):
    if len(titik) < 3:
        return list(titik)
    dipakai = {0, len(titik) - 1}
    tumpukan = [(0, len(titik) - 1)]
    while tumpukan:
        awal, akhir = tumpukan.pop()
        if akhir - awal < 2:
            continue
        terjauh, indeks = max((jarak_ke_ruas(titik[i], titik[awal], titik[akhir]), i) for i in range(awal + 1, akhir))
        if terjauh > toleransi:
            dipakai.add(indeks)
            tumpukan += [(awal, indeks), (indeks, akhir)]
    return [titik[i] for i in sorted(dipakai)]


def susun_garis(jawaban, asal, tujuan, toleransi=TOLERANSI_GARIS_DERAJAT):
    perjalanan = jawaban["trip"]
    titik = [pasangan for bagian in perjalanan["legs"] for pasangan in urai_polyline(bagian["shape"])]
    return rapikan_garis(titik, asal, tujuan, float(perjalanan["summary"]["length"]), toleransi)


def rapikan_garis(titik, asal, tujuan, jarak_km, toleransi=TOLERANSI_GARIS_DERAJAT):
    if not titik:
        raise ValueError("Garis jalan kosong")
    garis = [tuple(asal), *sederhanakan_garis(titik, toleransi), tuple(tujuan)]
    koordinat = []
    for lat, lng in garis:
        pasangan = [round(lat, 5), round(lng, 5)]
        if not koordinat or koordinat[-1] != pasangan:
            koordinat.append(pasangan)
    return {"koordinat": koordinat, "jarak_km": round(jarak_km, 3)}


def isi_permintaan_garis(asal, tujuan, moda):
    return {"locations": [titik_valhalla(asal), titik_valhalla(tujuan)], "costing": PROFIL_MODA[moda], "directions_type": "none", "units": "kilometers"}


def minta_osrm_garis(asal, tujuan, alamat):
    url = (
        f"{alamat}/route/v1/driving/"
        f"{asal[1]:.6f},{asal[0]:.6f};{tujuan[1]:.6f},{tujuan[0]:.6f}"
        "?overview=full&geometries=geojson"
    )
    permintaan = urllib.request.Request(url, headers={"User-Agent": AGEN_PENGGUNA})
    with urllib.request.urlopen(permintaan, timeout=BATAS_WAKTU_GARIS_DETIK) as respons:
        data = json.loads(respons.read().decode("utf-8"))
    if data.get("code") != "Ok":
        raise ValueError("OSRM gagal")
    rute = data["routes"][0]
    titik = [(float(lat), float(lng)) for lng, lat in rute["geometry"]["coordinates"]]
    return rapikan_garis(titik, asal, tujuan, float(rute["distance"]) / 1000)


def daftar_layanan_garis(asal, tujuan, moda, peminta=None):
    yield "valhalla", "garis", lambda: susun_garis((peminta or minta_valhalla)("route", isi_permintaan_garis(asal, tujuan, moda), BATAS_WAKTU_GARIS_DETIK), asal, tujuan)
    if peminta is None:
        for alamat in ALAMAT_OSRM[moda]:
            yield alamat, alamat, lambda alamat=alamat: minta_osrm_garis(asal, tujuan, alamat)


@lru_cache(maxsize=1)
def muat_garis_akses():
    lokasi = mesin_rute.FOLDER_DATA / "garis_akses.json"
    if not lokasi.exists():
        return {}
    return json.loads(lokasi.read_text(encoding="utf-8"))["garis"]


def garis_tersimpan(asal, tujuan, moda):
    kunci = kunci_pasangan(asal, tujuan, moda)
    if kunci in muat_garis_akses():
        return {"koordinat": muat_garis_akses()[kunci]}
    return _CACHE["garis"].get(kunci)


def pasang_garis_tersimpan(hasil):
    muat_cache_berkas()
    rute = [item for tahap in hasil.get("detail_tahap", [hasil]) for item in (tahap["ai"], tahap["baseline"])]
    for item in [*rute, *hasil.get("alternatif", [])]:
        for segmen in item["segmen_peta"]:
            if segmen["cari_garis"]:
                garis = garis_tersimpan(segmen["koordinat"][0], segmen["koordinat"][-1], segmen["moda"])
                if garis:
                    segmen.update({"koordinat": garis["koordinat"], "cari_garis": False})


def muat_garis_jalan(asal, tujuan, moda, peminta=None):
    muat_cache_berkas()
    tersimpan = garis_tersimpan(asal, tujuan, moda)
    if tersimpan:
        return tersimpan
    for host, bagian, minta in daftar_layanan_garis(asal, tujuan, moda, peminta):
        if sedang_gagal(bagian) or not tunggu_giliran(host):
            continue
        try:
            garis = minta()
        except Exception as galat:
            if getattr(galat, "code", None) != 400:
                catat_gagal(bagian)
            continue
        simpan_cache("garis", {kunci_pasangan(asal, tujuan, moda): garis})
        return garis
    return None


def baca_titik(teks):
    try:
        lat, lng = (float(bagian) for bagian in str(teks or "").split(","))
    except ValueError:
        raise ValueError("Titik harus berupa 'lat,lng'") from None
    if not mesin_rute.di_dalam_jabodetabek(lat, lng):
        raise ValueError("Lokasi berada di luar wilayah Jabodetabek")
    return lat, lng


def kode_galat_valhalla(galat):
    if getattr(galat, "code", None) != 400 or not hasattr(galat, "read"):
        return None
    try:
        return json.loads(galat.read().decode("utf-8")).get("error_code")
    except (OSError, ValueError, AttributeError):
        return None


def periksa_titik_valhalla(lat, lng, peminta):
    titik = titik_valhalla((lat, lng))
    try:
        jawaban = peminta("locate", {"locations": [titik], "costing": PROFIL_MODA["JALAN"], "verbose": False}, BATAS_WAKTU_MATRIKS_DETIK)
    except Exception as galat:
        if kode_galat_valhalla(galat) in KODE_TANPA_JALAN:
            return {"bisa": False, "alasan": "jauh_dari_jalan"}
        raise
    tepi = (jawaban[0] if jawaban else {}).get("edges") or []
    jarak = min((mesin_rute.hitung_jarak_haversine_km(lat, lng, float(item["correlated_lat"]), float(item["correlated_lon"])) * 1000 for item in tepi), default=None)
    if jarak is None or jarak > BATAS_JAUH_DARI_JALAN_M:
        return {"bisa": False, "alasan": "jauh_dari_jalan", "jarak_m": None if jarak is None else round(jarak)}
    graf = mesin_rute.muat_graf_dasar()
    simpul = min(graf["simpul"].values(), key=lambda item: mesin_rute.hitung_jarak_haversine_km(lat, lng, item["lat"], item["lng"]))
    if not tunggu_giliran("valhalla"):
        return {"bisa": True, "diperiksa": False}
    isi = {
        "locations": [titik, titik_valhalla((simpul["lat"], simpul["lng"]))], "costing": PROFIL_CEK_TERSAMBUNG,
        "costing_options": {PROFIL_CEK_TERSAMBUNG: {"use_ferry": 0}}, "directions_type": "none", "units": "kilometers",
    }
    try:
        peminta("route", isi, BATAS_WAKTU_GARIS_DETIK)
    except Exception as galat:
        if kode_galat_valhalla(galat) in KODE_TANPA_JALAN:
            return {"bisa": False, "alasan": "terpisah"}
        raise
    return {"bisa": True, "diperiksa": True}


def cek_titik(lat, lng, peminta=None):
    if not mesin_rute.di_dalam_jabodetabek(lat, lng):
        return {"bisa": False, "alasan": "luar_wilayah"}
    kunci = f"{lat:.4f},{lng:.4f}"
    if kunci in _CACHE_TITIK:
        return _CACHE_TITIK[kunci]
    if sedang_gagal("titik") or not tunggu_giliran("valhalla"):
        return {"bisa": True, "diperiksa": False}
    try:
        hasil = periksa_titik_valhalla(lat, lng, peminta or minta_valhalla)
    except Exception:
        catat_gagal("titik")
        return {"bisa": True, "diperiksa": False}
    if hasil.get("diperiksa", True):
        with _KUNCI:
            _CACHE_TITIK[kunci] = hasil
            for lama in list(_CACHE_TITIK)[:-UKURAN_CACHE_MAKSIMUM]:
                del _CACHE_TITIK[lama]
    return hasil


def garis_untuk_permintaan(teks_asal, teks_tujuan, moda):
    if moda not in BATAS_GARIS_KM:
        raise ValueError("'moda' harus OJEK atau JALAN")
    asal, tujuan = baca_titik(teks_asal), baca_titik(teks_tujuan)
    if mesin_rute.hitung_jarak_haversine_km(*asal, *tujuan) > BATAS_GARIS_KM[moda]:
        raise ValueError("Jarak kedua titik terlalu jauh")
    return muat_garis_jalan(asal, tujuan, moda)
