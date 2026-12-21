import json
from bisect import bisect_left
from functools import lru_cache

import mesin_rute

MENIT_SEHARI = 1440
MENIT_MASUK_PERON = 2.0
JAM_OPERASI_ANTARKOTA = (300, 1320)
JAM_OPERASI_SEHARIAN = (300, 300 + MENIT_SEHARI)
TOLERANSI_MENIT = 1e-6


@lru_cache(maxsize=1)
def muat_jadwal_krl():
    lokasi = mesin_rute.FOLDER_DATA / "jadwal_krl.json"
    if not lokasi.exists():
        return {"keberangkatan": {}, "tidak_berhenti": [], "stasiun_dihitung": []}
    return json.loads(lokasi.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def muat_jadwal_resmi():
    lokasi = mesin_rute.FOLDER_DATA / "jadwal_resmi.json"
    return json.loads(lokasi.read_text(encoding="utf-8"))["keberangkatan"] if lokasi.exists() else {}


@lru_cache(maxsize=1)
def susun_urutan_line():
    tetangga = {}
    for jalur in mesin_rute.muat_graf_dasar()["jalur"]:
        if jalur["line"] == mesin_rute.LINE_JALAN:
            continue
        line = tetangga.setdefault(jalur["line"], {})
        line.setdefault(jalur["asal"], {})[jalur["tujuan"]] = jalur["waktu_dasar_menit"]
        line.setdefault(jalur["tujuan"], {})[jalur["asal"]] = jalur["waktu_dasar_menit"]
    hasil = {}
    for line, peta in tetangga.items():
        kode = next(kode for kode, daftar in peta.items() if len(daftar) == 1)
        posisi = {kode: 0}
        menit = {kode: 0.0}
        while True:
            berikut = next((item for item in peta[kode] if item not in posisi), None)
            if berikut is None:
                break
            posisi[berikut] = posisi[kode] + 1
            menit[berikut] = menit[kode] + peta[kode][berikut]
            kode = berikut
        if len(posisi) != len(peta):
            raise ValueError(f"Jalur {line} bercabang sehingga jadwalnya tidak bisa disusun")
        hasil[line] = {"posisi": posisi, "menit": menit, "urutan": list(posisi)}
    return hasil


def daftar_ruas():
    for line, data in susun_urutan_line().items():
        for asal, tujuan in zip(data["urutan"], data["urutan"][1:]):
            yield f"{line}|{asal}|{tujuan}"
            yield f"{line}|{tujuan}|{asal}"


def arah_perjalanan(line, asal, tujuan):
    posisi = susun_urutan_line()[line]["posisi"]
    return 1 if posisi[tujuan] > posisi[asal] else -1


def masih_terjangkau(line, asal, tujuan, akhir):
    posisi = susun_urutan_line()[line]["posisi"]
    return (posisi[akhir] - posisi[asal]) * (posisi[tujuan] - posisi[asal]) > 0


def bisa_naik(line, asal, tujuan):
    return f"{line}|{asal}|{tujuan}" not in muat_jadwal_krl()["tidak_berhenti"]


def bisa_turun(line, kode, akhir):
    if kode == akhir:
        return True
    data = susun_urutan_line()[line]
    return bisa_naik(line, kode, data["urutan"][data["posisi"][kode] + arah_perjalanan(line, kode, akhir)])


def boleh_balik_arah(line, asal, tujuan, batas):
    if not any(kunci.startswith(f"{line}|") for kunci in muat_jadwal_krl()["tidak_berhenti"]):
        return False
    return asal == batas or not masih_terjangkau(line, asal, tujuan, batas)


def jam_operasi(line):
    return JAM_OPERASI_ANTARKOTA if line.startswith("TJB") else JAM_OPERASI_SEHARIAN


@lru_cache(maxsize=None)
def keberangkatan_ujung(line, akhir_pekan):
    mulai, selesai = jam_operasi(line)
    menit = float(mulai)
    hasil = []
    while menit < selesai:
        hasil.append(menit)
        menit += mesin_rute.ambil_headway(line, menit / 60, akhir_pekan)
    return hasil


@lru_cache(maxsize=None)
def jadwal_ruas(line, asal, tujuan, akhir_pekan=False):
    operator = muat_jadwal_resmi().get(f"{line}|{asal}|{tujuan}", {}).get("akhir_pekan" if akhir_pekan else "hari_kerja")
    if operator:
        return {"sumber": "resmi", "keberangkatan": operator}
    krl = muat_jadwal_krl()
    keberangkatan = krl["keberangkatan"].get(f"{line}|{asal}|{tujuan}")
    if keberangkatan:
        return {"sumber": "perkiraan" if asal in krl["stasiun_dihitung"] else "resmi", "keberangkatan": keberangkatan}
    data = susun_urutan_line()[line]
    arah = arah_perjalanan(line, asal, tujuan)
    ujung_awal, ujung_akhir = (data["urutan"][0], data["urutan"][-1]) if arah > 0 else (data["urutan"][-1], data["urutan"][0])
    geser = abs(data["menit"][asal] - data["menit"][ujung_awal])
    return {"sumber": "perkiraan", "keberangkatan": {ujung_akhir: sorted({round(menit + geser) % MENIT_SEHARI for menit in keberangkatan_ujung(line, akhir_pekan)})}}


def cari_setelah(daftar, menit, jumlah=1):
    hari, sisa = divmod(menit - TOLERANSI_MENIT, MENIT_SEHARI)
    indeks = bisect_left(daftar, sisa)
    hasil = []
    for urutan in range(indeks, indeks + jumlah):
        lewat_hari, posisi = divmod(urutan, len(daftar))
        hasil.append((hari + lewat_hari) * MENIT_SEHARI + daftar[posisi])
    return hasil


@lru_cache(maxsize=200000)
def calon_keberangkatan(line, asal, tujuan, menit_siap, akhir_pekan=False):
    if not bisa_naik(line, asal, tujuan):
        return ()
    data = jadwal_ruas(line, asal, tujuan, akhir_pekan)
    posisi = susun_urutan_line()[line]["posisi"]
    calon = sorted((cari_setelah(daftar, menit_siap)[0], -abs(posisi[akhir] - posisi[asal]), akhir) for akhir, daftar in data["keberangkatan"].items())
    hasil = []
    jangkauan = 0
    for berangkat, negatif_jarak, akhir in calon:
        if -negatif_jarak > jangkauan:
            jangkauan = -negatif_jarak
            hasil.append((berangkat, akhir))
    return tuple(hasil)


def keberangkatan_sampai(line, asal, tujuan, turun, menit_siap, akhir_pekan=False, jumlah=3):
    data = jadwal_ruas(line, asal, tujuan, akhir_pekan)
    posisi = susun_urutan_line()[line]["posisi"]
    jarak_turun = abs(posisi[turun] - posisi[asal])
    semua = set()
    for akhir, daftar in data["keberangkatan"].items():
        if abs(posisi[akhir] - posisi[asal]) >= jarak_turun:
            semua.update(cari_setelah(daftar, menit_siap, jumlah))
    return {"sumber": data["sumber"], "berangkat": sorted(semua)[:jumlah]}
