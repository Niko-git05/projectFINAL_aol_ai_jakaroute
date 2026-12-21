# Hasil Evaluasi JakaRoute (Bab 4 Laporan)

Dibangkitkan otomatis oleh `python skrip/jalankan_evaluasi.py` pada 2026-12-20. Jaringan: 188 simpul, 264 ruas, v_max = 127.8 km/jam. Semua angka memakai data simulasi Jabodetabek. Biaya tiap segmen berasal dari prediksi machine learning (aktif).

## 4.1 Desain pengujian

Setiap skenario dijalankan dengan tiga algoritma pada fungsi biaya dan jam keberangkatan yang sama:

1. **Baseline (Dijkstra jarak)**: rute dengan jarak fisik terpendek, tanpa memperhitungkan kepadatan, waktu tunggu, dan jam sibuk.
2. **JakaRoute (Weighted A\*, w = 1)**: f(n) = g(n) + w·h(n), dengan Cost = α·Time + β·CrowdingPenalty + γ·TransferPenalty (+ δ·Stairs bila mode ramah disabilitas aktif), h(n) = α·Haversine/v_max. Time dan Crowding tiap segmen adalah prediksi model ML (faktor kemacetan di-clip ≥ 1 agar h(n) tetap admissible).
3. **Acuan optimal (UCS)**: Uniform Cost Search pada fungsi biaya yang sama tanpa heuristik, untuk mengukur rasio optimalitas A\*.

Rute baseline dinilai ulang dengan metrik yang sama (waktu termasuk tunggu, tarif, transit, kepadatan) agar perbandingan adil.

## 4.2 Hasil 15 skenario

