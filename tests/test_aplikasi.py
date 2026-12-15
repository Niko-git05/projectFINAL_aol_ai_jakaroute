import itertools
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import evaluasi_model
import lalu_lintas_live
import mesin_rute
import pencarian_lokasi
from aplikasi import aplikasi

JAM_UJI = [7.5, 12.0, 17.5, 21.0]
TOLERANSI = 1e-6


def sampel_pasangan(jumlah, benih=3):
    pasangan = list(itertools.permutations(mesin_rute.muat_graf()["urutan_simpul"], 2))
    random.Random(benih).shuffle(pasangan)
    return pasangan[:jumlah]


class UjiDatasetGraf(unittest.TestCase):
    def setUp(self):
        self.graf = mesin_rute.muat_graf()

    def test_graf_terhubung(self):
        kode_awal = self.graf["urutan_simpul"][0]
        dikunjungi = {kode_awal}
        tumpukan = [kode_awal]
        while tumpukan:
            kode = tumpukan.pop()
            for jalur in self.graf["tetangga"][kode]:
                if jalur["tujuan"] not in dikunjungi:
                    dikunjungi.add(jalur["tujuan"])
                    tumpukan.append(jalur["tujuan"])
        self.assertEqual(dikunjungi, set(self.graf["simpul"]))

    def test_cakupan_jabodetabek(self):
        self.assertGreaterEqual(len(self.graf["simpul"]), 150)
        moda = {simpul["moda"] for simpul in self.graf["simpul"].values()}
        self.assertTrue({"KRL", "MRT", "LRT", "TJ"}.issubset(moda))
        for nama in ("Bogor", "Depok", "Tangerang", "Bekasi", "Cikarang", "Tigaraksa", "Parungpanjang", "Tanjung Priok", "Serpong"):
            self.assertTrue(any(nama in simpul["nama"] for simpul in self.graf["simpul"].values()), nama)
        wilayah = {simpul["wilayah"] for simpul in self.graf["simpul"].values()}
        for nama in ("Kabupaten Bogor", "Kota Depok", "Kota Tangerang Selatan", "Kabupaten Tangerang", "Kabupaten Bekasi", "Jakarta Utara"):
            self.assertIn(nama, wilayah)

    def test_jarak_jalur_tidak_kurang_dari_haversine(self):
        for jalur in self.graf["jalur"]:
            asal = self.graf["simpul"][jalur["asal"]]
            tujuan = self.graf["simpul"][jalur["tujuan"]]
            garis_lurus = mesin_rute.hitung_jarak_haversine_km(asal["lat"], asal["lng"], tujuan["lat"], tujuan["lng"])
            self.assertGreaterEqual(jalur["jarak_km"] + TOLERANSI, garis_lurus, f"{jalur['asal']}-{jalur['tujuan']}")

    def test_waktu_dasar_tidak_lebih_cepat_dari_v_maks(self):
        kecepatan = self.graf["kecepatan_maksimum_kmj"]
        for jalur in self.graf["jalur"]:
            self.assertGreaterEqual(jalur["waktu_dasar_menit"] + TOLERANSI, jalur["jarak_km"] / kecepatan * 60)


class UjiHeuristik(unittest.TestCase):
    def test_heuristik_konsisten_di_semua_jalur(self):
        graf = mesin_rute.muat_graf()
        daftar_tujuan = graf["urutan_simpul"][::3]
        for prioritas in mesin_rute.PRESET_PRIORITAS:
            for akhir_pekan in (False, True):
                bobot = mesin_rute.buat_bobot(prioritas, akhir_pekan=akhir_pekan)
                for jam in JAM_UJI:
                    for daftar_jalur in graf["tetangga"].values():
                        for jalur in daftar_jalur:
                            rincian = mesin_rute.hitung_rincian_langkah(jalur["line"], True, jalur, jam, bobot)
                            for tujuan in daftar_tujuan:
                                selisih_h = mesin_rute.hitung_heuristik(jalur["asal"], tujuan, bobot) - mesin_rute.hitung_heuristik(jalur["tujuan"], tujuan, bobot)
                                self.assertLessEqual(selisih_h, rincian["biaya"] + TOLERANSI)

    def test_heuristik_nol_di_tujuan(self):
        bobot = mesin_rute.buat_bobot()
        for kode in mesin_rute.muat_graf()["simpul"]:
            self.assertAlmostEqual(mesin_rute.hitung_heuristik(kode, kode, bobot), 0.0)

    def test_heuristik_admissible_terhadap_biaya_optimal(self):
        graf = mesin_rute.muat_graf()
        bobot = mesin_rute.buat_bobot()
        for asal, tujuan in itertools.permutations(graf["urutan_simpul"][::9], 2):
            optimal = mesin_rute.cari_rute_informasi(asal, tujuan, 17.5, bobot, pakai_heuristik=False, simpan_log=False)
            self.assertLessEqual(mesin_rute.hitung_heuristik(asal, tujuan, bobot), optimal["biaya"] + TOLERANSI)


