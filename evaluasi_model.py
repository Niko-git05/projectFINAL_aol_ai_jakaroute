import itertools
import math
import random
import statistics
import time

import mesin_rute

LABEL_KELAS = ["Tetap", "Pindah"]
JAM_EVALUASI = [7.5, 12.0, 17.5, 21.0]
AMBANG_LABEL_RELATIF = 0.10
AMBANG_LABEL_MENIT = 5.0
KANDIDAT_AMBANG = [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 7.5, 10.0, 15.0, 20.0]
JUMLAH_LIPATAN = 5
KODE_DIPAKAI = "jakaroute"
JUMLAH_PASANGAN_SAMPEL = 1500
JUMLAH_PASANGAN_UJI_W = 600

MODEL_PEMBANDING = [
    {"kode": "dijkstra_jarak", "nama": "Dijkstra jarak terpendek", "jenis": "Uninformed search", "keterangan": "Rute konvensional: hanya jarak fisik (km). Tidak pernah menyarankan pindah rute."},
    {"kode": "bfs_halte", "nama": "BFS jumlah halte", "jenis": "Uninformed search", "keterangan": "Jumlah halte/stasiun paling sedikit, tanpa bobot."},
    {"kode": "dijkstra_statis", "nama": "Dijkstra waktu jadwal statis", "jenis": "Uninformed search", "keterangan": "Waktu tempuh jadwal tanpa jam sibuk, kemacetan, dan kepadatan (seperti peta rute statis)."},
    {"kode": "dijkstra_waktu", "nama": "Dijkstra waktu dinamis", "jenis": "Uninformed search", "keterangan": "Waktu per jam (kemacetan + headway), tanpa penalti kepadatan dan transit."},
    {"kode": "greedy", "nama": "Greedy Best-First Search", "jenis": "Informed search", "keterangan": "Hanya h(n), mengabaikan g(n). Cepat, tetapi tidak menjamin optimal."},
    {"kode": "astar_w2", "nama": "Weighted A* (w = 2)", "jenis": "Informed search", "keterangan": "f = g + 2h. Lebih sedikit ekspansi, biaya ≤ 2 × optimal."},
    {"kode": "ucs", "nama": "Uniform Cost Search", "jenis": "Uninformed search", "keterangan": "Biaya dinamis yang sama dengan JakaRoute, tanpa heuristik."},
    {"kode": "jakaroute_tanpa_ambang", "nama": "JakaRoute A* tanpa ambang", "jenis": "Informed search", "keterangan": "A* (w = 1) biaya dinamis. Menyarankan pindah setiap kali rutenya berbeda."},
    {"kode": "jakaroute", "nama": "JakaRoute A* + ambang keputusan", "jenis": "Informed search + ambang", "keterangan": "A* (w = 1). Menyarankan pindah hanya bila prediksi hemat ≥ ambang hasil tuning."},
]


def sampel_pasangan(daftar_simpul, jumlah_maksimum, benih=42):
    pasangan = list(itertools.permutations(daftar_simpul, 2))
    random.Random(benih).shuffle(pasangan)
    return pasangan[:jumlah_maksimum] if jumlah_maksimum else pasangan


def bagi_pasangan(daftar_simpul, porsi_uji=0.3, benih=42, jumlah_maksimum=JUMLAH_PASANGAN_SAMPEL):
    pasangan = sampel_pasangan(daftar_simpul, jumlah_maksimum, benih)
    batas = int(round(len(pasangan) * (1 - porsi_uji)))
    return pasangan[:batas], pasangan[batas:]


def cari_rute_model(kode, asal, tujuan, jam, bobot):
    waktu_mulai = time.perf_counter()
    if kode == "dijkstra_jarak":
        hasil = mesin_rute.cari_rute_jarak_terpendek(asal, tujuan)
    elif kode == "bfs_halte":
        hasil = mesin_rute.cari_rute_jumlah_halte(asal, tujuan)
    elif kode == "dijkstra_statis":
        hasil = mesin_rute.cari_rute_informasi(asal, tujuan, jam, mesin_rute.buat_bobot("seimbang", 1.0, 0.0, 0.0), pakai_heuristik=False, simpan_log=False, kondisi=mesin_rute.KONDISI_STATIS)
    elif kode == "dijkstra_waktu":
        hasil = mesin_rute.cari_rute_informasi(asal, tujuan, jam, mesin_rute.buat_bobot("seimbang", 1.0, 0.0, 0.0), pakai_heuristik=False, simpan_log=False)
    elif kode == "greedy":
        hasil = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, simpan_log=False, serakah=True)
    elif kode == "astar_w2":
        hasil = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, bobot_heuristik=2.0, simpan_log=False)
    elif kode == "ucs":
        hasil = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, pakai_heuristik=False, simpan_log=False)
    else:
        hasil = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, simpan_log=False)
    return hasil["jalur"], hasil["jumlah_ekspansi"], (time.perf_counter() - waktu_mulai) * 1000


