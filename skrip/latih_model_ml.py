import json
import sys
import time
from datetime import date
from pathlib import Path

import joblib
import numpy as np
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor
from sklearn.ensemble import RandomForestRegressor, VotingRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_absolute_error, mean_squared_error, precision_score, r2_score, recall_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER_PROYEK))

import fitur_model
import mesin_rute

FOLDER_MODEL = FOLDER_PROYEK / "model"
JUMLAH_LIPATAN = 5
JUMLAH_PENGACAKAN = 20
PORSI_UJI_PETAK = 0.25
PERIODE_DISEMBUNYIKAN = ("lunch_hours", "evening_offpeak")
JAM_TERUKUR_KRL = ((5, 9), (16, 20))

KANDIDAT_MODEL = {
    "ridge": {"nama": "Ridge Regression", "jenis": "Linear", "buat": lambda: make_pipeline(StandardScaler(), Ridge(alpha=1.0))},
    "random_forest": {"nama": "Random Forest", "jenis": "Ensemble bagging", "buat": lambda: RandomForestRegressor(n_estimators=120, min_samples_leaf=5, max_features=0.6, n_jobs=-1, random_state=42)},
    "lightgbm": {"nama": "LightGBM (Gradient Boosting)", "jenis": "Ensemble boosting", "buat": lambda: LGBMRegressor(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=20, subsample=0.8, subsample_freq=1, colsample_bytree=0.9, random_state=42, verbose=-1)},
    "xgboost": {"nama": "XGBoost (Gradient Boosting)", "jenis": "Ensemble boosting", "buat": lambda: XGBRegressor(n_estimators=400, learning_rate=0.05, max_depth=6, min_child_weight=5, subsample=0.8, colsample_bytree=0.9, tree_method="hist", n_jobs=-1, random_state=42)},
    "catboost": {"nama": "CatBoost (Gradient Boosting)", "jenis": "Ensemble boosting", "buat": lambda: CatBoostRegressor(iterations=400, learning_rate=0.08, depth=6, loss_function="RMSE", random_seed=42, thread_count=-1, verbose=0, allow_writing_files=False)},
}
ANGGOTA_GABUNGAN = ("lightgbm", "xgboost", "catboost")
MODEL_GABUNGAN = {"nama": "Gabungan 3 model", "jenis": "Rata-rata LightGBM, XGBoost, CatBoost", "buat": lambda: VotingRegressor([(kode, KANDIDAT_MODEL[kode]["buat"]()) for kode in ANGGOTA_GABUNGAN])}
KANDIDAT_KEPADATAN = {**KANDIDAT_MODEL, "gabungan": MODEL_GABUNGAN}


def bulat(nilai, digit=4):
    return round(float(nilai), digit)


def metrik_waktu(faktor_benar, faktor_tebakan, menit_10km):
    waktu_benar = faktor_benar * menit_10km
    waktu_tebakan = np.maximum(1.0, faktor_tebakan) * menit_10km
    return {
        "mae_menit": bulat(mean_absolute_error(waktu_benar, waktu_tebakan), 3),
        "rmse_menit": bulat(np.sqrt(mean_squared_error(waktu_benar, waktu_tebakan)), 3),
        "r2": bulat(r2_score(waktu_benar, waktu_tebakan)),
        "mape_waktu_persen": bulat(np.mean(np.abs(waktu_benar - waktu_tebakan) / waktu_benar) * 100, 2),
        "mae_faktor": bulat(mean_absolute_error(faktor_benar, faktor_tebakan)),
        "r2_faktor": bulat(r2_score(faktor_benar, faktor_tebakan)),
    }


def metrik_kepadatan(nilai_benar, nilai_tebakan):
    kelas_benar = fitur_model.kelas_level(nilai_benar)
    kelas_tebakan = fitur_model.kelas_level(np.clip(nilai_tebakan, 0, mesin_rute.BATAS_KEPADATAN))
    label = list(range(len(fitur_model.nama_level())))
    padat = label[-1]
    return {
        "mae_poin_persen": bulat(mean_absolute_error(nilai_benar, nilai_tebakan) * 100, 2),
        "rmse_poin_persen": bulat(np.sqrt(mean_squared_error(nilai_benar, nilai_tebakan)) * 100, 2),
        "r2": bulat(r2_score(nilai_benar, nilai_tebakan)),
        "akurasi_level": bulat(accuracy_score(kelas_benar, kelas_tebakan)),
        "akurasi_padat": bulat(np.mean((kelas_benar == padat) == (kelas_tebakan == padat))),
        "presisi_makro": bulat(precision_score(kelas_benar, kelas_tebakan, labels=label, average="macro", zero_division=0)),
        "recall_makro": bulat(recall_score(kelas_benar, kelas_tebakan, labels=label, average="macro", zero_division=0)),
        "f1_makro": bulat(f1_score(kelas_benar, kelas_tebakan, labels=label, average="macro", zero_division=0)),
        "matriks_konfusi": confusion_matrix(kelas_benar, kelas_tebakan, labels=label).tolist(),
    }


