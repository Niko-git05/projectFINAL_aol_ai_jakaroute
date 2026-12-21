# Hasil Evaluasi JakaRoute (Bab 4 Laporan)

Dibangkitkan otomatis oleh `python skrip/jalankan_evaluasi.py` pada 2026-12-22. Jaringan: 188 simpul, 264 ruas, v_max = 127.8 km/jam. Kemacetan dan kepadatan disusun dari data terukur (`data/nyata/SUMBER.json`). Perjalanannya dihitung oleh program, bukan dicatat dari penumpang. Biaya tiap segmen berasal dari prediksi machine learning (aktif).

## 4.1 Desain pengujian

Setiap skenario dijalankan dengan tiga algoritma pada fungsi biaya dan jam keberangkatan yang sama:

1. **Baseline (Dijkstra jarak)**: rute dengan jarak fisik terpendek, tanpa memperhitungkan kepadatan, waktu tunggu, dan jam sibuk.
2. **JakaRoute (Weighted A\*, w = 1)**: f(n) = g(n) + w·h(n), dengan Cost = α·Time + β·CrowdingPenalty + γ·TransferPenalty (+ δ·Stairs bila mode ramah disabilitas aktif), h(n) = α·Haversine/v_max. Time dan Crowding tiap segmen adalah prediksi model ML (faktor kemacetan di-clip ≥ 1 agar h(n) tetap admissible).
3. **Acuan optimal (UCS)**: Uniform Cost Search pada fungsi biaya yang sama tanpa heuristik, untuk mengukur rasio optimalitas A\*.

Rute baseline dinilai ulang dengan metrik yang sama (waktu termasuk tunggu, tarif, transit, kepadatan) agar perbandingan adil.

## 4.2 Hasil 15 skenario

