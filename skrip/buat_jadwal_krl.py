import argparse
import json
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import jadwal
import mesin_rute

ALAMAT_API = "https://api.comuline.com/v1"
LOKASI_HASIL = mesin_rute.FOLDER_DATA / "jadwal_krl.json"
LIN_DIPAKAI = ("BOGOR", "CIKARANG", "RANGKASBITUNG", "TANGERANG", "TANJUNGPRIUK")
PENANDA_TANPA_PENUMPANG = "TIDAK ANGKUT"
NAMA_BERBEDA = {"universitas_indonesia": "UI", "universitas_pancasila": "UP"}
STASIUN_LUAR_PETA = {"CKY": ("KRL_RANGKAS", "tigaraksa", 5.0)}
AWAL_HARI_MENIT = 180
MENIT_SEHARI = 1440
BATAS_STASIUN_TERLEWAT = 5
BATAS_PENGALI_WAKTU = 4.0
BATAS_TAMBAHAN_WAKTU = 20


def unduh_json(alamat):
    permintaan = urllib.request.Request(alamat, headers={"User-Agent": "Mozilla/5.0"})
    for percobaan in range(3):
        try:
            with urllib.request.urlopen(permintaan, timeout=60) as respons:
                return json.load(respons)["data"]
        except OSError:
            if percobaan == 2:
                raise
            time.sleep(2)


def muat_data_mentah(folder):
    folder.mkdir(parents=True, exist_ok=True)
    berkas_stasiun = folder / "_stasiun.json"
    if not berkas_stasiun.exists():
        berkas_stasiun.write_text(json.dumps(unduh_json(f"{ALAMAT_API}/station")), encoding="utf-8")
    stasiun = json.loads(berkas_stasiun.read_text(encoding="utf-8"))
    data = {}
    for item in stasiun:
        berkas = folder / f"{item['id']}.json"
        if not berkas.exists():
            berkas.write_text(json.dumps(unduh_json(f"{ALAMAT_API}/schedule/{item['id']}")), encoding="utf-8")
            time.sleep(0.3)
        data[item["id"]] = json.loads(berkas.read_text(encoding="utf-8"))
    return stasiun, data


def sederhanakan_nama(teks):
    return re.sub(r"[^a-z]", "", re.sub(r"\(.*?\)|stasiun|krl", "", teks.lower()))


def cocokkan_stasiun(daftar_stasiun):
    kode_api = {sederhanakan_nama(item["name"]): item["id"] for item in daftar_stasiun}
    hasil = {}
    for kode, simpul in mesin_rute.muat_graf_dasar()["simpul"].items():
        if simpul["moda"] != "KRL":
            continue
        api = NAMA_BERBEDA.get(kode) or kode_api.get(sederhanakan_nama(simpul["nama"]))
        if api:
            hasil[api] = kode
    return hasil


def menit_wib(teks):
    menit = (int(teks[11:13]) + 7) * 60 + int(teks[14:16])
    return (menit - AWAL_HARI_MENIT) % MENIT_SEHARI + AWAL_HARI_MENIT


def kumpulkan_kereta(data, peta_stasiun):
    tanggal = {kode: max(baris["updated_at"][:10] for baris in isi) for kode, isi in data.items() if isi}
    versi = max(tanggal[kode] for kode in tanggal if kode in peta_stasiun)
    kereta = defaultdict(lambda: {"henti": {}, "asal": None, "akhir": None})
    for kode, isi in data.items():
        if tanggal.get(kode) != versi or kode not in peta_stasiun and kode not in STASIUN_LUAR_PETA:
            continue
        for baris in isi:
            lin = baris["line"].replace("COMMUTER LINE ", "").strip()
            if baris["updated_at"][:10] != versi or PENANDA_TANPA_PENUMPANG in baris["line"] or lin not in LIN_DIPAKAI:
                continue
            item = kereta[baris["train_id"]]
            item["henti"][kode] = menit_wib(baris["departs_at"])
            item["asal"] = baris["station_origin_id"]
            item["akhir"] = (baris["station_destination_id"], menit_wib(baris["arrives_at"]))
    terpakai = {peta_stasiun[kode] for kode, nilai in tanggal.items() if nilai == versi and kode in peta_stasiun}
    return kereta, versi, terpakai


def susun_lintasan():
    lintasan = {}
    for line, urutan in jadwal.susun_urutan_line().items():
        if line.startswith("KRL"):
            lintasan[line] = {"posisi": dict(urutan["posisi"]), "menit": dict(urutan["menit"])}
    for api, (line, tetangga, menit) in STASIUN_LUAR_PETA.items():
        data = lintasan[line]
        arah = 1 if data["posisi"][tetangga] > 0 else -1
        data["posisi"][api] = data["posisi"][tetangga] + arah
        data["menit"][api] = data["menit"][tetangga] + arah * menit
    return lintasan


def pilih_line(lintasan, asal, tujuan):
    calon = [(abs(data["posisi"][asal] - data["posisi"][tujuan]), line) for line, data in lintasan.items() if asal in data["posisi"] and tujuan in data["posisi"]]
    if not calon or min(calon)[0] > BATAS_STASIUN_TERLEWAT:
        return None
    return min(calon)[1]