| Kode | Skenario | Hari & jam | Prioritas | Waktu B → AI | Hemat waktu | Tarif B → AI | Transit B → AI | Kenyamanan B → AI | Efisiensi f | Optimalitas A\* | Ekspansi A\*/UCS |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| S01 | Bogor → Blok M BCA | Hari kerja 07:30 | Seimbang | 2 jam 9 menit → 1 jam 44 menit | 18,9% | Rp9.500 → Rp13.000 | 2 → 2 | 35,9 → 21,9 | 5,4% | 100,00% | 172 / 183 |
| S02 | Bekasi → Blok M BCA | Hari kerja 07:30 | Seimbang | 1 jam 6 menit → 1 jam 6 menit | 0,0% | Rp10.000 → Rp10.000 | 1 → 1 | 25,0 → 25,0 | 0,0% | 100,00% | 74 / 84 |
| S03 | Depok → Tanah Abang | Hari kerja 07:30 | Seimbang | 1 jam 5 menit → 1 jam 5 menit | 0,0% | Rp4.000 → Rp4.000 | 1 → 1 | 13,5 → 13,5 | 0,0% | 100,00% | 93 / 103 |
| S04 | Tebet → Sudirman | Hari kerja 07:30 | Paling sepi | 29 menit → 29 menit | 0,0% | Rp3.000 → Rp3.000 | 1 → 1 | 7,7 → 7,7 | 0,0% | 100,00% | 73 / 74 |
| S05 | Bogor → Blok M BCA | Hari kerja 12:00 | Seimbang | 1 jam 51 menit → 1 jam 36 menit | 13,7% | Rp9.500 → Rp13.000 | 2 → 2 | 59,3 → 61,5 | 12,0% | 100,00% | 172 / 180 |
| S06 | Depok → Jakarta Kota | Hari kerja 12:00 | Seimbang | 52 menit → 52 menit | 0,0% | Rp5.000 → Rp5.000 | 0 → 0 | 61,4 → 61,4 | 0,0% | 100,00% | 31 / 31 |
| S07 | Jatinegara → Harmoni (TJ) | Hari kerja 17:30 | Seimbang | 59 menit → 59 menit | 0,0% | Rp3.000 → Rp3.000 | 1 → 1 | 37,6 → 37,6 | 0,0% | 100,00% | 122 / 135 |
| S08 | Blok M BCA → Bekasi | Hari kerja 17:30 | Seimbang | 1 jam 10 menit → 1 jam 10 menit | 0,0% | Rp10.000 → Rp10.000 | 1 → 1 | 19,7 → 19,7 | 0,0% | 100,00% | 153 / 173 |
| S09 | Pasar Senen → Sudirman ♿ | Hari kerja 17:30 | Seimbang | 1 jam 27 menit → 50 menit | 42,8% | Rp11.500 → Rp3.000 | 2 → 1 | 31,3 → 27,3 | 57,6% | 100,00% | 36 / 41 |
| S10 | Bogor → Blok M BCA | Hari kerja 21:00 | Seimbang | 1 jam 47 menit → 1 jam 36 menit | 10,6% | Rp9.500 → Rp13.000 | 2 → 2 | 69,1 → 68,1 | 6,0% | 100,00% | 182 / 195 |
| S11 | Serpong → Bundaran HI Bank DKI | Hari kerja 07:30 | Seimbang | 1 jam 17 menit → 1 jam 17 menit | 0,0% | Rp13.000 → Rp13.000 | 2 → 2 | 30,2 → 30,2 | 0,0% | 100,00% | 64 / 67 |
| S12 | Cibinong → Dukuh Atas BNI | Hari kerja 07:30 | Seimbang | 1 jam 57 menit → 1 jam 57 menit | 0,0% | Rp5.000 → Rp5.000 | 2 → 2 | 17,9 → 17,9 | 0,0% | 100,00% | 96 / 104 |
| S13 | Kuningan (LRT) → Cikarang | Hari kerja 17:30 | Seimbang | 2 jam 28 menit → 1 jam 34 menit | 36,7% | Rp25.500 → Rp12.100 | 3 → 1 | 29,9 → 20,5 | 34,2% | 100,00% | 250 / 267 |
| S14 | Tangerang → Harmoni (TJ) | Hari kerja 07:30 | Seimbang | 1 jam 55 menit → 1 jam 37 menit | 15,8% | Rp9.500 → Rp6.500 | 3 → 2 | 26,3 → 26,9 | 20,4% | 100,00% | 123 / 138 |
| S15 | Tanjung Priok → Lebak Bulus Grab | Akhir pekan 12:00 | Seimbang | 2 jam 2 menit → 1 jam 44 menit | 14,5% | Rp13.000 → Rp17.000 | 2 → 2 | 36,6 → 36,5 | 13,7% | 100,00% | 222 / 231 |

Keterangan: B = rute konvensional (baseline). Kenyamanan = 100 − rata-rata kepadatan tertimbang waktu. Efisiensi f = penurunan biaya total f(n) AI terhadap baseline.

## 4.3 Ringkasan: jam sibuk vs di luar jam sibuk

| Metrik | Semua (15) | Jam sibuk | Di luar jam sibuk |
|---|---:|---:|---:|
| Jumlah skenario | 15 | 11 | 4 |
| Rata-rata hemat waktu (menit) | 11,9 | 12,2 | 11,0 |
| Rata-rata hemat waktu (%) | 10,2% | 10,4% | 9,7% |
| Rata-rata penurunan kepadatan (%) | -2,5% | -3,6% | 0,5% |
| Rata-rata efisiensi biaya f (%) | 9,9% | 10,7% | 7,9% |
| Rata-rata selisih tarif (AI − B) | −Rp693 | −Rp1.945 | +Rp2.750 |
| Rata-rata selisih transit (AI − B) | -0,27 | -0,36 | +0,00 |
| Optimalitas A\* minimum | 100,00% | 100,00% | 100,00% |
| AI tidak lebih buruk dari baseline (biaya f) | 100,0% | 100,0% | 100,0% |
| Rata-rata ekspansi A\* / UCS | 124,2 / 133,7 | 114,2 / 124,5 | 151,8 / 159,2 |
| Rute AI berbeda dari baseline | 7 | 4 | 3 |