| Kode | Skenario | Hari & jam | Prioritas | Waktu B → AI | Hemat waktu | Tarif B → AI | Transit B → AI | Kenyamanan B → AI | Efisiensi f | Optimalitas A\* | Ekspansi A\*/UCS |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S01 | Bogor → Blok M BCA | Hari kerja 07:30 | Seimbang | 2 jam 1 menit → 1 jam 41 menit | 16,6% | Rp9.500 → Rp13.000 | 2 → 2 | 29,2 → 31,5 | 10,5% | 100,00% | 175 / 184 |
| S02 | Bekasi → Blok M BCA | Hari kerja 07:30 | Seimbang | 1 jam → 1 jam | 0,0% | Rp10.000 → Rp10.000 | 1 → 1 | 25,7 → 25,7 | 0,0% | 100,00% | 52 / 58 |
| S03 | Depok → Tanah Abang | Hari kerja 07:30 | Seimbang | 59 menit → 59 menit | 0,0% | Rp4.000 → Rp4.000 | 1 → 1 | 15,5 → 15,5 | 0,0% | 100,00% | 84 / 96 |
| S04 | Tebet → Sudirman | Hari kerja 07:30 | Paling sepi | 22 menit → 22 menit | 0,0% | Rp3.000 → Rp3.000 | 1 → 1 | 22,1 → 22,1 | 0,0% | 100,00% | 51 / 55 |
| S05 | Bogor → Blok M BCA | Hari kerja 12:00 | Seimbang | 1 jam 53 menit → 1 jam 39 menit | 12,1% | Rp9.500 → Rp13.000 | 2 → 2 | 47,6 → 59,3 | 19,3% | 100,00% | 158 / 168 |
| S06 | Depok → Jakarta Kota | Hari kerja 12:00 | Seimbang | 56 menit → 56 menit | 0,0% | Rp5.000 → Rp5.000 | 0 → 0 | 61,2 → 61,2 | 0,0% | 100,00% | 28 / 28 |
| S07 | Jatinegara → Harmoni (TJ) | Hari kerja 17:30 | Seimbang | 56 menit → 56 menit | 0,0% | Rp3.000 → Rp3.000 | 1 → 1 | 53,1 → 53,1 | 0,0% | 100,00% | 141 / 155 |
| S08 | Blok M BCA → Bekasi | Hari kerja 17:30 | Seimbang | 1 jam → 1 jam | 0,0% | Rp10.000 → Rp10.000 | 1 → 1 | 14,8 → 14,8 | 0,0% | 100,00% | 152 / 180 |
| S09 | Pasar Senen → Sudirman ♿ | Hari kerja 17:30 | Seimbang | 1 jam 11 menit → 1 jam 8 menit | 4,1% | Rp11.500 → Rp3.000 | 2 → 1 | 30,5 → 63,4 | 46,8% | 100,00% | 49 / 54 |
| S10 | Bogor → Blok M BCA | Hari kerja 21:00 | Seimbang | 1 jam 51 menit → 1 jam 39 menit | 10,4% | Rp9.500 → Rp13.000 | 2 → 2 | 42,2 → 60,4 | 23,8% | 100,00% | 147 / 161 |
| S11 | Serpong → Bundaran HI Bank DKI | Hari kerja 07:30 | Seimbang | 1 jam 9 menit → 1 jam 9 menit | 0,0% | Rp13.000 → Rp13.000 | 2 → 2 | 31,1 → 31,1 | 0,0% | 100,00% | 44 / 47 |
| S12 | Cibinong → Dukuh Atas BNI | Hari kerja 07:30 | Seimbang | 1 jam 47 menit → 1 jam 47 menit | 0,0% | Rp5.000 → Rp5.000 | 2 → 2 | 21,6 → 21,6 | 0,0% | 100,00% | 80 / 84 |
| S13 | Kuningan (LRT) → Cikarang | Hari kerja 17:30 | Seimbang | 2 jam 13 menit → 1 jam 29 menit | 33,2% | Rp25.500 → Rp12.100 | 3 → 1 | 16,9 → 16,5 | 33,7% | 100,00% | 378 / 446 |
| S14 | Tangerang → Harmoni (TJ) | Hari kerja 07:30 | Seimbang | 1 jam 48 menit → 1 jam 30 menit | 17,2% | Rp9.500 → Rp6.500 | 3 → 2 | 27,4 → 25,7 | 20,6% | 100,00% | 90 / 107 |
| S15 | Tanjung Priok → Lebak Bulus Grab | Akhir pekan 12:00 | Seimbang | 2 jam 12 menit → 2 jam 2 menit | 7,5% | Rp13.000 → Rp17.000 | 2 → 3 | 45,5 → 61,7 | 9,9% | 100,00% | 423 / 462 |

Keterangan: B = rute konvensional (baseline). Kenyamanan = 100 − rata-rata kepadatan tertimbang waktu. Efisiensi f = penurunan biaya total f(n) AI terhadap baseline.

## 4.3 Ringkasan: jam sibuk vs di luar jam sibuk

| Metrik | Semua (15) | Jam sibuk | Di luar jam sibuk |
|---|---:|---:|---:|
| Jumlah skenario | 15 | 11 | 4 |
| Rata-rata hemat waktu (menit) | 8,1 | 7,8 | 8,8 |
| Rata-rata hemat waktu (%) | 6,7% | 6,5% | 7,5% |
| Rata-rata penurunan kepadatan (%) | 8,8% | 4,3% | 20,9% |
| Rata-rata efisiensi biaya f (%) | 11,0% | 10,2% | 13,2% |
| Rata-rata selisih tarif (AI − B) | −Rp693 | −Rp1.945 | +Rp2.750 |
| Rata-rata selisih transit (AI − B) | -0,20 | -0,36 | +0,25 |
| Optimalitas A\* minimum | 100,00% | 100,00% | 100,00% |
| AI tidak lebih buruk dari baseline (biaya f) | 100,0% | 100,0% | 100,0% |
| Rata-rata ekspansi A\* / UCS | 136,8 / 152,3 | 117,8 / 133,3 | 189,0 / 204,8 |
| Rute AI berbeda dari baseline | 7 | 4 | 3 |

