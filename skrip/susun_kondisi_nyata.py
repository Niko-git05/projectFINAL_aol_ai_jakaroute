import collections
import json
import sys
from pathlib import Path

import numpy as np

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER_PROYEK))

import fitur_model
import mesin_rute

KAPASITAS_KRL_MASUK = {5: 6252, 6: 5460, 7: 7044, 8: 5460, 16: 7808, 17: 6252, 18: 5460, 19: 6252}
KAPASITAS_KRL_KELUAR = {5: 3904, 6: 6252, 7: 6252, 8: 7808, 16: 5460, 17: 7044, 18: 5460, 19: 6252}
KAPASITAS_PER_KRL = 1952
KAPASITAS_PER_MRT = 920
BULAN_MRT = ("sep_2019", "okt_2019", "nov_2019", "des_2019", "jan_2020", "feb_2020")
KRL_HARI_KERJA, KRL_AKHIR_PEKAN = 986066, 725888
JAM_KRL_TERUKUR = tuple(KAPASITAS_KRL_MASUK)
BATAS_JARAK_POSISI = [0, 3, 6, 10, 15, 20, 30, 60]


def baca_mrt():
    data = {int(baris["jam"]): baris for baris in fitur_model.baca_csv("mrt_per_jam_2019_2020.csv")}
    baris_per_jam = [data.get(jam, data[23]) for jam in range(24)]
    penumpang = np.array([np.mean([float(baris[bulan]) for bulan in BULAN_MRT]) for baris in baris_per_jam])
    return penumpang, np.array([float(baris["perjalanan"]) for baris in baris_per_jam])


def pola_penumpang_per_jam():
    return baca_mrt()[0]


