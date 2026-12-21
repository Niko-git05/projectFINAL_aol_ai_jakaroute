import argparse
import csv
import html
import io
import json
import math
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

FOLDER_PROYEK = Path(__file__).resolve().parents[1]
FOLDER_DATA = FOLDER_PROYEK / "data"
RADIUS_BUMI_KM = 6371.0088
MENIT_SEHARI = 1440
AWAL_HARI_MENIT = 180

ALAMAT = {
    "gtfs": "https://gtfs.transjakarta.co.id/files/file_gtfs.zip",
    "mrt": "https://beweb-dev.jakartamrt.co.id/middleware/api/datum?pagination[pageSize]=100",
    "lrt_jadwal": "https://lrtjabodebek.kai.id/jadwal-keberangkatan",
    "lrt_tarif": "https://lrtjabodebek.kai.id/informasi-tarif",
    "lrtj": "https://www.lrtjakarta.co.id/schedule",
    "lrtj_jadwal": "https://www.lrtjakarta.co.id/api/schedules/get",
}

HALTE_RESMI = {
    "harmoni_tj": ["H00277P", "H00278P"],
    "monas_tj": ["H00131P"],
    "bundaran_hi_tj": ["H00022P"],
    "dukuh_atas_tj": ["H00047P", "H00283P"],
    "semanggi_tj": ["H00027C", "H00010P"],
    "bundaran_senayan_tj": ["H00023P"],
    "blok_m_tj": ["H00014P"],
    "glodok_tj": ["H00068P"],
    "kota_tj": ["H00275P"],
    "pulo_gadung_tj": ["H00184P"],
    "senen_tj": ["H00212P", "H00213P"],
    "kampung_melayu_tj": ["H00095P"],
    "cawang_uki_tj": ["H00030P"],
    "salemba_tj": ["H00206P"],
    "gunung_sahari_tj": ["H00072P"],
    "ancol_tj": ["H00003P"],
    "matraman_tj": ["H00128P", "H00129P"],
    "simpang_pramuka_tj": ["H00181P", "H00160P"],
    "manggarai_tj": ["B08301P", "B08302P"],
    "ragunan_tj": ["H00191P"],
    "duren_tiga_tj": ["H00049P"],
    "mampang_tj": ["H00123P"],
    "kuningan_tj": ["H00114P"],
    "kampung_rambutan_tj": ["H00096P"],
    "pgc_tj": ["H00172P", "H00171P"],
    "cawang_cililitan_tj": ["H00013P"],
    "lebak_bulus_tj": ["H00122P"],
    "pondok_indah_tj": ["H00178P"],
    "kebayoran_lama_tj": ["G00375", "G00588"],
    "kebon_jeruk_tj": ["H00103P"],
    "grogol_tj": ["H00070P", "H00071P"],
    "petojo_tj": ["H00170P"],
    "juanda_tj": ["G00117", "G00118"],
    "pasar_baru_tj": ["G00115"],
    "kalideres_tj": ["H00094P"],
    "rawa_buaya_tj": ["H00193P"],
    "pinang_ranti_tj": ["H00173P"],
    "cikoko_tj": ["G00412", "G00414"],
    "pancoran_tj": ["H00139P"],
    "slipi_tj": ["H00036C"],
    "pluit_tj": ["H00174P"],
    "tanjung_priok_tj": ["H00240P"],
    "pulo_gebang_tj": ["H00186P"],
    "jatinegara_tj": ["G00555", "G00556"],
    "csw_tj": ["H00041P"],
    "cipulir_tj": ["G00597", "G00598"],
    "cbd_ciledug_tj": ["H00031P"],
    "tegal_mampang_tj": ["H00246P"],
    "summarecon_bekasi_tj": ["H00228P"],
    "kayuringin_tj": ["B01852P", "B01853P"],
    "bnn_cawang_tj": ["B07309P"],
    "terminal_bekasi_tj": ["P00255"],
    "bekasi_barat_tj": ["B02397P"],
    "bogor_bus": ["B08181P"],
    "cibubur_bus": ["B00248P"],
    "hollywood_junction_tj": ["B08521P"],
    "cafe_walk_tj": ["B08519P"],
    "bsd_bus": ["B04683P"],
    "bundaran_alam_sutera_tj": ["B00216P", "B00217P"],
    "alam_sutera_tj": ["B08108P", "B08112P"],
    "tol_kebon_jeruk_tj": ["B05770P", "B05771P"],
    "poris_bus": ["B05720P"],
    "tangerang_city_tj": ["B05677P", "B05676P"],
    "depok_bus": ["B05703P"],
    "sawangan_tj": ["B08180P"],
    "pik_tj": ["B02832P", "B00197P"],
    "pik2_tj": ["B08123P"],
}