class UjiPencarian(unittest.TestCase):
    def test_a_bintang_sama_dengan_ucs_dan_tidak_kalah_dari_baseline(self):
        for akhir_pekan, jam in ((False, 17.5), (True, 12.0)):
            self.periksa_a_bintang(mesin_rute.buat_bobot(akhir_pekan=akhir_pekan), jam)

    def periksa_a_bintang(self, bobot, jam):
        for asal, tujuan in sampel_pasangan(700):
            ai = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, simpan_log=False)
            ucs = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, pakai_heuristik=False, simpan_log=False)
            baseline = mesin_rute.cari_rute_jarak_terpendek(asal, tujuan)
            biaya_baseline = mesin_rute.evaluasi_rute(baseline["jalur"], jam, bobot)["biaya_ai"]
            self.assertAlmostEqual(ai["biaya"], ucs["biaya"], places=6, msg=f"{asal}->{tujuan}")
            self.assertLessEqual(ai["biaya"], biaya_baseline + 1e-3, f"{asal}->{tujuan}")
            self.assertLessEqual(ai["jumlah_ekspansi"], ucs["jumlah_ekspansi"])

    def test_biaya_evaluator_sama_dengan_biaya_pencarian(self):
        for jam in JAM_UJI:
            for prioritas in mesin_rute.PRESET_PRIORITAS:
                bobot = mesin_rute.buat_bobot(prioritas, ramah_disabilitas=True)
                hasil = mesin_rute.cari_rute_informasi("bogor", "blok_m_mrt", jam, bobot, simpan_log=False)
                evaluasi = mesin_rute.evaluasi_rute(hasil["jalur"], jam, bobot)
                self.assertAlmostEqual(evaluasi["biaya_ai"], hasil["biaya"], places=2)

    def test_rute_tersambung_dari_asal_ke_tujuan(self):
        hasil = mesin_rute.rencanakan_rute("bekasi", "blok_m_mrt", 7.5)
        for kunci in ("baseline", "ai", "optimal_ucs"):
            simpul = hasil[kunci]["simpul"]
            self.assertEqual(simpul[0], "bekasi")
            self.assertEqual(simpul[-1], "blok_m_mrt")

    def test_w_lebih_besar_tetap_dalam_batas_suboptimal(self):
        for skenario in mesin_rute.SKENARIO_EVALUASI:
            hasil = mesin_rute.rencanakan_rute(skenario["asal"], skenario["tujuan"], skenario["jam"], skenario["prioritas"], skenario["ramah_disabilitas"], bobot_heuristik=3.0)
            self.assertLessEqual(hasil["ai"]["biaya_ai"], 3.0 * hasil["optimal_ucs"]["biaya_ai"] + 1e-3)

    def test_jam_sibuk_lebih_padat_dari_malam(self):
        self.assertGreater(mesin_rute.hitung_kepadatan_simpul("manggarai", 7.5), mesin_rute.hitung_kepadatan_simpul("manggarai", 21.0))

    def test_akhir_pekan_pagi_lebih_lengang(self):
        self.assertGreater(mesin_rute.hitung_kepadatan_simpul("manggarai", 7.5), mesin_rute.hitung_kepadatan_simpul("manggarai", 7.5, akhir_pekan=True))
        hari_kerja = mesin_rute.rencanakan_rute("bogor", "blok_m_mrt", 7.5)
        akhir_pekan = mesin_rute.rencanakan_rute("bogor", "blok_m_mrt", 7.5, akhir_pekan=True)
        self.assertLess(akhir_pekan["ai"]["waktu_total_menit"], hari_kerja["ai"]["waktu_total_menit"])
        self.assertEqual(akhir_pekan["permintaan"]["kategori_hari"], "Akhir pekan")

    def test_toggle_disabilitas_tidak_menambah_tangga(self):
        for skenario in mesin_rute.SKENARIO_EVALUASI:
            biasa = mesin_rute.rencanakan_rute(skenario["asal"], skenario["tujuan"], skenario["jam"])
            ramah = mesin_rute.rencanakan_rute(skenario["asal"], skenario["tujuan"], skenario["jam"], ramah_disabilitas=True)
            self.assertLessEqual(ramah["ai"]["tingkat_tangga"], biasa["ai"]["tingkat_tangga"])

    def test_input_tidak_valid_ditolak(self):
        with self.assertRaises(ValueError):
            mesin_rute.rencanakan_rute("bogor", "tidak_ada", 7.5)
        with self.assertRaises(ValueError):
            mesin_rute.rencanakan_rute("bogor", "bogor", 7.5)
        with self.assertRaises(ValueError):
            mesin_rute.rencanakan_rute("bogor", "depok", 25)
        with self.assertRaises(ValueError):
            mesin_rute.rencanakan_rute("bogor", "depok", 7.5, prioritas="asal")