def kereta_per_jam(berkas, kunci, hari=None):
    data = json.loads((mesin_rute.FOLDER_DATA / berkas).read_text(encoding="utf-8"))["keberangkatan"][kunci]
    hitung = collections.Counter(menit // 60 % 24 for deret in (data[hari] if hari else data).values() for menit in deret)
    return np.array([max(1, hitung.get(jam, 0)) for jam in range(24)])


def pola_akhir_pekan(total_hari_kerja):
    ramai = np.array(fitur_model.macet_kota_per_jam()["akhir_pekan"])
    ramai[1:5] = 0
    pola = pola_penumpang_per_jam()
    return total_hari_kerja * KRL_AKHIR_PEKAN / KRL_HARI_KERJA * (ramai / ramai.sum() + pola / pola.sum()) / 2


def susun_krl(pola):
    puncak = {1.0: {}, -1.0: {}}
    nilai_posisi = collections.defaultdict(list)
    simpul = mesin_rute.muat_graf()["simpul"]
    baris = []
    for item in fitur_model.baca_csv("keterisian_krl.csv"):
        asal, tujuan = simpul[item["asal"]]["jarak_pusat_km"], simpul[item["tujuan"]]["jarak_pusat_km"]
        baris.append((item["lintas"], 1.0 if tujuan < asal else -1.0, int(item["jam_mulai"]), (asal + tujuan) / 2, float(item["keterisian_persen"]) / 100))
    for lintas, arah, jam, _, nilai in baris:
        kunci = (lintas, arah, jam)
        puncak.setdefault(kunci, 0.0)
        puncak[kunci] = max(puncak[kunci], nilai)
    for lintas, arah, jam, jarak, nilai in baris:
        if puncak[(lintas, arah, jam)] >= 0.5:
            nilai_posisi[int(np.digitize(jarak, BATAS_JARAK_POSISI))].append((jarak, nilai / puncak[(lintas, arah, jam)]))
    posisi = [[round(float(np.mean([a for a, _ in isi])), 2), round(float(np.mean([b for _, b in isi])), 3)] for _, isi in sorted(nilai_posisi.items())]
    masuk = {jam: puncak[("tangerang", 1.0, jam)] for jam in JAM_KRL_TERUKUR}
    keluar = {jam: puncak[("tangerang", -1.0, jam)] for jam in JAM_KRL_TERUKUR}
    penumpang = {jam: masuk[jam] * KAPASITAS_KRL_MASUK[jam] + keluar[jam] * KAPASITAS_KRL_KELUAR[jam] for jam in JAM_KRL_TERUKUR}
    skala = float(np.mean([penumpang[jam] / pola[jam] for jam in JAM_KRL_TERUKUR if jam != 5]))
    kereta = kereta_per_jam("jadwal_krl.json", "KRL_TANGERANG|poris|kalideres")
    lain = pola * skala / (2 * kereta * KAPASITAS_PER_KRL)
    total = sum(penumpang.values()) + sum(pola[jam] * skala for jam in range(24) if jam not in penumpang)
    pekan = pola_akhir_pekan(total) / (2 * kereta * KAPASITAS_PER_KRL)
    bulat = lambda deret: [round(float(nilai), 4) for nilai in deret]
    keluar[20], keluar[21] = (float(nilai) for nilai in np.interp([20, 21], [19, 22], [keluar[19], lain[22]]))
    return {
        "masuk": bulat([masuk.get(jam, lain[jam]) for jam in range(24)]), "keluar": bulat([keluar.get(jam, lain[jam]) for jam in range(24)]),
        "akhir_pekan": bulat(pekan), "posisi": posisi,
    }


def susun_mrt():
    penumpang, perjalanan = baca_mrt()
    kerja = penumpang / (perjalanan * KAPASITAS_PER_MRT)
    pekan = pola_akhir_pekan(penumpang[5:].sum()) / (2 * kereta_per_jam("jadwal_resmi.json", "MRT_NS|blok_a|blok_m_mrt", "akhir_pekan") * KAPASITAS_PER_MRT)
    return [round(float(nilai), 4) for nilai in kerja], [round(float(nilai), 4) for nilai in pekan]


def susun_lrt(krl):
    terukur = collections.defaultdict(dict)
    for baris in fitur_model.baca_csv("keterisian_lrt.csv"):
        terukur[baris["layanan"]][int(baris["jam_mulai"]) if baris["jam_mulai"] else None] = float(baris["keterisian_persen"]) / 100
    jangkar = terukur["LRT_JABODEBEK"]
    pagi, sore = min(jangkar), max(jangkar)
    komuter = [max(a, b) for a, b in zip(krl["masuk"], krl["keluar"])]
    skala = {jam: jangkar[jam] / komuter[jam] for jam in jangkar}
    kerja = [min(jangkar[acuan], komuter[jam] * skala[acuan]) for jam, acuan in ((jam, pagi if jam < 12 else sore) for jam in range(24))]
    pekan = [nilai * float(np.mean(list(skala.values()))) for nilai in krl["akhir_pekan"]]
    rata = [terukur["LRT_JAKARTA"][None]] * 24
    return tuple([round(float(nilai), 4) for nilai in deret] for deret in (kerja, pekan)), (rata, rata)


def susun_bus(pola):
    per_jam = collections.defaultdict(list)
    for item in fitur_model.baca_pengamatan_bus():
        per_jam[int(item["jam"])].append(item["kepadatan"])
    jam_cukup = {jam: float(np.mean(isi)) for jam, isi in per_jam.items() if len(isi) >= 7}
    miring, dasar = np.polyfit([pola[jam] for jam in jam_cukup], list(jam_cukup.values()), 1, w=[len(per_jam[jam]) ** 0.5 for jam in jam_cukup])
    kerja = [round(min(1.0, jam_cukup.get(jam, dasar + miring * pola[jam])), 4) for jam in range(24)]
    pekan = [round(float(dasar + miring * nilai), 4) for nilai in pola_akhir_pekan(pola.sum())]
    return kerja, pekan


def main():
    lokasi = mesin_rute.FOLDER_DATA / "profil_kepadatan.json"
    profil = json.loads(lokasi.read_text(encoding="utf-8"))
    segmen = [jalur for jalur in fitur_model.daftar_segmen_berarah() if fitur_model.segmen_lewat_jalan(jalur)]
    terukur, per_profil, cakupan = {}, collections.defaultdict(list), []
    for jalur in segmen:
        nilai, porsi = fitur_model.faktor_terukur_segmen(jalur)
        cakupan.append(porsi)
        if nilai:
            terukur[mesin_rute.kunci_segmen(jalur)] = fitur_model.ubah_ke_per_jam(nilai)
            per_profil[jalur["profil_kemacetan"]].append(nilai)
    for kode, daftar in per_profil.items():
        rata = {periode: float(np.median([nilai[periode] for nilai in daftar])) for periode in fitur_model.PERIODE_DIPELAJARI}
        profil["faktor_kemacetan_moda"][kode], profil["faktor_kemacetan_moda_akhir_pekan"][kode] = fitur_model.ubah_ke_per_jam(rata)
    for kode in ("KRL", "MRT", "LRT", "JALAN"):
        profil["faktor_kemacetan_moda"][kode] = [1.0] * 24
        profil["faktor_kemacetan_moda_akhir_pekan"][kode] = [1.0] * 24
    pola = pola_penumpang_per_jam()
    krl = susun_krl(pola)
    mrt, bus = susun_mrt(), susun_bus(pola)
    lrt, lrt_jakarta = susun_lrt(krl)
    for nama, indeks in (("kurva_kepadatan_moda", 0), ("kurva_kepadatan_moda_akhir_pekan", 1)):
        rel = krl["akhir_pekan"] if indeks else [max(a, b) for a, b in zip(krl["masuk"], krl["keluar"])]
        profil[nama] = {"KRL": [min(1.0, nilai) for nilai in rel], "MRT": mrt[indeks], "LRT": lrt[indeks], "LRT_JAKARTA": lrt_jakarta[indeks], "TJ": bus[indeks], "JALAN": bus[indeks]}
    profil["keterisian_krl"] = krl
    profil["keterangan"] = "Disusun oleh skrip/susun_kondisi_nyata.py dari data di data/nyata (sumber di data/nyata/SUMBER.json). Faktor kemacetan = waktu tempuh dibanding dini hari yang lengang."
    lokasi.write_text(json.dumps(profil, ensure_ascii=False, indent=2), encoding="utf-8")
    (mesin_rute.FOLDER_DATA / "kemacetan_terukur.json").write_text(json.dumps({"sumber": "HERE Traffic (Zenodo 19211072) dan TomTom Traffic Index 2025", "segmen": terukur}, separators=(",", ":")), encoding="utf-8")
    ruas = fitur_model.muat_ruas_here()
    variasi = lambda saring: round(float(np.median([nilai for data in ruas if saring(data["kecepatan"]["night"]) for periode, nilai in data["variasi"].items() if periode != "night"])), 3)
    print(f"Ruas bus terukur langsung {len(terukur)} dari {len(segmen)}, cakupan rata-rata {np.mean(cakupan):.2f}")
    print("Variasi kecepatan jalan biasa", variasi(lambda v: v < 60), "jalan cepat", variasi(lambda v: v >= 60))
    for kode in ("TJ", "TOL"):
        print(kode, profil["faktor_kemacetan_moda"][kode], profil["faktor_kemacetan_moda_akhir_pekan"][kode])
    print(json.dumps(profil["kurva_kepadatan_moda"]), json.dumps(profil["kurva_kepadatan_moda_akhir_pekan"]), json.dumps(krl), sep="\n")


if __name__ == "__main__":
    main()