RUTE_BUS = {
    "TJ_K1": ("1", ["blok_m_tj", "csw_tj:G00012", "bundaran_senayan_tj", "semanggi_tj", "dukuh_atas_tj", "bundaran_hi_tj", "monas_tj", "harmoni_tj", "glodok_tj", "kota_tj:G00060"]),
    "TJ_K2": ("2", ["pulo_gadung_tj", "senen_tj", "monas_tj"]),
    "TJ_K3": ("3", ["kalideres_tj", "rawa_buaya_tj", "grogol_tj", "petojo_tj", "monas_tj"]),
    "TJ_K4": ("4", ["pulo_gadung_tj", "simpang_pramuka_tj:B08048P", "matraman_tj", "manggarai_tj", "dukuh_atas_tj"]),
    "TJ_K5": ("5", ["kampung_melayu_tj", "matraman_tj", "salemba_tj", "senen_tj", "gunung_sahari_tj", "ancol_tj"]),
    "TJ_K6": ("6", ["ragunan_tj", "duren_tiga_tj", "mampang_tj", "kuningan_tj", "dukuh_atas_tj"]),
    "TJ_K7": ("7", ["kampung_rambutan_tj", "pgc_tj", "cawang_cililitan_tj", "cawang_uki_tj", "kampung_melayu_tj"]),
    "TJ_K8": ("8", ["lebak_bulus_tj", "pondok_indah_tj", "kebayoran_lama_tj", "kebon_jeruk_tj", "grogol_tj", "petojo_tj", "juanda_tj", "pasar_baru_tj"]),
    "TJ_K9": ("9", ["pinang_ranti_tj", "cawang_uki_tj", "cikoko_tj", "pancoran_tj", "semanggi_tj", "slipi_tj", "grogol_tj", "pluit_tj"]),
    "TJ_K10": ("10", ["tanjung_priok_tj", "simpang_pramuka_tj", "cawang_uki_tj", "cawang_cililitan_tj", "pgc_tj"]),
    "TJ_K11": ("11", ["pulo_gebang_tj", "jatinegara_tj", "kampung_melayu_tj"]),
    "TJ_K13": ("13", ["cbd_ciledug_tj", "cipulir_tj", "kebayoran_lama_tj", "csw_tj", "tegal_mampang_tj"]),
    "TJB_B11": ("B11", ["summarecon_bekasi_tj", "kayuringin_tj", "bnn_cawang_tj"]),
    "TJB_B25": ("B25", ["terminal_bekasi_tj", "bekasi_barat_tj:B02192P", "jatinegara_tj", "manggarai_tj", "dukuh_atas_tj"]),
    "TJB_B51": ("B51", ["hollywood_junction_tj", "cafe_walk_tj", "cawang_uki_tj:B06942P"]),
    "TJB_P11": ("P11", ["bogor_bus", "cibubur_bus", "pancoran_tj:G00737", "blok_m_tj:B06579P"]),
    "TJB_7C": ("7C", ["cibubur_bus", "cawang_cililitan_tj"]),
    "TJB_S11": ("S11", ["bsd_bus", "bundaran_alam_sutera_tj", "tol_kebon_jeruk_tj", "grogol_tj:B01736P"]),
    "TJB_S61": ("S61", ["alam_sutera_tj", "tol_kebon_jeruk_tj", "slipi_tj", "bundaran_senayan_tj", "blok_m_tj:B06579P"]),
    "TJB_T11": ("T11", ["poris_bus", "tangerang_city_tj", "tol_kebon_jeruk_tj", "slipi_tj:B07587P"]),
    "TJB_T12": ("T12", ["poris_bus", "tangerang_city_tj", "tol_kebon_jeruk_tj", "petojo_tj:B07555P", "juanda_tj:B01791P"]),
    "TJB_T31": ("T31", ["pik2_tj", "pik_tj", "slipi_tj", "blok_m_tj:B06579P"]),
    "TJB_D11": ("D11", ["depok_bus", "cibubur_bus", "cawang_uki_tj:B06781P"]),
    "TJB_D41": ("D41", ["sawangan_tj", "lebak_bulus_tj"]),
}