def latih_dan_ukur(kode, X, y):
    model = KANDIDAT_KEPADATAN[kode]["buat"]()
    mulai = time.perf_counter()
    model.fit(X, y)
    return model, time.perf_counter() - mulai


def mikrodetik_prediksi(model, X):
    mulai = time.perf_counter()
    model.predict(X)
    return round((time.perf_counter() - mulai) / len(X) * 1e6, 2)


def kepentingan_fitur(model, nama_fitur, X, y, jumlah=4000):
    indeks = np.random.default_rng(7).choice(len(X), size=min(jumlah, len(X)), replace=False)
    hasil = permutation_importance(model, X[indeks], y[indeks], scoring="neg_mean_absolute_error", n_repeats=4, random_state=42, n_jobs=1)
    total = max(1e-12, float(np.clip(hasil.importances_mean, 0, None).sum()))
    daftar = [{"fitur": nama, "label": fitur_model.LABEL_FITUR[nama], "kepentingan": bulat(max(0.0, nilai) / total, 4)} for nama, nilai in zip(nama_fitur, hasil.importances_mean)]
    return sorted(daftar, key=lambda item: item["kepentingan"], reverse=True)


def latih_waktu():
    print("\n== Waktu tempuh jalan raya (HERE Traffic, terukur) ==")
    data = fitur_model.data_waktu_nyata()
    X, y, grup, menit = data["X"], data["y"], data["grup"], data["menit_10km"]
    petak = np.array(sorted(set(grup)))
    petak_uji = set(np.random.default_rng(42).choice(petak, size=round(len(petak) * PORSI_UJI_PETAK), replace=False))
    uji = np.array([kode in petak_uji for kode in grup])
    latih = ~uji
    print(f"{latih.sum()} baris latih di {len(petak) - len(petak_uji)} petak, {uji.sum()} baris uji di {len(petak_uji)} petak lain")
    rata_periode = {periode: float(y[latih & (data["periode"] == periode)].mean()) for periode in fitur_model.PERIODE_DIPELAJARI}
    tebakan_periode = np.array([rata_periode[periode] for periode in data["periode"]])
    hasil = [
        {"kode": "rata_rata", "nama": "Baseline rata-rata (dummy)", "jenis": "Baseline", "uji": metrik_waktu(y[uji], np.full(uji.sum(), y[latih].mean()), menit[uji])},
        {"kode": "profil_statis", "nama": "Rata-rata per jam (tanpa ML)", "jenis": "Baseline aturan", "uji": metrik_waktu(y[uji], tebakan_periode[uji], menit[uji])},
    ]
    model_terlatih = {}
    for kode, kandidat in KANDIDAT_MODEL.items():
        skor = []
        for indeks_latih, indeks_validasi in GroupKFold(n_splits=JUMLAH_LIPATAN).split(X[latih], y[latih], grup[latih]):
            model, _ = latih_dan_ukur(kode, X[latih][indeks_latih], y[latih][indeks_latih])
            skor.append(metrik_waktu(y[latih][indeks_validasi], model.predict(X[latih][indeks_validasi]), menit[latih][indeks_validasi])["mae_menit"])
        model, durasi = latih_dan_ukur(kode, X[latih], y[latih])
        model_terlatih[kode] = model
        hasil.append({"kode": kode, "nama": kandidat["nama"], "jenis": kandidat["jenis"], "uji": metrik_waktu(y[uji], model.predict(X[uji]), menit[uji]), "cv": {"rata": bulat(np.mean(skor)), "simpangan": bulat(np.std(skor))}, "detik_latih": round(durasi, 2), "mikrodetik_per_prediksi": mikrodetik_prediksi(model, X[uji])})
        print(f"  {kandidat['nama']:30s} CV {np.mean(skor):.3f} uji {hasil[-1]['uji']}")
    terbaik = min((item for item in hasil if "cv" in item), key=lambda item: item["cv"]["rata"])
    for item in hasil:
        item["terpilih"] = item is terbaik
        item.setdefault("cv", None)
    model = model_terlatih[terbaik["kode"]]
    ukur = lambda topeng, dipakai=model: {"jumlah_sampel": int(topeng.sum()), **metrik_waktu(y[topeng], dipakai.predict(X[topeng]), menit[topeng])}
    sibuk = np.isin(data["periode"], ["morning_peak", "evening_peak"])
    tersembunyi = np.isin(data["periode"], PERIODE_DISEMBUNYIKAN)
    model_jam, _ = latih_dan_ukur(terbaik["kode"], X[latih & ~tersembunyi], y[latih & ~tersembunyi])
    laporan = {
        "model_terpilih": terbaik["nama"], "kode_terpilih": terbaik["kode"], "uji": terbaik["uji"], "perbandingan": hasil,
        "kriteria_pemilihan": f"MAE validasi silang {JUMLAH_LIPATAN} lipatan (dikelompokkan per petak wilayah 2 km) terkecil",
        "ketahanan": {"jam_sibuk": ukur(uji & sibuk), "di_luar_jam_sibuk": ukur(uji & ~sibuk), "jam_belum_dilihat": ukur(uji & tersembunyi, model_jam)},
        "kepentingan_fitur": kepentingan_fitur(model, fitur_model.FITUR_WAKTU, X[uji], y[uji]),
        "jumlah_latih": int(latih.sum()), "jumlah_uji": int(uji.sum()), "petak_latih": len(petak) - len(petak_uji), "petak_uji": len(petak_uji),
    }
    return model, laporan