def siapkan_rute(daftar_pasangan, daftar_jam):
    bobot = mesin_rute.buat_bobot("seimbang")
    kode_model = [model["kode"] for model in MODEL_PEMBANDING if model["kode"] not in ("jakaroute", "jakaroute_tanpa_ambang")] + ["jakaroute"]
    hasil = {}
    for asal, tujuan in daftar_pasangan:
        for jam in daftar_jam:
            rute = {}
            for kode in kode_model:
                jalur, ekspansi, durasi = cari_rute_model(kode, asal, tujuan, jam, bobot)
                rute[kode] = {"jalur": jalur, "kunci": mesin_rute.kunci_rute(jalur), "ekspansi": ekspansi, "ms": durasi}
            biaya_baseline, _ = mesin_rute.hitung_biaya_realisasi(rute["dijkstra_jarak"]["jalur"], jam, bobot)
            biaya_ai, _ = mesin_rute.hitung_biaya_realisasi(rute["jakaroute"]["jalur"], jam, bobot)
            rute["prediksi_hemat"] = biaya_baseline - biaya_ai
            hasil[(asal, tujuan, jam)] = rute
    return hasil


def benih_hari(hari, jam):
    return hari * 1009 + int(round(jam * 4))


def kumpulkan_sampel(daftar_pasangan, daftar_jam, daftar_hari, rute_tersimpan, skala=1.0):
    bobot = mesin_rute.buat_bobot("seimbang")
    kode_model = [model["kode"] for model in MODEL_PEMBANDING if model["kode"] not in ("jakaroute", "jakaroute_tanpa_ambang")] + ["jakaroute"]
    sampel = []
    for hari in daftar_hari:
        for jam in daftar_jam:
            kondisi = mesin_rute.buat_kondisi_hari(benih_hari(hari, jam), skala)
            for asal, tujuan in daftar_pasangan:
                rute = rute_tersimpan[(asal, tujuan, jam)]
                oracle = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, pakai_heuristik=False, simpan_log=False, kondisi=kondisi)
                biaya_oracle = oracle["biaya"]
                kunci_oracle = mesin_rute.kunci_rute(oracle["jalur"])
                cache = {}
                realisasi = {}
                for kode in kode_model:
                    kunci = rute[kode]["kunci"]
                    if kunci not in cache:
                        cache[kunci] = mesin_rute.hitung_biaya_realisasi(rute[kode]["jalur"], jam, bobot, kondisi)
                    realisasi[kode] = {"biaya": cache[kunci][0], "waktu": cache[kunci][1], "beda": kunci != rute["dijkstra_jarak"]["kunci"], "tepat": kunci == kunci_oracle}
                biaya_baseline = realisasi["dijkstra_jarak"]["biaya"]
                label = int(biaya_baseline - biaya_oracle >= max(AMBANG_LABEL_MENIT, AMBANG_LABEL_RELATIF * biaya_oracle))
                sampel.append({"asal": asal, "tujuan": tujuan, "jam": jam, "hari": hari, "label": label, "oracle": biaya_oracle, "prediksi_hemat": rute["prediksi_hemat"], "realisasi": realisasi})
    return sampel


def keputusan_model(item, kode, ambang):
    realisasi = item["realisasi"]
    if kode == "jakaroute_tanpa_ambang":
        pindah = realisasi["jakaroute"]["beda"]
        return int(pindah), realisasi["jakaroute"] if pindah else realisasi["dijkstra_jarak"]
    if kode == "jakaroute":
        pindah = realisasi["jakaroute"]["beda"] and item["prediksi_hemat"] >= ambang
        return int(pindah), realisasi["jakaroute"] if pindah else realisasi["dijkstra_jarak"]
    data = realisasi[kode]
    return int(data["beda"]), data