STASIUN_MRT = {
    "lebak_bulus": "Lebak Bulus", "fatmawati": "Fatmawati", "cipete_raya": "Cipete Raya", "haji_nawi": "Haji Nawi", "blok_a": "Blok A", "blok_m_mrt": "Blok M",
    "asean_mrt": "ASEAN", "senayan_mrt": "Senayan", "istora_mrt": "Istora", "bendungan_hilir_mrt": "Bendungan Hilir", "setiabudi_mrt": "Setiabudi", "dukuh_atas_mrt": "Dukuh Atas", "bundaran_hi_mrt": "Bundaran HI",
}
STASIUN_LRT = {
    "dukuh_atas_lrt": "dukuh atas", "setiabudi_lrt": "setiabudi", "rasuna_said_lrt": "rasuna said", "kuningan_lrt": "kuningan", "pancoran_lrt": "pancoran", "cikoko_lrt": "cikoko", "ciliwung_lrt": "ciliwung", "cawang_lrt": "cawang",
    "halim_lrt": "halim", "jatibening_baru_lrt": "jati bening baru", "cikunir_1_lrt": "cikunir 1", "cikunir_2_lrt": "cikunir 2", "bekasi_barat_lrt": "bekasi barat", "jatimulya_lrt": "jati mulya",
    "taman_mini_lrt": "taman mini", "kampung_rambutan_lrt": "kampung rambutan", "ciracas_lrt": "ciracas", "harjamukti_lrt": "harjamukti",
}
BATANG_LRT = list(STASIUN_LRT)[:8]
LIN_LRT = {"LRT_CIBUBUR": BATANG_LRT + list(STASIUN_LRT)[14:], "LRT_BEKASI": BATANG_LRT + list(STASIUN_LRT)[8:14]}
STASIUN_LRTJ = {
    "kelapa_gading_lrtj": "KPG", "boulevard_utara_lrtj": "BVU", "boulevard_selatan_lrtj": "BVS", "pulomas_lrtj": "PUM", "equestrian_lrtj": "EQT", "velodrome_lrtj": "VEL",
    "rawamangun_lrtj": "RWM", "pramuka_lrtj": "PKA", "matraman_lrtj": "MAT", "proklamasi_lrtj": "PKM", "manggarai_lrtj": "MGI",
}
SUMBER_TARIF_MRT = "https://id.wikipedia.org/wiki/MRT_Jakarta"
TARIF_MRT = """
0 4 5 6 7 8 9 10 11 12 13 14 14
4 0 4 5 6 7 7 9 9 10 11 12 13
5 4 0 3 4 5 6 7 8 9 9 10 11
6 5 3 0 3 4 5 6 7 8 8 9 10
7 6 4 3 0 3 4 5 6 7 7 8 9
8 7 5 4 3 0 3 4 5 6 6 7 8
9 7 6 5 4 3 0 3 4 5 5 7 7
10 9 7 6 5 4 3 0 3 4 4 5 6
11 9 8 7 6 5 4 3 0 3 3 4 5
12 10 9 8 7 6 5 4 3 0 3 3 4
13 11 9 8 7 6 6 4 3 3 0 3 4
14 12 10 9 8 7 7 5 4 3 3 0 3
14 13 11 10 9 8 7 6 5 4 4 3 0
"""
KATEGORI = {
    "hari_kerja": ["malam"] * 5 + ["normal"] + ["sibuk"] * 4 + ["normal"] * 6 + ["sibuk"] * 4 + ["normal"] * 2 + ["malam"] * 2,
    "akhir_pekan": ["malam"] * 6 + ["normal"] * 16 + ["malam"] * 2,
}


def unduh(nama, folder, alamat, isi=None):
    lokasi = folder / nama
    if not lokasi.exists():
        kepala = {"User-Agent": "Mozilla/5.0", "X-Platform": "mrt"}
        if isi:
            kepala["Content-Type"] = "application/json"
        with urllib.request.urlopen(urllib.request.Request(alamat, headers=kepala, data=isi), timeout=120) as respons:
            lokasi.write_bytes(respons.read())
        time.sleep(0.4)
    return lokasi


def jarak_km(a, b):
    phi_1, phi_2 = math.radians(a[0]), math.radians(b[0])
    nilai = math.sin((phi_2 - phi_1) / 2) ** 2 + math.cos(phi_1) * math.cos(phi_2) * math.sin(math.radians(b[1] - a[1]) / 2) ** 2
    return 2 * RADIUS_BUMI_KM * math.asin(math.sqrt(nilai))


def menit_jam(teks):
    return int(teks[:2]) * 60 + int(teks[3:5])


def menit_layanan(teks):
    menit = menit_jam(teks)
    return menit + MENIT_SEHARI if menit < AWAL_HARI_MENIT else menit