class UjiRuteBerantai(unittest.TestCase):
    def test_rute_berantai_tersambung_berurutan(self):
        titik = ["bogor", "blok_m_mrt", "serpong", "bekasi"]
        hasil = mesin_rute.rencanakan_rute_berantai(titik, 7.5)
        self.assertEqual(len(hasil["tahapan"]), 3)
        self.assertEqual([item["kode"] for item in hasil["titik"]], titik)
        for tahap, (asal, tujuan) in zip(hasil["detail_tahap"], zip(titik, titik[1:])):
            self.assertEqual(tahap["ai"]["simpul"][0], asal)
            self.assertEqual(tahap["ai"]["simpul"][-1], tujuan)
        self.assertAlmostEqual(hasil["total"]["waktu_menit"], sum(item["waktu_menit"] for item in hasil["tahapan"]), places=1)
        jam_tahap = [item["berangkat"] for item in hasil["tahapan"]]
        self.assertEqual(jam_tahap, sorted(jam_tahap))
        self.assertEqual(hasil["total"]["durasi_teks"], mesin_rute.format_durasi(hasil["total"]["waktu_menit"]))

    def test_rute_berantai_dua_titik_sama_dengan_rute_biasa(self):
        hasil = mesin_rute.rencanakan_rute_berantai(["depok", "tanah_abang"], 7.5)
        biasa = mesin_rute.rencanakan_rute("depok", "tanah_abang", 7.5)
        self.assertEqual(hasil["ai"]["simpul"], biasa["ai"]["simpul"])
        self.assertEqual(len(hasil["tahapan"]), 1)

    def test_rute_berantai_menolak_titik_berurutan_sama(self):
        with self.assertRaises(ValueError):
            mesin_rute.rencanakan_rute_berantai(["bogor", "depok", "depok"], 7.5)
        with self.assertRaises(ValueError):
            mesin_rute.rencanakan_rute_berantai(["bogor"], 7.5)


class UjiFormatDurasi(unittest.TestCase):
    def test_format_durasi(self):
        self.assertEqual(mesin_rute.format_durasi(179), "2 jam 59 menit")
        self.assertEqual(mesin_rute.format_durasi(72), "1 jam 12 menit")
        self.assertEqual(mesin_rute.format_durasi(49), "49 menit")
        self.assertEqual(mesin_rute.format_durasi(60), "1 jam")
        self.assertEqual(mesin_rute.format_durasi(0.4), "0 menit")

    def test_level_kepadatan(self):
        self.assertEqual(mesin_rute.level_kepadatan(0.3), "Sepi")
        self.assertEqual(mesin_rute.level_kepadatan(0.6), "Sedang")
        self.assertEqual(mesin_rute.level_kepadatan(0.9), "Padat")


class UjiPrediksiMl(unittest.TestCase):
    def tearDown(self):
        mesin_rute.aktifkan_prediksi_ml(True)

    @unittest.skipUnless(mesin_rute.muat_prediksi_ml(), "Model ML belum dilatih")
    def test_tabel_prediksi_mencakup_semua_segmen_kendaraan(self):
        tabel = mesin_rute.muat_prediksi_ml()["segmen"]
        graf = mesin_rute.muat_graf()
        for daftar_jalur in graf["tetangga"].values():
            for jalur in daftar_jalur:
                if jalur["line"] == mesin_rute.LINE_JALAN:
                    continue
                data = tabel[mesin_rute.kunci_segmen(jalur)]
                for indeks_hari in (0, 1):
                    self.assertEqual(len(data["faktor"][indeks_hari]), mesin_rute.JUMLAH_SLOT_PREDIKSI)
                    self.assertGreaterEqual(min(data["faktor"][indeks_hari]), 1.0)

    @unittest.skipUnless(mesin_rute.muat_prediksi_ml(), "Model ML belum dilatih")
    def test_biaya_rute_memakai_prediksi_ml(self):
        hasil = mesin_rute.rencanakan_rute("bogor", "blok_m_mrt", 7.5)
        self.assertEqual(hasil["ai"]["status_kepadatan"]["sumber"], "ml")
        self.assertTrue(hasil["prediksi_ml"]["aktif"])
        self.assertIsNotNone(hasil["prediksi_ml"]["akurasi_level_persen"])

    def test_cadangan_profil_bila_ml_dimatikan(self):
        mesin_rute.aktifkan_prediksi_ml(False)
        hasil = mesin_rute.rencanakan_rute("bogor", "blok_m_mrt", 7.5)
        self.assertEqual(hasil["ai"]["status_kepadatan"]["sumber"], "profil")
        self.assertFalse(hasil["prediksi_ml"]["aktif"])

    @unittest.skipUnless(mesin_rute.muat_laporan_ml(), "Laporan ML belum dibuat")
    def test_laporan_ml_jujur(self):
        laporan = mesin_rute.muat_laporan_ml()
        kepadatan = laporan["kepadatan"]
        self.assertGreater(kepadatan["uji"]["akurasi_level"], 0.0)
        self.assertLessEqual(kepadatan["uji"]["akurasi_level"], 1.0)
        dummy = next(item for item in kepadatan["perbandingan"] if item["kode"] == "rata_rata")
        self.assertGreater(kepadatan["uji"]["akurasi_level"], dummy["uji"]["akurasi_level"])
        self.assertGreater(laporan["data"]["jumlah_uji"], 0)