## 4.4 Analisis sensitivitas bobot heuristik w

| w | Rata-rata ekspansi A\* | Rata-rata ekspansi UCS | Optimalitas rata-rata | Optimalitas minimum | Waktu A\* (ms) |
|---:|---:|---:|---:|---:|---:|
| 1 | 124,2 | 133,7 | 100,00% | 100,00% | 3,11 |
| 1.25 | 120,3 | 133,7 | 100,00% | 100,00% | 3,29 |
| 1.5 | 116,4 | 133,7 | 100,00% | 100,00% | 2,87 |
| 2 | 111,9 | 133,7 | 100,00% | 100,00% | 2,96 |
| 3 | 101,1 | 133,7 | 100,00% | 100,00% | 2,34 |

Waktu eksekusi (ms) bergantung pada perangkat. Nilai di atas diukur pada laptop pengembang dan hanya untuk perbandingan relatif.

## 4.5 Uji menyeluruh sampel acak pasangan asal–tujuan

1.500 pasangan acak (benih 42) dari 35.156 pasangan simpul diuji pada 4 jam preset (prioritas Seimbang, hari kerja), total 6.000 perencanaan rute (127,0 detik).

| Jam | Periode | Pasangan | AI ≤ baseline | A\* = UCS (optimal) | Optimalitas min. | Rute berbeda | Rata-rata hemat waktu | Rata-rata efisiensi f | Hemat maks. (mnt) | Ekspansi A\*/UCS | Pelanggaran admissible |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 07:30 | jam sibuk pagi | 1500 | 100,00% | 100,00% | 100,00% | 54,0% | 8,7% | 10,9% | 142,9 | 132,0 / 144,4 | 0 |
| 12:00 | jam normal | 1500 | 100,00% | 100,00% | 100,00% | 54,5% | 8,5% | 11,9% | 128,2 | 127,7 / 144,6 | 0 |
| 17:30 | jam sibuk sore | 1500 | 100,00% | 100,00% | 100,00% | 53,3% | 9,3% | 11,2% | 149,7 | 137,2 / 146,7 | 0 |
| 21:00 | malam hari yang sepi | 1500 | 100,00% | 100,00% | 100,00% | 53,3% | 7,7% | 10,9% | 118,4 | 129,3 / 147,8 | 0 |

Rata-rata hemat waktu di sini dihitung atas semua pasangan sampel, termasuk pasangan yang rutenya sama (hemat 0%), sehingga nilainya lebih kecil dari rata-rata skenario terpilih.

## 4.6 Contoh jejak iterasi Weighted A\* (S01, 20 ekspansi pertama)

| Langkah | Simpul | Line aktif | g(n) | h(n) | f(n) | Open set |
|---:|---|---|---:|---:|---:|---:|
| 1 | Bogor | - | 0.000 | 18.267 | 18.267 | 0 |
| 2 | Cilebut | KRL_BOGOR | 20.031 | 14.945 | 34.976 | 0 |
| 3 | Bojonggede | KRL_BOGOR | 29.294 | 12.988 | 42.282 | 1 |
| 4 | Citayam | KRL_BOGOR | 38.151 | 10.671 | 48.822 | 1 |
| 5 | Bogor | KRL_BOGOR | 31.533 | 18.267 | 49.800 | 2 |
| 6 | Depok | KRL_BOGOR | 46.696 | 8.430 | 55.126 | 1 |
| 7 | Depok Baru | KRL_BOGOR | 55.471 | 7.753 | 63.224 | 1 |
| 8 | Pondok Cina | KRL_BOGOR | 61.533 | 6.739 | 68.272 | 2 |
| 9 | Terminal Depok Baru (TJ) | JALAN | 62.710 | 7.757 | 70.468 | 2 |
| 10 | Universitas Indonesia | KRL_BOGOR | 66.544 | 6.301 | 72.845 | 2 |
| 11 | Universitas Pancasila | KRL_BOGOR | 72.811 | 5.297 | 78.108 | 2 |
| 12 | Lenteng Agung | KRL_BOGOR | 74.866 | 4.867 | 79.732 | 2 |
| 13 | Tanjung Barat | KRL_BOGOR | 78.981 | 3.937 | 82.918 | 2 |
| 14 | Pasar Minggu | KRL_BOGOR | 87.490 | 3.162 | 90.652 | 2 |
| 15 | Pasar Minggu Baru | KRL_BOGOR | 94.064 | 2.945 | 97.009 | 2 |
| 16 | Duren Kalibata | KRL_BOGOR | 96.103 | 3.013 | 99.115 | 2 |
| 17 | Cawang | KRL_BOGOR | 99.206 | 3.145 | 102.351 | 2 |
| 18 | Tebet | KRL_BOGOR | 101.282 | 3.269 | 104.551 | 4 |
| 19 | Cikoko (TJ) | JALAN | 106.478 | 3.116 | 109.594 | 4 |
| 20 | Pondok Rajeg | KRL_NAMBO | 98.558 | 11.374 | 109.932 | 5 |