def bagi_ruas(data, benih):
    return GroupKFold(n_splits=JUMLAH_LIPATAN, shuffle=True, random_state=benih).split(data["X"], data["y"], data["grup"])


def tebak_silang(kode, data, benih):
    X, y = data["X"], data["y"]
    tebakan = np.zeros(len(y))
    for latih, uji in bagi_ruas(data, benih):
        tebakan[uji] = latih_dan_ukur(kode, X[latih], y[latih])[0].predict(X[uji])
    return tebakan


def tebak_ulang(data):
    daftar = joblib.Parallel(n_jobs=4, backend="threading")(joblib.delayed(lambda kode, benih: tebak_silang(kode, data, benih))(kode, benih) for kode in KANDIDAT_MODEL for benih in range(JUMLAH_PENGACAKAN))
    tebakan = {kode: np.array(daftar[nomor * JUMLAH_PENGACAKAN:(nomor + 1) * JUMLAH_PENGACAKAN]) for nomor, kode in enumerate(KANDIDAT_MODEL)}
    tebakan["gabungan"] = np.mean([tebakan[kode] for kode in ANGGOTA_GABUNGAN], axis=0)
    return tebakan


def latih_kepadatan():
    print("\n== Kepadatan KRL (keterisian terukur) ==")
    semua = fitur_model.data_kepadatan_nyata()
    topeng_krl = np.char.startswith(semua["sumber"], "krl")
    data = {nama: isi[topeng_krl] for nama, isi in semua.items()}
    data_bus = {nama: isi[~topeng_krl] for nama, isi in semua.items()}
    X, y, sumber = data["X"], data["y"], data["sumber"]
    y_ulang = np.tile(y, JUMLAH_PENGACAKAN)
    dummy = np.zeros((JUMLAH_PENGACAKAN, len(y)))
    kelas_dummy = np.zeros((JUMLAH_PENGACAKAN, len(y)))
    for benih in range(JUMLAH_PENGACAKAN):
        for latih, uji in bagi_ruas(data, benih):
            dummy[benih, uji] = y[latih].mean()
            kelas_dummy[benih, uji] = np.bincount(fitur_model.kelas_level(y[latih])).argmax()
    hasil = [{"kode": "rata_rata", "nama": "Baseline rata-rata (dummy)", "jenis": "Baseline", "uji": metrik_kepadatan(y_ulang, dummy.ravel())}]
    tebakan = tebak_ulang(data)
    for kode, kandidat in KANDIDAT_KEPADATAN.items():
        model, durasi = latih_dan_ukur(kode, X, y)
        metrik = metrik_kepadatan(y_ulang, tebakan[kode].ravel())
        per_acak = [metrik_kepadatan(y, baris) for baris in tebakan[kode]]
        metrik["akurasi_terendah"], metrik["akurasi_tertinggi"] = (ambil(item["akurasi_level"] for item in per_acak) for ambil in (min, max))
        hasil.append({"kode": kode, "nama": kandidat["nama"], "jenis": kandidat["jenis"], "uji": metrik, "cv": {"rata": metrik["mae_poin_persen"], "simpangan": bulat(np.std([item["mae_poin_persen"] for item in per_acak]), 2)}, "detik_latih": round(durasi, 2), "mikrodetik_per_prediksi": mikrodetik_prediksi(model, X)})
        print(f"  {kandidat['nama']:30s} {({k: v for k, v in metrik.items() if k != 'matriks_konfusi'})}")
    terbaik = min((item for item in hasil if "cv" in item), key=lambda item: item["cv"]["rata"])
    for item in hasil:
        item["terpilih"] = item is terbaik
        item.setdefault("cv", None)
    kode = terbaik["kode"]
    kelas_bus = fitur_model.kelas_level(data_bus["y"])
    lintas_baru = sumber == "krl_nambo"
    model_utama, _ = latih_dan_ukur(kode, X[~lintas_baru], y[~lintas_baru])
    tebakan_utama = tebakan[kode][:, ~lintas_baru].ravel()
    model, _ = latih_dan_ukur(kode, X, y)
    padat = fitur_model.kelas_level(y) == len(fitur_model.nama_level()) - 1
    tebakan_bus = np.array([tebak_silang(kode, data_bus, benih) for benih in range(3)])
    laporan = {
        "model_terpilih": terbaik["nama"], "kode_terpilih": kode, "uji": terbaik["uji"], "perbandingan": hasil,
        "kriteria_pemilihan": f"MAE terkecil dari {JUMLAH_PENGACAKAN} kali validasi silang {JUMLAH_LIPATAN} lipatan. Ruas yang diuji tidak pernah ikut dilatih.",
        "jumlah_pengacakan": JUMLAH_PENGACAKAN,
        "ketahanan": {
            "lintas_utama": {"jumlah_sampel": int((~lintas_baru).sum()), **metrik_kepadatan(np.tile(y[~lintas_baru], JUMLAH_PENGACAKAN), tebakan_utama)},
            "lintas_belum_dilihat": {"jumlah_sampel": int(lintas_baru.sum()), **metrik_kepadatan(y[lintas_baru], model_utama.predict(X[lintas_baru]))},
        },
        "percobaan_bus": {"jumlah_sampel": len(data_bus["y"]), "akurasi_level_ml": metrik_kepadatan(np.tile(data_bus["y"], 3), tebakan_bus.ravel())["akurasi_level"], "akurasi_kelas_terbanyak": bulat(np.bincount(kelas_bus).max() / len(kelas_bus)), "keputusan": "ML tidak lebih baik dari tebakan kelas terbanyak, jadi kepadatan bus memakai rata-rata pengamatan per jam."},
        "akurasi_kelas_terbanyak": bulat(np.mean(kelas_dummy.ravel() == fitur_model.kelas_level(y_ulang))),
        "akurasi_padat_terbanyak": bulat(max(padat.mean(), 1 - padat.mean())),
        "kepentingan_fitur": kepentingan_fitur(model, fitur_model.FITUR_KEPADATAN, X, y),
        "jumlah_latih": len(y), "jumlah_krl": len(y), "jumlah_bus": len(data_bus["y"]),
    }
    return model, laporan


