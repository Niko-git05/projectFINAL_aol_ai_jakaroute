import json
import math
import sys
from pathlib import Path

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
FOLDER_DATA = FOLDER_PROYEK / "data"

RADIUS_BUMI_KM = 6371.0088
KECEPATAN_JALAN_KAKI_KMJ = 4.5
FAKTOR_LINTASAN_MODA = {"KRL": 1.12, "MRT": 1.08, "LRT": 1.10, "TJ": 1.25, "TOL": 1.12, "JALAN": 1.30}

KECEPATAN_LINE_KMJ = {"KRL": 45.0, "MRT": 40.0, "LRT": 45.0, "LRTJ": 30.0, "TJ": 20.0, "TOL": 55.0}
WAKTU_BERHENTI_MENIT = {"KRL": 0.6, "MRT": 0.5, "LRT": 0.5, "LRTJ": 0.5, "TJ": 0.5, "TOL": 0.0}
JARAK_TRANSFER_OTOMATIS_KM = 0.6
JARAK_MINIMUM_TOL_KM = 8.0
BATAS_TANGGA_KURSI_RODA = {"ya": (0, 1), "tidak": (2, 9), "belum_diisi": (0, 9)}
TARIF_TJ_PAGI = 2000
JAM_TARIF_TJ_PAGI = [5, 7]
JAM_SIBUK_TARIF_LRT = [[6, 9], [16, 20]]

JP, JS, JU, JB, JT = "Jakarta Pusat", "Jakarta Selatan", "Jakarta Utara", "Jakarta Barat", "Jakarta Timur"
KOBO, KABO, DPK = "Kota Bogor", "Kabupaten Bogor", "Kota Depok"
KOTANG, KABTANG, TANGSEL = "Kota Tangerang", "Kabupaten Tangerang", "Kota Tangerang Selatan"
KOBE, KABE = "Kota Bekasi", "Kabupaten Bekasi"

