import json
import sys
import time
from datetime import date
from pathlib import Path

import joblib
import numpy as np
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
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
HARI_LATIH = range(0, 70)
HARI_UJI = range(1000, 1030)
JUMLAH_LIPATAN = 5
INDEKS_WAKTU_JADWAL = fitur_model.NAMA_FITUR.index("waktu_jadwal_menit")
JAM_DISEMBUNYIKAN = ((9.0, 11.0), (19.0, 21.0))

KANDIDAT_MODEL = {
    "ridge": {"nama": "Ridge Regression", "jenis": "Linear", "buat": lambda: make_pipeline(StandardScaler(), Ridge(alpha=1.0))},
    "random_forest": {"nama": "Random Forest", "jenis": "Ensemble bagging", "buat": lambda: RandomForestRegressor(n_estimators=120, min_samples_leaf=5, max_features=0.6, n_jobs=-1, random_state=42)},
    "lightgbm": {"nama": "LightGBM (Gradient Boosting)", "jenis": "Ensemble boosting", "buat": lambda: LGBMRegressor(n_estimators=400, learning_rate=0.05, num_leaves=31, min_child_samples=20, subsample=0.8, subsample_freq=1, colsample_bytree=0.9, random_state=42, verbose=-1)},
    "xgboost": {"nama": "XGBoost (Gradient Boosting)", "jenis": "Ensemble boosting", "buat": lambda: XGBRegressor(n_estimators=400, learning_rate=0.05, max_depth=6, min_child_weight=5, subsample=0.8, colsample_bytree=0.9, tree_method="hist", n_jobs=-1, random_state=42)},
    "catboost": {"nama": "CatBoost (Gradient Boosting)", "jenis": "Ensemble boosting", "buat": lambda: CatBoostRegressor(iterations=400, learning_rate=0.08, depth=6, loss_function="RMSE", random_seed=42, thread_count=-1, verbose=0, allow_writing_files=False)},
}


def bulat(nilai, digit=4):
    return round(float(nilai), digit)


def metrik_waktu(faktor_benar, faktor_tebakan, waktu_jadwal):
    waktu_benar = faktor_benar * waktu_jadwal
    waktu_tebakan = np.maximum(1.0, faktor_tebakan) * waktu_jadwal
    return {
        "mae_menit": bulat(mean_absolute_error(waktu_benar, waktu_tebakan), 3),
        "rmse_menit": bulat(np.sqrt(mean_squared_error(waktu_benar, waktu_tebakan)), 3),
        "r2": bulat(r2_score(waktu_benar, waktu_tebakan)),
        "mape_waktu_persen": bulat(np.mean(np.abs(waktu_benar - waktu_tebakan) / waktu_benar) * 100, 2),
        "r2_faktor": bulat(r2_score(faktor_benar, faktor_tebakan)),
    }


def metrik_kepadatan(nilai_benar, nilai_tebakan):
    kelas_benar = fitur_model.kelas_level(nilai_benar)
    kelas_tebakan = fitur_model.kelas_level(np.clip(nilai_tebakan, 0, mesin_rute.BATAS_KEPADATAN))
    label = list(range(len(fitur_model.nama_level())))
    return {
        "mae_poin_persen": bulat(mean_absolute_error(nilai_benar, nilai_tebakan) * 100, 2),
        "rmse_poin_persen": bulat(np.sqrt(mean_squared_error(nilai_benar, nilai_tebakan)) * 100, 2),
        "r2": bulat(r2_score(nilai_benar, nilai_tebakan)),
        "akurasi_level": bulat(accuracy_score(kelas_benar, kelas_tebakan)),
        "presisi_makro": bulat(precision_score(kelas_benar, kelas_tebakan, labels=label, average="macro", zero_division=0)),
        "recall_makro": bulat(recall_score(kelas_benar, kelas_tebakan, labels=label, average="macro", zero_division=0)),
        "f1_makro": bulat(f1_score(kelas_benar, kelas_tebakan, labels=label, average="macro", zero_division=0)),
        "matriks_konfusi": confusion_matrix(kelas_benar, kelas_tebakan, labels=label).tolist(),
    }