def muat_gtfs(lokasi):
    arsip = zipfile.ZipFile(lokasi)

    def baca(nama):
        return list(csv.DictReader(io.StringIO(arsip.read(nama).decode("utf-8-sig"))))

    henti = defaultdict(list)
    for item in baca("stop_times.txt"):
        henti[item["trip_id"]].append((int(item["stop_sequence"]), item["stop_id"]))
    selang = defaultdict(list)
    for item in baca("frequencies.txt"):
        selang[item["trip_id"]].append((menit_jam(item["start_time"]), menit_jam(item["end_time"]), int(item["headway_secs"]) / 60))
    bentuk = defaultdict(list)
    for item in baca("shapes.txt"):
        bentuk[item["shape_id"]].append((int(item["shape_pt_sequence"]), float(item["shape_pt_lat"]), float(item["shape_pt_lon"])))
    tarif_rute = defaultdict(set)
    for item in baca("fare_rules.txt"):
        tarif_rute[item["route_id"]].add(item["fare_id"])
    versi = max(info.date_time for info in arsip.infolist())
    return {
        "halte": {item["stop_id"]: item for item in baca("stops.txt")},
        "trip": {item["trip_id"]: item for item in baca("trips.txt")},
        "henti": {kode: [stop for _, stop in sorted(isi)] for kode, isi in henti.items()},
        "selang": selang,
        "bentuk": {kode: [(lat, lng) for _, lat, lng in sorted(isi)] for kode, isi in bentuk.items()},
        "tarif": {item["fare_id"]: int(float(item["price"])) for item in baca("fare_attributes.txt")},
        "tarif_rute": tarif_rute,
        "versi": "%04d-%02d-%02d" % versi[:3],
    }


def titik_halte(gtfs, kode):
    return float(gtfs["halte"][kode]["stop_lat"]), float(gtfs["halte"][kode]["stop_lon"])


def susun_halte(gtfs):
    hasil = {}
    for simpul, daftar in HALTE_RESMI.items():
        titik = [titik_halte(gtfs, kode) for kode in daftar]
        akses = {gtfs["halte"][kode]["wheelchair_boarding"] for kode in daftar}
        hasil[simpul] = {
            "lat": round(sum(item[0] for item in titik) / len(titik), 6),
            "lng": round(sum(item[1] for item in titik) / len(titik), 6),
            "nama_resmi": sorted({gtfs["halte"][kode]["stop_name"] for kode in daftar}),
            "kode_gtfs": daftar,
            "kursi_roda": "tidak" if "2" in akses else "ya" if akses == {"1"} else "belum_diisi",
        }
    return hasil


def sepanjang_hari(selang):
    return len(selang) == 1 and selang[0][0] <= 300 and selang[0][1] >= 1320


def posisi_halte(gtfs, trip, kode_halte):
    posisi, terpilih = -1, []
    daftar = gtfs["henti"][trip]
    for pilihan in kode_halte:
        indeks = next((nomor for nomor in range(posisi + 1, len(daftar)) if daftar[nomor] in pilihan or gtfs["halte"][daftar[nomor]]["parent_station"] in pilihan), None)
        if indeks is None:
            return None
        posisi = indeks
        terpilih.append(daftar[indeks])
    return terpilih


def pilih_pola(gtfs, rute, kode_halte):
    reguler = {"0": [], "1": []}
    lingkar = []
    for kode, trip in gtfs["trip"].items():
        if trip["route_id"] != rute or trip["service_id"] != "SH" or not sepanjang_hari(gtfs["selang"][kode]):
            continue
        selang = gtfs["selang"][kode][0][2]
        jenis = kode.split("-")[1][0]
        if jenis == "R":
            reguler[trip["direction_id"]].append((selang, kode))
        elif jenis == "L" and posisi_halte(gtfs, kode, kode_halte):
            lingkar.append((selang, kode))
    if reguler["0"] and reguler["1"]:
        dipakai = [min(reguler["0"]), min(reguler["1"])]
    else:
        dipakai = [min(reguler["0"] + reguler["1"] + lingkar)]
    return round(sum(item[0] for item in dipakai) / len(dipakai), 1), [item[1] for item in dipakai]


def potong_bentuk(bentuk, titik):
    jauh = [[jarak_km(posisi, item) for posisi in bentuk] for item in titik]
    biaya = jauh[0]
    jejak_semua = []
    for baris in jauh[1:]:
        terbaik, posisi = math.inf, 0
        berikut, jejak = [], []
        for indeks, nilai in enumerate(baris):
            if biaya[indeks] < terbaik - 1e-9:
                terbaik, posisi = biaya[indeks], indeks
            berikut.append(terbaik + nilai)
            jejak.append(posisi)
        biaya = berikut
        jejak_semua.append(jejak)
    posisi = [min(range(len(biaya)), key=biaya.__getitem__)]
    for jejak in reversed(jejak_semua):
        posisi.append(jejak[posisi[-1]])
    posisi.reverse()
    return [bentuk[a:b + 1] for a, b in zip(posisi, posisi[1:])], max(jauh[nomor][indeks] for nomor, indeks in enumerate(posisi))