def susun_ruas(kereta, lintasan, peta_stasiun, stasiun_terpakai):
    def kode_lokal(api):
        return peta_stasiun.get(api, api if api in STASIUN_LUAR_PETA else None)

    urutan = sorted(((menit, kode_lokal(api)) for api, menit in kereta["henti"].items()))
    akhir = kode_lokal(kereta["akhir"][0])
    menit_akhir = kereta["akhir"][1]
    if akhir and urutan and menit_akhir > urutan[-1][0]:
        urutan.append((menit_akhir, akhir))
    ruas = []
    ditolak = 0
    for (menit_a, kode_a), (menit_b, kode_b) in zip(urutan, urutan[1:]):
        line = pilih_line(lintasan, kode_a, kode_b)
        if not line or kode_a == kode_b:
            ditolak += 1
            continue
        data = lintasan[line]
        arah = 1 if data["posisi"][kode_b] > data["posisi"][kode_a] else -1
        dasar = abs(data["menit"][kode_b] - data["menit"][kode_a])
        if menit_b <= menit_a or menit_b - menit_a > dasar * BATAS_PENGALI_WAKTU + BATAS_TAMBAHAN_WAKTU:
            ditolak += 1
            continue
        if ruas and ruas[-1]["line"] == line and ruas[-1]["arah"] == arah and ruas[-1]["henti"][-1][1] == kode_a:
            ruas[-1]["henti"].append((menit_b, kode_b))
        else:
            ruas.append({"line": line, "arah": arah, "henti": [(menit_a, kode_a), (menit_b, kode_b)]})
    asal = kode_lokal(kereta["asal"])
    if ruas and asal and asal not in stasiun_terpakai:
        pertama = ruas[0]
        data = lintasan[pertama["line"]]
        menit, kode = pertama["henti"][0]
        if asal in data["posisi"] and (data["posisi"][kode] - data["posisi"][asal]) * pertama["arah"] > 0:
            pertama["henti"].insert(0, (menit - abs(data["menit"][kode] - data["menit"][asal]), asal))
    return ruas, ditolak


def isi_stasiun_kosong(ruas, lintasan, stasiun_terpakai):
    data = lintasan[ruas["line"]]
    kode_posisi = {posisi: kode for kode, posisi in data["posisi"].items()}
    hasil = [ruas["henti"][0]]
    for (menit_a, kode_a), (menit_b, kode_b) in zip(ruas["henti"], ruas["henti"][1:]):
        rentang = data["menit"][kode_b] - data["menit"][kode_a]
        for posisi in range(data["posisi"][kode_a] + ruas["arah"], data["posisi"][kode_b], ruas["arah"]):
            kode = kode_posisi[posisi]
            if kode not in stasiun_terpakai:
                hasil.append((menit_a + (menit_b - menit_a) * (data["menit"][kode] - data["menit"][kode_a]) / rentang, kode))
        hasil.append((menit_b, kode_b))
    return hasil


def susun_jadwal(semua_kereta, lintasan, peta_stasiun, stasiun_terpakai):
    graf = mesin_rute.muat_graf_dasar()
    hasil = defaultdict(lambda: defaultdict(set))
    ditolak = Counter()
    for nomor, kereta in semua_kereta.items():
        daftar_ruas, jumlah_ditolak = susun_ruas(kereta, lintasan, peta_stasiun, stasiun_terpakai)
        if jumlah_ditolak:
            ditolak[nomor] = jumlah_ditolak
        for ruas in daftar_ruas:
            posisi = lintasan[ruas["line"]]["posisi"]
            kode_posisi = {nilai: kode for kode, nilai in posisi.items()}
            henti = [item for item in isi_stasiun_kosong(ruas, lintasan, stasiun_terpakai) if item[1] in graf["simpul"]]
            if len(henti) < 2:
                continue
            for menit, kode in henti[:-1]:
                kunci = f"{ruas['line']}|{kode}|{kode_posisi[posisi[kode] + ruas['arah']]}"
                hasil[kunci][henti[-1][1]].add(int(menit + 1e-9) % MENIT_SEHARI)
    return {kunci: {akhir: sorted(menit) for akhir, menit in sorted(isi.items())} for kunci, isi in sorted(hasil.items())}, ditolak


def jalankan():
    pengurai = argparse.ArgumentParser(description="Susun data/jadwal_krl.json dari API Comuline")
    pengurai.add_argument("--folder", type=Path, default=mesin_rute.FOLDER_PROYEK / ".tmp" / "jadwal_krl", help="folder penyimpan data mentah")
    opsi = pengurai.parse_args()
    daftar_stasiun, data = muat_data_mentah(opsi.folder)
    peta_stasiun = cocokkan_stasiun(daftar_stasiun)
    kereta, versi, stasiun_terpakai = kumpulkan_kereta(data, peta_stasiun)
    lintasan = susun_lintasan()
    keberangkatan, ditolak = susun_jadwal(kereta, lintasan, peta_stasiun, stasiun_terpakai)
    semua_stasiun = {kode for kode, simpul in mesin_rute.muat_graf_dasar()["simpul"].items() if simpul["moda"] == "KRL"}
    ruas_kosong = [kunci for kunci in jadwal.daftar_ruas() if kunci.startswith("KRL") and kunci not in keberangkatan]
    hasil = {
        "sumber": "Comuline API (jadwal KAI Commuter)",
        "alamat": ALAMAT_API,
        "versi_jadwal": versi,
        "stasiun_dihitung": sorted(semua_stasiun - stasiun_terpakai),
        "tidak_berhenti": [kunci for kunci in ruas_kosong if kunci.split("|")[1] in stasiun_terpakai],
        "keberangkatan": keberangkatan,
    }
    LOKASI_HASIL.write_text(json.dumps(hasil, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Versi jadwal {versi}, kereta {len(kereta)}, ruas {len(keberangkatan)}, ruas tanpa jadwal {ruas_kosong}")
    print(f"Stasiun yang jamnya dihitung dari stasiun tetangga {hasil['stasiun_dihitung']}")
    print(f"Kereta dengan potongan yang dibuang {len(ditolak)} {dict(ditolak.most_common(8))}")
    print(f"Ukuran berkas {LOKASI_HASIL.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    jalankan()
