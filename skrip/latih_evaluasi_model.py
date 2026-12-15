import json
import sys
import time
from datetime import date
from pathlib import Path

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER_PROYEK))

import evaluasi_model
import mesin_rute

LOKASI_LAPORAN = FOLDER_PROYEK / "model" / "laporan_model.json"


def main():
    waktu_mulai = time.perf_counter()
    laporan = evaluasi_model.jalankan_evaluasi_model()
    print("Menguji optimalitas A* terhadap UCS untuk beberapa w…")
    laporan["uji_optimalitas_w"] = evaluasi_model.uji_optimalitas_w()
    graf = mesin_rute.muat_graf()
    laporan["tanggal_dibuat"] = date.today().isoformat()
    laporan["durasi_detik"] = round(time.perf_counter() - waktu_mulai, 1)
    laporan["jaringan"] = {"jumlah_simpul": len(graf["simpul"]), "jumlah_ruas": len(graf["jalur"]), "jumlah_line": len([kode for kode in graf["line"] if kode != mesin_rute.LINE_JALAN]), "kecepatan_maksimum_kmj": round(graf["kecepatan_maksimum_kmj"], 1)}
    LOKASI_LAPORAN.parent.mkdir(exist_ok=True)
    LOKASI_LAPORAN.write_text(json.dumps(laporan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Ambang keputusan: {laporan['ambang_keputusan_menit']} · uji akurasi {laporan['akurasi']:.4f} · macro F1 {laporan['macro_f1']:.4f}")
    for baris in laporan["perbandingan_model"]:
        print(f"  {baris['nama']:<36} F1 uji {baris['macro_f1']:.3f} · akurasi {baris['akurasi']:.3f} · optimalitas realisasi {baris['rasio_optimalitas_realisasi']:.2f}%")
    print(f"Tersimpan: {LOKASI_LAPORAN} ({laporan['durasi_detik']} detik)")


if __name__ == "__main__":
    main()
