import csv
import itertools
import json
import random
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import evaluasi_model
import jadwal
import lalu_lintas_live
import mesin_rute
import pencarian_lokasi
import rute_jalan
from aplikasi import aplikasi

JAM_UJI = [7.5, 12.0, 17.5, 21.0]
TOLERANSI = 1e-6
FOLDER_SEMENTARA = tempfile.TemporaryDirectory()
PENGGANTI = [
    mock.patch.object(rute_jalan, "minta_valhalla", side_effect=OSError("tanpa internet")),
    mock.patch.object(rute_jalan, "minta_osrm_garis", side_effect=OSError("tanpa internet")),
    mock.patch.object(rute_jalan, "lokasi_berkas_cache", return_value=Path(FOLDER_SEMENTARA.name) / "cache_jalan.json"),
    mock.patch.object(rute_jalan, "JEDA_MINIMUM_DETIK", 0.0),
]


def setUpModule():
    for pengganti in PENGGANTI:
        pengganti.start()


def tearDownModule():
    for pengganti in PENGGANTI:
        pengganti.stop()
    FOLDER_SEMENTARA.cleanup()


def kosongkan_rute_jalan():
    for bagian in rute_jalan._CACHE.values():
        bagian.clear()
    rute_jalan._STATUS.update({"berikutnya": {}, "gagal_terakhir": {}})


def akses_sia_sia(daftar_jalur):
    sudah_naik = False
    for indeks, jalur in enumerate(daftar_jalur):
        if jalur["line"] == mesin_rute.LINE_OJEK and indeks and not sudah_naik:
            return True
        sudah_naik = sudah_naik or mesin_rute.naik_kendaraan(jalur)
    return len(daftar_jalur) > 1 and not sudah_naik


def sampel_pasangan(jumlah, benih=3):
    pasangan = list(itertools.permutations(mesin_rute.muat_graf()["urutan_simpul"], 2))
    random.Random(benih).shuffle(pasangan)
    return pasangan[:jumlah]


def menit_jam(teks):
    jam, menit = teks.split(":")
    return int(jam) * 60 + int(menit)


class UjiJadwal(unittest.TestCase):
    RUAS = ("KRL_RANGKAS", "cisauk", "serpong")

    def pakai_tiruan(self, isi, tidak_berhenti=()):
        line, asal, tujuan = self.RUAS
        data = {"keberangkatan": {f"{line}|{asal}|{tujuan}": isi}, "tidak_berhenti": list(tidak_berhenti), "stasiun_dihitung": []}
        pengganti = mock.patch.object(jadwal, "muat_jadwal_krl", return_value=data)
        pengganti.start()
        jadwal.jadwal_ruas.cache_clear()
        jadwal.calon_keberangkatan.cache_clear()

        def pulihkan():
            pengganti.stop()
            jadwal.jadwal_ruas.cache_clear()
            jadwal.calon_keberangkatan.cache_clear()

        self.addCleanup(pulihkan)

    def test_kereta_terdekat_yang_masih_terkejar(self):
        self.pakai_tiruan({"tanah_abang": [625, 630, 640]})
        siap = jadwal.MENIT_MASUK_PERON
        self.assertEqual(jadwal.keberangkatan_sampai(*self.RUAS, "tanah_abang", 622 + siap)["berangkat"], [625, 630, 640])
        self.assertEqual(jadwal.keberangkatan_sampai(*self.RUAS, "tanah_abang", 627 + siap)["berangkat"][:2], [630, 640])
        self.assertEqual(jadwal.calon_keberangkatan(*self.RUAS, 628 + siap), ((630, "tanah_abang"),))
        self.assertEqual(jadwal.calon_keberangkatan(*self.RUAS, 629 + siap), ((640, "tanah_abang"),))

    def test_kereta_yang_berakhir_lebih_dekat_tidak_dipakai(self):
        self.pakai_tiruan({"rawa_buntu": [630], "tanah_abang": [640]})
        self.assertEqual(jadwal.keberangkatan_sampai(*self.RUAS, "rawa_buntu", 620)["berangkat"][0], 630)
        self.assertEqual(jadwal.keberangkatan_sampai(*self.RUAS, "kebayoran", 620)["berangkat"][0], 640)
        self.assertEqual(jadwal.calon_keberangkatan(*self.RUAS, 620), ((630, "rawa_buntu"), (640, "tanah_abang")))

    def test_lewat_tengah_malam(self):
        self.pakai_tiruan({"tanah_abang": [240, 600]})
        self.assertEqual(jadwal.calon_keberangkatan(*self.RUAS, 1430), ((1440 + 240, "tanah_abang"),))
        with mesin_rute.pakai_jadwal():
            hasil = mesin_rute.rencanakan_rute("bogor", "sudirman", 23.9)
        self.assertEqual(hasil["ai"]["langkah"][-1]["jam_turun"], hasil["ai"]["waktu_tiba"])
        self.assertLess(menit_jam(hasil["ai"]["waktu_tiba"]), 12 * 60)

    def test_isi_jadwal_krl(self):
        data = jadwal.muat_jadwal_krl()
        semua = [kunci for kunci in jadwal.daftar_ruas() if kunci.startswith("KRL")]
        self.assertEqual(set(data["keberangkatan"]) | set(data["tidak_berhenti"]), set(semua))
        for kunci, isi in data["keberangkatan"].items():
            line, asal, tujuan = kunci.split("|")
            for akhir, daftar in isi.items():
                self.assertEqual(daftar, sorted(set(daftar)), kunci)
                self.assertTrue(0 <= daftar[0] and daftar[-1] < jadwal.MENIT_SEHARI, kunci)
                self.assertTrue(jadwal.masih_terjangkau(line, asal, tujuan, akhir), kunci)

    def test_sumber_jadwal(self):
        self.assertEqual(jadwal.jadwal_ruas("KRL_BOGOR", "bogor", "cilebut")["sumber"], "resmi")
        self.assertEqual(jadwal.jadwal_ruas("KRL_RANGKAS", "tigaraksa", "tenjo")["sumber"], "perkiraan")
        self.assertEqual(jadwal.jadwal_ruas("TJB_S61", *jadwal.susun_urutan_line()["TJB_S61"]["urutan"][:2])["sumber"], "perkiraan")

    def test_tidak_turun_di_stasiun_yang_dilewati(self):
        self.assertFalse(jadwal.bisa_turun("KRL_SENEN", "pasar_senen", "jatinegara"))
        self.assertTrue(jadwal.bisa_turun("KRL_SENEN", "pasar_senen", "kampung_bandan"))
        bobot = mesin_rute.buat_bobot()
        with mesin_rute.pakai_jadwal():
            rute = mesin_rute.cari_rute_informasi("kemayoran", "pasar_senen", 10.5, bobot)["jalur"]
        self.assertNotEqual((rute[-1]["line"], rute[-1]["asal"]), ("KRL_SENEN", "kemayoran"))

    def test_astar_sama_dengan_ucs_dan_evaluasi(self):
        pengacak = random.Random(11)
        with mesin_rute.pakai_jadwal():
            for asal, tujuan in sampel_pasangan(80, benih=21):
                jam = pengacak.randrange(1440) / 60
                bobot = mesin_rute.buat_bobot(pengacak.choice(list(mesin_rute.PRESET_PRIORITAS)), akhir_pekan=pengacak.random() < 0.3)
                astar = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot)
                ucs = mesin_rute.cari_rute_informasi(asal, tujuan, jam, bobot, pakai_heuristik=False)
                self.assertAlmostEqual(astar["biaya"], ucs["biaya"], places=6)
                self.assertAlmostEqual(mesin_rute.evaluasi_rute(astar["jalur"], jam, bobot)["biaya_ai"], astar["biaya"], places=2)

    def test_jam_langkah_berurutan_dan_terkejar(self):
        pengacak = random.Random(4)
        with mesin_rute.pakai_jadwal():
            for asal, tujuan in sampel_pasangan(40, benih=8):
                jam = pengacak.randrange(300, 1200) / 60
                rute = mesin_rute.cari_rute_informasi(asal, tujuan, jam, mesin_rute.buat_bobot())["jalur"]
                for langkah in mesin_rute.evaluasi_rute(rute, jam, mesin_rute.buat_bobot())["langkah"]:
                    tunggu = (menit_jam(langkah["jam_berangkat"]) - menit_jam(langkah["jam_tiba_di_titik"])) % 1440
                    if langkah["jadwal"]:
                        self.assertGreaterEqual(tunggu, jadwal.MENIT_MASUK_PERON - 1)
                        self.assertNotIn(langkah["jam_berangkat"], langkah["berikutnya"])

    def test_bawaan_tanpa_jadwal_tidak_berubah(self):
        langkah = mesin_rute.rencanakan_rute("bogor", "sudirman", 7.5)["ai"]["langkah"][0]
        self.assertNotIn("jadwal", langkah)
        self.assertAlmostEqual(mesin_rute.hitung_rincian_langkah(None, False, mesin_rute.muat_graf()["tetangga"]["bogor"][0], 12.0, mesin_rute.buat_bobot())["waktu_tunggu"], mesin_rute.ambil_headway(mesin_rute.muat_graf()["tetangga"]["bogor"][0]["line"], 12.0) / 2)