class UjiTitikTempat(unittest.TestCase):
    def test_rute_dari_mall_ke_mall(self):
        hasil = mesin_rute.rencanakan_rute("lokasi:mall_alam_sutera", "lokasi:summarecon_mall_bekasi", 7.5)
        langkah = hasil["ai"]["langkah"]
        self.assertTrue(langkah[0]["akses"])
        self.assertTrue(langkah[-1]["akses"])
        self.assertEqual(hasil["ai"]["simpul"][0], "lokasi:mall_alam_sutera")
        self.assertEqual(hasil["ai"]["simpul"][-1], "lokasi:summarecon_mall_bekasi")
        self.assertTrue(any(not item["akses"] for item in langkah))
        jumlah = sum(item["durasi_menit"] + item["tunggu_menit"] + item["transfer_menit"] for item in langkah)
        self.assertAlmostEqual(jumlah, hasil["ai"]["waktu_total_menit"], delta=0.6)
        self.assertNotIn("lokasi:mall_alam_sutera", mesin_rute.muat_graf()["simpul"])

    def test_a_bintang_sama_dengan_ucs_untuk_tempat(self):
        bobot = mesin_rute.buat_bobot()
        tempat = ["lokasi:mall_alam_sutera", "lokasi:summarecon_mall_bekasi", "lokasi:universitas_indonesia", "lokasi:monas", "lokasi:bandara_soetta"]
        for asal, tujuan in itertools.permutations(tempat, 2):
            with mesin_rute.graf_dengan_titik(asal, tujuan):
                for jam in (7.5, 17.5):
                    a_bintang = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, simpan_log=False)
                    ucs = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, pakai_heuristik=False, simpan_log=False)
                    self.assertAlmostEqual(a_bintang["biaya"], ucs["biaya"], places=6)
                    self.assertLessEqual(mesin_rute.hitung_heuristik(asal, tujuan, bobot), ucs["biaya"] + TOLERANSI)

    def test_titik_osm_dan_validasi(self):
        kode = mesin_rute.kode_osm(-6.2, 106.8, "Titik uji")
        hasil = mesin_rute.rencanakan_rute(kode, "bogor", 12.0)
        self.assertEqual(hasil["permintaan"]["nama_asal"], "Titik uji")
        with self.assertRaises(ValueError):
            mesin_rute.rencanakan_rute("osm:10,10:Luar", "bogor", 12.0)
        with self.assertRaises(ValueError):
            mesin_rute.rencanakan_rute("lokasi:tidak_ada", "bogor", 12.0)

    def test_rute_alternatif_berbeda(self):
        daftar = mesin_rute.rute_alternatif("bogor", "blok_m_mrt", 7.5)
        self.assertLessEqual(len(daftar), 3)
        self.assertGreaterEqual(len(daftar), 2)
        kunci = {tuple(item["moda"] for item in [alt]) + (alt["waktu_menit"],) for alt in daftar}
        self.assertEqual(len(kunci), len(daftar))
        self.assertEqual(sum(1 for item in daftar if item["aktif"]), 1)

    def test_alias_prioritas_lama(self):
        self.assertEqual(mesin_rute.buat_bobot("terlengang")["prioritas"], "paling_sepi")

    def test_optimasi_dengan_tujuan_tetap_sama_dengan_brute_force(self):
        hasil = mesin_rute.optimasi_multi_tujuan("bogor", ["lokasi:monas", "depok", "lokasi:kota_tua"], 10.0, tujuan="bekasi")
        self.assertAlmostEqual(hasil["simulated_annealing"]["biaya"], hasil["brute_force"]["biaya"], places=6)
        self.assertEqual(hasil["simulated_annealing"]["urutan_kode"][0], "bogor")
        self.assertEqual(hasil["simulated_annealing"]["urutan_kode"][-1], "bekasi")