def hitung_metrik_klasifikasi(label_benar, label_tebakan):
    matriks = [[0, 0], [0, 0]]
    for benar, tebakan in zip(label_benar, label_tebakan):
        matriks[benar][tebakan] += 1
    laporan = {}
    daftar_f1 = []
    for indeks, nama in enumerate(LABEL_KELAS):
        tp = matriks[indeks][indeks]
        jumlah_tebakan = matriks[0][indeks] + matriks[1][indeks]
        jumlah_benar = sum(matriks[indeks])
        presisi = tp / jumlah_tebakan if jumlah_tebakan else 0.0
        recall = tp / jumlah_benar if jumlah_benar else 0.0
        f1 = 2 * presisi * recall / (presisi + recall) if presisi + recall else 0.0
        laporan[nama] = {"precision": round(presisi, 4), "recall": round(recall, 4), "f1": round(f1, 4), "support": jumlah_benar}
        daftar_f1.append(f1)
    total = len(label_benar)
    return {
        "jumlah_data": total,
        "akurasi": round((matriks[0][0] + matriks[1][1]) / total, 4) if total else 0.0,
        "macro_f1": round(sum(daftar_f1) / len(daftar_f1), 4),
        "laporan_per_kelas": laporan,
        "matriks_konfusi": matriks,
    }


def evaluasi_model_pada(sampel, kode, ambang):
    label_benar = []
    label_tebakan = []
    rasio = []
    tepat = 0
    tidak_lebih_buruk = 0
    waktu = []
    hemat = []
    for item in sampel:
        tebakan, data = keputusan_model(item, kode, ambang)
        label_benar.append(item["label"])
        label_tebakan.append(tebakan)
        rasio.append(item["oracle"] / data["biaya"] if data["biaya"] > 0 else 1.0)
        tepat += int(data["tepat"])
        tidak_lebih_buruk += int(data["biaya"] <= item["realisasi"]["dijkstra_jarak"]["biaya"] + 1e-9)
        waktu.append(data["waktu"])
        hemat.append(item["realisasi"]["dijkstra_jarak"]["waktu"] - data["waktu"])
    hasil = hitung_metrik_klasifikasi(label_benar, label_tebakan)
    rasio.sort()
    jumlah = len(sampel)
    hasil.update({
        "persen_disarankan_pindah": round(sum(label_tebakan) / jumlah * 100, 2) if jumlah else 0.0,
        "rasio_optimalitas_realisasi": round(statistics.fmean(rasio) * 100, 2) if rasio else 0.0,
        "rasio_optimalitas_p10": round(rasio[int(jumlah * 0.1)] * 100, 2) if rasio else 0.0,
        "akurasi_rute_tepat": round(tepat / jumlah, 4) if jumlah else 0.0,
        "persen_tidak_lebih_buruk": round(tidak_lebih_buruk / jumlah * 100, 2) if jumlah else 0.0,
        "rata_waktu_realisasi_menit": round(statistics.fmean(waktu), 2) if waktu else 0.0,
        "rata_hemat_waktu_menit": round(statistics.fmean(hemat), 2) if hemat else 0.0,
    })
    return hasil


def bagi_lipatan(sampel, jumlah_lipatan=JUMLAH_LIPATAN, benih=7):
    daftar_pasangan = sorted({(item["asal"], item["tujuan"]) for item in sampel})
    random.Random(benih).shuffle(daftar_pasangan)
    nomor = {pasangan: indeks % jumlah_lipatan for indeks, pasangan in enumerate(daftar_pasangan)}
    lipatan = [[] for _ in range(jumlah_lipatan)]
    for item in sampel:
        lipatan[nomor[(item["asal"], item["tujuan"])]].append(item)
    return lipatan


def validasi_silang(lipatan, kode, ambang):
    nilai = [evaluasi_model_pada(bagian, kode, ambang)["macro_f1"] for bagian in lipatan if bagian]
    return statistics.fmean(nilai), (statistics.stdev(nilai) if len(nilai) > 1 else 0.0)


def tuning_ambang(sampel_latih):
    lipatan = bagi_lipatan(sampel_latih)
    kurva = []
    for ambang in KANDIDAT_AMBANG:
        rata, simpangan = validasi_silang(lipatan, KODE_DIPAKAI, ambang)
        kurva.append({"ambang": ambang, "macro_f1_cv": round(rata, 4), "simpangan_cv": round(simpangan, 4)})
    terbaik = max(kurva, key=lambda item: (item["macro_f1_cv"], -item["ambang"]))
    return terbaik["ambang"], kurva, lipatan


def sebaran_label(sampel):
    jumlah_pindah = sum(item["label"] for item in sampel)
    return {"Tetap": len(sampel) - jumlah_pindah, "Pindah": jumlah_pindah}


def statistik_pencarian(rute_tersimpan):
    hasil = {}
    for model in MODEL_PEMBANDING:
        kode = "jakaroute" if model["kode"] == "jakaroute_tanpa_ambang" else model["kode"]
        ekspansi = [rute[kode]["ekspansi"] for rute in rute_tersimpan.values()]
        durasi = [rute[kode]["ms"] for rute in rute_tersimpan.values()]
        hasil[model["kode"]] = {"rata_ekspansi": round(statistics.fmean(ekspansi), 2), "rata_ms": round(statistics.fmean(durasi), 4)}
    return hasil