class UjiDatasetGraf(unittest.TestCase):
    def setUp(self):
        self.graf = mesin_rute.muat_graf()

    def test_garis_kereta_mengikuti_rel(self):
        garis = mesin_rute.muat_garis_jaringan()
        for jalur in (jalur for jalur in self.graf["jalur"] if jalur["moda"] in ("KRL", "MRT", "LRT")):
            self.assertIn(f"{jalur['line']}|{jalur['asal']}|{jalur['tujuan']}", garis)
            asal, tujuan = (self.graf["simpul"][jalur[sisi]] for sisi in ("asal", "tujuan"))
            koordinat = mesin_rute.koordinat_jalur(jalur, asal, tujuan)
            panjang = sum(mesin_rute.hitung_jarak_haversine_km(*a, *b) for a, b in zip(koordinat, koordinat[1:]))
            lurus = mesin_rute.hitung_jarak_haversine_km(asal["lat"], asal["lng"], tujuan["lat"], tujuan["lng"])
            self.assertLessEqual(panjang, lurus * 1.7 + 0.1)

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
        self.assertGreater(kepadatan["uji"]["akurasi_level"], kepadatan["akurasi_kelas_terbanyak"])
        self.assertGreater(kepadatan["uji"]["akurasi_padat"], kepadatan["akurasi_padat_terbanyak"])
        galat = {item["kode"]: item["cv"]["rata"] for item in kepadatan["perbandingan"] if item["cv"]}
        self.assertEqual(min(galat, key=galat.get), kepadatan["kode_terpilih"])
        self.assertGreater(laporan["data"]["jumlah_uji"], 0)
        waktu = {item["kode"]: item["uji"]["mae_menit"] for item in laporan["waktu"]["perbandingan"]}
        self.assertLess(laporan["waktu"]["uji"]["mae_menit"], waktu["profil_statis"])

    def test_sumber_data_bisa_dibuka_dan_berkasnya_ada(self):
        folder = mesin_rute.FOLDER_DATA / "nyata"
        sumber = json.loads((folder / "SUMBER.json").read_text(encoding="utf-8"))["dataset"]
        disebut = {berkas for item in sumber for berkas in item["berkas"]}
        for item in sumber:
            self.assertTrue(item["alamat"].startswith("https://"))
            self.assertTrue(item["pengolahan"])
        self.assertEqual(disebut, {berkas.name for berkas in folder.iterdir()} - {"SUMBER.json"})