Log lengkap tiap rute tersedia di respons `/api/rute` (`log_iterasi`).

## 4.7 Penjelasan AI (XAI) per skenario

- **S01** (Bogor → Blok M BCA, 07:30): JakaRoute menghindari Transjabodetabek P11 Bogor–Blok M karena pada pukul 07:30 jalan tol sedang macet (waktu tempuh ×2.03, tertunda ±18 menit), lalu mengalihkan rute melalui KRL Lin Cikarang, MRT Lin Utara-Selatan (transit di Manggarai, Dukuh Atas BNI) dengan penghematan waktu 24 menit.
- **S02** (Bekasi → Blok M BCA, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 74 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S03** (Depok → Tanah Abang, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 93 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S04** (Tebet → Sudirman, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 73 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S05** (Bogor → Blok M BCA, 12:00): JakaRoute menghindari Transjabodetabek P11 Bogor–Blok M karena pada pukul 12:00 jalan tol sedang macet (waktu tempuh ×1.42, tertunda ±8 menit), lalu mengalihkan rute melalui KRL Lin Cikarang, MRT Lin Utara-Selatan (transit di Manggarai, Dukuh Atas BNI) dengan penghematan waktu 15 menit.
- **S06** (Depok → Jakarta Kota, 12:00): Pada pukul 12:00 (jam normal), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 31 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S07** (Jatinegara → Harmoni (TJ), 17:30): Pada pukul 17:30 (jam sibuk sore), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 122 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S08** (Blok M BCA → Bekasi, 17:30): Pada pukul 17:30 (jam sibuk sore), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 153 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S09** (Pasar Senen → Sudirman, 17:30): JakaRoute menghindari tangga dan jembatan penyeberangan (JPO) di Pasar Senen karena mode ramah disabilitas aktif (jumlah tangga 6 → 1), lalu mengalihkan rute melalui KRL Lin Cikarang (via Pasar Senen) (transit di Jatinegara) dengan penghematan waktu 37 menit.
- **S10** (Bogor → Blok M BCA, 21:00): JakaRoute menghindari Transjabodetabek P11 Bogor–Blok M karena pada pukul 21:00 jalan tol sedang macet (waktu tempuh ×1.24, tertunda ±4 menit), lalu mengalihkan rute melalui KRL Lin Cikarang, MRT Lin Utara-Selatan (transit di Manggarai, Dukuh Atas BNI) dengan penghematan waktu 11 menit.
- **S11** (Serpong → Bundaran HI Bank DKI, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 64 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S12** (Cibinong → Dukuh Atas BNI, 07:30): Pada pukul 07:30 (jam sibuk pagi), rute dengan jarak terpendek ternyata juga rute terbaik, jadi JakaRoute tetap memakainya. JakaRoute sudah membandingkan 96 kemungkinan dan tidak menemukan rute lain yang lebih cepat, lebih sepi, atau dengan lebih sedikit pindah kendaraan.
- **S13** (Kuningan (LRT) → Cikarang, 17:30): JakaRoute memilih lintasan yang lebih cepat ditempuh pada pukul 17:30 walaupun jaraknya 44.96 km (rute standar 42.83 km), lalu mengalihkan rute melalui LRT Jabodebek Lin Bekasi, KRL Lin Cikarang (transit di Sudirman) dengan penghematan waktu 54 menit.
- **S14** (Tangerang → Harmoni (TJ), 07:30): JakaRoute menghindari transit di Juanda pada pukul 07:30 karena kepadatannya mencapai 69%, lalu mengalihkan rute melalui TransJakarta Koridor 1 (transit di Grogol / Grogol Reformasi (TJ), Monas (TJ)) dengan penghematan waktu 18 menit.
- **S15** (Tanjung Priok → Lebak Bulus Grab, 12:00): JakaRoute menghindari transit di Kota (TJ) pada pukul 12:00 karena kepadatannya mencapai 55%, lalu mengalihkan rute melalui KRL Lin Cikarang (transit di Kampung Bandan, Dukuh Atas BNI) dengan penghematan waktu 18 menit.

## 4.8 Model machine learning segmen

Data: 89.880 observasi latih (70 hari) dan 38.520 observasi uji (30 hari berbeda). Simulator perjalanan JakaRoute: profil jam sibuk per moda × variasi harian acak (kemacetan lognormal, gangguan layanan, kepadatan per lin) × variasi per perjalanan. Bukan data tap-in atau GPS nyata.

| Model | Akurasi level kepadatan | Macro F1 | MAE kepadatan (poin %) | MAE waktu (menit) | MAPE waktu | Waktu latih (detik) | Prediksi (µs/segmen) |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline rata-rata (dummy) | 63,2% | 0,258 | 17,07 | 2,54 | 19,6% | – | – |
| Profil jam sibuk tetap (tanpa ML) | 84,8% | 0,761 | 5,21 | 1,79 | 11,5% | – | – |
| Ridge Regression | 69,8% | 0,464 | 10,17 | 2,12 | 14,6% | 0,10 | 0,13 |
| Random Forest | 84,0% | 0,744 | 5,45 | 1,89 | 12,8% | 4,00 | 2,75 |
| LightGBM (Gradient Boosting) | 84,4% | 0,749 | 5,32 | 1,84 | 12,3% | 1,51 | 3,06 |
| XGBoost (Gradient Boosting) | 84,4% | 0,748 | 5,32 | 1,85 | 12,4% | 2,39 | 0,76 |
| CatBoost (Gradient Boosting) (dipakai) | 84,6% | 0,750 | 5,29 | 1,83 | 12,3% | 5,10 | 0,22 |

Batas atas teoretis akurasi level (rumus pola rata-rata diketahui persis): 84,8%. Akurasi terhadap kondisi rata-rata: 97,4%.

## 4.9 Pembahasan singkat

- Pada jam sibuk, JakaRoute menghemat rata-rata **10,4%** waktu tempuh (±12 menit per perjalanan). Di luar jam sibuk penghematannya 9,7%, karena rute terpendek umumnya sudah cukup baik ketika jaringan sepi.
- Weighted A\* dengan w = 1 selalu menemukan rute dengan biaya sama dengan UCS (optimalitas minimum 100,00%), sambil memperluas lebih sedikit keadaan (124,2 vs 133,7). Angka 100% ini adalah jaminan matematis (heuristik consistent) terhadap model biaya yang sama, bukan akurasi dunia nyata. Uji terhadap hari acak ada di `model/laporan_model.json`.
- Rute JakaRoute berbeda dari rute terpendek pada 7 dari 15 skenario. Hal yang perlu diperhatikan (tarif, kepadatan, transit) dilaporkan apa adanya di tabel 4.2.
