import json
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

LOKASI_HARI_LIBUR = Path(__file__).resolve().parent / "data" / "hari_libur.json"
BATAS_HARI_KE_DEPAN = 14
NAMA_HARI = ("senin", "selasa", "rabu", "kamis", "jumat", "sabtu", "minggu")
SINGKATAN_HARI = ("Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min")
SINGKATAN_BULAN = ("Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des")


@lru_cache(maxsize=1)
def muat_hari_libur():
    return json.loads(LOKASI_HARI_LIBUR.read_text(encoding="utf-8"))["tanggal"]


def nama_libur(tanggal):
    return muat_hari_libur().get(tanggal.isoformat())


def pola_akhir_pekan(tanggal):
    return tanggal.weekday() >= 5 or nama_libur(tanggal) is not None


def baca_tanggal(teks, hari_ini):
    try:
        tanggal = date.fromisoformat(str(teks).strip())
    except ValueError:
        raise ValueError("'tanggal' harus berformat TTTT-BB-HH, misalnya 2026-12-25")
    if not hari_ini <= tanggal <= hari_ini + timedelta(days=BATAS_HARI_KE_DEPAN):
        raise ValueError(f"Tanggal harus antara hari ini dan {BATAS_HARI_KE_DEPAN} hari ke depan")
    return tanggal


def format_tanggal(tanggal):
    return f"{SINGKATAN_HARI[tanggal.weekday()]}, {tanggal.day} {SINGKATAN_BULAN[tanggal.month - 1]}"


def daftar_tanggal(hari_ini):
    awalan = {0: "Hari ini · ", 1: "Besok · "}
    pilihan = []
    for selisih in range(BATAS_HARI_KE_DEPAN + 1):
        tanggal = hari_ini + timedelta(days=selisih)
        libur = nama_libur(tanggal)
        teks = format_tanggal(tanggal)
        pilihan.append({
            "tanggal": tanggal.isoformat(),
            "hari": NAMA_HARI[tanggal.weekday()],
            "kategori": "akhir_pekan" if pola_akhir_pekan(tanggal) else "hari_kerja",
            "libur": libur or "",
            "teks": teks,
            "label": f"{awalan.get(selisih, '')}{teks}{f' · {libur}' if libur else ''}",
        })
    return pilihan