DAFTAR_SIMPUL = [
    ("jakarta_kota", "Jakarta Kota", "KRL", -6.13758, 106.81462, JB, 0.80, 3, 0),
    ("jayakarta", "Jayakarta", "KRL", -6.14134, 106.82308, JB, 0.55, 0, 0),
    ("mangga_besar", "Mangga Besar", "KRL", -6.14980, 106.82699, JP, 0.60, 0, 0),
    ("sawah_besar", "Sawah Besar", "KRL", -6.16067, 106.82764, JB, 0.55, 0, 0),
    ("juanda", "Juanda", "KRL", -6.16667, 106.83046, JP, 0.75, 0, 0),
    ("gondangdia", "Gondangdia", "KRL", -6.18591, 106.83257, JP, 0.65, 0, 0),
    ("cikini", "Cikini", "KRL", -6.19852, 106.84124, JP, 0.60, 0, 0),
    ("manggarai", "Manggarai", "KRL", -6.21017, 106.84994, JS, 1.12, 7, 2),
    ("tebet", "Tebet", "KRL", -6.22640, 106.85844, JS, 0.70, 0, 0),
    ("cawang", "Cawang", "KRL", -6.24207, 106.85868, JS, 0.70, 0, 0),
    ("duren_kalibata", "Duren Kalibata", "KRL", -6.25520, 106.85517, JS, 0.65, 0, 0),
    ("pasar_minggu_baru", "Pasar Minggu Baru", "KRL", -6.26280, 106.85180, JS, 0.60, 0, 0),
    ("pasar_minggu", "Pasar Minggu", "KRL", -6.28333, 106.84486, JS, 0.75, 0, 0),
    ("tanjung_barat", "Tanjung Barat", "KRL", -6.30804, 106.83895, JS, 0.65, 0, 0),
    ("lenteng_agung", "Lenteng Agung", "KRL", -6.33031, 106.83468, JS, 0.65, 0, 0),
    ("universitas_pancasila", "Universitas Pancasila", "KRL", -6.33935, 106.83426, JS, 0.55, 0, 0),
    ("universitas_indonesia", "Universitas Indonesia", "KRL", -6.36043, 106.83178, DPK, 0.70, 0, 0),
    ("pondok_cina", "Pondok Cina", "KRL", -6.36906, 106.83208, DPK, 0.65, 0, 0),
    ("depok_baru", "Depok Baru", "KRL", -6.39113, 106.82164, DPK, 0.80, 0, 0),
    ("depok", "Depok", "KRL", -6.40483, 106.81708, DPK, 0.85, 0, 0),
    ("citayam", "Citayam", "KRL", -6.44882, 106.80236, DPK, 0.80, 3, 1),
    ("bojonggede", "Bojonggede", "KRL", -6.49323, 106.79502, KABO, 0.80, 0, 0),
    ("cilebut", "Cilebut", "KRL", -6.53072, 106.80069, KABO, 0.70, 0, 0),
    ("bogor", "Bogor", "KRL", -6.59429, 106.79077, KOBO, 0.90, 0, 0),
    ("pondok_rajeg", "Pondok Rajeg", "KRL", -6.46078, 106.82430, DPK, 0.50, 0, 0),
    ("cibinong", "Cibinong", "KRL", -6.46425, 106.85252, KABO, 0.60, 0, 0),
    ("nambo", "Nambo", "KRL", -6.46628, 106.90627, KABO, 0.50, 0, 0),
    ("cikarang", "Cikarang", "KRL", -6.25531, 107.14507, KABE, 0.80, 0, 0),
    ("metland_telagamurni", "Metland Telagamurni", "KRL", -6.25747, 107.11123, KABE, 0.55, 0, 0),
    ("cibitung", "Cibitung", "KRL", -6.26182, 107.08380, KABE, 0.65, 0, 0),
    ("tambun", "Tambun", "KRL", -6.25855, 107.05580, KABE, 0.70, 0, 0),
    ("bekasi_timur", "Bekasi Timur", "KRL", -6.24680, 107.01810, KOBE, 0.70, 0, 0),
    ("bekasi", "Bekasi", "KRL", -6.23621, 106.99874, KOBE, 0.95, 0, 0),
    ("kranji", "Kranji", "KRL", -6.22451, 106.97983, KOBE, 0.75, 0, 0),
    ("cakung", "Cakung", "KRL", -6.21908, 106.95248, JT, 0.65, 0, 0),
    ("klender_baru", "Klender Baru", "KRL", -6.21766, 106.94018, JT, 0.60, 0, 0),
    ("buaran", "Buaran", "KRL", -6.21561, 106.92316, JT, 0.65, 0, 0),
    ("klender", "Klender", "KRL", -6.21332, 106.89941, JT, 0.65, 0, 0),
    ("jatinegara", "Jatinegara", "KRL", -6.21493, 106.87034, JT, 0.85, 4, 1),
    ("matraman", "Matraman", "KRL", -6.21257, 106.85975, JT, 0.55, 0, 0),
    ("sudirman", "Sudirman", "KRL", -6.20241, 106.82345, JP, 1.00, 0, 0),
    ("tanah_abang", "Tanah Abang", "KRL", -6.18453, 106.81079, JP, 1.10, 5, 2),
    ("duri", "Duri", "KRL", -6.15528, 106.80130, JB, 1.05, 5, 2),
    ("angke", "Angke", "KRL", -6.14474, 106.80078, JB, 0.65, 0, 0),
    ("kampung_bandan", "Kampung Bandan", "KRL", -6.13270, 106.82849, JU, 0.60, 4, 2),
    ("pondok_jati", "Pondok Jati", "KRL", -6.20912, 106.86234, JT, 0.50, 0, 0),
    ("kramat", "Kramat", "KRL", -6.19357, 106.85645, JP, 0.50, 0, 0),
    ("gang_sentiong", "Gang Sentiong", "KRL", -6.18604, 106.85076, JP, 0.55, 0, 0),
    ("pasar_senen", "Pasar Senen", "KRL", -6.17442, 106.84457, JP, 0.70, 0, 0),
    ("kemayoran", "Kemayoran", "KRL", -6.16168, 106.84152, JP, 0.60, 0, 0),
    ("rajawali", "Rajawali", "KRL", -6.14509, 106.83681, JP, 0.55, 0, 0),
    ("palmerah", "Palmerah", "KRL", -6.20792, 106.79723, JP, 0.75, 0, 0),
    ("kebayoran", "Kebayoran", "KRL", -6.23723, 106.78253, JS, 0.75, 0, 0),
    ("pondok_ranji", "Pondok Ranji", "KRL", -6.27668, 106.74469, TANGSEL, 0.70, 0, 0),
    ("jurangmangu", "Jurangmangu", "KRL", -6.28858, 106.72915, TANGSEL, 0.75, 0, 0),
    ("sudimara", "Sudimara", "KRL", -6.29684, 106.71265, TANGSEL, 0.75, 0, 0),
    ("rawa_buntu", "Rawa Buntu", "KRL", -6.31488, 106.67615, TANGSEL, 0.70, 0, 0),
    ("serpong", "Serpong", "KRL", -6.32015, 106.66558, TANGSEL, 0.85, 0, 0),
    ("cisauk", "Cisauk", "KRL", -6.32444, 106.64163, KABTANG, 0.65, 0, 0),
    ("cicayur", "Cicayur", "KRL", -6.32968, 106.61897, KABTANG, 0.55, 0, 0),
    ("jatake", "Jatake", "KRL", -6.33499, 106.60661, KABTANG, 0.50, 0, 0),
    ("parungpanjang", "Parungpanjang", "KRL", -6.34434, 106.56985, KABO, 0.75, 0, 0),
    ("cilejit", "Cilejit", "KRL", -6.35427, 106.50964, KABO, 0.55, 0, 0),
    ("daru", "Daru", "KRL", -6.33797, 106.49256, KABTANG, 0.55, 0, 0),
    ("tenjo", "Tenjo", "KRL", -6.32732, 106.46166, KABO, 0.55, 0, 0),
    ("tigaraksa", "Tigaraksa", "KRL", -6.32884, 106.43406, KABTANG, 0.65, 0, 0),
    ("grogol", "Grogol", "KRL", -6.16212, 106.78911, JB, 0.70, 0, 0),
    ("pesing", "Pesing", "KRL", -6.16125, 106.77186, JB, 0.55, 0, 0),
    ("taman_kota", "Taman Kota", "KRL", -6.15862, 106.75658, JB, 0.55, 0, 0),
    ("bojong_indah", "Bojong Indah", "KRL", -6.16022, 106.73614, JB, 0.60, 0, 0),
    ("rawa_buaya", "Rawa Buaya", "KRL", -6.16274, 106.72275, JB, 0.65, 0, 0),
    ("kalideres", "Kalideres", "KRL", -6.16598, 106.70372, JB, 0.70, 0, 0),
    ("poris", "Poris", "KRL", -6.16973, 106.68075, KOTANG, 0.60, 0, 0),
    ("batu_ceper", "Batu Ceper", "KRL", -6.17209, 106.66531, KOTANG, 0.65, 0, 0),
    ("tanah_tinggi", "Tanah Tinggi", "KRL", -6.17527, 106.64606, KOTANG, 0.55, 0, 0),
    ("tangerang", "Tangerang", "KRL", -6.17696, 106.63201, KOTANG, 0.85, 0, 0),
    ("ancol", "Ancol", "KRL", -6.12812, 106.84514, JU, 0.55, 0, 0),
    ("jis", "Jakarta International Stadium", "KRL", -6.12282, 106.86136, JU, 0.50, 0, 0),
    ("tanjung_priok", "Tanjung Priok", "KRL", -6.11069, 106.88150, JU, 0.60, 0, 0),
    ("lebak_bulus", "Lebak Bulus Grab", "MRT", -6.28927, 106.77494, JS, 0.75, 0, 0),
    ("fatmawati", "Fatmawati Indomaret", "MRT", -6.29245, 106.79246, JS, 0.60, 0, 0),
    ("cipete_raya", "Cipete Raya", "MRT", -6.27836, 106.79732, JS, 0.55, 0, 0),
    ("haji_nawi", "Haji Nawi", "MRT", -6.26669, 106.79733, JS, 0.55, 0, 0),
    ("blok_a", "Blok A", "MRT", -6.25578, 106.79714, JS, 0.55, 0, 0),
    ("blok_m_mrt", "Blok M BCA", "MRT", -6.24446, 106.79813, JS, 0.80, 0, 0),
    ("asean_mrt", "ASEAN", "MRT", -6.23877, 106.79845, JS, 0.60, 0, 0),
    ("senayan_mrt", "Senayan Mastercard", "MRT", -6.22673, 106.80249, JP, 0.70, 0, 0),
    ("istora_mrt", "Istora Mandiri", "MRT", -6.22239, 106.80862, JS, 0.60, 0, 0),
    ("bendungan_hilir_mrt", "Bendungan Hilir", "MRT", -6.21503, 106.81795, JS, 0.70, 0, 0),
    ("setiabudi_mrt", "Setiabudi Astra", "MRT", -6.20906, 106.82169, JS, 0.65, 0, 0),
    ("dukuh_atas_mrt", "Dukuh Atas BNI", "MRT", -6.20080, 106.82279, JP, 0.95, 0, 0),
    ("bundaran_hi_mrt", "Bundaran HI Bank DKI", "MRT", -6.19152, 106.82298, JP, 0.85, 0, 0),
    ("dukuh_atas_lrt", "Dukuh Atas (LRT)", "LRT", -6.20483, 106.82553, JS, 0.85, 0, 0),
    ("setiabudi_lrt", "Setiabudi (LRT)", "LRT", -6.20932, 106.83023, JS, 0.55, 0, 0),
    ("rasuna_said_lrt", "Rasuna Said (LRT)", "LRT", -6.22161, 106.83224, JS, 0.55, 0, 0),
    ("kuningan_lrt", "Kuningan (LRT)", "LRT", -6.22877, 106.83320, JS, 0.60, 0, 0),
    ("pancoran_lrt", "Pancoran (LRT)", "LRT", -6.24214, 106.83851, JS, 0.55, 0, 0),
    ("cikoko_lrt", "Cikoko (LRT)", "LRT", -6.24347, 106.85707, JS, 0.60, 0, 0),
    ("ciliwung_lrt", "Ciliwung (LRT)", "LRT", -6.24345, 106.86397, JT, 0.50, 0, 0),
    ("cawang_lrt", "Cawang (LRT)", "LRT", -6.24591, 106.87123, JT, 0.70, 4, 1),
    ("taman_mini_lrt", "Taman Mini (LRT)", "LRT", -6.29291, 106.88056, JT, 0.55, 0, 0),
    ("kampung_rambutan_lrt", "Kampung Rambutan (LRT)", "LRT", -6.30955, 106.88438, JT, 0.60, 0, 0),
    ("ciracas_lrt", "Ciracas (LRT)", "LRT", -6.32377, 106.88664, JT, 0.50, 0, 0),
    ("harjamukti_lrt", "Harjamukti Cibubur (LRT)", "LRT", -6.37389, 106.89567, DPK, 0.60, 0, 0),
    ("halim_lrt", "Halim (LRT)", "LRT", -6.24587, 106.88729, JT, 0.55, 0, 0),
    ("jatibening_baru_lrt", "Jatibening Baru (LRT)", "LRT", -6.25775, 106.92792, KOBE, 0.55, 0, 0),
    ("cikunir_1_lrt", "Cikunir 1 (LRT)", "LRT", -6.25660, 106.95187, KOBE, 0.50, 0, 0),
    ("cikunir_2_lrt", "Cikunir 2 (LRT)", "LRT", -6.25465, 106.96321, KOBE, 0.50, 0, 0),
    ("bekasi_barat_lrt", "Bekasi Barat (LRT)", "LRT", -6.25295, 106.99042, KOBE, 0.55, 0, 0),
    ("jatimulya_lrt", "Jati Mulya Bekasi (LRT)", "LRT", -6.26411, 107.02167, KABE, 0.65, 0, 0),
    ("kelapa_gading_lrtj", "Kelapa Gading (LRT Jakarta)", "LRT", -6.15743, 106.91421, JU, 0.55, 0, 0),
    ("boulevard_utara_lrtj", "Boulevard Utara (LRT Jakarta)", "LRT", -6.15941, 106.90602, JU, 0.50, 0, 0),
    ("boulevard_selatan_lrtj", "Boulevard Selatan (LRT Jakarta)", "LRT", -6.16919, 106.89987, JU, 0.50, 0, 0),
    ("pulomas_lrtj", "Pulomas (LRT Jakarta)", "LRT", -6.17731, 106.89339, JT, 0.50, 0, 0),
    ("equestrian_lrtj", "Equestrian (LRT Jakarta)", "LRT", -6.18355, 106.89135, JT, 0.50, 0, 0),
    ("velodrome_lrtj", "Velodrome (LRT Jakarta)", "LRT", -6.19213, 106.89118, JT, 0.55, 0, 0),
    ("rawamangun_lrtj", "Rawamangun (LRT Jakarta)", "LRT", -6.19314, 106.88251, JT, 0.50, 0, 0),
    ("pramuka_lrtj", "Pramuka BPKP (LRT Jakarta)", "LRT", -6.19201, 106.87074, JP, 0.50, 0, 0),
    ("matraman_lrtj", "Matraman (LRT Jakarta)", "LRT", -6.19508, 106.85998, JP, 0.50, 0, 0),
    ("proklamasi_lrtj", "Proklamasi (LRT Jakarta)", "LRT", -6.20212, 106.85021, JP, 0.50, 0, 0),
    ("manggarai_lrtj", "Manggarai (LRT Jakarta)", "LRT", -6.20865, 106.84567, JS, 0.65, 0, 0),
    ("harmoni_tj", "Harmoni (TJ)", "TJ", None, None, JP, 0.90, 3, 3),
    ("monas_tj", "Monas (TJ)", "TJ", None, None, JP, 0.70, 3, 3),
    ("bundaran_hi_tj", "Bundaran HI Astra (TJ)", "TJ", None, None, JP, 0.80, 0, 0),
    ("dukuh_atas_tj", "Dukuh Atas / Galunggung (TJ)", "TJ", None, None, JS, 0.90, 3, 2),
    ("semanggi_tj", "Semanggi / Benhil (TJ)", "TJ", None, None, JS, 0.85, 6, 3),
    ("bundaran_senayan_tj", "Bundaran Senayan (TJ)", "TJ", None, None, JP, 0.75, 3, 2),
    ("blok_m_tj", "Terminal Blok M (TJ)", "TJ", None, None, JS, 0.80, 2, 0),
    ("glodok_tj", "Glodok (TJ)", "TJ", None, None, JB, 0.70, 0, 0),
    ("kota_tj", "Kota (TJ)", "TJ", None, None, JB, 0.75, 0, 0),
    ("pulo_gadung_tj", "Pulo Gadung (TJ)", "TJ", None, None, JT, 0.80, 3, 1),
    ("senen_tj", "Senen (TJ)", "TJ", None, None, JP, 0.80, 4, 3),
    ("kampung_melayu_tj", "Kampung Melayu (TJ)", "TJ", None, None, JT, 0.75, 3, 1),
    ("cawang_uki_tj", "Cawang Sentral (TJ)", "TJ", None, None, JT, 0.85, 4, 3),
    ("salemba_tj", "Salemba (TJ)", "TJ", None, None, JP, 0.60, 0, 0),
    ("gunung_sahari_tj", "Gunung Sahari (TJ)", "TJ", None, None, JU, 0.60, 0, 0),
    ("ancol_tj", "Ancol (TJ)", "TJ", None, None, JU, 0.55, 0, 0),
    ("matraman_tj", "Matraman / Flyover Pramuka (TJ)", "TJ", None, None, JT, 0.65, 3, 2),
    ("simpang_pramuka_tj", "Simpang Pramuka (TJ)", "TJ", None, None, JT, 0.60, 3, 2),
    ("manggarai_tj", "Manggarai (TJ)", "TJ", None, None, JS, 0.75, 3, 2),
    ("ragunan_tj", "Ragunan (TJ)", "TJ", None, None, JS, 0.60, 0, 0),
    ("duren_tiga_tj", "Duren Tiga (TJ)", "TJ", None, None, JS, 0.60, 0, 0),
    ("mampang_tj", "Mampang Prapatan (TJ)", "TJ", None, None, JS, 0.65, 3, 2),
    ("kuningan_tj", "Kuningan Madya (TJ)", "TJ", None, None, JS, 0.70, 3, 2),
    ("kampung_rambutan_tj", "Terminal Kampung Rambutan (TJ)", "TJ", None, None, JT, 0.80, 2, 0),
    ("pgc_tj", "PGC Cililitan (TJ)", "TJ", None, None, JT, 0.80, 3, 1),
    ("cawang_cililitan_tj", "Cawang Cililitan (TJ)", "TJ", None, None, JT, 0.65, 3, 1),
    ("lebak_bulus_tj", "Lebak Bulus (TJ)", "TJ", None, None, JS, 0.65, 0, 0),
    ("pondok_indah_tj", "Pondok Indah (TJ)", "TJ", None, None, JS, 0.60, 0, 0),
    ("kebayoran_lama_tj", "Kebayoran / Velbak (TJ)", "TJ", None, None, JS, 0.65, 3, 2),
    ("kebon_jeruk_tj", "Kebon Jeruk (TJ)", "TJ", None, None, JB, 0.60, 0, 0),
    ("grogol_tj", "Grogol / Grogol Reformasi (TJ)", "TJ", None, None, JB, 0.75, 3, 1),
    ("petojo_tj", "Petojo (TJ)", "TJ", None, None, JP, 0.65, 3, 1),
    ("juanda_tj", "Juanda (TJ)", "TJ", None, None, JP, 0.70, 2, 1),
    ("pasar_baru_tj", "Pasar Baru (TJ)", "TJ", None, None, JP, 0.65, 0, 0),
    ("kalideres_tj", "Kalideres (TJ)", "TJ", None, None, JB, 0.70, 0, 0),
    ("rawa_buaya_tj", "Rawa Buaya (TJ)", "TJ", None, None, JB, 0.60, 0, 0),
    ("pinang_ranti_tj", "Pinang Ranti (TJ)", "TJ", None, None, JT, 0.65, 0, 0),
    ("cikoko_tj", "Cikoko (TJ)", "TJ", None, None, JS, 0.65, 0, 0),
    ("pancoran_tj", "Pancoran Tugu (TJ)", "TJ", None, None, JS, 0.65, 2, 1),
    ("slipi_tj", "Petamburan (TJ)", "TJ", None, None, JP, 0.65, 2, 1),
    ("pluit_tj", "Pluit (TJ)", "TJ", None, None, JU, 0.60, 0, 0),
    ("tanjung_priok_tj", "Tanjung Priok (TJ)", "TJ", None, None, JU, 0.65, 0, 0),
    ("pulo_gebang_tj", "Pulo Gebang (TJ)", "TJ", None, None, JT, 0.70, 0, 0),
    ("jatinegara_tj", "Stasiun Jatinegara (TJ)", "TJ", None, None, JT, 0.70, 2, 1),
    ("csw_tj", "CSW 1 / ASEAN (TJ)", "TJ", None, None, JS, 0.70, 3, 2),
    ("cipulir_tj", "Cipulir (TJ)", "TJ", None, None, JS, 0.60, 0, 0),
    ("cbd_ciledug_tj", "CBD Ciledug (TJ)", "TJ", None, None, KOTANG, 0.65, 0, 0),
    ("tegal_mampang_tj", "Tegal Mampang (TJ)", "TJ", None, None, JS, 0.65, 0, 0),
    ("summarecon_bekasi_tj", "Summarecon Bekasi (TJ)", "TJ", None, None, KOBE, 0.72, 0, 0),
    ("kayuringin_tj", "Kayuringin (TJ)", "TJ", None, None, KOBE, 0.65, 0, 0),
    ("bnn_cawang_tj", "Cawang BNN (TJ)", "TJ", None, None, JT, 0.75, 0, 0),
    ("terminal_bekasi_tj", "Terminal Bekasi (TJ)", "TJ", None, None, KOBE, 0.80, 0, 0),
    ("bekasi_barat_tj", "Mega Mall Bekasi (TJ)", "TJ", None, None, KOBE, 0.72, 0, 0),
    ("hollywood_junction_tj", "Hollywood Junction Cikarang (TJ)", "TJ", None, None, KABE, 0.65, 0, 0),
    ("cafe_walk_tj", "Cafe Walk (TJ)", "TJ", None, None, KABE, 0.60, 0, 0),
    ("bogor_bus", "Botani Square Bogor (TJ)", "TJ", None, None, KOBO, 0.80, 0, 0),
    ("bsd_bus", "Serpong BSD (TJ)", "TJ", None, None, KABTANG, 0.70, 0, 0),
    ("bundaran_alam_sutera_tj", "Bundaran Alam Sutera (TJ)", "TJ", None, None, TANGSEL, 0.68, 0, 0),
    ("alam_sutera_tj", "Mall Alam Sutera (TJ)", "TJ", None, None, TANGSEL, 0.72, 0, 0),
    ("tol_kebon_jeruk_tj", "Tol Kebon Jeruk (TJ)", "TJ", None, None, JB, 0.70, 3, 1),
    ("poris_bus", "Terminal Poris Plawad (TJ)", "TJ", None, None, KOTANG, 0.70, 2, 0),
    ("tangerang_city_tj", "Tangerang City (TJ)", "TJ", None, None, KOTANG, 0.70, 2, 0),
    ("depok_bus", "Terminal Depok Baru (TJ)", "TJ", None, None, DPK, 0.75, 0, 0),
    ("sawangan_tj", "Terminal Sawangan (TJ)", "TJ", None, None, DPK, 0.68, 0, 0),
    ("pik_tj", "PIK Avenue (TJ)", "TJ", None, None, JU, 0.68, 0, 0),
    ("pik2_tj", "Shelter PIK 2 (TJ)", "TJ", None, None, KABTANG, 0.65, 0, 0),
    ("cibubur_bus", "Cibubur Junction (TJ)", "TJ", None, None, JT, 0.65, 3, 1),
]