def uji_optimalitas_w(daftar_w=(1.0, 1.5, 2.0, 3.0, 5.0), daftar_jam=JAM_EVALUASI, daftar_pasangan=None):
    graf = mesin_rute.muat_graf()
    daftar_pasangan = daftar_pasangan or sampel_pasangan(graf["urutan_simpul"], JUMLAH_PASANGAN_UJI_W, benih=11)
    bobot = mesin_rute.buat_bobot("seimbang")
    acuan = {}
    for asal, tujuan in daftar_pasangan:
        for jam in daftar_jam:
            hasil = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, pakai_heuristik=False, simpan_log=False)
            acuan[(asal, tujuan, jam)] = (hasil["biaya"], hasil["jumlah_ekspansi"])
    baris = []
    for nilai_w in daftar_w:
        rasio = []
        ekspansi = []
        for (asal, tujuan, jam), (biaya_optimal, _) in acuan.items():
            hasil = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, bobot_heuristik=nilai_w, simpan_log=False)
            rasio.append(biaya_optimal / hasil["biaya"] * 100 if hasil["biaya"] > 0 else 100.0)
            ekspansi.append(hasil["jumlah_ekspansi"])
        baris.append({
            "w": nilai_w,
            "jumlah_rute": len(rasio),
            "rata_optimalitas": round(statistics.fmean(rasio), 3),
            "minimum_optimalitas": round(min(rasio), 2),
            "jumlah_di_bawah_100": sum(1 for nilai in rasio if nilai < 99.999),
            "jumlah_di_bawah_85": sum(1 for nilai in rasio if nilai < 85.0),
            "rata_ekspansi": round(statistics.fmean(ekspansi), 2),
            "rata_ekspansi_ucs": round(statistics.fmean(item[1] for item in acuan.values()), 2),
        })
    return baris