## 4.4 Analisis sensitivitas bobot heuristik w

| w | Rata-rata ekspansi A\* | Rata-rata ekspansi UCS | Optimalitas rata-rata | Optimalitas minimum | Waktu A\* (ms) |
|---:|---:|---:|---:|---:|---:|
| 1 | 136,8 | 152,3 | 100,00% | 100,00% | 2,37 |
| 1.25 | 132,2 | 152,3 | 100,00% | 100,00% | 2,42 |
| 1.5 | 128,4 | 152,3 | 100,00% | 100,00% | 2,36 |
| 2 | 121,8 | 152,3 | 100,00% | 100,00% | 2,10 |
| 3 | 106,3 | 152,3 | 100,00% | 100,00% | 1,82 |

Waktu eksekusi (ms) bergantung pada perangkat. Nilai di atas diukur pada laptop pengembang dan hanya untuk perbandingan relatif.

## 4.5 Uji menyeluruh sampel acak pasangan asal–tujuan

1.500 pasangan acak (benih 42) dari 35.156 pasangan simpul diuji pada 4 jam preset (prioritas Seimbang, hari kerja), total 6.000 perencanaan rute (78,6 detik).

| Jam | Periode | Pasangan | AI ≤ baseline | A\* = UCS (optimal) | Optimalitas min. | Rute berbeda | Rata-rata hemat waktu | Rata-rata efisiensi f | Hemat maks. (mnt) | Ekspansi A\*/UCS | Pelanggaran admissible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 07:30 | jam sibuk pagi | 1500 | 100,00% | 100,00% | 100,00% | 53,7% | 8,0% | 10,6% | 118,7 | 129,4 / 142,7 | 0 |
| 12:00 | jam normal | 1500 | 100,00% | 100,00% | 100,00% | 55,3% | 9,6% | 13,5% | 127,3 | 125,7 / 140,6 | 0 |
| 17:30 | jam sibuk sore | 1500 | 100,00% | 100,00% | 100,00% | 54,9% | 9,3% | 12,3% | 128,6 | 134,0 / 145,1 | 0 |
| 21:00 | malam hari yang sepi | 1500 | 100,00% | 100,00% | 100,00% | 56,1% | 8,9% | 14,7% | 123,4 | 123,5 / 137,9 | 0 |

Rata-rata hemat waktu di sini dihitung atas semua pasangan sampel, termasuk pasangan yang rutenya sama (hemat 0%), sehingga nilainya lebih kecil dari rata-rata skenario terpilih.

## 4.6 Contoh jejak iterasi Weighted A\* (S01, 20 ekspansi pertama)

| Langkah | Simpul | Line aktif | g(n) | h(n) | f(n) | Open set |
|---:|---|---|---:|---:|---:|---:|
| 1 | Bogor | - | 0.000 | 18.267 | 18.267 | 0 |
| 2 | Cilebut | KRL_BOGOR | 15.262 | 14.945 | 30.207 | 0 |
| 3 | Bojonggede | KRL_BOGOR | 21.020 | 12.988 | 34.008 | 1 |
| 4 | Citayam | KRL_BOGOR | 26.509 | 10.671 | 37.180 | 1 |
| 5 | Depok | KRL_BOGOR | 32.543 | 8.430 | 40.972 | 2 |
| 6 | Bogor | KRL_BOGOR | 22.762 | 18.267 | 41.029 | 2 |
| 7 | Depok Baru | KRL_BOGOR | 39.571 | 7.753 | 47.325 | 1 |
| 8 | Pondok Cina | KRL_BOGOR | 44.958 | 6.739 | 51.697 | 2 |
| 9 | Terminal Depok Baru (TJ) | JALAN | 45.211 | 7.757 | 52.968 | 2 |
| 10 | Universitas Indonesia | KRL_BOGOR | 49.576 | 6.301 | 55.877 | 2 |
| 11 | Universitas Pancasila | KRL_BOGOR | 54.665 | 5.297 | 59.961 | 2 |
| 12 | Lenteng Agung | KRL_BOGOR | 56.701 | 4.867 | 61.568 | 2 |
| 13 | Tanjung Barat | KRL_BOGOR | 60.819 | 3.937 | 64.756 | 2 |
| 14 | Pasar Minggu | KRL_BOGOR | 69.484 | 3.162 | 72.646 | 2 |
| 15 | Pasar Minggu Baru | KRL_BOGOR | 76.218 | 2.945 | 79.164 | 2 |
| 16 | Duren Kalibata | KRL_BOGOR | 78.394 | 3.013 | 81.407 | 2 |
| 17 | Cawang | KRL_BOGOR | 81.627 | 3.145 | 84.772 | 2 |
| 18 | Tebet | KRL_BOGOR | 83.783 | 3.269 | 87.052 | 4 |
| 19 | Manggarai | KRL_BOGOR | 89.352 | 3.230 | 92.582 | 4 |
| 20 | Cikoko (TJ) | JALAN | 90.328 | 3.116 | 93.444 | 8 |