class UjiLaluLintasLive(unittest.TestCase):
    def tearDown(self):
        lalu_lintas_live._CACHE.update({"data": None, "waktu": 0.0, "gagal_terakhir": 0.0})

    def test_faktor_live_dipakai_untuk_bus_dan_tidak_untuk_kereta(self):
        data = {"sumber": "Uji", "diperbarui": "08:00", "faktor": {kode: 3.0 for kode in lalu_lintas_live.titik_sampel_koridor()}, "faktor_jalan_raya": 3.0}
        biasa = mesin_rute.rencanakan_rute("bogor", "blok_m_mrt", 12.0)
        jalur_bus = mesin_rute.cari_rute_jarak_terpendek("bogor", "blok_m_mrt")["jalur"]
        jalur_kereta = mesin_rute.cari_rute_informasi("bogor", "manggarai", 12.0, mesin_rute.buat_bobot(), simpan_log=False)["jalur"]
        with mesin_rute.pakai_lalu_lintas_live(data):
            macet = mesin_rute.rencanakan_rute("bogor", "blok_m_mrt", 12.0)
            bus = mesin_rute.evaluasi_rute(jalur_bus, 12.0, mesin_rute.buat_bobot())
            kereta = mesin_rute.evaluasi_rute(jalur_kereta, 12.0, mesin_rute.buat_bobot())
        self.assertTrue(macet["lalu_lintas_live"]["aktif"])
        self.assertFalse(biasa["lalu_lintas_live"]["aktif"])
        self.assertGreaterEqual(macet["baseline"]["waktu_total_menit"], biasa["baseline"]["waktu_total_menit"])
        self.assertEqual(bus["status_kepadatan"]["sumber"], "live")
        self.assertEqual(kereta["status_kepadatan"]["sumber"], "ml")

    def test_muat_data_live_dengan_pengambil_tiruan(self):
        lalu_lintas_live.os.environ[lalu_lintas_live.NAMA_VARIABEL_KUNCI] = "kunci-uji"
        try:
            data = lalu_lintas_live.muat_data_live(paksa=True, pengambil=lambda lat, lng, kunci: 1.8)
        finally:
            del lalu_lintas_live.os.environ[lalu_lintas_live.NAMA_VARIABEL_KUNCI]
        self.assertEqual(set(data["faktor"]), set(lalu_lintas_live.titik_sampel_koridor()))
        self.assertAlmostEqual(data["faktor_jalan_raya"], 1.8)

    def test_tanpa_kunci_tidak_live(self):
        kunci = lalu_lintas_live.os.environ.pop(lalu_lintas_live.NAMA_VARIABEL_KUNCI, None)
        try:
            self.assertFalse(lalu_lintas_live.tersedia())
            self.assertIsNone(lalu_lintas_live.muat_data_live())
        finally:
            if kunci is not None:
                lalu_lintas_live.os.environ[lalu_lintas_live.NAMA_VARIABEL_KUNCI] = kunci


class UjiPencarianLokasi(unittest.TestCase):
    def test_cari_lokal(self):
        hasil = pencarian_lokasi.cari_lokasi("sumarecon bekasi", pakai_osm=False)["hasil"]
        self.assertEqual(hasil[0]["kode"], "lokasi:summarecon_mall_bekasi")
        stasiun = pencarian_lokasi.cari_lokasi("manggarai", pakai_osm=False)["hasil"]
        self.assertEqual(stasiun[0]["jenis"], "simpul")

    def test_osm_tiruan_disaring_ke_jabodetabek(self):
        tiruan = lambda teks: [
            {"lat": "-6.30", "lon": "106.70", "name": "Tempat Uji", "display_name": "Tempat Uji, Tangerang Selatan", "address": {"city": "Tangerang Selatan"}},
            {"lat": "-7.80", "lon": "110.36", "name": "Luar Wilayah", "display_name": "Yogyakarta", "address": {}},
        ]
        pencarian_lokasi._CACHE_OSM.pop("tempat uji xyz", None)
        pencarian_lokasi._STATUS_OSM["terakhir"] = 0.0
        simpan_asli = pencarian_lokasi.simpan_cache_berkas
        pencarian_lokasi.simpan_cache_berkas = lambda: None
        try:
            hasil = pencarian_lokasi.cari_osm("tempat uji xyz", peminta=tiruan)
        finally:
            pencarian_lokasi.simpan_cache_berkas = simpan_asli
        self.assertEqual([item["nama"] for item in hasil], ["Tempat Uji"])
        self.assertTrue(hasil[0]["kode"].startswith("osm:"))
        pencarian_lokasi._CACHE_OSM.pop("tempat uji xyz", None)


