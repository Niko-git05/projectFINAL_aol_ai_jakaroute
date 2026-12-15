import math
import random

import numpy as np

import mesin_rute

DAFTAR_MODA_FITUR = ["KRL", "MRT", "LRT", "TJ"]
NAMA_FITUR = [
    "jam_keberangkatan", "jam_sin", "jam_cos", "kategori_hari",
    "moda_KRL", "moda_MRT", "moda_LRT", "moda_TJ", "lewat_tol",
    "jarak_km", "waktu_jadwal_menit", "kepadatan_koridor", "faktor_hub",
    "arah_masuk_kota", "jarak_pusat_km",
]
LABEL_FITUR = {
    "jam_keberangkatan": "Jam keberangkatan",
    "jam_sin": "Jam (siklus sinus)",
    "jam_cos": "Jam (siklus kosinus)",
    "kategori_hari": "Hari kerja / akhir pekan",
    "moda_KRL": "Moda KRL",
    "moda_MRT": "Moda MRT",
    "moda_LRT": "Moda LRT",
    "moda_TJ": "Moda bus TransJakarta",
    "lewat_tol": "Lewat jalan tol",
    "jarak_km": "Jarak segmen (km)",
    "waktu_jadwal_menit": "Waktu jadwal segmen",
    "kepadatan_koridor": "Kepadatan historis koridor",
    "faktor_hub": "Tingkat keramaian stasiun/halte",
    "arah_masuk_kota": "Arah masuk pusat kota",
    "jarak_pusat_km": "Jarak ke pusat Jakarta",
}
SIMPANGAN_PER_PERJALANAN = 0.05
JUMLAH_JAM_PER_SEGMEN_HARIAN = 3
JAM_OPERASI = (5.0, 23.5)


def daftar_segmen_berarah():
    graf = mesin_rute.muat_graf()
    hasil = []
    for kode in graf["urutan_simpul"]:
        for jalur in graf["tetangga"][kode]:
            if jalur["line"] != mesin_rute.LINE_JALAN:
                hasil.append(jalur)
    return hasil


def vektor_fitur(jalur, jam, akhir_pekan):
    graf = mesin_rute.muat_graf()
    asal = graf["simpul"][jalur["asal"]]
    tujuan = graf["simpul"][jalur["tujuan"]]
    sudut = 2 * math.pi * (jam % 24) / 24
    return [
        jam % 24,
        math.sin(sudut),
        math.cos(sudut),
        1.0 if akhir_pekan else 0.0,
        *[1.0 if jalur["moda"] == moda else 0.0 for moda in DAFTAR_MODA_FITUR],
        1.0 if jalur["profil_kemacetan"] == "TOL" else 0.0,
        jalur["jarak_km"],
        jalur["waktu_dasar_menit"],
        graf["line"][jalur["line"]]["faktor_kepadatan"],
        max(asal["faktor_hub"], tujuan["faktor_hub"]),
        1.0 if jalur["arah_masuk_kota"] else 0.0,
        (asal["jarak_pusat_km"] + tujuan["jarak_pusat_km"]) / 2,
    ]


def observasi_segmen(jalur, jam, akhir_pekan, kondisi, pengacak):
    faktor_jadwal = mesin_rute.ambil_faktor_kemacetan(jalur["profil_kemacetan"], jam, akhir_pekan)
    getaran = math.exp(pengacak.gauss(0, SIMPANGAN_PER_PERJALANAN))
    faktor = max(0.85, faktor_jadwal * kondisi["kemacetan"][jalur["line"]] * getaran)
    kepadatan = min(mesin_rute.BATAS_KEPADATAN, mesin_rute.hitung_kepadatan_jalur(jalur, jam, akhir_pekan) * kondisi["kepadatan_line"][jalur["line"]])
    return faktor, kepadatan


def bangkitkan_data(daftar_hari, benih=2024, jumlah_jam=JUMLAH_JAM_PER_SEGMEN_HARIAN, saring_jam=None):
    segmen = daftar_segmen_berarah()
    fitur, faktor, kepadatan, hari, akhir_pekan_list, faktor_profil, kepadatan_profil = [], [], [], [], [], [], []
    for nomor_hari in daftar_hari:
        akhir_pekan = nomor_hari % 7 in (5, 6)
        kondisi = mesin_rute.buat_kondisi_hari(benih * 100000 + nomor_hari)
        pengacak = random.Random(benih * 7919 + nomor_hari)
        for jalur in segmen:
            for _ in range(jumlah_jam):
                jam = round(pengacak.uniform(*JAM_OPERASI) * 4) / 4
                if saring_jam and not saring_jam(jam):
                    continue
                nilai_faktor, nilai_kepadatan = observasi_segmen(jalur, jam, akhir_pekan, kondisi, pengacak)
                fitur.append(vektor_fitur(jalur, jam, akhir_pekan))
                faktor.append(nilai_faktor)
                kepadatan.append(nilai_kepadatan)
                hari.append(nomor_hari)
                akhir_pekan_list.append(akhir_pekan)
                faktor_profil.append(mesin_rute.ambil_faktor_kemacetan(jalur["profil_kemacetan"], jam, akhir_pekan))
                kepadatan_profil.append(mesin_rute.hitung_kepadatan_jalur(jalur, jam, akhir_pekan))
    return {
        "X": np.array(fitur, dtype=float),
        "faktor": np.array(faktor),
        "kepadatan": np.array(kepadatan),
        "hari": np.array(hari),
        "akhir_pekan": np.array(akhir_pekan_list),
        "faktor_profil": np.array(faktor_profil),
        "kepadatan_profil": np.array(kepadatan_profil),
    }


def kelas_level(nilai):
    nilai = np.asarray(nilai)
    batas = [batas for batas, _ in mesin_rute.BATAS_LEVEL_KEPADATAN[:-1]]
    return np.digitize(nilai, batas)


def nama_level():
    return [label for _, label in mesin_rute.BATAS_LEVEL_KEPADATAN]