def di_dalam(jam, rentang):
    return any(awal <= jam < akhir for awal, akhir in rentang)


def buat_tabel_prediksi(model_waktu, model_kepadatan):
    simpul = mesin_rute.muat_graf()["simpul"]
    daftar_jam = [indeks * 24 / mesin_rute.JUMLAH_SLOT_PREDIKSI for indeks in range(mesin_rute.JUMLAH_SLOT_PREDIKSI)]
    ruas = fitur_model.muat_ruas_here()
    cadangan = {}
    for profil, saring in (("TJ", lambda v: v < 60), ("TOL", lambda v: v >= 60)):
        terpilih = [data for data in ruas if saring(data["kecepatan"][fitur_model.PERIODE_ACUAN])]
        cadangan[profil] = (float(np.median([data["kecepatan"][fitur_model.PERIODE_ACUAN] for data in terpilih])), float(np.median([data["panjang_m"] for data in terpilih])))
    tabel = {}
    for jalur in fitur_model.daftar_segmen_berarah():
        if fitur_model.segmen_lewat_jalan(jalur):
            per_jam = fitur_model.ubah_ke_per_jam(fitur_model.faktor_prediksi_segmen(jalur, model_waktu, cadangan))
            faktor = [[round(max(1.0, mesin_rute.interpolasi_kurva(deret, jam)), 4) for jam in daftar_jam] for deret in per_jam]
        else:
            faktor = [[1.0] * len(daftar_jam)] * 2
        kepadatan = [[round(mesin_rute.hitung_kepadatan_jalur(jalur, jam, akhir_pekan), 4) for jam in daftar_jam] for akhir_pekan in (False, True)]
        rentang = JAM_TERUKUR_KRL if jalur["moda"] == "KRL" else ()
        masuk = 1.0 if jalur["arah_masuk_kota"] else -1.0
        jarak = (simpul[jalur["asal"]]["jarak_pusat_km"] + simpul[jalur["tujuan"]]["jarak_pusat_km"]) / 2
        indeks = [nomor for nomor, jam in enumerate(daftar_jam) if di_dalam(jam, rentang)]
        if indeks:
            tebakan = model_kepadatan.predict(np.array([fitur_model.vektor_kepadatan(daftar_jam[nomor], masuk, jarak) for nomor in indeks]))
            for nomor, nilai in zip(indeks, tebakan):
                kepadatan[0][nomor] = round(float(np.clip(nilai, 0.0, mesin_rute.BATAS_KEPADATAN)), 4)
        tabel[mesin_rute.kunci_segmen(jalur)] = {"faktor": faktor, "kepadatan": kepadatan}
    return {"jumlah_slot": len(daftar_jam), "kategori_hari": ["hari_kerja", "akhir_pekan"], "segmen": tabel}