class UjiTarif(unittest.TestCase):
    def test_tarif_krl(self):
        self.assertEqual(mesin_rute.hitung_tarif_kelompok("KRL", 20, 8), 3000)
        self.assertEqual(mesin_rute.hitung_tarif_kelompok("KRL", 45, 8), 5000)

    def test_tarif_mrt_dibatasi(self):
        self.assertLessEqual(mesin_rute.hitung_tarif_kelompok("MRT", 40, 8), 14000)
        self.assertGreaterEqual(mesin_rute.hitung_tarif_kelompok("MRT", 0.5, 8), 3000)

    def test_tarif_tj_pagi_dini(self):
        self.assertEqual(mesin_rute.hitung_tarif_kelompok("TJ", 5, 6), 2000)
        self.assertEqual(mesin_rute.hitung_tarif_kelompok("TJ", 5, 9), 3500)


class UjiMultiTujuan(unittest.TestCase):
    def test_sa_dan_hc_mencapai_optimum_brute_force(self):
        hasil = mesin_rute.optimasi_multi_tujuan("bogor", ["jakarta_kota", "senayan_mrt", "bekasi", "dukuh_atas_mrt"], 12.0)
        self.assertAlmostEqual(hasil["simulated_annealing"]["biaya"], hasil["brute_force"]["biaya"], places=2)
        self.assertGreaterEqual(hasil["hill_climbing"]["rasio_optimalitas_persen"], 85.0)
        self.assertLessEqual(hasil["simulated_annealing"]["biaya"], hasil["urutan_input"]["biaya"] + TOLERANSI)

    def test_sa_deterministik_dengan_benih(self):
        matriks = [[0, 4, 9, 3, 7], [4, 0, 2, 8, 5], [9, 2, 0, 6, 1], [3, 8, 6, 0, 4], [7, 5, 1, 4, 0]]
        pertama = mesin_rute.jalankan_simulated_annealing([1, 2, 3, 4], matriks, True, benih=7)
        kedua = mesin_rute.jalankan_simulated_annealing([1, 2, 3, 4], matriks, True, benih=7)
        optimum = mesin_rute.jalankan_brute_force(4, matriks, True)
        self.assertEqual(pertama["urutan"], kedua["urutan"])
        self.assertAlmostEqual(pertama["biaya"], optimum["biaya"])

    def test_jumlah_singgah_dibatasi(self):
        with self.assertRaises(ValueError):
            mesin_rute.optimasi_multi_tujuan("bogor", ["depok"], 12.0)


class UjiEvaluasi(unittest.TestCase):
    def test_skenario_memenuhi_target(self):
        hasil = mesin_rute.jalankan_evaluasi()
        self.assertEqual(len(hasil["skenario"]), len(mesin_rute.SKENARIO_EVALUASI))
        self.assertGreaterEqual(hasil["ringkasan"]["semua"]["minimum_rasio_optimalitas_persen"], 85.0)
        self.assertEqual(hasil["ringkasan"]["semua"]["persen_ai_tidak_lebih_buruk"], 100.0)
        self.assertGreater(hasil["ringkasan"]["jam_sibuk"]["rata_hemat_waktu_persen"], 0)


class UjiKeputusanDanKondisiAcak(unittest.TestCase):
    def test_kondisi_hari_deterministik(self):
        self.assertEqual(mesin_rute.buat_kondisi_hari(7)["kemacetan"], mesin_rute.buat_kondisi_hari(7)["kemacetan"])
        self.assertNotEqual(mesin_rute.buat_kondisi_hari(7)["kemacetan"], mesin_rute.buat_kondisi_hari(8)["kemacetan"])

    def test_putuskan_rekomendasi(self):
        self.assertEqual(mesin_rute.putuskan_rekomendasi(100, 80, False, ambang=5)["status"], "pindah")
        self.assertEqual(mesin_rute.putuskan_rekomendasi(100, 98, False, ambang=5)["status"], "setara")
        self.assertEqual(mesin_rute.putuskan_rekomendasi(100, 100, True, ambang=5)["status"], "sama")

    def test_keyakinan_dalam_rentang(self):
        hasil = mesin_rute.rencanakan_rute("blok_m_mrt", "bekasi", 17.5)
        keyakinan = hasil["keyakinan"]
        self.assertIsNotNone(keyakinan)
        self.assertGreaterEqual(keyakinan["peluang_lebih_baik_persen"], 0)
        self.assertLessEqual(keyakinan["peluang_lebih_baik_persen"], 100)
        self.assertLessEqual(keyakinan["hemat_waktu_p10_menit"], keyakinan["hemat_waktu_p90_menit"])


