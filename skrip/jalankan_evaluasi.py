import argparse
import csv
import itertools
import json
import random
import sys
import time
from datetime import date
from pathlib import Path

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER_PROYEK))

import mesin_rute

FOLDER_DOKUMEN = FOLDER_PROYEK / "dokumen"
JAM_UJI_MENYELURUH = [7.5, 12.0, 17.5, 21.0]
JUMLAH_PASANGAN_MENYELURUH = 1500
KOLOM_CSV = [
    "kode", "fokus", "asal", "tujuan", "jam", "periode", "prioritas", "ramah_disabilitas",
    "baseline_waktu", "ai_waktu", "hemat_waktu_menit", "hemat_waktu_persen",
    "baseline_tarif", "ai_tarif", "baseline_transit", "ai_transit",
    "baseline_kepadatan", "ai_kepadatan", "turun_kepadatan_persen",
    "baseline_kenyamanan", "ai_kenyamanan", "baseline_tangga", "ai_tangga",
    "baseline_biaya", "ai_biaya", "optimal_biaya", "efisiensi_biaya_persen", "rasio_optimalitas_persen",
    "ekspansi_baseline", "ekspansi_ai", "ekspansi_ucs", "ms_baseline", "ms_ai", "ms_ucs",
    "kategori_hari", "baseline_durasi_teks", "ai_durasi_teks", "hemat_durasi_teks",
    "rute_baseline", "rute_ai", "xai",
]


def format_angka(nilai, desimal=1):
    teks = f"{nilai:,.{desimal}f}"
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


def format_rupiah(nilai):
    return "Rp" + f"{int(nilai):,}".replace(",", ".")


def jalankan_uji_menyeluruh():
    graf = mesin_rute.muat_graf()
    pasangan = list(itertools.permutations(graf["urutan_simpul"], 2))
    random.Random(42).shuffle(pasangan)
    pasangan = pasangan[:JUMLAH_PASANGAN_MENYELURUH]
    hasil_per_jam = {}
    waktu_mulai = time.perf_counter()
    for jam in JAM_UJI_MENYELURUH:
        statistik = {
            "jumlah_pasangan": 0, "ai_tidak_lebih_buruk": 0, "astar_sama_ucs": 0, "rute_berbeda": 0,
            "total_hemat_waktu": 0.0, "total_efisiensi": 0.0, "total_ekspansi_ai": 0, "total_ekspansi_ucs": 0,
            "hemat_waktu_maksimum": 0.0, "rasio_minimum": 100.0, "pelanggaran_admissible": 0,
        }
        for asal, tujuan in pasangan:
            if True:
                hasil = mesin_rute.rencanakan_rute(asal, tujuan, jam)
                perbandingan = hasil["perbandingan"]
                statistik["jumlah_pasangan"] += 1
                if hasil["ai"]["biaya_ai"] <= hasil["baseline"]["biaya_ai"] + 1e-6:
                    statistik["ai_tidak_lebih_buruk"] += 1
                if abs(hasil["ai"]["biaya_ai"] - hasil["optimal_ucs"]["biaya_ai"]) <= 1e-6:
                    statistik["astar_sama_ucs"] += 1
                if not hasil["rute_sama"]:
                    statistik["rute_berbeda"] += 1
                if mesin_rute.hitung_heuristik(asal, tujuan, hasil["bobot"]) > hasil["optimal_ucs"]["biaya_ai"] + 1e-6:
                    statistik["pelanggaran_admissible"] += 1
                statistik["total_hemat_waktu"] += perbandingan["hemat_waktu_persen"]
                statistik["total_efisiensi"] += perbandingan["efisiensi_biaya_persen"]
                statistik["total_ekspansi_ai"] += hasil["ai"]["jumlah_ekspansi"]
                statistik["total_ekspansi_ucs"] += hasil["optimal_ucs"]["jumlah_ekspansi"]
                statistik["hemat_waktu_maksimum"] = max(statistik["hemat_waktu_maksimum"], perbandingan["hemat_waktu_menit"])
                statistik["rasio_minimum"] = min(statistik["rasio_minimum"], perbandingan["rasio_optimalitas_persen"])
        jumlah = statistik["jumlah_pasangan"]
        hasil_per_jam[mesin_rute.format_jam(jam)] = {
            "periode": mesin_rute.label_periode(jam),
            "jumlah_pasangan": jumlah,
            "persen_ai_tidak_lebih_buruk": round(statistik["ai_tidak_lebih_buruk"] / jumlah * 100, 2),
            "persen_astar_optimal": round(statistik["astar_sama_ucs"] / jumlah * 100, 2),
            "rasio_optimalitas_minimum": round(statistik["rasio_minimum"], 2),
            "persen_rute_berbeda": round(statistik["rute_berbeda"] / jumlah * 100, 2),
            "rata_hemat_waktu_persen": round(statistik["total_hemat_waktu"] / jumlah, 2),
            "rata_efisiensi_biaya_persen": round(statistik["total_efisiensi"] / jumlah, 2),
            "hemat_waktu_maksimum_menit": round(statistik["hemat_waktu_maksimum"], 1),
            "rata_ekspansi_ai": round(statistik["total_ekspansi_ai"] / jumlah, 2),
            "rata_ekspansi_ucs": round(statistik["total_ekspansi_ucs"] / jumlah, 2),
            "pelanggaran_admissible": statistik["pelanggaran_admissible"],
        }
    return {"durasi_detik": round(time.perf_counter() - waktu_mulai, 1), "jumlah_pasangan_total": len(graf["urutan_simpul"]) * (len(graf["urutan_simpul"]) - 1), "per_jam": hasil_per_jam}