def susun_rute_bus(gtfs, halte):
    ruas, headway, sumber = {}, {}, {}
    for line, (rute, urutan) in RUTE_BUS.items():
        simpul = [item.split(":")[0] for item in urutan]
        kode_halte = [item.split(":")[1:] + HALTE_RESMI[item.split(":")[0]] for item in urutan]
        selang, pola = pilih_pola(gtfs, rute, kode_halte)
        calon = sorted((kode for kode, trip in gtfs["trip"].items() if trip["route_id"] == rute and kode.split("-")[1][0] in "RL"), key=lambda kode: (kode not in pola, gtfs["trip"][kode]["service_id"] != "SH", kode))
        trip = next((kode for kode in calon if posisi_halte(gtfs, kode, kode_halte)), None)
        if trip is None:
            raise ValueError(f"Tidak ada trip {rute} yang melewati semua halte {simpul}")
        titik = [titik_halte(gtfs, kode) for kode in posisi_halte(gtfs, trip, kode_halte)]
        potongan, meleset = potong_bentuk(gtfs["bentuk"][gtfs["trip"][trip]["shape_id"]], titik)
        if meleset > 0.15:
            raise ValueError(f"Garis {trip} terlalu jauh dari halte, {meleset:.2f} km")
        for a, b, garis in zip(simpul, simpul[1:], potongan):
            garis = [(halte[a]["lat"], halte[a]["lng"]), *garis, (halte[b]["lat"], halte[b]["lng"])]
            panjang = sum(jarak_km(p, q) for p, q in zip(garis, garis[1:]))
            ruas[f"{line}|{a}|{b}"] = {"jarak_km": round(panjang + 0.005, 2), "koordinat": [[round(lat, 5), round(lng, 5)] for lat, lng in garis]}
        headway[line] = {hari: {"sibuk": selang, "normal": selang, "malam": selang} for hari in KATEGORI}
        sumber[line] = {"rute": rute, "pola_selang": pola, "pola_garis": trip, "tarif": sorted(gtfs["tarif"][kode] for kode in gtfs["tarif_rute"][rute])}
    return ruas, headway, sumber


def muat_jadwal_mrt(lokasi):
    data = [item for item in json.loads(lokasi.read_text(encoding="utf-8"))["data"] if isinstance(item.get("object"), dict) and item["object"].get("schedule")]
    hasil = {hari: {} for hari in KATEGORI}
    for kode, nama in STASIUN_MRT.items():
        jadwal = next(item["object"]["schedule"] for item in data if nama.lower() in item["name"].lower())
        for hari, awalan in (("hari_kerja", "weekdays"), ("akhir_pekan", "weekends")):
            for arah, akhiran in ((1, "End"), (-1, "Start")):
                daftar = [teks.strip() for teks in (jadwal.get(awalan + akhiran) or "").split(";") if teks.strip()]
                hasil[hari][(kode, arah)] = sorted(menit_layanan(teks) + int(teks[6:8] or 0) / 60 for teks in daftar)
    return hasil, max(item["updatedAt"][:10] for item in data)


def baca_tabel_lrt(lokasi):
    hasil = {hari: {} for hari in KATEGORI}
    for judul, isi in re.findall(r"<caption[^>]*>\s*(Jam keberangkatan hari (?:biasa|libur) stasiun [^<]+)</caption>(.*?)</table>", lokasi.read_text(encoding="utf-8"), re.S):
        hari = "hari_kerja" if "biasa" in judul else "akhir_pekan"
        nama = html.unescape(judul.split("stasiun", 1)[1]).strip().lower()
        kode = next(kode for kode, awalan in STASIUN_LRT.items() if nama.startswith(awalan))
        hasil[hari][kode] = Counter(menit_layanan(jam) for jam in re.findall(r"<small>\s*(\d\d:\d\d)", isi))
    return hasil


def perkiraan_menit(titik, a, b):
    return jarak_km(titik[a], titik[b]) * 1.1 / 45 * 60 + 0.5


def cari_geser(daftar, posisi, kode, dasar):
    calon = []
    for geser in range(max(1, math.floor(dasar * 0.7)), math.ceil(dasar * 1.6) + 2):
        cocok = sum(sum(1 for waktu in isi if daftar[hari][kode].get(waktu + geser)) / max(1, len(isi)) for hari, isi in posisi.items())
        calon.append((round(cocok, 3), -abs(geser - dasar), geser))
    return max(calon)[2]


def susuri_lrt(daftar, titik, kereta, urutan):
    jalan = {hari: [[waktu] for waktu in isi] for hari, isi in kereta.items()}
    nilai = {hari: [0] * len(isi) for hari, isi in kereta.items()}
    for a, b in zip(urutan, urutan[1:]):
        geser = cari_geser(daftar, {hari: [item[-1] for item in isi] for hari, isi in jalan.items()}, b, perkiraan_menit(titik, a, b))
        for hari, isi in jalan.items():
            for nomor, item in enumerate(isi):
                pilihan = next((item[-1] + geser + beda for beda in (0, 1, -1) if daftar[hari][b].get(item[-1] + geser + beda)), None)
                nilai[hari][nomor] += pilihan is not None
                item.append(item[-1] + geser if pilihan is None else pilihan)
    return jalan, nilai