DAFTAR_LINE = {
    "KRL_BOGOR": {"nama": "KRL Lin Bogor", "moda": "KRL", "warna": "#d6202a", "faktor_kepadatan": 1.08},
    "KRL_NAMBO": {"nama": "KRL Lin Bogor (cabang Nambo)", "moda": "KRL", "warna": "#ef5b62", "faktor_kepadatan": 0.85},
    "KRL_CIKARANG": {"nama": "KRL Lin Cikarang", "moda": "KRL", "warna": "#1f7ad6", "faktor_kepadatan": 1.05},
    "KRL_SENEN": {"nama": "KRL Lin Cikarang (via Pasar Senen)", "moda": "KRL", "warna": "#4f9be0", "faktor_kepadatan": 0.95},
    "KRL_RANGKAS": {"nama": "KRL Lin Rangkasbitung", "moda": "KRL", "warna": "#1d9a52", "faktor_kepadatan": 1.02},
    "KRL_TANGERANG": {"nama": "KRL Lin Tangerang", "moda": "KRL", "warna": "#7b4a2a", "faktor_kepadatan": 0.98},
    "KRL_PRIOK": {"nama": "KRL Lin Tanjung Priok", "moda": "KRL", "warna": "#e277b3", "faktor_kepadatan": 0.70},
    "MRT_NS": {"nama": "MRT Lin Utara-Selatan", "moda": "MRT", "warna": "#0b2a6f", "faktor_kepadatan": 0.95},
    "LRT_CIBUBUR": {"nama": "LRT Jabodebek Lin Cibubur", "moda": "LRT", "warna": "#0f9e94", "faktor_kepadatan": 0.85},
    "LRT_BEKASI": {"nama": "LRT Jabodebek Lin Bekasi", "moda": "LRT", "warna": "#13b8a6", "faktor_kepadatan": 0.85},
    "LRT_JAKARTA": {"nama": "LRT Jakarta Kelapa Gading–Manggarai", "moda": "LRT", "kecepatan": "LRTJ", "warna": "#c0392b", "faktor_kepadatan": 0.60},
    "TJ_K1": {"nama": "TransJakarta Koridor 1", "moda": "TJ", "warna": "#f08a24", "faktor_kepadatan": 1.05},
    "TJ_K2": {"nama": "TransJakarta Koridor 2", "moda": "TJ", "warna": "#f5a04a", "faktor_kepadatan": 0.95},
    "TJ_K3": {"nama": "TransJakarta Koridor 3", "moda": "TJ", "warna": "#e8a33d", "faktor_kepadatan": 0.95},
    "TJ_K4": {"nama": "TransJakarta Koridor 4", "moda": "TJ", "warna": "#d9822b", "faktor_kepadatan": 0.85},
    "TJ_K5": {"nama": "TransJakarta Koridor 5", "moda": "TJ", "warna": "#e07b10", "faktor_kepadatan": 0.95},
    "TJ_K6": {"nama": "TransJakarta Koridor 6", "moda": "TJ", "warna": "#f2b468", "faktor_kepadatan": 0.95},
    "TJ_K7": {"nama": "TransJakarta Koridor 7", "moda": "TJ", "warna": "#c96a0a", "faktor_kepadatan": 0.95},
    "TJ_K8": {"nama": "TransJakarta Koridor 8", "moda": "TJ", "warna": "#b85c0c", "faktor_kepadatan": 0.90},
    "TJ_K9": {"nama": "TransJakarta Koridor 9", "moda": "TJ", "warna": "#ffb361", "faktor_kepadatan": 1.00},
    "TJ_K10": {"nama": "TransJakarta Koridor 10", "moda": "TJ", "warna": "#cf7a2e", "faktor_kepadatan": 0.85},
    "TJ_K11": {"nama": "TransJakarta Koridor 11", "moda": "TJ", "warna": "#e39a5a", "faktor_kepadatan": 0.85},
    "TJ_K13": {"nama": "TransJakarta Koridor 13 (layang)", "moda": "TJ", "profil_kemacetan": "LRT", "warna": "#a65c1a", "faktor_kepadatan": 0.85},
    "TJB_B11": {"nama": "Transjabodetabek B11 Summarecon Bekasi–Cawang", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#a855f7", "faktor_kepadatan": 0.90},
    "TJB_B25": {"nama": "Transjabodetabek B25 Bekasi–Dukuh Atas", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#6d28d9", "faktor_kepadatan": 0.90},
    "TJB_B51": {"nama": "Transjabodetabek B51 Cikarang–Cawang", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#7b2cbf", "faktor_kepadatan": 0.85},
    "TJB_P11": {"nama": "Transjabodetabek P11 Bogor–Blok M", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#7c3aed", "faktor_kepadatan": 0.90},
    "TJB_7C": {"nama": "TransJakarta 7C Cibubur–Cawang Cililitan", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#9333ea", "faktor_kepadatan": 0.85},
    "TJB_S11": {"nama": "Transjabodetabek S11 BSD–Grogol", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#8b5cf6", "faktor_kepadatan": 0.85},
    "TJB_S61": {"nama": "Transjabodetabek S61 Alam Sutera–Blok M", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#9d4edd", "faktor_kepadatan": 0.85},
    "TJB_T11": {"nama": "Transjabodetabek T11 Poris Plawad–Petamburan", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#c084fc", "faktor_kepadatan": 0.85},
    "TJB_T12": {"nama": "Transjabodetabek T12 Poris Plawad–Juanda", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#b794f4", "faktor_kepadatan": 0.85},
    "TJB_T31": {"nama": "Transjabodetabek T31 PIK 2–Blok M", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#a21caf", "faktor_kepadatan": 0.85},
    "TJB_D11": {"nama": "Transjabodetabek D11 Depok–Cawang via Cibubur", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#86198f", "faktor_kepadatan": 0.90},
    "TJB_D41": {"nama": "Transjabodetabek D41 Sawangan–Lebak Bulus", "moda": "TJ", "profil_kemacetan": "TOL", "warna": "#5a189a", "faktor_kepadatan": 0.80},
    "JALAN": {"nama": "Jalan kaki / transfer antar-moda", "moda": "JALAN", "warna": "#8a8f98", "faktor_kepadatan": 1.00, "headway_menit": {"sibuk": 0, "normal": 0, "malam": 0}},
}

URUTAN_LINE = {
    "KRL_BOGOR": ["jakarta_kota", "jayakarta", "mangga_besar", "sawah_besar", "juanda", "gondangdia", "cikini", "manggarai", "tebet", "cawang", "duren_kalibata", "pasar_minggu_baru", "pasar_minggu", "tanjung_barat", "lenteng_agung", "universitas_pancasila", "universitas_indonesia", "pondok_cina", "depok_baru", "depok", "citayam", "bojonggede", "cilebut", "bogor"],
    "KRL_NAMBO": ["citayam", "pondok_rajeg", "cibinong", "nambo"],
    "KRL_CIKARANG": ["cikarang", "metland_telagamurni", "cibitung", "tambun", "bekasi_timur", "bekasi", "kranji", "cakung", "klender_baru", "buaran", "klender", "jatinegara", "matraman", "manggarai", "sudirman", "tanah_abang", "duri", "angke", "kampung_bandan"],
    "KRL_SENEN": ["jatinegara", "pondok_jati", "kramat", "gang_sentiong", "pasar_senen", "kemayoran", "rajawali", "kampung_bandan"],
    "KRL_RANGKAS": ["tanah_abang", "palmerah", "kebayoran", "pondok_ranji", "jurangmangu", "sudimara", "rawa_buntu", "serpong", "cisauk", "cicayur", "jatake", "parungpanjang", "cilejit", "daru", "tenjo", "tigaraksa"],
    "KRL_TANGERANG": ["duri", "grogol", "pesing", "taman_kota", "bojong_indah", "rawa_buaya", "kalideres", "poris", "batu_ceper", "tanah_tinggi", "tangerang"],
    "KRL_PRIOK": ["jakarta_kota", "kampung_bandan", "ancol", "jis", "tanjung_priok"],
    "MRT_NS": ["lebak_bulus", "fatmawati", "cipete_raya", "haji_nawi", "blok_a", "blok_m_mrt", "asean_mrt", "senayan_mrt", "istora_mrt", "bendungan_hilir_mrt", "setiabudi_mrt", "dukuh_atas_mrt", "bundaran_hi_mrt"],
    "LRT_CIBUBUR": ["dukuh_atas_lrt", "setiabudi_lrt", "rasuna_said_lrt", "kuningan_lrt", "pancoran_lrt", "cikoko_lrt", "ciliwung_lrt", "cawang_lrt", "taman_mini_lrt", "kampung_rambutan_lrt", "ciracas_lrt", "harjamukti_lrt"],
    "LRT_BEKASI": ["dukuh_atas_lrt", "setiabudi_lrt", "rasuna_said_lrt", "kuningan_lrt", "pancoran_lrt", "cikoko_lrt", "ciliwung_lrt", "cawang_lrt", "halim_lrt", "jatibening_baru_lrt", "cikunir_1_lrt", "cikunir_2_lrt", "bekasi_barat_lrt", "jatimulya_lrt"],
    "LRT_JAKARTA": ["kelapa_gading_lrtj", "boulevard_utara_lrtj", "boulevard_selatan_lrtj", "pulomas_lrtj", "equestrian_lrtj", "velodrome_lrtj", "rawamangun_lrtj", "pramuka_lrtj", "matraman_lrtj", "proklamasi_lrtj", "manggarai_lrtj"],
    "TJ_K1": ["blok_m_tj", "csw_tj", "bundaran_senayan_tj", "semanggi_tj", "dukuh_atas_tj", "bundaran_hi_tj", "monas_tj", "harmoni_tj", "glodok_tj", "kota_tj"],
    "TJ_K2": ["pulo_gadung_tj", "senen_tj", "monas_tj"],
    "TJ_K3": ["kalideres_tj", "rawa_buaya_tj", "grogol_tj", "petojo_tj", "monas_tj"],
    "TJ_K4": ["pulo_gadung_tj", "simpang_pramuka_tj", "matraman_tj", "manggarai_tj", "dukuh_atas_tj"],
    "TJ_K5": ["kampung_melayu_tj", "matraman_tj", "salemba_tj", "senen_tj", "gunung_sahari_tj", "ancol_tj"],
    "TJ_K6": ["ragunan_tj", "duren_tiga_tj", "mampang_tj", "kuningan_tj", "dukuh_atas_tj"],
    "TJ_K7": ["kampung_rambutan_tj", "pgc_tj", "cawang_cililitan_tj", "cawang_uki_tj", "kampung_melayu_tj"],
    "TJ_K8": ["lebak_bulus_tj", "pondok_indah_tj", "kebayoran_lama_tj", "kebon_jeruk_tj", "grogol_tj", "petojo_tj", "juanda_tj", "pasar_baru_tj"],
    "TJ_K9": ["pinang_ranti_tj", "cawang_uki_tj", "cikoko_tj", "pancoran_tj", "semanggi_tj", "slipi_tj", "grogol_tj", "pluit_tj"],
    "TJ_K10": ["tanjung_priok_tj", "simpang_pramuka_tj", "cawang_uki_tj", "cawang_cililitan_tj", "pgc_tj"],
    "TJ_K11": ["pulo_gebang_tj", "jatinegara_tj", "kampung_melayu_tj"],
    "TJ_K13": ["cbd_ciledug_tj", "cipulir_tj", "kebayoran_lama_tj", "csw_tj", "tegal_mampang_tj"],
    "TJB_B11": ["summarecon_bekasi_tj", "kayuringin_tj", "bnn_cawang_tj"],
    "TJB_B25": ["terminal_bekasi_tj", "bekasi_barat_tj", "jatinegara_tj", "manggarai_tj", "dukuh_atas_tj"],
    "TJB_B51": ["hollywood_junction_tj", "cafe_walk_tj", "cawang_uki_tj"],
    "TJB_P11": ["bogor_bus", "cibubur_bus", "pancoran_tj", "blok_m_tj"],
    "TJB_7C": ["cibubur_bus", "cawang_cililitan_tj"],
    "TJB_S11": ["bsd_bus", "bundaran_alam_sutera_tj", "tol_kebon_jeruk_tj", "grogol_tj"],
    "TJB_S61": ["alam_sutera_tj", "tol_kebon_jeruk_tj", "slipi_tj", "bundaran_senayan_tj", "blok_m_tj"],
    "TJB_T11": ["poris_bus", "tangerang_city_tj", "tol_kebon_jeruk_tj", "slipi_tj"],
    "TJB_T12": ["poris_bus", "tangerang_city_tj", "tol_kebon_jeruk_tj", "petojo_tj", "juanda_tj"],
    "TJB_T31": ["pik2_tj", "pik_tj", "slipi_tj", "blok_m_tj"],
    "TJB_D11": ["depok_bus", "cibubur_bus", "cawang_uki_tj"],
    "TJB_D41": ["sawangan_tj", "lebak_bulus_tj"],
}

TRANSFER_JALAN_KAKI = [
    ("sudirman", "dukuh_atas_mrt", 2),
    ("sudirman", "dukuh_atas_lrt", 2),
    ("sudirman", "dukuh_atas_tj", 3),
    ("dukuh_atas_mrt", "dukuh_atas_tj", 2),
    ("dukuh_atas_mrt", "dukuh_atas_lrt", 1),
    ("dukuh_atas_lrt", "dukuh_atas_tj", 3),
    ("bundaran_hi_mrt", "bundaran_hi_tj", 1),
    ("cawang", "cikoko_lrt", 2),
    ("cawang_lrt", "cawang_uki_tj", 3),
    ("blok_m_mrt", "blok_m_tj", 1),
    ("bendungan_hilir_mrt", "semanggi_tj", 3),
    ("pasar_senen", "senen_tj", 2),
    ("jatinegara", "jatinegara_tj", 1),
    ("jakarta_kota", "kota_tj", 2),
    ("manggarai", "manggarai_lrtj", 2),
    ("cibubur_bus", "harjamukti_lrt", 1),
    ("pulo_gebang_tj", "cakung", 2),
    ("pancoran_tj", "pancoran_lrt", 2),
    ("lebak_bulus_tj", "lebak_bulus", 1),
    ("kampung_rambutan_tj", "kampung_rambutan_lrt", 1),
    ("pinang_ranti_tj", "taman_mini_lrt", 1),
    ("sawah_besar", "harmoni_tj", 1),
    ("palmerah", "slipi_tj", 2),
    ("mampang_tj", "tegal_mampang_tj", 2),
    ("poris_bus", "batu_ceper", 1),
    ("depok_bus", "depok_baru", 1),
    ("terminal_bekasi_tj", "bekasi_timur", 1),
]

KURVA_KEPADATAN_MODA = {
    "KRL": [0.05, 0.03, 0.03, 0.06, 0.30, 0.65, 0.88, 0.97, 0.86, 0.58, 0.42, 0.38, 0.40, 0.42, 0.46, 0.58, 0.80, 0.95, 0.97, 0.82, 0.55, 0.36, 0.20, 0.10],
    "MRT": [0.02, 0.02, 0.02, 0.04, 0.15, 0.45, 0.72, 0.86, 0.75, 0.48, 0.35, 0.36, 0.40, 0.38, 0.38, 0.50, 0.70, 0.86, 0.82, 0.62, 0.42, 0.28, 0.14, 0.05],
    "LRT": [0.02, 0.02, 0.02, 0.03, 0.12, 0.40, 0.66, 0.78, 0.66, 0.40, 0.28, 0.26, 0.30, 0.28, 0.30, 0.42, 0.62, 0.78, 0.74, 0.55, 0.36, 0.22, 0.10, 0.04],
    "TJ": [0.05, 0.04, 0.04, 0.08, 0.30, 0.62, 0.85, 0.92, 0.82, 0.58, 0.48, 0.50, 0.55, 0.52, 0.52, 0.62, 0.80, 0.92, 0.90, 0.72, 0.50, 0.34, 0.20, 0.10],
    "JALAN": [0.05, 0.03, 0.03, 0.06, 0.25, 0.55, 0.80, 0.92, 0.80, 0.52, 0.40, 0.40, 0.45, 0.42, 0.44, 0.55, 0.75, 0.90, 0.92, 0.75, 0.50, 0.32, 0.18, 0.08],
}

FAKTOR_KEMACETAN_MODA = {
    "KRL": [1.00, 1.00, 1.00, 1.00, 1.00, 1.03, 1.08, 1.12, 1.08, 1.03, 1.00, 1.00, 1.00, 1.00, 1.00, 1.03, 1.08, 1.12, 1.12, 1.06, 1.02, 1.00, 1.00, 1.00],
    "MRT": [1.00] * 24,
    "LRT": [1.00] * 24,
    "TJ": [1.00, 1.00, 1.00, 1.00, 1.05, 1.20, 1.45, 1.60, 1.45, 1.25, 1.15, 1.18, 1.22, 1.20, 1.20, 1.30, 1.50, 1.65, 1.60, 1.40, 1.20, 1.10, 1.02, 1.00],
    "TOL": [1.00, 1.00, 1.00, 1.00, 1.10, 1.40, 1.90, 2.15, 1.85, 1.45, 1.30, 1.30, 1.35, 1.30, 1.30, 1.50, 1.95, 2.20, 2.10, 1.70, 1.35, 1.15, 1.05, 1.00],
    "JALAN": [1.00, 1.00, 1.00, 1.00, 1.00, 1.05, 1.12, 1.18, 1.12, 1.05, 1.00, 1.00, 1.02, 1.00, 1.00, 1.05, 1.12, 1.18, 1.18, 1.10, 1.03, 1.00, 1.00, 1.00],
}

KATEGORI_HEADWAY_PER_JAM = ["malam"] * 5 + ["normal"] + ["sibuk"] * 4 + ["normal"] * 6 + ["sibuk"] * 4 + ["normal"] * 2 + ["malam"] * 2

KURVA_KEPADATAN_MODA_AKHIR_PEKAN = {
    "KRL": [0.04, 0.03, 0.03, 0.04, 0.12, 0.25, 0.38, 0.50, 0.60, 0.68, 0.74, 0.76, 0.75, 0.72, 0.70, 0.72, 0.76, 0.78, 0.72, 0.60, 0.45, 0.30, 0.16, 0.08],
    "MRT": [0.02, 0.02, 0.02, 0.03, 0.08, 0.18, 0.30, 0.42, 0.52, 0.60, 0.66, 0.70, 0.70, 0.66, 0.64, 0.66, 0.70, 0.72, 0.66, 0.55, 0.42, 0.28, 0.12, 0.04],
    "LRT": [0.02, 0.02, 0.02, 0.02, 0.06, 0.14, 0.24, 0.34, 0.42, 0.50, 0.55, 0.58, 0.58, 0.55, 0.52, 0.55, 0.58, 0.60, 0.55, 0.45, 0.32, 0.20, 0.08, 0.03],
    "TJ": [0.04, 0.03, 0.03, 0.05, 0.14, 0.28, 0.42, 0.54, 0.62, 0.68, 0.72, 0.74, 0.74, 0.72, 0.70, 0.72, 0.75, 0.76, 0.70, 0.58, 0.44, 0.30, 0.16, 0.08],
    "JALAN": [0.04, 0.03, 0.03, 0.04, 0.10, 0.22, 0.35, 0.48, 0.58, 0.66, 0.72, 0.74, 0.74, 0.72, 0.70, 0.72, 0.74, 0.74, 0.68, 0.56, 0.42, 0.28, 0.14, 0.06],
}

FAKTOR_KEMACETAN_MODA_AKHIR_PEKAN = {
    "KRL": [1.00] * 9 + [1.02, 1.03, 1.03, 1.03, 1.02, 1.02, 1.03, 1.04, 1.04, 1.02] + [1.00] * 5,
    "MRT": [1.00] * 24,
    "LRT": [1.00] * 24,
    "TJ": [1.00, 1.00, 1.00, 1.00, 1.00, 1.03, 1.08, 1.15, 1.22, 1.30, 1.35, 1.38, 1.38, 1.35, 1.32, 1.35, 1.40, 1.42, 1.38, 1.30, 1.18, 1.08, 1.02, 1.00],
    "TOL": [1.00, 1.00, 1.00, 1.00, 1.00, 1.05, 1.12, 1.25, 1.40, 1.50, 1.50, 1.45, 1.40, 1.38, 1.40, 1.55, 1.75, 1.80, 1.65, 1.45, 1.25, 1.10, 1.03, 1.00],
    "JALAN": [1.00] * 8 + [1.03, 1.05, 1.06, 1.06, 1.06, 1.05, 1.05, 1.06, 1.07, 1.07, 1.05, 1.03] + [1.00] * 4,
}

KATEGORI_HEADWAY_PER_JAM_AKHIR_PEKAN = ["malam"] * 6 + ["normal"] * 16 + ["malam"] * 2

PUSAT_KOTA = {"nama": "Monas", "lat": -6.1754, "lng": 106.8272}


def hitung_jarak_haversine_km(lat_1, lng_1, lat_2, lng_2):
    phi_1 = math.radians(lat_1)
    phi_2 = math.radians(lat_2)
    delta_phi = math.radians(lat_2 - lat_1)
    delta_lambda = math.radians(lng_2 - lng_1)
    nilai_a = math.sin(delta_phi / 2) ** 2 + math.cos(phi_1) * math.cos(phi_2) * math.sin(delta_lambda / 2) ** 2
    return 2 * RADIUS_BUMI_KM * math.asin(math.sqrt(nilai_a))


def muat_sumber_resmi():
    return json.loads((FOLDER_DATA / "sumber_resmi.json").read_text(encoding="utf-8"))


def buat_daftar_simpul(resmi):
    daftar = []
    for kode, nama, moda, lat, lng, wilayah, faktor_hub, waktu_transfer, tangga in DAFTAR_SIMPUL:
        ramah = tangga <= 1
        if moda == "TJ":
            halte = resmi["halte"][kode]
            lat, lng = halte["lat"], halte["lng"]
            terendah, tertinggi = BATAS_TANGGA_KURSI_RODA[halte["kursi_roda"]]
            tangga = min(tertinggi, max(terendah, tangga))
            ramah = tangga <= 1
        daftar.append({
            "id": kode,
            "nama": nama,
            "moda": moda,
            "lat": lat,
            "lng": lng,
            "wilayah": wilayah,
            "faktor_hub": faktor_hub,
            "waktu_transfer_internal_menit": waktu_transfer,
            "tingkat_tangga_internal": tangga,
            "ramah_disabilitas": ramah,
        })
    return daftar


def hitung_waktu_segmen(jarak_km, jenis_kecepatan):
    waktu = jarak_km / KECEPATAN_LINE_KMJ[jenis_kecepatan] * 60 + WAKTU_BERHENTI_MENIT[jenis_kecepatan]
    return max(1.5, round(waktu, 1))


def buat_jalur_jalan_kaki(simpul_asal, simpul_tujuan, tangga):
    jarak_lurus = hitung_jarak_haversine_km(simpul_asal["lat"], simpul_asal["lng"], simpul_tujuan["lat"], simpul_tujuan["lng"])
    jarak_jalan = max(0.15, round(jarak_lurus * FAKTOR_LINTASAN_MODA["JALAN"] + 0.005, 2))
    return {
        "asal": simpul_asal["id"],
        "tujuan": simpul_tujuan["id"],
        "line": "JALAN",
        "moda": "JALAN",
        "jarak_km": jarak_jalan,
        "waktu_dasar_menit": round(jarak_jalan / KECEPATAN_JALAN_KAKI_KMJ * 60 + 1.5 * tangga, 1),
        "tingkat_tangga": tangga,
    }


def ukur_ruas(line, info, simpul_asal, simpul_tujuan, resmi):
    asal, tujuan = simpul_asal["id"], simpul_tujuan["id"]
    jarak_lurus = hitung_jarak_haversine_km(simpul_asal["lat"], simpul_asal["lng"], simpul_tujuan["lat"], simpul_tujuan["lng"])
    if info["moda"] == "TJ":
        jarak = resmi["ruas_bus"][f"{line}|{asal}|{tujuan}"]["jarak_km"]
        lewat_tol = info.get("profil_kemacetan") == "TOL" and jarak >= JARAK_MINIMUM_TOL_KM
        return jarak, hitung_waktu_segmen(jarak, "TOL" if lewat_tol else "TJ")
    jarak = round(jarak_lurus * FAKTOR_LINTASAN_MODA[info["moda"]] + 0.005, 2)
    menit = resmi["menit_ruas"].get("|".join([line, *sorted((asal, tujuan))]))
    return jarak, menit or hitung_waktu_segmen(jarak, info.get("kecepatan", info["moda"]))


def lengkapi_line(resmi):
    return {kode: {**info, **({"headway_menit": resmi["headway"][kode]["hari_kerja"], "headway_menit_akhir_pekan": resmi["headway"][kode]["akhir_pekan"]} if kode in resmi["headway"] else {})} for kode, info in DAFTAR_LINE.items()}


def susun_tarif(resmi):
    return {**resmi["tarif"], "TJ_PAGI": TARIF_TJ_PAGI, "JAM_TJ_PAGI": JAM_TARIF_TJ_PAGI, "JAM_SIBUK_LRT": JAM_SIBUK_TARIF_LRT}


def buat_daftar_jalur(peta_simpul, resmi):
    daftar = []
    line_per_simpul = {kode: set() for kode in peta_simpul}
    for kode_line, urutan in URUTAN_LINE.items():
        info = DAFTAR_LINE[kode_line]
        for asal, tujuan in zip(urutan, urutan[1:]):
            jarak, waktu = ukur_ruas(kode_line, info, peta_simpul[asal], peta_simpul[tujuan], resmi)
            daftar.append({
                "asal": asal,
                "tujuan": tujuan,
                "line": kode_line,
                "moda": info["moda"],
                "jarak_km": jarak,
                "waktu_dasar_menit": waktu,
                "tingkat_tangga": 0,
            })
            line_per_simpul[asal].add(kode_line)
            line_per_simpul[tujuan].add(kode_line)
    pasangan_jalan = {}
    for asal, tujuan, tangga in TRANSFER_JALAN_KAKI:
        pasangan_jalan[frozenset((asal, tujuan))] = (asal, tujuan, tangga)
    kode_simpul = list(peta_simpul)
    for indeks, asal in enumerate(kode_simpul):
        for tujuan in kode_simpul[indeks + 1:]:
            kunci = frozenset((asal, tujuan))
            if kunci in pasangan_jalan or line_per_simpul[asal] & line_per_simpul[tujuan]:
                continue
            simpul_asal = peta_simpul[asal]
            simpul_tujuan = peta_simpul[tujuan]
            if hitung_jarak_haversine_km(simpul_asal["lat"], simpul_asal["lng"], simpul_tujuan["lat"], simpul_tujuan["lng"]) <= JARAK_TRANSFER_OTOMATIS_KM:
                tangga = 2 if "TJ" in (simpul_asal["moda"], simpul_tujuan["moda"]) else 1
                pasangan_jalan[kunci] = (asal, tujuan, tangga)
    for asal, tujuan, tangga in pasangan_jalan.values():
        daftar.append(buat_jalur_jalan_kaki(peta_simpul[asal], peta_simpul[tujuan], tangga))
    return daftar


def periksa_dataset(daftar_simpul, daftar_jalur):
    peta_simpul = {simpul["id"]: simpul for simpul in daftar_simpul}
    tetangga = {kode: set() for kode in peta_simpul}
    kecepatan_tertinggi = 0.0
    for jalur in daftar_jalur:
        asal = peta_simpul[jalur["asal"]]
        tujuan = peta_simpul[jalur["tujuan"]]
        jarak_lurus = hitung_jarak_haversine_km(asal["lat"], asal["lng"], tujuan["lat"], tujuan["lng"])
        if jalur["jarak_km"] + 1e-9 < jarak_lurus:
            raise ValueError(f"Jarak {jalur['asal']}-{jalur['tujuan']} lebih pendek dari garis lurus")
        kecepatan = jalur["jarak_km"] / (jalur["waktu_dasar_menit"] / 60)
        kecepatan_tertinggi = max(kecepatan_tertinggi, kecepatan)
        tetangga[jalur["asal"]].add(jalur["tujuan"])
        tetangga[jalur["tujuan"]].add(jalur["asal"])
    awal = daftar_simpul[0]["id"]
    sudah = {awal}
    antrean = [awal]
    while antrean:
        sekarang = antrean.pop()
        for berikut in tetangga[sekarang]:
            if berikut not in sudah:
                sudah.add(berikut)
                antrean.append(berikut)
    if len(sudah) != len(peta_simpul):
        raise ValueError(f"Graf tidak terhubung: {sorted(set(peta_simpul) - sudah)}")
    return kecepatan_tertinggi


def main():
    FOLDER_DATA.mkdir(parents=True, exist_ok=True)
    resmi = muat_sumber_resmi()
    daftar_simpul = buat_daftar_simpul(resmi)
    peta_simpul = {simpul["id"]: simpul for simpul in daftar_simpul}
    daftar_jalur = buat_daftar_jalur(peta_simpul, resmi)
    kecepatan_tertinggi = periksa_dataset(daftar_simpul, daftar_jalur)
    profil = {
        "keterangan": "Profil kepadatan historis per jam (0-1) per moda, faktor kemacetan (pengali waktu tempuh, >= 1), dan kategori headway per jam. Nilai disusun dari pola jam sibuk komuter Jabodetabek (06.00-09.00 dan 16.00-19.30) untuk hari kerja, serta pola rekreasi siang-sore untuk akhir pekan, sebagai data simulasi.",
        "pusat_kota": PUSAT_KOTA,
        "kurva_kepadatan_moda": KURVA_KEPADATAN_MODA,
        "faktor_kemacetan_moda": FAKTOR_KEMACETAN_MODA,
        "kategori_headway_per_jam": KATEGORI_HEADWAY_PER_JAM,
        "kurva_kepadatan_moda_akhir_pekan": KURVA_KEPADATAN_MODA_AKHIR_PEKAN,
        "faktor_kemacetan_moda_akhir_pekan": FAKTOR_KEMACETAN_MODA_AKHIR_PEKAN,
        "kategori_headway_per_jam_akhir_pekan": KATEGORI_HEADWAY_PER_JAM_AKHIR_PEKAN,
    }
    (FOLDER_DATA / "simpul.json").write_text(json.dumps({"simpul": daftar_simpul}, ensure_ascii=False, indent=2), encoding="utf-8")
    (FOLDER_DATA / "jalur.json").write_text(json.dumps({"line": lengkapi_line(resmi), "tarif": susun_tarif(resmi), "jalur": daftar_jalur}, ensure_ascii=False, indent=2), encoding="utf-8")
    (FOLDER_DATA / "profil_kepadatan.json").write_text(json.dumps(profil, ensure_ascii=False, indent=2), encoding="utf-8")
    jumlah_moda = {}
    for simpul in daftar_simpul:
        jumlah_moda[simpul["moda"]] = jumlah_moda.get(simpul["moda"], 0) + 1
    print(f"Simpul: {len(daftar_simpul)} {jumlah_moda}")
    jumlah_jalan = sum(1 for jalur in daftar_jalur if jalur["line"] == "JALAN")
    jumlah_wilayah = len({simpul["wilayah"] for simpul in daftar_simpul})
    print(f"Jalur: {len(daftar_jalur)} (termasuk {jumlah_jalan} transfer jalan kaki) · {len(DAFTAR_LINE) - 1} lin · {jumlah_wilayah} kota/kabupaten")
    print(f"Kecepatan segmen tertinggi: {kecepatan_tertinggi:.1f} km/jam")
    return 0


if __name__ == "__main__":
    sys.exit(main())
