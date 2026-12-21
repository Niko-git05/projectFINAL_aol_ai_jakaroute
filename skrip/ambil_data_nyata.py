import csv
import gzip
import sqlite3
import struct
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

FOLDER_NYATA = Path(__file__).resolve().parent.parent / "data" / "nyata"
ALAMAT_HERE = "https://zenodo.org/api/records/19211072/files/zenodo_traffic_data_v2_20260320.zip/content"
ALAMAT_BUS = "https://zenodo.org/api/records/25189233/files/TransJakarta_Data_Collection_Fixed.csv/content"
PERIODE = ["night", "morning_peak", "morning_offpeak", "lunch_hours", "afternoon_offpeak", "evening_peak", "evening_offpeak", "late_night"]
JUMLAH_PENGAMATAN_MINIMUM = 300


def baca_garis(isi):
    ukuran_amplop = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(isi[3] >> 1) & 7]
    awal = 8 + ukuran_amplop
    urutan = "<" if isi[awal] else ">"
    jenis, jumlah = struct.unpack(urutan + "II", isi[awal + 1:awal + 9])
    if jenis != 2:
        raise ValueError(f"Geometri bukan garis: {jenis}")
    angka = struct.unpack(f"{urutan}{2 * jumlah}d", isi[awal + 9:awal + 9 + 16 * jumlah])
    return list(zip(angka[1::2], angka[0::2]))


def susun_here(folder):
    bentuk, kecepatan = {}, []
    for periode in PERIODE:
        with sqlite3.connect(f"file:{(folder / f'{periode}_jkt.gpkg').as_posix()}?mode=ro", uri=True) as koneksi:
            for garis, ruas, cepat, simpangan, banyak, lancar in koneksi.execute(f'SELECT geom, osm_composite_id, speed_mean, speed_std, speed_count, free_flow_mean FROM "{periode}_jkt" ORDER BY osm_composite_id'):
                if banyak < JUMLAH_PENGAMATAN_MINIMUM or not cepat or not lancar:
                    continue
                bentuk.setdefault(ruas, baca_garis(garis))
                kecepatan.append((ruas, periode, round(cepat * 3.6, 2), round(lancar * 3.6, 2), round((simpangan or 0) * 3.6, 2), banyak))
    nomor = {ruas: urutan for urutan, ruas in enumerate(sorted(bentuk))}
    with gzip.open(FOLDER_NYATA / "here_ruas.csv.gz", "wt", encoding="utf-8", newline="") as berkas:
        penulis = csv.writer(berkas)
        penulis.writerow(["nomor", "ruas_osm", "garis_lat_lng"])
        for ruas, urutan in nomor.items():
            penulis.writerow([urutan, ruas, ";".join(f"{lat:.5f} {lng:.5f}" for lat, lng in bentuk[ruas])])
    with gzip.open(FOLDER_NYATA / "here_kecepatan.csv.gz", "wt", encoding="utf-8", newline="") as berkas:
        penulis = csv.writer(berkas)
        penulis.writerow(["nomor", "periode", "kecepatan_kmj", "kecepatan_lancar_kmj", "simpangan_kmj", "jumlah_pengamatan"])
        for ruas, *angka in kecepatan:
            penulis.writerow([nomor[ruas], *angka])
    print(f"HERE Jakarta: {len(nomor)} ruas jalan, {len(kecepatan)} baris terukur")


def main():
    FOLDER_NYATA.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(ALAMAT_BUS, FOLDER_NYATA / "bus_transjakarta_2026.csv")
    if len(sys.argv) > 1:
        susun_here(Path(sys.argv[1]))
        return
    with tempfile.TemporaryDirectory() as sementara:
        arsip = Path(sementara) / "here.zip"
        urllib.request.urlretrieve(ALAMAT_HERE, arsip)
        with zipfile.ZipFile(arsip) as isi:
            for periode in PERIODE:
                (Path(sementara) / f"{periode}_jkt.gpkg").write_bytes(isi.read(f"zenodo_export/{periode}_jkt.gpkg"))
        susun_here(Path(sementara))


if __name__ == "__main__":
    main()