class UjiKepadatanKereta(unittest.TestCase):
    TABEL_JURNAL_MRT = {7: (39, 40, 39, 39, 36, 31), 8: (49, 50, 50, 50, 49, 48), 17: (67, 70, 77, 80, 83, 86), 18: (100, 101, 103, 106, 108, 111)}

    def baca(self, nama):
        with (mesin_rute.FOLDER_DATA / "nyata" / nama).open(encoding="utf-8", newline="") as berkas:
            return list(csv.DictReader(berkas))

    def kurva(self, nama):
        return mesin_rute.muat_graf()["profil"]["kurva_kepadatan_moda"][nama]

    def test_keterisian_mrt_sama_dengan_tabel_jurnal(self):
        for baris in self.baca("mrt_per_jam_2019_2020.csv"):
            nilai = [float(isi) / (float(baris["perjalanan"]) * 920) for kunci, isi in baris.items() if kunci not in ("jam", "perjalanan")]
            self.assertAlmostEqual(self.kurva("MRT")[int(baris["jam"])], sum(nilai) / 6, places=3)
            if int(baris["jam"]) in self.TABEL_JURNAL_MRT:
                self.assertEqual(tuple(round(angka * 100) for angka in nilai), self.TABEL_JURNAL_MRT[int(baris["jam"])])

    def test_keterisian_lrt_sama_dengan_pernyataan_operator(self):
        for baris in self.baca("keterisian_lrt.csv"):
            nilai = float(baris["keterisian_persen"]) / 100
            if baris["layanan"] == "LRT_JABODEBEK":
                self.assertAlmostEqual(self.kurva("LRT")[int(baris["jam_mulai"])], nilai, places=3)
            else:
                self.assertEqual(set(self.kurva("LRT_JAKARTA")), {nilai})

    def test_lrt_jakarta_terpisah_dari_lrt_jabodebek(self):
        for jalur in mesin_rute.muat_graf()["jalur"]:
            if jalur["moda"] == "LRT":
                jakarta = jalur["line"] == "LRT_JAKARTA"
                self.assertEqual(jakarta, jalur["asal"].endswith("_lrtj") and jalur["tujuan"].endswith("_lrtj"))
                kepadatan = mesin_rute.perkiraan_segmen(jalur, 7)["kepadatan"]
                (self.assertLess if jakarta else self.assertGreater)(kepadatan, 0.5)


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


class UjiLabelRute(unittest.TestCase):
    def test_label_hanya_untuk_rute_yang_unggul_sendiri(self):
        ukuran = {"Tercepat": lambda item: item["waktu_menit"], "Termurah": lambda item: item["tarif"], "Paling sepi": lambda item: item["kepadatan"]["persen"], "Sedikit transit": lambda item: item["transit"]}
        for asal, tujuan, jam in (("bogor", "sudirman", 17.5), ("lokasi:mall_alam_sutera", "lokasi:summarecon_mall_bekasi", 7.5), ("lokasi:central_park", "lokasi:glodok", 17.5)):
            daftar = mesin_rute.rencanakan_perjalanan(asal, tujuan, jam)["alternatif"]
            for item in daftar:
                self.assertLessEqual(len(item["label"]), mesin_rute.BATAS_LABEL_RUTE)
                for label in set(item["label"]) & set(ukuran):
                    nilai = ukuran[label]
                    self.assertTrue(all(nilai(item) < nilai(lain) for lain in daftar if lain is not item))


class UjiOjek(unittest.TestCase):
    def test_tempat_berdekatan_naik_ojek_langsung(self):
        hasil = mesin_rute.rencanakan_perjalanan("lokasi:central_park", "lokasi:glodok", 17.5)
        self.assertEqual([item["line"] for item in hasil["ai"]["langkah"]], ["OJEK"])
        self.assertIn("ojek langsung", hasil["xai"]["ringkasan"])
        umum = [item for item in hasil["alternatif"] if "Angkutan umum" in item["label"]]
        self.assertEqual(len(umum), 1)
        self.assertTrue(any(not item["akses"] for item in umum[0]["langkah"]))

    def test_akses_selalu_disambung_angkutan_umum(self):
        bobot = mesin_rute.buat_bobot()
        tempat = [f"lokasi:{kode}" for kode in mesin_rute.muat_lokasi_populer()]
        acak = random.Random(7)
        for _ in range(120):
            asal, tujuan = acak.sample(tempat, 2)
            with mesin_rute.graf_dengan_titik(asal, tujuan):
                cepat = mesin_rute.cari_rute_informasi(asal, tujuan, 7.5, bobot, simpan_log=False)["jalur"]
                pendek = mesin_rute.cari_rute_jarak_terpendek(asal, tujuan)
            self.assertFalse(akses_sia_sia(cepat), f"{asal} {tujuan}")
            self.assertFalse(akses_sia_sia(pendek["jalur"]), f"{asal} {tujuan}")
            self.assertAlmostEqual(sum(item["jarak_km"] for item in pendek["jalur"]), pendek["jarak_km"], places=6)

    def test_ojek_tidak_melewati_tujuan(self):
        self.assertEqual(mesin_rute.saring_akses({"a": 2.0, "b": 2.9, "c": 5.0}, 6.0), {"a": 2.0, "b": 2.9})
        self.assertEqual(mesin_rute.saring_akses({"a": 4.0, "b": 5.0}, 6.0), {"a": 4.0})
        hasil = mesin_rute.rencanakan_rute("lokasi:kota_tua", "lokasi:grand_indonesia", 9.5)
        ojek = sum(item["jarak_km"] for item in hasil["ai"]["langkah"] if item["line"] == "OJEK")
        self.assertLess(ojek, 5)

    def test_perjalanan_jauh_tetap_naik_angkutan_umum(self):
        hasil = mesin_rute.rencanakan_rute("lokasi:mall_alam_sutera", "lokasi:summarecon_mall_bekasi", 7.5)
        self.assertTrue(any(not item["akses"] for item in hasil["ai"]["langkah"]))