def hitung_metrik(target, benar, tebakan, X):
    if target == "faktor":
        return metrik_waktu(benar, tebakan, X[:, INDEKS_WAKTU_JADWAL])
    return metrik_kepadatan(benar, tebakan)


def skor_utama(target, metrik):
    return metrik["mae_menit"] if target == "faktor" else metrik["mae_poin_persen"]


def validasi_silang(target, data):
    X, y, grup = data["X"], data[target], data["hari"]
    hasil = {}
    for kode, kandidat in KANDIDAT_MODEL.items():
        skor = []
        mulai = time.perf_counter()
        for indeks_latih, indeks_validasi in GroupKFold(n_splits=JUMLAH_LIPATAN).split(X, y, grup):
            model = kandidat["buat"]()
            model.fit(X[indeks_latih], y[indeks_latih])
            skor.append(skor_utama(target, hitung_metrik(target, y[indeks_validasi], model.predict(X[indeks_validasi]), X[indeks_validasi])))
        hasil[kode] = {"rata": bulat(np.mean(skor), 4), "simpangan": bulat(np.std(skor), 4), "detik": round(time.perf_counter() - mulai, 1)}
        print(f"  CV {target:9s} {kandidat['nama']:30s} MAE {hasil[kode]['rata']:.4f} ± {hasil[kode]['simpangan']:.4f} ({hasil[kode]['detik']} dtk)")
    return hasil


def uji_semua_model(target, latih, uji):
    hasil = []
    dummy = DummyRegressor().fit(latih["X"], latih[target])
    hasil.append({"kode": "rata_rata", "nama": "Baseline rata-rata (dummy)", "jenis": "Baseline", "uji": hitung_metrik(target, uji[target], dummy.predict(uji["X"]), uji["X"])})
    hasil.append({"kode": "profil_statis", "nama": "Profil jam sibuk tetap (tanpa ML)", "jenis": "Baseline aturan", "uji": hitung_metrik(target, uji[target], uji[f"{target}_profil"], uji["X"])})
    model_terlatih = {}
    for kode, kandidat in KANDIDAT_MODEL.items():
        model = kandidat["buat"]()
        mulai = time.perf_counter()
        model.fit(latih["X"], latih[target])
        durasi_latih = time.perf_counter() - mulai
        mulai = time.perf_counter()
        tebakan = model.predict(uji["X"])
        durasi_prediksi = (time.perf_counter() - mulai) / len(uji["X"]) * 1e6
        model_terlatih[kode] = model
        hasil.append({"kode": kode, "nama": kandidat["nama"], "jenis": kandidat["jenis"], "uji": hitung_metrik(target, uji[target], tebakan, uji["X"]), "detik_latih": round(durasi_latih, 2), "mikrodetik_per_prediksi": round(durasi_prediksi, 2)})
    return hasil, model_terlatih


def metrik_per_kategori(target, model, uji):
    hasil = {}
    for nama, topeng in (("hari_kerja", ~uji["akhir_pekan"]), ("akhir_pekan", uji["akhir_pekan"])):
        hasil[nama] = {"jumlah_sampel": int(topeng.sum()), **hitung_metrik(target, uji[target][topeng], model.predict(uji["X"][topeng]), uji["X"][topeng])}
    return hasil


def di_jam_tersembunyi(jam):
    return any(awal <= jam < akhir for awal, akhir in JAM_DISEMBUNYIKAN)


def uji_jam_belum_dilihat(target, kode_model, latih, uji):
    indeks_jam = fitur_model.NAMA_FITUR.index("jam_keberangkatan")
    topeng_latih = np.array([not di_jam_tersembunyi(jam) for jam in latih["X"][:, indeks_jam]])
    topeng_uji = np.array([di_jam_tersembunyi(jam) for jam in uji["X"][:, indeks_jam]])
    model = KANDIDAT_MODEL[kode_model]["buat"]()
    model.fit(latih["X"][topeng_latih], latih[target][topeng_latih])
    return {
        "jam_disembunyikan": [f"{int(awal):02d}:00–{int(akhir):02d}:00" for awal, akhir in JAM_DISEMBUNYIKAN],
        "jumlah_sampel_uji": int(topeng_uji.sum()),
        **hitung_metrik(target, uji[target][topeng_uji], model.predict(uji["X"][topeng_uji]), uji["X"][topeng_uji]),
    }