def rangkai_lrt(daftar, titik):
    perjalanan = {hari: {line: [] for line in LIN_LRT} for hari in daftar}
    cabang = {line: urutan[len(BATANG_LRT):] for line, urutan in LIN_LRT.items()}
    sampai_cawang, _ = susuri_lrt(daftar, titik, {hari: sorted(isi["dukuh_atas_lrt"].elements()) for hari, isi in daftar.items()}, BATANG_LRT)
    di_cawang = {hari: [item[-1] for item in isi] for hari, isi in sampai_cawang.items()}
    lanjut = {line: susuri_lrt(daftar, titik, di_cawang, [BATANG_LRT[-1], *urutan[:-1]]) for line, urutan in cabang.items()}
    for hari, isi in sampai_cawang.items():
        for nomor, item in enumerate(isi):
            line = max(LIN_LRT, key=lambda kode: lanjut[kode][1][hari][nomor] / (len(cabang[kode]) - 1))
            perjalanan[hari][line].append((1, item + lanjut[line][0][hari][nomor][1:]))
    for line, urutan in LIN_LRT.items():
        balik = urutan[::-1]
        jalan, _ = susuri_lrt(daftar, titik, {hari: sorted(isi[balik[0]].elements()) for hari, isi in daftar.items()}, balik[:-1])
        for hari, isi in jalan.items():
            perjalanan[hari][line].extend((-1, item) for item in isi)
    terpakai = {hari: defaultdict(set) for hari in daftar}
    for hari, semua in perjalanan.items():
        for line, isi in semua.items():
            for arah, waktu in isi:
                for kode, menit in zip(LIN_LRT[line][::arah], waktu):
                    terpakai[hari][kode].add(menit)
    jumlah = sum(len(isi) for hari in daftar for isi in daftar[hari].values())
    terpasang = sum(1 for hari in daftar for kode, isi in daftar[hari].items() for menit in isi if menit in terpakai[hari][kode])
    di_luar = sum(1 for hari in daftar for kode, isi in terpakai[hari].items() for menit in isi if not daftar[hari][kode].get(menit))
    return perjalanan, terpasang / jumlah, di_luar / sum(len(isi) for hari in daftar for isi in terpakai[hari].values())


def simpan_perjalanan(tujuan, beda, line, urutan, hari, waktu):
    akhir = urutan[min(len(waktu), len(urutan) - 1)]
    for nomor, menit in enumerate(waktu[:len(urutan) - 1]):
        tujuan[f"{line}|{urutan[nomor]}|{urutan[nomor + 1]}"][hari][akhir].add(int(menit + 1e-9) % MENIT_SEHARI)
        if nomor + 1 < len(waktu):
            beda[frozenset(urutan[nomor:nomor + 2])].append(waktu[nomor + 1] - menit)


def rangkai_mrt(data, tujuan, beda):
    for hari, isi in data.items():
        for arah in (1, -1):
            urutan = list(STASIUN_MRT)[::arah]
            sudah = defaultdict(set)
            for awal, kode_awal in enumerate(urutan[:-1]):
                for mulai in isi[(kode_awal, arah)]:
                    if mulai in sudah[kode_awal]:
                        continue
                    waktu = [mulai]
                    for kode in urutan[awal + 1:-1]:
                        berikut = next((menit for menit in isi[(kode, arah)] if 0.5 < menit - waktu[-1] <= 4.5 and menit not in sudah[kode]), None)
                        if berikut is None:
                            break
                        sudah[kode].add(berikut)
                        waktu.append(berikut)
                    simpan_perjalanan(tujuan, beda, "MRT_NS", urutan[awal:], hari, waktu)


def ambil_lrtj(folder, tujuan, beda):
    halaman = unduh("lrtj.html", folder, ALAMAT["lrtj"]).read_text(encoding="utf-8")
    stasiun = json.loads(re.search(r'id="__NEXT_DATA__"[^>]*>(.*?)</script>', halaman, re.S)[1])["props"]["pageProps"]["stations"]
    kode_api = {item["code"]: item["id"] for item in stasiun}
    if set(kode_api) != set(STASIUN_LRTJ.values()):
        raise ValueError(f"Daftar stasiun LRT Jakarta berubah {sorted(kode_api)}")
    lokal = {api: kode for kode, api in STASIUN_LRTJ.items()}
    sudah = set()
    for arah in (1, -1):
        urutan = list(STASIUN_LRTJ)[::arah]
        for asal in urutan[:-1]:
            isi = json.dumps({"src_station_id": kode_api[STASIUN_LRTJ[asal]], "dst_station_id": kode_api[STASIUN_LRTJ[urutan[-1]]]}).encode()
            for kereta in json.loads(unduh(f"lrtj_{asal}_{arah}.json", folder, ALAMAT["lrtj_jadwal"], isi).read_text(encoding="utf-8"))["data"]:
                henti = [(lokal[item["code"]], menit_layanan(item["start_at"] or item["arrival_at"])) for item in kereta["stop_detail"]]
                if (arah, *henti[0]) in sudah:
                    continue
                sudah.update((arah, *item) for item in henti)
                for hari in KATEGORI:
                    simpan_perjalanan(tujuan, beda, "LRT_JAKARTA", [kode for kode, _ in henti], hari, [menit for _, menit in henti])
    tarif = {int(float(lain["price"])) for item in stasiun for lain in item["relations"]}
    return tarif, max(item["updated_at"][:10] for item in stasiun)