def jalankan_evaluasi_model(hari_latih=range(0, 6), hari_uji=range(1000, 1006), daftar_jam=JAM_EVALUASI, daftar_simpul=None, cetak=print):
    graf = mesin_rute.muat_graf()
    daftar_simpul = daftar_simpul or graf["urutan_simpul"]
    pasangan_latih, pasangan_uji = bagi_pasangan(daftar_simpul)
    cetak(f"Pasangan latih {len(pasangan_latih)}, uji {len(pasangan_uji)}. Menyiapkan rute semua model…")
    rute_tersimpan = siapkan_rute(pasangan_latih + pasangan_uji, daftar_jam)
    cetak("Mengumpulkan sampel latih…")
    sampel_latih = kumpulkan_sampel(pasangan_latih, daftar_jam, list(hari_latih), rute_tersimpan)
    cetak("Mengumpulkan sampel uji…")
    sampel_uji = kumpulkan_sampel(pasangan_uji, daftar_jam, list(hari_uji), rute_tersimpan)
    cetak("Mengumpulkan sampel uji gangguan berat…")
    sampel_berat = kumpulkan_sampel(pasangan_uji, daftar_jam, list(hari_uji), rute_tersimpan, skala=2.0)

    ambang, kurva, lipatan = tuning_ambang(sampel_latih)
    cetak(f"Ambang keputusan terpilih: {ambang} menit-ekuivalen")

    jam_awal = [jam for jam in daftar_jam if jam < 15]
    jam_akhir = [jam for jam in daftar_jam if jam >= 15]
    ambang_jam, _, _ = tuning_ambang([item for item in sampel_latih if item["jam"] in jam_awal])
    sampel_jam_baru = [item for item in sampel_uji if item["jam"] in jam_akhir]

    pencarian = statistik_pencarian(rute_tersimpan)
    perbandingan = []
    for model in MODEL_PEMBANDING:
        ambang_model = ambang if model["kode"] == KODE_DIPAKAI else 0.0
        cv_rata, cv_simpangan = validasi_silang(lipatan, model["kode"], ambang_model)
        latih = evaluasi_model_pada(sampel_latih, model["kode"], ambang_model)
        uji = evaluasi_model_pada(sampel_uji, model["kode"], ambang_model)
        berat = evaluasi_model_pada(sampel_berat, model["kode"], ambang_model)
        perbandingan.append({
            **model,
            "macro_f1_validasi_silang": round(cv_rata, 4),
            "simpangan_validasi_silang": round(cv_simpangan, 4),
            "akurasi_latih": latih["akurasi"], "macro_f1_latih": latih["macro_f1"],
            "akurasi": uji["akurasi"], "macro_f1": uji["macro_f1"],
            "precision_pindah": uji["laporan_per_kelas"]["Pindah"]["precision"],
            "recall_pindah": uji["laporan_per_kelas"]["Pindah"]["recall"],
            "macro_f1_gangguan_berat": berat["macro_f1"],
            "rasio_optimalitas_realisasi": uji["rasio_optimalitas_realisasi"],
            "rasio_optimalitas_p10": uji["rasio_optimalitas_p10"],
            "akurasi_rute_tepat": uji["akurasi_rute_tepat"],
            "persen_tidak_lebih_buruk": uji["persen_tidak_lebih_buruk"],
            "rata_waktu_realisasi_menit": uji["rata_waktu_realisasi_menit"],
            "rata_hemat_waktu_menit": uji["rata_hemat_waktu_menit"],
            "persen_disarankan_pindah": uji["persen_disarankan_pindah"],
            **pencarian[model["kode"]],
        })

    evaluasi_latih = evaluasi_model_pada(sampel_latih, KODE_DIPAKAI, ambang)
    evaluasi_uji = evaluasi_model_pada(sampel_uji, KODE_DIPAKAI, ambang)
    per_jam = []
    for jam in daftar_jam:
        bagian = [item for item in sampel_uji if item["jam"] == jam]
        hasil = evaluasi_model_pada(bagian, KODE_DIPAKAI, ambang)
        per_jam.append({"jam": jam, "jam_teks": mesin_rute.format_jam(jam), "periode": mesin_rute.label_periode(jam), "sebaran": sebaran_label(bagian), **{kunci: hasil[kunci] for kunci in ("jumlah_data", "akurasi", "macro_f1", "rasio_optimalitas_realisasi", "persen_disarankan_pindah", "rata_hemat_waktu_menit")}, "precision_pindah": hasil["laporan_per_kelas"]["Pindah"]["precision"], "recall_pindah": hasil["laporan_per_kelas"]["Pindah"]["recall"]})

    return {
        "nama_model": "JakaRoute A* + ambang keputusan",
        "biaya_dari_prediksi_ml": mesin_rute.prediksi_ml_tersedia(),
        "ambang_keputusan_menit": ambang,
        "definisi_label": {
            "Pindah": f"Pada hari simulasi itu rute terpendek ternyata ≥ {int(AMBANG_LABEL_RELATIF * 100)}% dan ≥ {AMBANG_LABEL_MENIT:g} menit-ekuivalen lebih buruk daripada rute terbaik yang baru bisa diketahui setelah perjalanan (hindsight).",
            "Tetap": "Rute terpendek sudah cukup baik pada hari itu, jadi berpindah rute tidak sepadan.",
        },
        "urutan_label_matriks": LABEL_KELAS,
        "skema_evaluasi": {
            "jumlah_simpul": len(daftar_simpul),
            "jumlah_pasangan_total": len(daftar_simpul) * (len(daftar_simpul) - 1),
            "pasangan_disampel": len(pasangan_latih) + len(pasangan_uji),
            "jumlah_pasangan_latih": len(pasangan_latih),
            "jumlah_pasangan_uji": len(pasangan_uji),
            "jumlah_hari_latih": len(list(hari_latih)),
            "jumlah_hari_uji": len(list(hari_uji)),
            "jam": [mesin_rute.format_jam(jam) for jam in daftar_jam],
            "jumlah_data_latih": len(sampel_latih),
            "jumlah_data_uji": len(sampel_uji),
            "sebaran_data_latih": sebaran_label(sampel_latih),
            "sebaran_data_uji": sebaran_label(sampel_uji),
            "jumlah_lipatan": JUMLAH_LIPATAN,
        },
        "akurasi": evaluasi_uji["akurasi"],
        "macro_f1": evaluasi_uji["macro_f1"],
        "evaluasi_latih": evaluasi_latih,
        "evaluasi_uji": evaluasi_uji,
        "evaluasi_jam_baru": {"jam_latih": [mesin_rute.format_jam(jam) for jam in jam_awal], "jam_uji": [mesin_rute.format_jam(jam) for jam in jam_akhir], "ambang": ambang_jam, **evaluasi_model_pada(sampel_jam_baru, KODE_DIPAKAI, ambang_jam)},
        "evaluasi_gangguan_berat": evaluasi_model_pada(sampel_berat, KODE_DIPAKAI, ambang),
        "dummy_selalu_tetap": evaluasi_model_pada(sampel_uji, "dijkstra_jarak", 0.0),
        "kurva_ambang": kurva,
        "per_jam": per_jam,
        "perbandingan_model": perbandingan,
    }