def kepentingan_fitur(model, target, uji, jumlah=6000):
    pengacak = np.random.default_rng(7)
    indeks = pengacak.choice(len(uji["X"]), size=min(jumlah, len(uji["X"])), replace=False)
    hasil = permutation_importance(model, uji["X"][indeks], uji[target][indeks], scoring="neg_mean_absolute_error", n_repeats=4, random_state=42, n_jobs=1)
    total = max(1e-12, float(np.clip(hasil.importances_mean, 0, None).sum()))
    daftar = [
        {"fitur": nama, "label": fitur_model.LABEL_FITUR[nama], "kepentingan": bulat(max(0.0, nilai) / total, 4)}
        for nama, nilai in zip(fitur_model.NAMA_FITUR, hasil.importances_mean)
    ]
    return sorted(daftar, key=lambda item: item["kepentingan"], reverse=True)


def buat_tabel_prediksi(model_faktor, model_kepadatan):
    segmen = fitur_model.daftar_segmen_berarah()
    daftar_jam = [indeks * 24 / mesin_rute.JUMLAH_SLOT_PREDIKSI for indeks in range(mesin_rute.JUMLAH_SLOT_PREDIKSI)]
    baris = []
    for jalur in segmen:
        for akhir_pekan in (False, True):
            for jam in daftar_jam:
                baris.append(fitur_model.vektor_fitur(jalur, jam, akhir_pekan))
    X = np.array(baris, dtype=float)
    faktor = np.maximum(1.0, model_faktor.predict(X))
    kepadatan = np.clip(model_kepadatan.predict(X), 0.0, mesin_rute.BATAS_KEPADATAN)
    tabel = {}
    langkah = len(daftar_jam)
    for nomor, jalur in enumerate(segmen):
        awal = nomor * 2 * langkah
        tabel[mesin_rute.kunci_segmen(jalur)] = {
            "faktor": [[round(float(nilai), 4) for nilai in faktor[awal + hari * langkah: awal + (hari + 1) * langkah]] for hari in (0, 1)],
            "kepadatan": [[round(float(nilai), 4) for nilai in kepadatan[awal + hari * langkah: awal + (hari + 1) * langkah]] for hari in (0, 1)],
        }
    return {"jumlah_slot": langkah, "kategori_hari": ["hari_kerja", "akhir_pekan"], "segmen": tabel}


def latih_target(target, latih, uji):
    print(f"\n== Target: {target} ==")
    cv = validasi_silang(target, latih)
    kode_terbaik = min(cv, key=lambda kode: cv[kode]["rata"])
    hasil_uji, model_terlatih = uji_semua_model(target, latih, uji)
    for item in hasil_uji:
        item["cv"] = cv.get(item["kode"])
        item["terpilih"] = item["kode"] == kode_terbaik
    model = model_terlatih[kode_terbaik]
    terpilih = next(item for item in hasil_uji if item["terpilih"])
    print(f"  Terpilih: {terpilih['nama']} → uji {terpilih['uji']}")
    return model, {
        "model_terpilih": terpilih["nama"],
        "kode_terpilih": kode_terbaik,
        "kriteria_pemilihan": f"MAE validasi silang {JUMLAH_LIPATAN}-lipatan (dikelompokkan per hari) terkecil",
        "uji": terpilih["uji"],
        "perbandingan": hasil_uji,
        "per_kategori_hari": metrik_per_kategori(target, model, uji),
        "uji_jam_belum_dilihat": uji_jam_belum_dilihat(target, kode_terbaik, latih, uji),
        "kepentingan_fitur": kepentingan_fitur(model, target, uji),
    }