def susun_tarif_lrt(lokasi):
    def kode_dari(teks):
        return next((kode for kode, awalan in STASIUN_LRT.items() if teks.lower().startswith(awalan)), None)

    hasil = []
    for tabel in re.findall(r"<table.*?</table>", lokasi.read_text(encoding="utf-8"), re.S):
        baris = [[html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sel))).strip() for sel in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", isi, re.S)] for isi in re.findall(r"<tr.*?</tr>", tabel, re.S)]
        kolom = [kode_dari(isi[0]) for isi in baris]
        judul = [kode_dari(html.unescape(nama).strip()) for nama in re.findall(r"<small[^>]*>([^<]+)</small>", tabel.split("</thead>")[0])][1:]
        if judul != kolom or set(kolom) != set(STASIUN_LRT):
            raise ValueError("Susunan tabel tarif LRT Jabodebek berubah")
        peta = {f"{asal}|{tujuan}": int(re.sub(r"\D", "", sel)) for asal, isi in zip(kolom, baris) for tujuan, sel in zip(kolom, isi[1:]) if asal != tujuan}
        hasil.append(peta)
    return {"sibuk": next(item for item in hasil if max(item.values()) == 20000), "biasa": next(item for item in hasil if max(item.values()) == 10000)}


def susun_tarif_mrt():
    kode = list(STASIUN_MRT)
    matriks = [[int(nilai) * 1000 for nilai in baris.split()] for baris in TARIF_MRT.strip().splitlines()]
    return {f"{kode[i]}|{kode[j]}": matriks[i][j] for i in range(len(kode)) for j in range(len(kode)) if i != j}


