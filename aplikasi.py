import csv
import hashlib
import io
import mimetypes
import os
import re
from functools import lru_cache
from pathlib import Path

from flask import Flask, Response, jsonify, redirect, render_template, request, url_for

import kalender
import lalu_lintas_live
import mesin_rute
import pencarian_lokasi
import rute_jalan

FOLDER_PROYEK = Path(__file__).resolve().parent
mimetypes.add_type("application/manifest+json", ".webmanifest")

aplikasi = Flask(__name__)
aplikasi.json.ensure_ascii = False
aplikasi.json.sort_keys = False

KOLOM_CSV_EVALUASI = [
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

NAMA_HARI = kalender.NAMA_HARI


@lru_cache(maxsize=256)
def sidik_berkas(lokasi, waktu_ubah, ukuran):
    return hashlib.sha1(Path(lokasi).read_bytes()).hexdigest()[:10]


def alamat_statis(nama_file):
    lokasi = FOLDER_PROYEK / "static" / nama_file
    if not lokasi.exists():
        return url_for("static", filename=nama_file)
    info = lokasi.stat()
    return url_for("static", filename=nama_file, v=sidik_berkas(str(lokasi), info.st_mtime_ns, info.st_size))


def format_angka(nilai, desimal=2):
    if nilai is None:
        return "-"
    teks = f"{float(nilai):,.{desimal}f}"
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


aplikasi.jinja_env.filters["angka"] = format_angka


@aplikasi.context_processor
def sisipkan_pembantu_template():
    return {"alamat_statis": alamat_statis}


@aplikasi.after_request
def tambah_header_keamanan(respons):
    respons.headers["X-Content-Type-Options"] = "nosniff"
    respons.headers["X-Frame-Options"] = "SAMEORIGIN"
    respons.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return respons


def respons_error(pesan, status=400):
    return jsonify({"pesan_error": pesan}), status


def ambil_json_permintaan():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValueError("Body permintaan harus berupa JSON objek")
    return data


def baca_bilangan(data, kunci, bawaan=None):
    nilai = data.get(kunci, bawaan)
    if nilai is None:
        raise ValueError(f"'{kunci}' wajib diisi")
    try:
        return float(nilai)
    except (TypeError, ValueError):
        raise ValueError(f"'{kunci}' harus berupa angka")


def baca_jam(data):
    nilai = data.get("jam")
    if isinstance(nilai, str) and ":" in nilai:
        cocok = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", nilai.strip())
        if not cocok:
            raise ValueError("'jam' harus berformat JJ:MM, contoh 10:22")
        return int(cocok[1]) + int(cocok[2]) / 60
    return baca_bilangan(data, "jam")


def baca_boolean(data, kunci):
    nilai = data.get(kunci, False)
    if isinstance(nilai, str):
        return nilai.strip().lower() in ("1", "true", "ya", "on")
    return bool(nilai)


def hari_ini_wib():
    return lalu_lintas_live.waktu_sekarang_wib().date()


def baca_akhir_pekan(data):
    if data.get("tanggal"):
        return kalender.pola_akhir_pekan(kalender.baca_tanggal(data["tanggal"], hari_ini_wib()))
    kategori = str(data.get("kategori_hari", "")).strip().lower()
    if kategori in NAMA_HARI:
        return NAMA_HARI.index(kategori) >= 5
    if kategori:
        if kategori not in ("hari_kerja", "akhir_pekan"):
            raise ValueError("'kategori_hari' harus nama hari (senin–minggu), 'hari_kerja', atau 'akhir_pekan'")
        return kategori == "akhir_pekan"
    return baca_boolean(data, "akhir_pekan")


def baca_daftar_kode(data, kunci):
    nilai = data.get(kunci, [])
    if nilai is None:
        return []
    if not isinstance(nilai, list):
        raise ValueError(f"'{kunci}' harus berupa daftar kode simpul")
    return [str(kode) for kode in nilai if str(kode).strip()]


@lru_cache(maxsize=1)
def ambil_evaluasi_tersimpan():
    return mesin_rute.jalankan_evaluasi()


@aplikasi.route("/")
def tampilkan_perencana():
    return render_template("beranda.html", status_live=lalu_lintas_live.status_live(), daftar_tanggal=kalender.daftar_tanggal(hari_ini_wib()))


@aplikasi.route("/multi-tujuan")
def alihkan_multi_tujuan():
    return redirect(url_for("tampilkan_perencana", **request.args), code=301)


@aplikasi.route("/evaluasi")
def tampilkan_evaluasi():
    akurasi = (mesin_rute.muat_laporan_model() or {}).get("evaluasi_uji", {}).get("akurasi")
    return render_template(
        "evaluasi.html",
        jumlah_skenario=len(mesin_rute.SKENARIO_EVALUASI),
        akurasi_keputusan=None if akurasi is None else akurasi * 100,
    )


def ringkas_perbandingan_ml(laporan_ml):
    if not laporan_ml:
        return None
    waktu_per_kode = {model["kode"]: model for model in laporan_ml["waktu"]["perbandingan"]}
    baris = []
    for model in laporan_ml["kepadatan"]["perbandingan"]:
        model_waktu = waktu_per_kode.get(model["kode"], {})
        baris.append({
            "kode": model["kode"],
            "nama": model["nama"].replace(" (Gradient Boosting)", "").replace("Baseline rata-rata", "Tebakan rata-rata"),
            "jenis": model.get("jenis", ""),
            "ml": "detik_latih" in model,
            "terpilih": model.get("terpilih", False),
            "terpilih_waktu": model_waktu.get("terpilih", False),
            "akurasi": model["uji"]["akurasi_level"] * 100,
            "f1": model["uji"]["f1_makro"],
            "mae_waktu": model_waktu.get("uji", {}).get("mae_menit"),
            "r2_waktu": model_waktu.get("uji", {}).get("r2"),
            "detik_latih": model.get("detik_latih", 0) + model_waktu.get("detik_latih", 0) if "detik_latih" in model else None,
            "mikrodetik_prediksi": model.get("mikrodetik_per_prediksi"),
        })
    model_ml = [item for item in baris if item["ml"]]
    terbaik = {
        "akurasi": max(item["akurasi"] for item in model_ml),
        "f1": max(item["f1"] for item in model_ml),
        "mae_waktu": min(item["mae_waktu"] for item in model_ml if item["mae_waktu"] is not None),
        "r2_waktu": max(item["r2_waktu"] for item in model_ml if item["r2_waktu"] is not None),
        "detik_latih": min(item["detik_latih"] for item in model_ml),
        "mikrodetik_prediksi": min(item["mikrodetik_prediksi"] for item in model_ml),
    }
    baris.sort(key=lambda item: not (item["terpilih"] or item["terpilih_waktu"]))
    padat = next(item for item in model_ml if item["terpilih"])
    waktu = next(item for item in model_ml if item["terpilih_waktu"])
    dummy = next(item for item in baris if not item["ml"])
    kesimpulan = f"{waktu['nama']} dipakai untuk waktu tempuh karena galat validasi silangnya paling kecil. Pada wilayah yang belum pernah dilihat, perkiraannya meleset rata-rata {format_angka(waktu['mae_waktu'], 2)} menit tiap 10 km, sedangkan tebakan rata-rata meleset {format_angka(dummy['mae_waktu'], 2)} menit."
    kesimpulan += f" {padat['nama']} dipakai untuk kepadatan KRL dengan alasan yang sama. Angkanya adalah rata-rata dari tiga model sekaligus. Level yang ditebak benar {format_angka(padat['akurasi'], 1)}%, sedangkan selalu menebak level terbanyak hanya benar {format_angka(laporan_ml['kepadatan']['akurasi_kelas_terbanyak'] * 100, 1)}%."
    return {"baris": baris, "terbaik": terbaik, "kesimpulan": kesimpulan, "terpilih": " dan ".join(dict.fromkeys((waktu["nama"], padat["nama"])))}


def ringkas_akurasi():
    laporan, laporan_ml = mesin_rute.muat_laporan_model(), mesin_rute.muat_laporan_ml()
    if not laporan:
        return None
    return {
        "saran": round(laporan["evaluasi_uji"]["akurasi"] * 100),
        "jumlah_uji": laporan["evaluasi_uji"]["jumlah_data"],
        "kepadatan": round(laporan_ml["kepadatan"]["uji"]["akurasi_level"] * 100) if laporan_ml else None,
    }


@aplikasi.route("/tentang")
def tampilkan_tentang():
    return render_template("tentang.html", akurasi=ringkas_akurasi())


@aplikasi.route("/rincian-ai")
def tampilkan_rincian_ai():
    graf = mesin_rute.muat_graf()
    laporan_ml = mesin_rute.muat_laporan_ml()
    return render_template(
        "rincian_ai.html",
        laporan=mesin_rute.muat_laporan_model(),
        laporan_ml=laporan_ml,
        perbandingan_ml=ringkas_perbandingan_ml(laporan_ml),
        jumlah_simpul=len(graf["simpul"]),
        jumlah_jalur=len(graf["jalur"]),
        jumlah_line=len([kode for kode in graf["line"] if kode != mesin_rute.LINE_JALAN]),
        jumlah_wilayah=len({simpul.get("wilayah") for simpul in graf["simpul"].values() if simpul.get("wilayah")}),
    )


@aplikasi.route("/tentang-ai")
def alihkan_tentang_lama():
    return redirect(url_for("tampilkan_tentang"), code=301)


@aplikasi.route("/api/laporan-ml")
def api_laporan_ml():
    laporan = mesin_rute.muat_laporan_ml()
    if not laporan:
        return respons_error("Model ML belum dilatih. Jalankan python skrip/latih_model_ml.py", 404)
    return jsonify(laporan)


@aplikasi.route("/api/laporan-model")
def api_laporan_model():
    laporan = mesin_rute.muat_laporan_model()
    if not laporan:
        return respons_error("Laporan model belum dibuat. Jalankan python skrip/latih_evaluasi_model.py", 404)
    return jsonify(laporan)


@aplikasi.route("/api/jaringan")
def api_jaringan():
    return jsonify(mesin_rute.ambil_data_jaringan())


@aplikasi.route("/api/kepadatan")
def api_kepadatan():
    try:
        jam = baca_jam(request.args)
        return jsonify(mesin_rute.ambil_kepadatan_jaringan(jam, baca_akhir_pekan(request.args)))
    except ValueError as galat:
        return respons_error(str(galat))


def hari_sesuai_hari_ini(data):
    if data.get("tanggal"):
        return kalender.baca_tanggal(data["tanggal"], hari_ini_wib()) == hari_ini_wib()
    hari = str(data.get("kategori_hari", "")).strip().lower()
    return hari not in NAMA_HARI or NAMA_HARI.index(hari) == lalu_lintas_live.waktu_sekarang_wib().weekday()


def baca_waktu_berangkat(data):
    if baca_boolean(data, "berangkat_sekarang"):
        return lalu_lintas_live.jam_sekarang_wib(), lalu_lintas_live.akhir_pekan_sekarang(), True
    jam = baca_jam(data)
    akhir_pekan = baca_akhir_pekan(data)
    return jam, akhir_pekan, hari_sesuai_hari_ini(data) and lalu_lintas_live.berangkat_sekarang(jam, akhir_pekan)


def data_live_untuk(sekarang):
    if not sekarang or not lalu_lintas_live.tersedia():
        return None
    return lalu_lintas_live.muat_data_live()


@aplikasi.route("/api/rute", methods=["POST"])
def api_rute():
    try:
        data = ambil_json_permintaan()
        jam, akhir_pekan, sekarang = baca_waktu_berangkat(data)
        asal, tujuan, singgah = str(data.get("asal", "")), str(data.get("tujuan", "")), baca_daftar_kode(data, "singgah")
        if len(singgah) > mesin_rute.BATAS_TITIK_SINGGAH:
            raise ValueError(f"Maksimal {mesin_rute.BATAS_TITIK_SINGGAH} tujuan tambahan")
        jarak_jalan = rute_jalan.muat_jarak_jalan([asal, *singgah, tujuan])
        with mesin_rute.pakai_lalu_lintas_live(data_live_untuk(sekarang)), mesin_rute.pakai_jarak_jalan(jarak_jalan), mesin_rute.pakai_jadwal():
            hasil = mesin_rute.rencanakan_perjalanan(
                asal=asal,
                tujuan=tujuan,
                jam=jam,
                singgah=singgah,
                prioritas=str(data.get("prioritas", "seimbang")),
                ramah_disabilitas=baca_boolean(data, "ramah_disabilitas"),
                akhir_pekan=akhir_pekan,
                atur_urutan=baca_boolean(data, "atur_urutan"),
                bobot_heuristik=baca_bilangan(data, "bobot_heuristik", 1.0),
            )
        rute_jalan.pasang_garis_tersimpan(hasil)
        hasil["waktu_berangkat"] = {"jam": jam, "jam_teks": mesin_rute.format_jam(jam), "sekarang": sekarang, "akhir_pekan": akhir_pekan}
        hasil["status_live"] = lalu_lintas_live.status_live()
        return jsonify(hasil)
    except ValueError as galat:
        return respons_error(str(galat))


@aplikasi.route("/api/lokasi")
def api_lokasi():
    return jsonify({"lokasi": pencarian_lokasi.daftar_tempat_populer(), "kategori": pencarian_lokasi.NAMA_KATEGORI})


@aplikasi.route("/api/cari-lokasi")
def api_cari_lokasi():
    teks = str(request.args.get("q", "")).strip()[:100]
    if not teks:
        return respons_error("'q' wajib diisi")
    return jsonify(pencarian_lokasi.cari_lokasi(teks, pakai_osm=request.args.get("osm", "1") != "0"))


@aplikasi.route("/api/garis-jalan")
def api_garis_jalan():
    try:
        garis = rute_jalan.garis_untuk_permintaan(request.args.get("asal"), request.args.get("tujuan"), str(request.args.get("moda", "")).upper())
    except ValueError as galat:
        return respons_error(str(galat))
    return jsonify({"koordinat": garis["koordinat"] if garis else None, "coba_lagi": garis is None})


@aplikasi.route("/api/cek-titik")
def api_cek_titik():
    try:
        lat, lng = float(request.args.get("lat", "")), float(request.args.get("lng", ""))
    except ValueError:
        return respons_error("'lat' dan 'lng' wajib berupa angka")
    return jsonify(rute_jalan.cek_titik(lat, lng))


@aplikasi.route("/api/status-live")
def api_status_live():
    return jsonify({**lalu_lintas_live.status_live(), "jam_sekarang": mesin_rute.format_jam(lalu_lintas_live.jam_sekarang_wib()), "akhir_pekan": lalu_lintas_live.akhir_pekan_sekarang()})


@aplikasi.route("/api/multi-tujuan", methods=["POST"])
def api_multi_tujuan():
    try:
        data = ambil_json_permintaan()
        hasil = mesin_rute.optimasi_multi_tujuan(
            asal=str(data.get("asal", "")),
            daftar_singgah=baca_daftar_kode(data, "singgah"),
            jam=baca_jam(data),
            prioritas=str(data.get("prioritas", "seimbang")),
            ramah_disabilitas=baca_boolean(data, "ramah_disabilitas"),
            kembali_ke_asal=baca_boolean(data, "kembali_ke_asal"),
            akhir_pekan=baca_akhir_pekan(data),
            tujuan=str(data["tujuan"]) if data.get("tujuan") else None,
        )
        return jsonify(hasil)
    except ValueError as galat:
        return respons_error(str(galat))


@aplikasi.route("/api/evaluasi")
def api_evaluasi():
    evaluasi = ambil_evaluasi_tersimpan()
    return jsonify({
        **evaluasi,
        "kpi": mesin_rute.ringkas_kpi_evaluasi(evaluasi),
        "daftar_skenario": mesin_rute.SKENARIO_EVALUASI,
    })


@aplikasi.route("/api/evaluasi.csv")
def api_evaluasi_csv():
    penampung = io.StringIO()
    penulis = csv.DictWriter(penampung, fieldnames=KOLOM_CSV_EVALUASI, extrasaction="ignore")
    penulis.writeheader()
    for baris in ambil_evaluasi_tersimpan()["skenario"]:
        penulis.writerow(baris)
    return Response(
        "﻿" + penampung.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=evaluasi_skenario_jakaroute.csv"},
    )


if __name__ == "__main__":
    aplikasi.run(
        host="127.0.0.1",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG") == "1",
    )