def main():
    mulai = time.perf_counter()
    FOLDER_MODEL.mkdir(exist_ok=True)
    mesin_rute.aktifkan_prediksi_ml(False)
    print("Membangkitkan data observasi segmen dari simulator harian…")
    latih = fitur_model.bangkitkan_data(HARI_LATIH)
    uji = fitur_model.bangkitkan_data(HARI_UJI)
    print(f"Data latih {len(latih['X'])} baris ({len(HARI_LATIH)} hari), data uji {len(uji['X'])} baris ({len(HARI_UJI)} hari berbeda)")
    model_faktor, laporan_waktu = latih_target("faktor", latih, uji)
    model_kepadatan, laporan_kepadatan = latih_target("kepadatan", latih, uji)
    kelas_rata = fitur_model.kelas_level(uji["kepadatan_profil"])
    kelas_ml = fitur_model.kelas_level(np.clip(model_kepadatan.predict(uji["X"]), 0, mesin_rute.BATAS_KEPADATAN))
    laporan_kepadatan["akurasi_vs_kondisi_rata_rata"] = bulat(accuracy_score(kelas_rata, kelas_ml))
    laporan_kepadatan["batas_atas_derau"] = metrik_kepadatan(uji["kepadatan"], uji["kepadatan_profil"])["akurasi_level"]
    joblib.dump(model_faktor, FOLDER_MODEL / "model_waktu_segmen.pkl")
    joblib.dump(model_kepadatan, FOLDER_MODEL / "model_kepadatan_segmen.pkl")
    tabel = buat_tabel_prediksi(model_faktor, model_kepadatan)
    (FOLDER_MODEL / "prediksi_segmen.json").write_text(json.dumps(tabel, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    laporan = {
        "dibuat": date.today().isoformat(),
        "durasi_detik": round(time.perf_counter() - mulai, 1),
        "sumber_data": "Simulator perjalanan JakaRoute: profil jam sibuk per moda × variasi harian acak (kemacetan lognormal, gangguan layanan, kepadatan per lin) × variasi per perjalanan. Bukan data tap-in atau GPS nyata.",
        "fitur": [{"kode": nama, "label": fitur_model.LABEL_FITUR[nama]} for nama in fitur_model.NAMA_FITUR],
        "level_kepadatan": [{"label": label, "batas_atas_persen": round(batas * 100) if batas < 2 else None} for batas, label in mesin_rute.BATAS_LEVEL_KEPADATAN],
        "data": {
            "jumlah_segmen_berarah": len(fitur_model.daftar_segmen_berarah()),
            "jumlah_latih": int(len(latih["X"])),
            "jumlah_uji": int(len(uji["X"])),
            "hari_latih": len(HARI_LATIH),
            "hari_uji": len(HARI_UJI),
            "pembagian": "Latih dan uji memakai hari simulasi yang berbeda (tidak ada hari yang sama), validasi silang dikelompokkan per hari.",
        },
        "waktu": laporan_waktu,
        "kepadatan": laporan_kepadatan,
        "berkas": ["model/model_waktu_segmen.pkl", "model/model_kepadatan_segmen.pkl", "model/prediksi_segmen.json"],
    }
    (FOLDER_MODEL / "laporan_ml.json").write_text(json.dumps(laporan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSelesai dalam {laporan['durasi_detik']} detik.")
    print(f"Waktu tempuh  : {laporan_waktu['model_terpilih']} · MAE {laporan_waktu['uji']['mae_menit']} menit · MAPE {laporan_waktu['uji']['mape_waktu_persen']}% · R² {laporan_waktu['uji']['r2']}")
    print(f"Kepadatan     : {laporan_kepadatan['model_terpilih']} · akurasi level {laporan_kepadatan['uji']['akurasi_level']:.4f} · F1 makro {laporan_kepadatan['uji']['f1_makro']:.4f} · R² {laporan_kepadatan['uji']['r2']}")
    print(f"Akurasi vs kondisi rata-rata: {laporan_kepadatan['akurasi_vs_kondisi_rata_rata']:.4f} · batas atas (derau harian): {laporan_kepadatan['batas_atas_derau']:.4f}")


if __name__ == "__main__":
    main()