class UjiEvaluasiModel(unittest.TestCase):
    def test_metrik_klasifikasi(self):
        metrik = evaluasi_model.hitung_metrik_klasifikasi([0, 0, 1, 1], [0, 1, 1, 0])
        self.assertAlmostEqual(metrik["akurasi"], 0.5)
        self.assertAlmostEqual(metrik["macro_f1"], 0.5)
        self.assertEqual(metrik["matriks_konfusi"], [[1, 1], [1, 1]])

    def test_evaluasi_subset_kecil(self):
        simpul = mesin_rute.muat_graf()["urutan_simpul"][:8]
        laporan = evaluasi_model.jalankan_evaluasi_model(hari_latih=range(0, 1), hari_uji=range(1000, 1001), daftar_jam=(7.5,), daftar_simpul=simpul, cetak=lambda *_: None)
        self.assertGreater(laporan["skema_evaluasi"]["jumlah_data_uji"], 0)
        self.assertGreaterEqual(laporan["macro_f1"], 0)
        self.assertLessEqual(laporan["macro_f1"], 1)
        kode = [model["kode"] for model in laporan["perbandingan_model"]]
        self.assertIn("jakaroute", kode)
        self.assertIn("dijkstra_jarak", kode)


class UjiAplikasiWeb(unittest.TestCase):
    def setUp(self):
        aplikasi.config["TESTING"] = True
        self.klien = aplikasi.test_client()

    def test_halaman_dapat_dibuka(self):
        for alamat in ("/", "/evaluasi", "/tentang"):
            respons = self.klien.get(alamat)
            self.assertEqual(respons.status_code, 200, alamat)
            teks = respons.get_data(as_text=True)
            self.assertIn("JakaRoute", teks)
            self.assertNotIn("JakaRoute AI", teks)
            self.assertNotIn("<footer", teks)
        self.assertEqual(self.klien.get("/tentang-ai").status_code, 301)
        self.assertEqual(self.klien.get("/multi-tujuan").status_code, 301)
        beranda = self.klien.get("/").get_data(as_text=True)
        self.assertIn('id="pilih-prioritas"', beranda)
        self.assertIn("Contoh: Mall Alam Sutera", beranda)
        self.assertNotIn("Terlengang", beranda)

    def test_api_jaringan_dan_kepadatan(self):
        self.assertEqual(self.klien.get("/api/jaringan").status_code, 200)
        respons = self.klien.get("/api/kepadatan?jam=17.5")
        self.assertEqual(respons.status_code, 200)
        self.assertTrue(self.klien.get("/api/kepadatan?jam=7.5&kategori_hari=akhir_pekan").get_json()["akhir_pekan"])
        self.assertEqual(self.klien.get("/api/kepadatan?jam=7.5&kategori_hari=libur").status_code, 400)
        self.assertEqual(self.klien.get("/api/kepadatan?jam=abc").status_code, 400)
        self.assertEqual(self.klien.get("/api/kepadatan?jam=30").status_code, 400)

    def test_api_rute(self):
        respons = self.klien.post("/api/rute", json={"asal": "bogor", "tujuan": "blok_m_mrt", "jam": 7.5, "prioritas": "seimbang"})
        self.assertEqual(respons.status_code, 200)
        data = respons.get_json()
        for kunci in ("baseline", "ai", "optimal_ucs", "perbandingan", "xai", "log_iterasi", "keputusan", "keyakinan"):
            self.assertIn(kunci, data)
        self.assertIn(data["keputusan"]["status"], ("pindah", "setara", "sama"))
        self.assertTrue(data["xai"]["ringkasan"])
        self.assertGreater(len(data["log_iterasi"]["ai"]), 0)
        self.assertEqual(len(data["tahapan"]), 1)
        self.assertIn("prediksi_ml", data)

    def test_api_rute_berantai_akhir_pekan(self):
        respons = self.klien.post("/api/rute", json={"asal": "bogor", "tujuan": "bekasi", "singgah": ["depok", "tanah_abang"], "jam": 9, "kategori_hari": "akhir_pekan"})
        self.assertEqual(respons.status_code, 200)
        data = respons.get_json()
        self.assertEqual(len(data["tahapan"]), 3)
        self.assertEqual(len(data["detail_tahap"]), 3)
        self.assertTrue(data["permintaan"]["akhir_pekan"])
        self.assertIn("jam", data["total"]["durasi_teks"])
        self.assertEqual(self.klien.post("/api/rute", json={"asal": "bogor", "tujuan": "bekasi", "singgah": "depok", "jam": 9}).status_code, 400)

    def test_api_rute_input_salah(self):
        self.assertEqual(self.klien.post("/api/rute", json={"asal": "bogor", "tujuan": "x", "jam": 7.5}).status_code, 400)
        self.assertEqual(self.klien.post("/api/rute", json={"asal": "bogor", "tujuan": "depok"}).status_code, 400)
        self.assertEqual(self.klien.post("/api/rute", data="bukan json").status_code, 400)
        self.assertIn("pesan_error", self.klien.post("/api/rute", json=[]).get_json())

    def test_api_multi_tujuan(self):
        respons = self.klien.post("/api/multi-tujuan", json={"asal": "bogor", "singgah": ["senayan_mrt", "bekasi", "jakarta_kota"], "jam": 12})
        self.assertEqual(respons.status_code, 200)
        data = respons.get_json()
        terbaik = data["simulated_annealing"]
        self.assertEqual(len(terbaik["urutan_kode"]), 4)
        self.assertAlmostEqual(terbaik["biaya"], data["brute_force"]["biaya"], places=2)
        self.assertEqual(self.klien.post("/api/multi-tujuan", json={"asal": "bogor", "singgah": "senayan_mrt", "jam": 12}).status_code, 400)

    def test_api_rute_atur_urutan_dan_tempat(self):
        respons = self.klien.post("/api/rute", json={"asal": "bogor", "tujuan": "bogor", "singgah": ["lokasi:grand_indonesia", "lokasi:universitas_indonesia", "lokasi:kota_tua"], "jam": 9, "atur_urutan": True})
        self.assertEqual(respons.status_code, 200)
        data = respons.get_json()
        opt = data["optimasi_urutan"]
        self.assertTrue(opt["sama_dengan_brute_force"])
        self.assertGreaterEqual(opt["hemat_menit"], 0)
        self.assertLessEqual(data["total"]["waktu_menit"], opt["waktu_awal_menit"] + 0.1)
        self.assertEqual(data["titik"][0]["kode"], "bogor")
        self.assertEqual(data["titik"][-1]["kode"], "bogor")
        self.assertIn("jam", opt["hemat_teks"] + opt["waktu_awal_teks"])

    def test_api_rute_berangkat_sekarang(self):
        respons = self.klien.post("/api/rute", json={"asal": "lokasi:mall_alam_sutera", "tujuan": "lokasi:summarecon_mall_bekasi", "berangkat_sekarang": True})
        self.assertEqual(respons.status_code, 200)
        data = respons.get_json()
        self.assertTrue(data["waktu_berangkat"]["sekarang"])
        self.assertGreaterEqual(len(data["alternatif"]), 1)
        self.assertIn("dikonfigurasi", data["status_live"])

    def test_api_cari_lokasi_tanpa_osm(self):
        data = self.klien.get("/api/cari-lokasi?q=alam%20sutera&osm=0").get_json()
        self.assertIn("lokasi:mall_alam_sutera", [item["kode"] for item in data["hasil"]])
        self.assertEqual(self.klien.get("/api/cari-lokasi").status_code, 400)
        self.assertGreaterEqual(len(self.klien.get("/api/lokasi").get_json()["lokasi"]), 100)

    def test_api_evaluasi_dan_csv(self):
        respons = self.klien.get("/api/evaluasi")
        self.assertEqual(respons.status_code, 200)
        data = respons.get_json()
        self.assertEqual(len(data["skenario"]), len(mesin_rute.SKENARIO_EVALUASI))
        for kunci in ("akurasi_ml_persen", "rata_efisiensi_waktu_persen", "rata_ms_komputasi", "jumlah_simpul", "jumlah_wilayah"):
            self.assertIn(kunci, data["kpi"])
        self.assertGreaterEqual(data["kpi"]["jumlah_wilayah"], 13)
        self.assertEqual(data["kpi"]["akurasi_keputusan_persen"], round(mesin_rute.muat_laporan_model()["evaluasi_uji"]["akurasi"] * 100, 1))
        csv = self.klien.get("/api/evaluasi.csv")
        self.assertEqual(csv.status_code, 200)
        self.assertIn("kode", csv.get_data(as_text=True).splitlines()[0])
        laporan = self.klien.get("/api/laporan-model")
        self.assertIn(laporan.status_code, (200, 404))
        self.assertIn(self.klien.get("/api/laporan-ml").status_code, (200, 404))


if __name__ == "__main__":
    unittest.main()