def main():
    mulai = time.perf_counter()
    FOLDER_MODEL.mkdir(exist_ok=True)
    model_waktu, laporan_waktu = latih_waktu()
    model_kepadatan, laporan_kepadatan = latih_kepadatan()
    joblib.dump(model_waktu, FOLDER_MODEL / "model_waktu_segmen.pkl")
    joblib.dump(model_kepadatan, FOLDER_MODEL / "model_kepadatan_segmen.pkl")
    tabel = buat_tabel_prediksi(model_waktu, model_kepadatan)
    (FOLDER_MODEL / "prediksi_segmen.json").write_text(json.dumps(tabel, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    nama_fitur = list(dict.fromkeys(fitur_model.FITUR_WAKTU + fitur_model.FITUR_KEPADATAN))
    laporan = {
        "dibuat": date.today().isoformat(),
        "durasi_detik": round(time.perf_counter() - mulai, 1),
        "sumber_data": "Data terukur: kecepatan jalan HERE Traffic di Jakarta (Zenodo 19211072), TomTom Traffic Index Jakarta 2025, keterisian KRL (PTDI-STTD dan JEIIS), dan pengamatan bus TransJakarta (Zenodo 25189233). Kepadatan MRT dan LRT tidak memakai ML, tetapi dihitung dari penumpang MRT per jam 2019–2020 (Jurnal Penelitian STTD) dan pernyataan operator LRT. Rincian di data/nyata/SUMBER.json.",
        "sumber": json.loads((fitur_model.FOLDER_NYATA / "SUMBER.json").read_text(encoding="utf-8"))["dataset"],
        "fitur": [{"kode": nama, "label": fitur_model.LABEL_FITUR[nama]} for nama in nama_fitur],
        "level_kepadatan": [{"label": label, "batas_atas_persen": round(batas * 100) if batas < 2 else None} for batas, label in mesin_rute.BATAS_LEVEL_KEPADATAN],
        "data": {
            "jumlah_segmen_berarah": len(tabel["segmen"]), "ruas_jalan": len(fitur_model.muat_ruas_here()),
            "jumlah_latih": laporan_waktu["jumlah_latih"], "jumlah_uji": laporan_waktu["jumlah_uji"],
            "petak_latih": laporan_waktu["petak_latih"], "petak_uji": laporan_waktu["petak_uji"],
            "jumlah_kepadatan": laporan_kepadatan["jumlah_latih"], "jumlah_krl": laporan_kepadatan["jumlah_krl"], "jumlah_bus": laporan_kepadatan["jumlah_bus"],
        },
        "waktu": laporan_waktu,
        "kepadatan": laporan_kepadatan,
        "berkas": ["model/model_waktu_segmen.pkl", "model/model_kepadatan_segmen.pkl", "model/prediksi_segmen.json"],
    }
    (FOLDER_MODEL / "laporan_ml.json").write_text(json.dumps(laporan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSelesai dalam {laporan['durasi_detik']} detik.")
    print("Waktu:", laporan_waktu["model_terpilih"], laporan_waktu["ketahanan"])
    print("Kepadatan:", laporan_kepadatan["model_terpilih"], laporan_kepadatan["akurasi_kelas_terbanyak"], laporan_kepadatan["ketahanan"])


if __name__ == "__main__":
    main()