def hitung_headway(keberangkatan):
    kumpulan = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for kunci, isi in keberangkatan.items():
        for hari in KATEGORI:
            menit = sorted({item + MENIT_SEHARI if item < AWAL_HARI_MENIT else item for daftar in isi.get(hari, isi.get("setiap_hari", {})).values() for item in daftar})
            per_kategori = defaultdict(list)
            for a, b in zip(menit, menit[1:]):
                if b - a <= 90:
                    per_kategori[KATEGORI[hari][(a // 60) % 24]].append(b - a)
            for kategori, daftar in per_kategori.items():
                kumpulan[kunci.split("|")[0]][hari][kategori].append(sum(daftar) / len(daftar))
    hasil = {}
    for line, per_hari in kumpulan.items():
        hasil[line] = {}
        for hari, per_kategori in per_hari.items():
            nilai = {kategori: round(statistics.median(isi), 1) for kategori, isi in per_kategori.items()}
            hasil[line][hari] = {"sibuk": nilai.get("sibuk", nilai["normal"]), "normal": nilai["normal"], "malam": nilai["malam"]}
    return hasil


def rata_rata_tengah(isi):
    isi = sorted(isi)
    buang = len(isi) // 10
    return max(1.0, round(statistics.mean(isi[buang:len(isi) - buang]), 1))


def menit_ruas_krl(keberangkatan, beda):
    ruas = defaultdict(list)
    for kunci, isi in keberangkatan.items():
        line, asal, tujuan = kunci.split("|")
        ruas[(line, asal)].append((tujuan, isi))
    for (line, asal), daftar in list(ruas.items()):
        for tujuan, isi in daftar:
            lanjutan = next((lain for berikut, lain in ruas.get((line, tujuan), []) if berikut != asal), None)
            for akhir, menit in isi.items() if lanjutan else ():
                for waktu in menit:
                    berikut = min(((lain - waktu) % MENIT_SEHARI for lain in lanjutan.get(akhir, [])), default=0)
                    if 1 <= berikut <= 25:
                        beda[line][frozenset((asal, tujuan))].append(berikut)


def jalankan():
    pengurai = argparse.ArgumentParser(description="Ambil data resmi operator untuk data/sumber_resmi.json dan data/jadwal_resmi.json")
    pengurai.add_argument("--folder", type=Path, default=FOLDER_PROYEK / ".tmp" / "data_resmi", help="folder penyimpan unduhan")
    folder = pengurai.parse_args().folder
    folder.mkdir(parents=True, exist_ok=True)
    gtfs = muat_gtfs(unduh("gtfs.zip", folder, ALAMAT["gtfs"]))
    halte = susun_halte(gtfs)
    ruas_bus, headway, sumber_bus = susun_rute_bus(gtfs, halte)

    keberangkatan = defaultdict(lambda: defaultdict(lambda: defaultdict(set)))
    beda = defaultdict(lambda: defaultdict(list))
    data_mrt, versi_mrt = muat_jadwal_mrt(unduh("mrt.json", folder, urllib.parse.quote(ALAMAT["mrt"], safe=":/?=&")))
    rangkai_mrt(data_mrt, keberangkatan, beda["MRT_NS"])
    simpul = {item["id"]: item for item in json.loads((FOLDER_DATA / "simpul.json").read_text(encoding="utf-8"))["simpul"]}
    daftar_lrt = baca_tabel_lrt(unduh("lrt_jadwal.html", folder, ALAMAT["lrt_jadwal"]))
    perjalanan, terpasang, di_luar = rangkai_lrt(daftar_lrt, {kode: (simpul[kode]["lat"], simpul[kode]["lng"]) for kode in STASIUN_LRT})
    for hari, semua in perjalanan.items():
        for line, isi in semua.items():
            for arah, waktu in isi:
                simpan_perjalanan(keberangkatan, beda[line], line, LIN_LRT[line][::arah], hari, waktu)
    tarif_lrtj, versi_lrtj = ambil_lrtj(folder, keberangkatan, beda["LRT_JAKARTA"])

    krl = json.loads((FOLDER_DATA / "jadwal_krl.json").read_text(encoding="utf-8"))["keberangkatan"]
    menit_ruas_krl(krl, beda)
    rapi = {kunci: {hari: {akhir: sorted(menit) for akhir, menit in sorted(tujuan.items())} for hari, tujuan in isi.items()} for kunci, isi in sorted(keberangkatan.items())}
    headway.update(hitung_headway({**rapi, **{kunci: {"setiap_hari": isi} for kunci, isi in krl.items()}}))
    menit_ruas = {f"{line}|{'|'.join(sorted(pasangan))}": rata_rata_tengah(isi) for line, peta in beda.items() for pasangan, isi in peta.items()}

    hari_ini = date.today().isoformat()
    sumber_jadwal = {
        "MRT_NS": {"alamat": "https://jakartamrt.co.id", "versi": versi_mrt},
        "LRT_BEKASI": {"alamat": ALAMAT["lrt_jadwal"], "versi": hari_ini},
        "LRT_CIBUBUR": {"alamat": ALAMAT["lrt_jadwal"], "versi": hari_ini},
        "LRT_JAKARTA": {"alamat": ALAMAT["lrtj"], "versi": versi_lrtj},
    }
    (FOLDER_DATA / "jadwal_resmi.json").write_text(json.dumps({"diambil": hari_ini, "sumber": sumber_jadwal, "keberangkatan": rapi}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    resmi = {
        "diambil": hari_ini,
        "sumber": {"bus": {"alamat": ALAMAT["gtfs"], "versi": gtfs["versi"]}, "tarif_lrt": ALAMAT["lrt_tarif"], "tarif_mrt": SUMBER_TARIF_MRT, "tarif_lrt_jakarta": ALAMAT["lrtj"]},
        "tarif": {"MRT": susun_tarif_mrt(), "LRT": susun_tarif_lrt(unduh("lrt_tarif.html", folder, ALAMAT["lrt_tarif"])), "LRT_JAKARTA": min(tarif_lrtj), "TJ": gtfs["tarif"]["FP"]},
        "halte": halte,
        "rute_bus": sumber_bus,
        "headway": headway,
        "menit_ruas": menit_ruas,
        "ruas_bus": ruas_bus,
    }
    (FOLDER_DATA / "sumber_resmi.json").write_text(json.dumps(resmi, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    for line, isi in headway.items():
        print(line, list(isi["hari_kerja"].values()), list(isi["akhir_pekan"].values()), sumber_bus.get(line, ""))
    print(f"LRT Jabodebek, {terpasang:.1%} jam di situs terpasang ke kereta, {di_luar:.1%} jam hasil pasangan tidak ada di situs")
    print({hari: {line: len(isi) for line, isi in semua.items()} for hari, semua in perjalanan.items()})
    print(f"Tarif LRT Jakarta {tarif_lrtj}, menit ruas {len(menit_ruas)}, ruas bus {len(ruas_bus)}")
    return 0


if __name__ == "__main__":
    sys.exit(jalankan())