class UjiRuteJalan(unittest.TestCase):
    def setUp(self):
        kosongkan_rute_jalan()
        self.addCleanup(kosongkan_rute_jalan)
        self.klien = aplikasi.test_client()

    def test_jarak_jalan_dipakai_untuk_ojek(self):
        def peminta(layanan, isi, batas):
            self.assertLessEqual(len(isi["sources"]) * len(isi["targets"]), rute_jalan.BATAS_SEL_MATRIKS)
            return {"sources_to_targets": {"distances": [[8.5] * len(isi["targets"]) for _ in isi["sources"]]}}

        titik = ["lokasi:central_park", "lokasi:glodok"]
        jarak = rute_jalan.muat_jarak_jalan(titik, peminta)
        with mesin_rute.pakai_jarak_jalan(jarak):
            self.assertEqual(mesin_rute.rencanakan_rute(*titik, 12.0)["ai"]["jarak_km"], 8.5)
        tiruan = mock.Mock(side_effect=AssertionError("seharusnya dari cache"))
        self.assertEqual(rute_jalan.muat_jarak_jalan(titik, tiruan), jarak)
        tiruan.assert_not_called()
        banyak = [f"lokasi:{kode}" for kode in list(mesin_rute.muat_lokasi_populer())[:8]]
        hasil = rute_jalan.muat_jarak_jalan(banyak, peminta)
        self.assertEqual(hasil[(banyak[0], banyak[7])], hasil[(banyak[7], banyak[0])])

    def test_layanan_mati_tetap_memberi_rute(self):
        self.assertIsNone(rute_jalan.muat_jarak_jalan(["lokasi:central_park", "lokasi:glodok"]))
        respons = self.klien.post("/api/rute", json={"asal": "lokasi:central_park", "tujuan": "lokasi:glodok", "jam": 9})
        self.assertEqual(respons.status_code, 200)
        self.assertGreater(respons.get_json()["total"]["jarak_km"], 5)
        garis = self.klien.get("/api/garis-jalan?moda=OJEK&asal=-6.17,106.79&tujuan=-6.14,106.81")
        self.assertEqual((garis.status_code, garis.get_json()), (200, {"koordinat": None, "coba_lagi": True}))

    def test_layanan_cadangan_dan_coba_lagi(self):
        titik = ((-6.201908, 106.781476), (-6.22673, 106.80249))
        cadangan = {"koordinat": [[-6.2, 106.78], [-6.21, 106.79], [-6.22, 106.8]], "jarak_km": 6.0}
        rute_jalan.muat_jarak_jalan(["lokasi:central_park", "lokasi:glodok"])
        self.assertTrue(rute_jalan.sedang_gagal("matriks"))
        self.assertFalse(rute_jalan.sedang_gagal("garis"))
        self.assertIsNone(rute_jalan.muat_garis_jalan(*titik, "OJEK"))
        rute_jalan._STATUS["gagal_terakhir"].pop(rute_jalan.ALAMAT_OSRM["OJEK"][0])
        with mock.patch.object(rute_jalan, "minta_osrm_garis", return_value=cadangan):
            self.assertEqual(rute_jalan.muat_garis_jalan(*titik, "OJEK"), cadangan)
        self.assertEqual(rute_jalan.muat_garis_jalan(*titik, "OJEK"), cadangan)

    def test_garis_tersimpan_langsung_dipasang(self):
        isi = {"asal": "lokasi:mall_alam_sutera", "tujuan": "lokasi:summarecon_mall_bekasi", "jam": 9}
        with mock.patch.object(rute_jalan, "garis_tersimpan", return_value={"koordinat": [[-6.2, 106.7], [-6.3, 106.8], [-6.2, 107.0]]}):
            data = self.klien.post("/api/rute", json=isi).get_json()
        akses = [segmen for item in [data["ai"], data["baseline"], *data["alternatif"]] for segmen in item["segmen_peta"] if len(segmen["koordinat"]) == 3]
        self.assertTrue(akses)
        self.assertFalse(any(segmen["cari_garis"] for item in [data["ai"], data["baseline"], *data["alternatif"]] for segmen in item["segmen_peta"]))

    def test_garis_jalan_mengikuti_bentuk_jalan(self):
        jawaban = {"trip": {"legs": [{"shape": ""}], "summary": {"length": 9.0}}}
        with mock.patch.object(rute_jalan, "urai_polyline", return_value=[(-6.171, 106.79), (-6.171, 106.8), (-6.15, 106.8)]):
            garis = rute_jalan.muat_garis_jalan((-6.17, 106.79), (-6.14, 106.81), "OJEK", lambda *_: jawaban)
        self.assertEqual(garis["koordinat"][0], [-6.17, 106.79])
        self.assertEqual(garis["koordinat"][-1], [-6.14, 106.81])
        self.assertIn([-6.171, 106.8], garis["koordinat"])
        self.assertEqual([tuple(round(nilai, 3) for nilai in titik) for titik in rute_jalan.urai_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@", 5)], [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)])

    def test_permintaan_garis_dibatasi(self):
        for alamat in (
            "moda=OJEK&asal=48.85,2.35&tujuan=-6.14,106.81", "moda=OJEK&asal=abc&tujuan=-6.14,106.81", "moda=OJEK&asal=nan,nan&tujuan=-6.14,106.81",
            "moda=MOBIL&asal=-6.17,106.79&tujuan=-6.14,106.81", "moda=JALAN&asal=-6.17,106.79&tujuan=-6.6,106.8", "",
        ):
            self.assertEqual(self.klien.get(f"/api/garis-jalan?{alamat}").status_code, 400, alamat)

    def test_garis_jaringan_menyambung_stasiun(self):
        data = mesin_rute.ambil_data_jaringan()
        simpul = {item["id"]: item for item in data["simpul"]}
        panjang = 0
        for jalur in data["jalur"]:
            for kode, titik in ((jalur["asal"], jalur["koordinat"][0]), (jalur["tujuan"], jalur["koordinat"][-1])):
                self.assertAlmostEqual(simpul[kode]["lat"], titik[0], places=4)
                self.assertAlmostEqual(simpul[kode]["lng"], titik[1], places=4)
            panjang += jalur["moda"] == "TJ" and len(jalur["koordinat"]) > 2
        self.assertGreater(panjang, 45)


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

    def test_pencarian_di_luar_jabodetabek_ditandai(self):
        def tiruan(teks, terbatas=True):
            if terbatas or teks != "kota luar qwz":
                return []
            return [{"lat": "-7.80", "lon": "110.36", "name": "Kota Luar", "display_name": "Yogyakarta", "address": {}}]

        kunci = ["kota luar qwz", "luar:kota luar qwz", "zzqx tanpa hasil", "luar:zzqx tanpa hasil"]
        for item in kunci:
            pencarian_lokasi._CACHE_OSM.pop(item, None)
        simpan_asli = pencarian_lokasi.simpan_cache_berkas
        pencarian_lokasi.simpan_cache_berkas = lambda: None
        jeda_asli = pencarian_lokasi.JEDA_MINIMUM_DETIK
        pencarian_lokasi.JEDA_MINIMUM_DETIK = 0
        try:
            luar = pencarian_lokasi.cari_lokasi("kota luar qwz", peminta=tiruan)
            kosong = pencarian_lokasi.cari_lokasi("zzqx tanpa hasil", peminta=tiruan)
        finally:
            pencarian_lokasi.simpan_cache_berkas = simpan_asli
            pencarian_lokasi.JEDA_MINIMUM_DETIK = jeda_asli
            for item in kunci:
                pencarian_lokasi._CACHE_OSM.pop(item, None)
        self.assertEqual(luar["hasil"], [])
        self.assertTrue(luar["di_luar_wilayah"])
        self.assertEqual(kosong["hasil"], [])
        self.assertFalse(kosong["di_luar_wilayah"])


class GalatValhalla(Exception):
    code = 400

    def __init__(self, kode):
        super().__init__(kode)
        self.kode = kode

    def read(self):
        return json.dumps({"error_code": self.kode}).encode("utf-8")


class UjiCekTitik(unittest.TestCase):
    def setUp(self):
        kosongkan_rute_jalan()
        rute_jalan._CACHE_TITIK.clear()

    def tiruan(self, jarak_derajat, galat_rute=None):
        def peminta(layanan, isi, batas_waktu):
            if layanan == "locate":
                titik = isi["locations"][0]
                return [{"edges": [{"correlated_lat": titik["lat"] + jarak_derajat, "correlated_lon": titik["lon"]}]}]
            if galat_rute:
                raise GalatValhalla(galat_rute)
            return {"trip": {}}
        return peminta

    def test_titik_di_darat_bisa_dijangkau(self):
        self.assertEqual(rute_jalan.cek_titik(-6.1754, 106.8272, self.tiruan(0.0001)), {"bisa": True, "diperiksa": True})

    def test_titik_di_laut_ditolak(self):
        hasil = rute_jalan.cek_titik(-6.02, 106.85, self.tiruan(0.03))
        self.assertFalse(hasil["bisa"])
        self.assertEqual(hasil["alasan"], "jauh_dari_jalan")

    def test_titik_di_pulau_tanpa_jalan_darat_ditolak(self):
        hasil = rute_jalan.cek_titik(-5.9765, 106.7066, self.tiruan(0.0001, galat_rute=442))
        self.assertEqual(hasil, {"bisa": False, "alasan": "terpisah"})

    def test_titik_di_luar_jabodetabek_ditolak(self):
        self.assertEqual(rute_jalan.cek_titik(-7.80, 110.36), {"bisa": False, "alasan": "luar_wilayah"})

    def test_layanan_gagal_tidak_menghalangi_pengguna(self):
        hasil = rute_jalan.cek_titik(-6.2, 106.8)
        self.assertEqual(hasil, {"bisa": True, "diperiksa": False})
        self.assertNotIn("-6.2000,106.8000", rute_jalan._CACHE_TITIK)

    def test_api_cek_titik(self):
        klien = aplikasi.test_client()
        self.assertEqual(klien.get("/api/cek-titik?lat=abc&lng=1").status_code, 400)
        self.assertEqual(klien.get("/api/cek-titik?lat=-7.8&lng=110.36").get_json()["alasan"], "luar_wilayah")


class UjiTarif(unittest.TestCase):
    def tarif(self, operator, asal, tujuan, jam, akhir_pekan=False, jarak_km=10):
        kelompok = {"operator": operator, "moda": operator, "asal": asal, "tujuan": tujuan, "jarak_km": jarak_km}
        return mesin_rute.hitung_tarif_kelompok(kelompok, jam, akhir_pekan)

    def test_tarif_krl(self):
        self.assertEqual(self.tarif("KRL", "bogor", "depok", 8, jarak_km=20), 3000)
        self.assertEqual(self.tarif("KRL", "bogor", "tebet", 8, jarak_km=45), 5000)

    def test_tarif_mrt_sesuai_tabel(self):
        self.assertEqual(self.tarif("MRT", "lebak_bulus", "bundaran_hi_mrt", 8), 14000)
        self.assertEqual(self.tarif("MRT", "blok_m_mrt", "asean_mrt", 8), 3000)

    def test_tarif_lrt_jabodebek_per_waktu(self):
        pasangan = ("dukuh_atas_lrt", "jatimulya_lrt")
        self.assertEqual(self.tarif("LRT", *pasangan, 8.9), 20000)
        self.assertEqual(self.tarif("LRT", *pasangan, 9), 10000)
        self.assertEqual(self.tarif("LRT", *pasangan, 17), 20000)
        self.assertEqual(self.tarif("LRT", *pasangan, 17, akhir_pekan=True), 10000)

    def test_tarif_lrt_jakarta_dan_transjakarta(self):
        self.assertEqual(self.tarif("LRT_JAKARTA", "kelapa_gading_lrtj", "manggarai_lrtj", 8), 5000)
        self.assertEqual(self.tarif("TJ", "blok_m_tj", "kota_tj", 6), 2000)
        self.assertEqual(self.tarif("TJ", "blok_m_tj", "kota_tj", 9), 3500)

    def test_batas_tarif_integrasi(self):
        jalur = [
            {"line": "MRT_NS", "moda": "MRT", "asal": "lebak_bulus", "tujuan": "bundaran_hi_mrt", "jarak_km": 16},
            {"line": "JALAN", "moda": "JALAN", "asal": "bundaran_hi_mrt", "tujuan": "bundaran_hi_tj", "jarak_km": 0.2},
            {"line": "TJ_K1", "moda": "TJ", "asal": "bundaran_hi_tj", "tujuan": "monas_tj", "jarak_km": 2},
        ]
        hasil = mesin_rute.hitung_tarif(jalur, 9)
        self.assertEqual((hasil["total"], hasil["potongan_jaklingko"]), (10000, 7500))


class UjiDataResmi(unittest.TestCase):
    def test_dataset_sama_dengan_sumber_resmi(self):
        resmi = mesin_rute.baca_json("sumber_resmi.json")
        graf = mesin_rute.muat_graf_dasar()
        halte = {kode for kode, simpul in graf["simpul"].items() if simpul["moda"] == "TJ"}
        self.assertEqual(halte, set(resmi["halte"]))
        for kode in halte:
            self.assertEqual((graf["simpul"][kode]["lat"], graf["simpul"][kode]["lng"]), (resmi["halte"][kode]["lat"], resmi["halte"][kode]["lng"]))
        for line, info in graf["line"].items():
            if line != mesin_rute.LINE_JALAN:
                self.assertEqual(info["headway_menit"], resmi["headway"][line]["hari_kerja"])

    def test_jadwal_operator_dipakai(self):
        for line in ("MRT_NS", "LRT_BEKASI", "LRT_CIBUBUR", "LRT_JAKARTA"):
            urutan = jadwal.susun_urutan_line()[line]["urutan"]
            for akhir_pekan in (False, True):
                for asal, tujuan in [*zip(urutan, urutan[1:]), *zip(urutan[1:], urutan)]:
                    self.assertEqual(jadwal.jadwal_ruas(line, asal, tujuan, akhir_pekan)["sumber"], "resmi", f"{asal}->{tujuan}")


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
        contoh = mesin_rute.SKENARIO_EVALUASI[0]
        with mesin_rute.pakai_jadwal():
            dengan_jadwal = mesin_rute.rencanakan_rute(contoh["asal"], contoh["tujuan"], contoh["jam"])
        self.assertEqual(hasil["skenario"][0]["ai_waktu"], dengan_jadwal["ai"]["waktu_total_menit"])
        self.assertEqual(len(hasil["skenario"]), len(mesin_rute.SKENARIO_EVALUASI))
        self.assertGreaterEqual(hasil["ringkasan"]["semua"]["minimum_rasio_optimalitas_persen"], 85.0)
        self.assertEqual(hasil["ringkasan"]["semua"]["persen_ai_tidak_lebih_buruk"], 100.0)
        seimbang = [item for item in hasil["skenario"] if item["prioritas"] == "seimbang" and item["jam_sibuk"]]
        self.assertGreater(sum(item["hemat_waktu_persen"] for item in seimbang), 0)
        for item in hasil["skenario"]:
            if item["prioritas"] == "paling_sepi":
                self.assertGreaterEqual(item["turun_kepadatan_persen"], 0)


class UjiKeputusanDanKondisiAcak(unittest.TestCase):
    def test_kondisi_hari_deterministik(self):
        self.assertEqual(mesin_rute.buat_kondisi_hari(7)["kemacetan"], mesin_rute.buat_kondisi_hari(7)["kemacetan"])
        self.assertNotEqual(mesin_rute.buat_kondisi_hari(7)["kemacetan"], mesin_rute.buat_kondisi_hari(8)["kemacetan"])

    def test_putuskan_rekomendasi(self):
        self.assertEqual(mesin_rute.putuskan_rekomendasi(100, 80, False, ambang=5)["status"], "pindah")
        self.assertEqual(mesin_rute.putuskan_rekomendasi(100, 98, False, ambang=5)["status"], "setara")
        self.assertEqual(mesin_rute.putuskan_rekomendasi(100, 100, True, ambang=5)["status"], "sama")

    def test_keyakinan_dalam_rentang(self):
        hasil = mesin_rute.rencanakan_rute("bogor", "blok_m_mrt", 12.0)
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
            self.assertEqual(teks.count("<footer"), 1)
            self.assertIn('id="isi-sapaan"', teks)
            self.assertIn('id="jam-digital"', teks)
            self.assertIn('id="layar-pembuka"', teks)
            self.assertIn('rel="manifest"', teks)
            self.assertIn('rel="apple-touch-icon"', teks)
        beranda = self.klien.get("/").get_data(as_text=True)
        self.assertIn('id="tombol-cari"', beranda)
        self.assertIn('type="submit"', beranda)
        self.assertIn('id="status-memuat"', beranda)
        self.assertEqual(self.klien.get("/tentang-ai").status_code, 301)
        self.assertEqual(self.klien.get("/multi-tujuan").status_code, 301)
        beranda = self.klien.get("/").get_data(as_text=True)
        self.assertIn('id="pilih-prioritas"', beranda)
        self.assertIn("Contoh: Mall Alam Sutera", beranda)
        self.assertNotIn("Terlengang", beranda)
        self.assertEqual(beranda.count('data-kategori='), 15)
        self.assertIn("Tambahkan tujuan", beranda)
        self.assertIn('id="panel-kalender"', beranda)
        self.assertNotIn("label-periode", beranda)
        self.assertNotIn("Tambah singgah", beranda)
        tentang = self.klien.get("/tentang").get_data(as_text=True)
        self.assertIn('id="tentang-jakaroute"', tentang)
        self.assertEqual(tentang.count("kartu-fitur"), 4)
        self.assertEqual(tentang.count('class="tepat"'), round(mesin_rute.muat_laporan_model()["evaluasi_uji"]["akurasi"] * 100))
        self.assertEqual(tentang.count("data-geser"), 1)
        self.assertIn("Etika dan transparansi AI", tentang)
        self.assertIn("js/geser.js", tentang)
        for kata in ("Latar belakang", "Nominatim", "CatBoost", "Macro F1"):
            self.assertNotIn(kata, tentang)
        self.assertIn('id="pilih-jam"', beranda)
        self.assertIn('id="panel-jam"', beranda)
        self.assertIn('id="pilih-peta"', beranda)
        self.assertNotIn("keadaan-kosong", beranda)

    def test_manifest_dan_ikon_aplikasi(self):
        respons = self.klien.get("/static/manifest.webmanifest")
        self.assertEqual(respons.status_code, 200)
        self.assertIn("manifest+json", respons.content_type)
        manifest = json.loads(respons.get_data(as_text=True))
        respons.close()
        self.assertEqual(manifest["short_name"], "JakaRoute")
        for ikon in [*manifest["icons"], {"src": "/static/ikon/apple-touch-icon.png"}]:
            gambar = self.klien.get(ikon["src"])
            self.assertEqual(gambar.status_code, 200, ikon["src"])
            gambar.close()

    def test_susunan_tampilan(self):
        beranda = self.klien.get("/").get_data(as_text=True)
        for kode in ("peta", "panel-perencana", "ringkas-isian", "bagian-isian", "hasil", "pilihan-rute", "pilihan-tahap", "linimasa", "tabel-banding", "detail-alasan", "panel-detail", "kartu-angka", "tombol-lapisan", "saring-moda", "tampil-baseline", "legenda-peta"):
            self.assertEqual(beranda.count(f'id="{kode}"'), 1, kode)
        for detail in ("langkah", "banding", "alasan"):
            self.assertIn(f'data-detail="{detail}"', beranda)
            self.assertIn(f'id="detail-{detail}"', beranda)
        self.assertIn("css/perencana.css", beranda)
        self.assertNotIn("grid-fitur", beranda)
        evaluasi = self.klien.get("/evaluasi").get_data(as_text=True)
        for kode in ("grid-kpi", "grafik-skenario", "peringkat-hemat", "tabel-skenario", "ringkas-riwayat", "ajakan-riwayat", "hapus-riwayat"):
            self.assertIn(f'id="{kode}"', evaluasi)
        self.assertNotIn('id="pilih-sumber"', evaluasi)
        for kode in ("buka-amplop", "dialog-uji", "grid-kpi-uji", "grafik-uji", "tabel-uji"):
            self.assertEqual(evaluasi.count(f'id="{kode}"'), 1, kode)
        akurasi = mesin_rute.muat_laporan_model()["evaluasi_uji"]["akurasi"] * 100
        self.assertIn(f"{akurasi:.1f}%".replace(".", ","), evaluasi)
        for halaman in (beranda, evaluasi):
            self.assertIn("js/riwayat.js", halaman)
            self.assertNotIn("pintu ke pintu", halaman.lower())
        self.assertEqual(self.klien.get("/static/huruf/plus-jakarta-sans.woff2").status_code, 200)
        self.assertIn("grid-fitur", self.klien.get("/tentang").get_data(as_text=True))
        for alamat in ("/", "/evaluasi", "/tentang"):
            halaman = self.klien.get(alamat).get_data(as_text=True)
            self.assertIn("viewport-fit=cover", halaman)
            self.assertIn('name="theme-color"', halaman)

    def test_rincian_ai(self):
        for alamat in ("/", "/evaluasi", "/tentang"):
            halaman = self.klien.get(alamat).get_data(as_text=True)
            self.assertIn("data-buka-rincian", halaman)
            self.assertIn('data-alamat="/rincian-ai"', halaman)
        rincian = self.klien.get("/rincian-ai").get_data(as_text=True)
        self.assertNotIn("<html", rincian)
        for kode in ("model-ml", "keputusan-rute", "penelitian"):
            self.assertEqual(rincian.count(f'data-halaman="{kode}"'), 1, kode)
            self.assertEqual(rincian.count(f'id="halaman-{kode}"'), 1, kode)
        self.assertNotIn('data-halaman="data"', rincian)
        for kata in ("CatBoost", "Matriks konfusi", "Uji ketahanan", "de Caro"):
            self.assertIn(kata, rincian)

    def test_id_di_skrip_ada_di_halaman(self):
        folder = Path(mesin_rute.FOLDER_PROYEK) / "static" / "js"
        beranda = self.klien.get("/").get_data(as_text=True)
        for kode in re.findall(r'getElementById\("([\w-]+)"\)', (folder / "perencana.js").read_text(encoding="utf-8")):
            self.assertIn(f'id="{kode}"', beranda, kode)

    def test_api_jaringan_dan_kepadatan(self):
        self.assertEqual(self.klien.get("/api/jaringan").status_code, 200)
        respons = self.klien.get("/api/kepadatan?jam=17.5")
        self.assertEqual(respons.status_code, 200)
        self.assertTrue(self.klien.get("/api/kepadatan?jam=7.5&kategori_hari=akhir_pekan").get_json()["akhir_pekan"])
        self.assertEqual(self.klien.get("/api/kepadatan?jam=7.5&kategori_hari=libur").status_code, 400)
        self.assertEqual(self.klien.get("/api/kepadatan?jam=abc").status_code, 400)
        self.assertEqual(self.klien.get("/api/kepadatan?jam=30").status_code, 400)

    def test_jam_bebas(self):
        for jam, teks in (("10:22", "10:22"), ("7:05", "07:05"), (7.5, "07:30"), ("7.5", "07:30")):
            hasil = self.klien.post("/api/rute", json={"asal": "cisauk", "tujuan": "tanah_abang", "jam": jam}).get_json()
            self.assertEqual(hasil["waktu_berangkat"]["jam_teks"], teks)
            naik = hasil["ai"]["langkah"][0]
            self.assertEqual(naik["jadwal"], "resmi")
            self.assertGreaterEqual(menit_jam(naik["jam_berangkat"]), menit_jam(teks) + jadwal.MENIT_MASUK_PERON)
        self.assertEqual(self.klien.get("/api/kepadatan?jam=10:22").status_code, 200)
        for salah in ("24:00", "10:60", "10:2", "::"):
            self.assertEqual(self.klien.get(f"/api/kepadatan?jam={salah}").status_code, 400, salah)

    def test_berangkat_sekarang_tidak_dibulatkan(self):
        waktu = datetime(2026, 12, 15, 10, 22, tzinfo=lalu_lintas_live.ZONA_WIB)
        with mock.patch.object(lalu_lintas_live, "waktu_sekarang_wib", return_value=waktu):
            hasil = self.klien.post("/api/rute", json={"asal": "bogor", "tujuan": "sudirman", "berangkat_sekarang": True}).get_json()
        self.assertEqual(hasil["waktu_berangkat"]["jam_teks"], "10:22")

    def test_kemacetan_koridor_bus(self):
        jaringan = self.klien.get("/api/jaringan").get_json()
        kunci = {"|".join([jalur["line"], *sorted((jalur["asal"], jalur["tujuan"]))]) for jalur in jaringan["jalur"] if jalur["moda"] == "TJ"}
        sore = self.klien.get("/api/kepadatan?jam=17.5&kategori_hari=senin").get_json()["kemacetan"]
        malam = self.klien.get("/api/kepadatan?jam=22&kategori_hari=senin").get_json()["kemacetan"]
        self.assertEqual(set(sore), kunci)
        self.assertGreaterEqual(min(malam.values()), 1.0)
        self.assertGreater(sum(sore.values()), sum(malam.values()))

    def test_nama_hari_dipetakan_ke_kategori(self):
        for nama, akhir_pekan in (("senin", False), ("jumat", False), ("sabtu", True), ("Minggu", True)):
            data = self.klien.get(f"/api/kepadatan?jam=7.5&kategori_hari={nama}").get_json()
            self.assertEqual(data["akhir_pekan"], akhir_pekan, nama)

    def test_tanggal_14_hari_ke_depan(self):
        sekarang = datetime(2026, 12, 15, 10, 0, tzinfo=lalu_lintas_live.ZONA_WIB)
        with mock.patch.object(lalu_lintas_live, "waktu_sekarang_wib", return_value=sekarang):
            pola = {tanggal: self.klien.get(f"/api/kepadatan?jam=7.5&tanggal=2026-12-{tanggal}").get_json()["akhir_pekan"] for tanggal in (15, 19, 24, 25, 28, 29)}
            self.assertEqual(pola, {15: False, 19: True, 24: True, 25: True, 28: False, 29: False})
            for salah in ("2026-12-14", "2026-12-30", "25-12-2026", "besok"):
                self.assertEqual(self.klien.get(f"/api/kepadatan?jam=7.5&tanggal={salah}").status_code, 400, salah)
            isi = {"asal": "bogor", "tujuan": "sudirman", "jam": 10}
            status = {tanggal: self.klien.post("/api/rute", json={**isi, "tanggal": tanggal}).get_json()["waktu_berangkat"]["sekarang"] for tanggal in ("2026-12-15", "2026-12-16", "2026-12-22")}
        self.assertEqual(status, {"2026-12-15": True, "2026-12-16": False, "2026-12-22": False})

    def test_berangkat_sekarang_saat_libur(self):
        natal = datetime(2026, 12, 25, 8, 0, tzinfo=lalu_lintas_live.ZONA_WIB)
        with mock.patch.object(lalu_lintas_live, "waktu_sekarang_wib", return_value=natal):
            hasil = self.klien.post("/api/rute", json={"asal": "bogor", "tujuan": "sudirman", "berangkat_sekarang": True}).get_json()
        self.assertTrue(hasil["waktu_berangkat"]["akhir_pekan"])

    def test_hari_lain_tidak_dianggap_sekarang(self):
        isi = {"asal": "bogor", "tujuan": "sudirman", "jam": 10}
        selasa_pagi = datetime(2026, 12, 15, 10, 0, tzinfo=lalu_lintas_live.ZONA_WIB)
        with mock.patch.object(lalu_lintas_live, "waktu_sekarang_wib", return_value=selasa_pagi):
            sekarang = {hari: self.klien.post("/api/rute", json={**isi, "kategori_hari": hari}).get_json()["waktu_berangkat"]["sekarang"] for hari in ("selasa", "senin", "sabtu", "hari_kerja")}
        self.assertEqual(sekarang, {"selasa": True, "senin": False, "sabtu": False, "hari_kerja": True})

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

    def test_segmen_peta_punya_kode_titik(self):
        data = self.klien.post("/api/rute", json={"asal": "cisauk", "tujuan": "lokasi:glodok", "jam": "08:00", "kategori_hari": "hari_kerja"}).get_json()
        for rute in (data["ai"], data["baseline"], *data["alternatif"]):
            segmen = rute["segmen_peta"]
            self.assertEqual(segmen[0]["asal"], "cisauk")
            self.assertEqual(segmen[-1]["tujuan"], "lokasi:glodok")
            for sebelum, sesudah in zip(segmen, segmen[1:]):
                self.assertEqual(sebelum["tujuan"], sesudah["asal"])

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