Log lengkap tiap rute tersedia di respons `/api/rute` (`log_iterasi`).

## 4.7 Penjelasan AI (XAI) per skenario

- **S01** (Bogor → Blok M BCA, 07:30): JakaRoute menghindari Transjabodetabek P11 Bogor–Blok M karena pada pukul 07:30 jalan tol sedang macet (waktu tempuh ×1.36, tertunda ±6 menit), lalu mengalihkan rute melalui KRL Lin Cikarang, MRT Lin Utara-Selatan (transit di Manggarai, Dukuh Atas BNI) dengan penghematan waktu 20 menit.
- **S02** (Bekasi → Blok M BCA, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 52 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S03** (Depok → Tanah Abang, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 84 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S04** (Tebet → Sudirman, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 51 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S05** (Bogor → Blok M BCA, 12:00): JakaRoute menghindari transit di Pancoran Tugu (TJ) pada pukul 12:00 karena kepadatannya mencapai 42%, lalu mengalihkan rute melalui KRL Lin Cikarang, MRT Lin Utara-Selatan (transit di Manggarai, Dukuh Atas BNI) dengan penghematan waktu 14 menit.
- **S06** (Depok → Jakarta Kota, 12:00): Pada pukul 12:00 (jam normal), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 28 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S07** (Jatinegara → Harmoni (TJ), 17:30): Pada pukul 17:30 (jam sibuk sore), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 141 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S08** (Blok M BCA → Bekasi, 17:30): Pada pukul 17:30 (jam sibuk sore), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 152 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S09** (Pasar Senen → Sudirman, 17:30): JakaRoute menghindari tangga dan jembatan penyeberangan (JPO) di Pasar Senen karena mode ramah disabilitas aktif (jumlah tangga 6 → 2), lalu mengalihkan rute melalui KRL Lin Cikarang (via Pasar Senen) (transit di Kampung Bandan) dengan penghematan waktu 3 menit.
- **S10** (Bogor → Blok M BCA, 21:00): JakaRoute menghindari transit di Pancoran Tugu (TJ) pada pukul 21:00 karena kepadatannya mencapai 51%, lalu mengalihkan rute melalui KRL Lin Cikarang, MRT Lin Utara-Selatan (transit di Manggarai, Dukuh Atas BNI) dengan penghematan waktu 12 menit.
- **S11** (Serpong → Bundaran HI Bank DKI, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 44 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S12** (Cibinong → Dukuh Atas BNI, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 80 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S13** (Kuningan (LRT) → Cikarang, 17:30): JakaRoute menghindari transit di Bekasi Timur pada pukul 17:30 karena kepadatannya mencapai 70%, lalu mengalihkan rute melalui LRT Jabodebek Lin Bekasi, KRL Lin Cikarang (transit di Sudirman) dengan penghematan waktu 44 menit.
- **S14** (Tangerang → Harmoni (TJ), 07:30): JakaRoute menghindari transit di Juanda pada pukul 07:30 karena kepadatannya mencapai 75%, lalu mengalihkan rute melalui TransJakarta Koridor 1 (transit di Grogol / Grogol Reformasi (TJ), Monas (TJ)) dengan penghematan waktu 19 menit.
- **S15** (Tanjung Priok → Lebak Bulus Grab, 12:00): JakaRoute menghindari transit di Kota (TJ) pada pukul 12:00 karena kepadatannya mencapai 49%, lalu mengalihkan rute melalui KRL Lin Bogor, KRL Lin Cikarang (transit di Jakarta Kota, Manggarai, Dukuh Atas BNI) dengan penghematan waktu 10 menit.

## 4.8 Model machine learning segmen

Data terukur: kecepatan jalan HERE Traffic di Jakarta (Zenodo 19211072), TomTom Traffic Index Jakarta 2025, keterisian KRL (PTDI-STTD dan JEIIS), dan pengamatan bus TransJakarta (Zenodo 25189233). Kepadatan MRT dan LRT tidak memakai ML, tetapi dihitung dari penumpang MRT per jam 2019–2020 (Jurnal Penelitian STTD) dan pernyataan operator LRT. Rincian di data/nyata/SUMBER.json.

Model waktu tempuh dilatih dengan 51.168 catatan dan diuji pada 19.024 catatan dari petak wilayah lain. Model kepadatan KRL memakai 184 angka keterisian, tiap ruas diuji tanpa ikut dilatih, dan hasilnya adalah rata-rata 20 kali pengacakan ruas.

| Model | Akurasi level KRL | Macro F1 | MAE keterisian (poin %) | MAE waktu (menit per 10 km) | MAPE waktu | R² waktu |
|---|---:|---:|---:|---:|---:|---:|
| Baseline rata-rata (dummy) | 44,2% | 0,262 | 36,98 | 4,09 | 12,6% | 0,679 |
| Ridge Regression | 35,3% | 0,245 | 37,39 | 3,37 | 10,6% | 0,767 |
| Random Forest | 68,8% | 0,617 | 20,22 | 2,72 | 8,8% | 0,846 |
| LightGBM (Gradient Boosting) (dipakai untuk waktu) | 80,2% | 0,711 | 12,66 | 2,70 | 8,7% | 0,847 |
| XGBoost (Gradient Boosting) | 78,3% | 0,668 | 10,97 | 2,74 | 8,8% | 0,843 |
| CatBoost (Gradient Boosting) | 81,4% | 0,676 | 10,87 | 2,74 | 8,8% | 0,843 |
| Gabungan 3 model (dipakai untuk kepadatan) | 82,9% | 0,733 | 10,20 | – | – | – |

Untuk "Padat atau tidak padat" saja, Gabungan 3 model benar 86,4%, sedangkan selalu menebak kelas terbanyak benar 64,1%. Angka ini hanya berlaku untuk KRL.

Untuk bus, ML hanya mencapai 34,9% pada 280 pengamatan, lebih rendah dari selalu menebak level terbanyak (60,4%). Karena itu kepadatan bus memakai rata-rata pengamatan per jam.

## 4.9 Pembahasan singkat

- Rata-rata selisih waktu JakaRoute terhadap rute terpendek adalah 8,1 menit per perjalanan (jam sibuk 7,8 menit, di luar jam sibuk 8,8 menit). Angka positif berarti lebih cepat.
- Weighted A\* dengan w = 1 selalu menemukan rute dengan biaya sama dengan UCS (optimalitas minimum 100,00%), sambil memperluas lebih sedikit keadaan (136,8 vs 152,3). Angka 100% ini adalah jaminan matematis (heuristik consistent) terhadap model biaya yang sama, bukan akurasi dunia nyata. Uji terhadap hari acak ada di `model/laporan_model.json`.
- Rute JakaRoute berbeda dari rute terpendek pada 7 dari 15 skenario. Hal yang perlu diperhatikan (tarif, kepadatan, transit) dilaporkan apa adanya di tabel 4.2.