def tulis_csv(baris, lokasi):
    with lokasi.open("w", newline="", encoding="utf-8-sig") as berkas:
        penulis = csv.DictWriter(berkas, fieldnames=KOLOM_CSV, extrasaction="ignore")
        penulis.writeheader()
        penulis.writerows(baris)


def susun_markdown(evaluasi, sensitivitas, menyeluruh, contoh_log):
    graf = mesin_rute.muat_graf()
    semua = evaluasi["ringkasan"]["semua"]
    sibuk = evaluasi["ringkasan"]["jam_sibuk"]
    luar = evaluasi["ringkasan"]["di_luar_jam_sibuk"]
    baris = []
    tambah = baris.append
    tambah("# Hasil Evaluasi JakaRoute (Bab 4 Laporan)")
    tambah("")
    tambah(f"Dibangkitkan otomatis oleh `python skrip/jalankan_evaluasi.py` pada {date.today().isoformat()}. Jaringan: {len(graf['simpul'])} simpul, {len(graf['jalur'])} ruas, v_max = {graf['kecepatan_maksimum_kmj']:.1f} km/jam. Semua angka memakai data simulasi Jabodetabek. Biaya tiap segmen berasal dari prediksi machine learning ({'aktif' if mesin_rute.prediksi_ml_tersedia() else 'tidak aktif, memakai profil historis'}).")
    tambah("")
    tambah("## 4.1 Desain pengujian")
    tambah("")
    tambah("Setiap skenario dijalankan dengan tiga algoritma pada fungsi biaya dan jam keberangkatan yang sama:")
    tambah("")
    tambah("1. **Baseline (Dijkstra jarak)**: rute dengan jarak fisik terpendek, tanpa memperhitungkan kepadatan, waktu tunggu, dan jam sibuk.")
    tambah("2. **JakaRoute (Weighted A\\*, w = 1)**: f(n) = g(n) + w·h(n), dengan Cost = α·Time + β·CrowdingPenalty + γ·TransferPenalty (+ δ·Stairs bila mode ramah disabilitas aktif), h(n) = α·Haversine/v_max. Time dan Crowding tiap segmen adalah prediksi model ML (faktor kemacetan di-clip ≥ 1 agar h(n) tetap admissible).")
    tambah("3. **Acuan optimal (UCS)**: Uniform Cost Search pada fungsi biaya yang sama tanpa heuristik, untuk mengukur rasio optimalitas A\\*.")
    tambah("")
    tambah("Rute baseline dinilai ulang dengan metrik yang sama (waktu termasuk tunggu, tarif, transit, kepadatan) agar perbandingan adil.")
    tambah("")
    tambah(f"## 4.2 Hasil {len(evaluasi['skenario'])} skenario")
    tambah("")
    tambah("| Kode | Skenario | Hari & jam | Prioritas | Waktu B → AI | Hemat waktu | Tarif B → AI | Transit B → AI | Kenyamanan B → AI | Efisiensi f | Optimalitas A\\* | Ekspansi A\\*/UCS |")
    tambah("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for item in evaluasi["skenario"]:
        label_prioritas = mesin_rute.PRESET_PRIORITAS[item["prioritas"]]["label"].split(" (")[0]
        ramah = " ♿" if item["ramah_disabilitas"] else ""
        tambah(
            f"| {item['kode']} | {item['asal']} → {item['tujuan']}{ramah} | {item['kategori_hari']} {item['jam']} | {label_prioritas} | "
            f"{item['baseline_durasi_teks']} → {item['ai_durasi_teks']} | {format_angka(item['hemat_waktu_persen'])}% | "
            f"{format_rupiah(item['baseline_tarif'])} → {format_rupiah(item['ai_tarif'])} | {item['baseline_transit']} → {item['ai_transit']} | "
            f"{format_angka(item['baseline_kenyamanan'])} → {format_angka(item['ai_kenyamanan'])} | {format_angka(item['efisiensi_biaya_persen'])}% | "
            f"{format_angka(item['rasio_optimalitas_persen'], 2)}% | {item['ekspansi_ai']} / {item['ekspansi_ucs']} |"
        )
    tambah("")
    tambah("Keterangan: B = rute konvensional (baseline). Kenyamanan = 100 − rata-rata kepadatan tertimbang waktu. Efisiensi f = penurunan biaya total f(n) AI terhadap baseline.")
    tambah("")
    tambah("## 4.3 Ringkasan: jam sibuk vs di luar jam sibuk")
    tambah("")
    tambah(f"| Metrik | Semua ({semua['jumlah_skenario']}) | Jam sibuk | Di luar jam sibuk |")
    tambah("|---|---:|---:|---:|")
    metrik = [
        ("Jumlah skenario", "jumlah_skenario", lambda nilai: str(nilai)),
        ("Rata-rata hemat waktu (menit)", "rata_hemat_waktu_menit", lambda nilai: format_angka(nilai)),
        ("Rata-rata hemat waktu (%)", "rata_hemat_waktu_persen", lambda nilai: f"{format_angka(nilai)}%"),
        ("Rata-rata penurunan kepadatan (%)", "rata_turun_kepadatan_persen", lambda nilai: f"{format_angka(nilai)}%"),
        ("Rata-rata efisiensi biaya f (%)", "rata_efisiensi_biaya_persen", lambda nilai: f"{format_angka(nilai)}%"),
        ("Rata-rata selisih tarif (AI − B)", "rata_selisih_tarif", lambda nilai: ("+" if nilai >= 0 else "−") + format_rupiah(abs(nilai))),
        ("Rata-rata selisih transit (AI − B)", "rata_selisih_transit", lambda nilai: f"{nilai:+.2f}".replace(".", ",")),
        ("Optimalitas A\\* minimum", "minimum_rasio_optimalitas_persen", lambda nilai: f"{format_angka(nilai, 2)}%"),
        ("AI tidak lebih buruk dari baseline (biaya f)", "persen_ai_tidak_lebih_buruk", lambda nilai: f"{format_angka(nilai)}%"),
        ("Rata-rata ekspansi A\\* / UCS", None, None),
        ("Rute AI berbeda dari baseline", "jumlah_rute_berbeda", lambda nilai: str(nilai)),
    ]
    for label, kunci, format_nilai in metrik:
        if kunci is None:
            tambah(f"| {label} | {format_angka(semua['rata_ekspansi_ai'])} / {format_angka(semua['rata_ekspansi_ucs'])} | {format_angka(sibuk['rata_ekspansi_ai'])} / {format_angka(sibuk['rata_ekspansi_ucs'])} | {format_angka(luar['rata_ekspansi_ai'])} / {format_angka(luar['rata_ekspansi_ucs'])} |")
            continue
        tambah(f"| {label} | {format_nilai(semua[kunci])} | {format_nilai(sibuk[kunci])} | {format_nilai(luar[kunci])} |")
    tambah("")
    tambah("## 4.4 Analisis sensitivitas bobot heuristik w")
    tambah("")
    tambah("| w | Rata-rata ekspansi A\\* | Rata-rata ekspansi UCS | Optimalitas rata-rata | Optimalitas minimum | Waktu A\\* (ms) |")
    tambah("|---:|---:|---:|---:|---:|---:|")
    for item in sensitivitas:
        tambah(f"| {item['w']:g} | {format_angka(item['rata_ekspansi_ai'])} | {format_angka(item['rata_ekspansi_ucs'])} | {format_angka(item['rata_rasio_optimalitas_persen'], 2)}% | {format_angka(item['minimum_rasio_optimalitas_persen'], 2)}% | {format_angka(item['rata_ms_ai'], 2)} |")
    tambah("")
    tambah("Waktu eksekusi (ms) bergantung pada perangkat. Nilai di atas diukur pada laptop pengembang dan hanya untuk perbandingan relatif.")
    tambah("")
    if menyeluruh:
        tambah("## 4.5 Uji menyeluruh sampel acak pasangan asal–tujuan")
        tambah("")
        total_rute = f"{sum(item['jumlah_pasangan'] for item in menyeluruh['per_jam'].values()):,}".replace(",", ".")
        tambah(f"{format_angka(JUMLAH_PASANGAN_MENYELURUH, 0)} pasangan acak (benih 42) dari {format_angka(menyeluruh['jumlah_pasangan_total'], 0)} pasangan simpul diuji pada 4 jam preset (prioritas Seimbang, hari kerja), total {total_rute} perencanaan rute ({format_angka(menyeluruh['durasi_detik'])} detik).")
        tambah("")
        tambah("| Jam | Periode | Pasangan | AI ≤ baseline | A\\* = UCS (optimal) | Optimalitas min. | Rute berbeda | Rata-rata hemat waktu | Rata-rata efisiensi f | Hemat maks. (mnt) | Ekspansi A\\*/UCS | Pelanggaran admissible |")
        tambah("|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for jam, item in menyeluruh["per_jam"].items():
            tambah(f"| {jam} | {item['periode']} | {item['jumlah_pasangan']} | {format_angka(item['persen_ai_tidak_lebih_buruk'], 2)}% | {format_angka(item['persen_astar_optimal'], 2)}% | {format_angka(item['rasio_optimalitas_minimum'], 2)}% | {format_angka(item['persen_rute_berbeda'])}% | {format_angka(item['rata_hemat_waktu_persen'])}% | {format_angka(item['rata_efisiensi_biaya_persen'])}% | {format_angka(item['hemat_waktu_maksimum_menit'])} | {format_angka(item['rata_ekspansi_ai'])} / {format_angka(item['rata_ekspansi_ucs'])} | {item['pelanggaran_admissible']} |")
        tambah("")
        tambah("Rata-rata hemat waktu di sini dihitung atas semua pasangan sampel, termasuk pasangan yang rutenya sama (hemat 0%), sehingga nilainya lebih kecil dari rata-rata skenario terpilih.")
        tambah("")
    tambah("## 4.6 Contoh jejak iterasi Weighted A\\* (S01, 20 ekspansi pertama)")
    tambah("")
    tambah("| Langkah | Simpul | Line aktif | g(n) | h(n) | f(n) | Open set |")
    tambah("|---:|---|---|---:|---:|---:|---:|")
    for item in contoh_log[:20]:
        tambah(f"| {item['langkah']} | {item['nama']} | {item['line']} | {item['g']:.3f} | {item['h']:.3f} | {item['f']:.3f} | {item['ukuran_open_set']} |")
    tambah("")
    tambah("Log lengkap tiap rute tersedia di respons `/api/rute` (`log_iterasi`).")
    tambah("")
    tambah("## 4.7 Penjelasan AI (XAI) per skenario")
    tambah("")
    for item in evaluasi["skenario"]:
        tambah(f"- **{item['kode']}** ({item['asal']} → {item['tujuan']}, {item['jam']}): {item['xai']}")
    tambah("")
    laporan_ml = mesin_rute.muat_laporan_ml()
    if laporan_ml:
        kepadatan = laporan_ml["kepadatan"]
        waktu = laporan_ml["waktu"]
        tambah("## 4.8 Model machine learning segmen")
        tambah("")
        tambah(f"Data: {format_angka(laporan_ml['data']['jumlah_latih'], 0)} observasi latih ({laporan_ml['data']['hari_latih']} hari) dan {format_angka(laporan_ml['data']['jumlah_uji'], 0)} observasi uji ({laporan_ml['data']['hari_uji']} hari berbeda). {laporan_ml['sumber_data']}")
        tambah("")
        tambah("| Model | Akurasi level kepadatan | Macro F1 | MAE kepadatan (poin %) | MAE waktu (menit) | MAPE waktu | Waktu latih (detik) | Prediksi (µs/segmen) |")
        tambah("|---|---:|---:|---:|---:|---:|---:|---:|")
        for item_kepadatan, item_waktu in zip(kepadatan["perbandingan"], waktu["perbandingan"]):
            tanda = " (dipakai)" if item_kepadatan["terpilih"] else ""
            tambah(f"| {item_kepadatan['nama']}{tanda} | {format_angka(item_kepadatan['uji']['akurasi_level'] * 100)}% | {format_angka(item_kepadatan['uji']['f1_makro'], 3)} | {format_angka(item_kepadatan['uji']['mae_poin_persen'], 2)} | {format_angka(item_waktu['uji']['mae_menit'], 2)} | {format_angka(item_waktu['uji']['mape_waktu_persen'])}% | {format_angka(item_kepadatan['detik_latih'] + item_waktu['detik_latih'], 2) if 'detik_latih' in item_kepadatan else '–'} | {format_angka(item_kepadatan['mikrodetik_per_prediksi'], 2) if 'mikrodetik_per_prediksi' in item_kepadatan else '–'} |")
        tambah("")
        tambah(f"Batas atas teoretis akurasi level (rumus pola rata-rata diketahui persis): {format_angka(kepadatan['batas_atas_derau'] * 100)}%. Akurasi terhadap kondisi rata-rata: {format_angka(kepadatan['akurasi_vs_kondisi_rata_rata'] * 100)}%.")
        tambah("")
    tambah("## 4.9 Pembahasan singkat")
    tambah("")
    tambah(f"- Pada jam sibuk, JakaRoute menghemat rata-rata **{format_angka(sibuk['rata_hemat_waktu_persen'])}%** waktu tempuh (±{mesin_rute.format_durasi(sibuk['rata_hemat_waktu_menit'])} per perjalanan). Di luar jam sibuk penghematannya {format_angka(luar['rata_hemat_waktu_persen'])}%, karena rute terpendek umumnya sudah cukup baik ketika jaringan sepi.")
    tambah(f"- Weighted A\\* dengan w = 1 selalu menemukan rute dengan biaya sama dengan UCS (optimalitas minimum {format_angka(semua['minimum_rasio_optimalitas_persen'], 2)}%), sambil memperluas lebih sedikit keadaan ({format_angka(semua['rata_ekspansi_ai'])} vs {format_angka(semua['rata_ekspansi_ucs'])}). Angka 100% ini adalah jaminan matematis (heuristik consistent) terhadap model biaya yang sama, bukan akurasi dunia nyata. Uji terhadap hari acak ada di `model/laporan_model.json`.")
    berbeda = [item for item in evaluasi["skenario"] if not item["rute_sama"]]
    tambah(f"- Rute JakaRoute berbeda dari rute terpendek pada {len(berbeda)} dari {len(evaluasi['skenario'])} skenario. Hal yang perlu diperhatikan (tarif, kepadatan, transit) dilaporkan apa adanya di tabel 4.2.")
    tambah("")
    return "\n".join(baris)


def main():
    parser = argparse.ArgumentParser(description="Evaluasi skenario JakaRoute untuk Bab 4 laporan")
    parser.add_argument("--cepat", action="store_true", help="Lewati uji menyeluruh sampel pasangan simpul")
    argumen = parser.parse_args()
    FOLDER_DOKUMEN.mkdir(parents=True, exist_ok=True)
    print(f"Menjalankan {len(mesin_rute.SKENARIO_EVALUASI)} skenario...")
    evaluasi = mesin_rute.jalankan_evaluasi()
    print("Menjalankan analisis sensitivitas w...")
    sensitivitas = mesin_rute.jalankan_analisis_sensitivitas_w()
    menyeluruh = None
    if not argumen.cepat:
        print(f"Menjalankan uji menyeluruh {JUMLAH_PASANGAN_MENYELURUH} pasangan acak × 4 jam...")
        menyeluruh = jalankan_uji_menyeluruh()
    skenario_pertama = mesin_rute.SKENARIO_EVALUASI[0]
    contoh = mesin_rute.rencanakan_rute(skenario_pertama["asal"], skenario_pertama["tujuan"], skenario_pertama["jam"], skenario_pertama["prioritas"], skenario_pertama["ramah_disabilitas"])
    tulis_csv(evaluasi["skenario"], FOLDER_DOKUMEN / "hasil_evaluasi.csv")
    (FOLDER_DOKUMEN / "hasil_evaluasi.json").write_text(json.dumps({"evaluasi": evaluasi, "sensitivitas_w": sensitivitas, "uji_menyeluruh": menyeluruh}, ensure_ascii=False, indent=2), encoding="utf-8")
    (FOLDER_DOKUMEN / "hasil_evaluasi.md").write_text(susun_markdown(evaluasi, sensitivitas, menyeluruh, contoh["log_iterasi"]["ai"]), encoding="utf-8")
    semua = evaluasi["ringkasan"]["semua"]
    sibuk = evaluasi["ringkasan"]["jam_sibuk"]
    print(f"Rata-rata hemat waktu jam sibuk: {sibuk['rata_hemat_waktu_persen']}% | efisiensi biaya: {semua['rata_efisiensi_biaya_persen']}% | optimalitas minimum: {semua['minimum_rasio_optimalitas_persen']}%")
    if menyeluruh:
        for jam, item in menyeluruh["per_jam"].items():
            print(f"  {jam}: AI<=baseline {item['persen_ai_tidak_lebih_buruk']}% | A*=UCS {item['persen_astar_optimal']}% | rute berbeda {item['persen_rute_berbeda']}% | pelanggaran admissible {item['pelanggaran_admissible']}")
    print(f"Tersimpan: {FOLDER_DOKUMEN / 'hasil_evaluasi.md'}, .csv, .json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
