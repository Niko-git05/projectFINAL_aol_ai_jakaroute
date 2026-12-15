import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

FOLDER_PROYEK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(FOLDER_PROYEK))

import mesin_rute

LOKASI_KELUARAN = FOLDER_PROYEK / "data" / "lokasi_populer.json"
BATAS_WILAYAH = {"lat_min": -6.75, "lat_max": -5.95, "lng_min": 106.35, "lng_max": 107.25}
AMBANG_KOREKSI_KM = 3.0
AGEN_PENGGUNA = "JakaRoute/1.0 (proyek edukasi)"

DAFTAR_LOKASI = [
    ("mall_alam_sutera", "Mall @ Alam Sutera", "mall", "Kota Tangerang Selatan", -6.2235, 106.6532, ["alam sutera", "mall alam sutera"]),
    ("summarecon_mall_bekasi", "Summarecon Mall Bekasi", "mall", "Kota Bekasi", -6.2260, 107.0005, ["sumarecon bekasi", "smb", "summarecon bekasi"]),
    ("summarecon_mall_serpong", "Summarecon Mall Serpong", "mall", "Kabupaten Tangerang", -6.2410, 106.6283, ["sms", "summarecon serpong", "gading serpong"]),
    ("aeon_mall_bsd", "AEON Mall BSD City", "mall", "Kabupaten Tangerang", -6.3045, 106.6435, ["aeon bsd", "bsd"]),
    ("aeon_mall_jgc", "AEON Mall Jakarta Garden City", "mall", "Jakarta Timur", -6.1785, 106.9405, ["aeon jgc", "jakarta garden city"]),
    ("aeon_mall_sentul", "AEON Mall Sentul City", "mall", "Kabupaten Bogor", -6.5480, 106.8535, ["aeon sentul", "sentul city"]),
    ("aeon_mall_tanjung_barat", "AEON Mall Tanjung Barat", "mall", "Jakarta Selatan", -6.3070, 106.8385, ["aeon tanjung barat"]),
    ("ice_bsd", "ICE BSD (Indonesia Convention Exhibition)", "wisata", "Kabupaten Tangerang", -6.3010, 106.6355, ["ice", "indonesia convention exhibition"]),
    ("the_breeze_bsd", "The Breeze BSD City", "mall", "Kabupaten Tangerang", -6.3025, 106.6530, ["the breeze"]),
    ("ikea_alam_sutera", "IKEA Alam Sutera", "mall", "Kota Tangerang Selatan", -6.2245, 106.6610, ["ikea"]),
    ("living_world_alam_sutera", "Living World Alam Sutera", "mall", "Kota Tangerang Selatan", -6.2460, 106.6540, ["living world"]),
    ("supermal_karawaci", "Supermal Karawaci", "mall", "Kabupaten Tangerang", -6.2265, 106.6075, ["karawaci", "lippo karawaci"]),
    ("tangcity_mall", "Tangcity Mall", "mall", "Kota Tangerang", -6.1975, 106.6325, ["tang city"]),
    ("bintaro_xchange", "Bintaro Jaya Xchange Mall", "mall", "Kota Tangerang Selatan", -6.2850, 106.7290, ["bintaro xchange", "bxc"]),
    ("grand_indonesia", "Grand Indonesia", "mall", "Jakarta Pusat", -6.1950, 106.8205, ["gi", "grand indonesia"]),
    ("plaza_indonesia", "Plaza Indonesia", "mall", "Jakarta Pusat", -6.1935, 106.8220, ["pi"]),
    ("thamrin_city", "Thamrin City", "mall", "Jakarta Pusat", -6.1955, 106.8175, ["thamcit"]),
    ("tanah_abang_blok_a", "Pasar Tanah Abang Blok A", "belanja", "Jakarta Pusat", -6.1870, 106.8140, ["pasar tanah abang", "blok a"]),
    ("plaza_senayan", "Plaza Senayan", "mall", "Jakarta Pusat", -6.2255, 106.7990, ["plangi"]),
    ("senayan_city", "Senayan City", "mall", "Jakarta Pusat", -6.2275, 106.7975, ["sency"]),
    ("fx_sudirman", "FX Sudirman", "mall", "Jakarta Pusat", -6.2245, 106.8035, ["fx"]),
    ("pacific_place", "Pacific Place", "mall", "Jakarta Selatan", -6.2245, 106.8095, ["scbd", "pacific place"]),
    ("lotte_shopping_avenue", "Lotte Shopping Avenue", "mall", "Jakarta Selatan", -6.2235, 106.8230, ["lotte avenue"]),
    ("kota_kasablanka", "Kota Kasablanka", "mall", "Jakarta Selatan", -6.2240, 106.8425, ["kokas", "kasablanka"]),
    ("mall_ambassador", "Mall Ambassador", "mall", "Jakarta Selatan", -6.2240, 106.8270, ["ambassador"]),
    ("pondok_indah_mall", "Pondok Indah Mall", "mall", "Jakarta Selatan", -6.2655, 106.7840, ["pim", "pondok indah"]),
    ("gandaria_city", "Gandaria City", "mall", "Jakarta Selatan", -6.2445, 106.7835, ["gancit"]),
    ("blok_m_plaza", "Blok M Plaza", "mall", "Jakarta Selatan", -6.2435, 106.7985, ["blok m", "melawai"]),
    ("cilandak_town_square", "Cilandak Town Square", "mall", "Jakarta Selatan", -6.2915, 106.8000, ["citos"]),
    ("lippo_mall_kemang", "Lippo Mall Kemang", "mall", "Jakarta Selatan", -6.2610, 106.8125, ["kemang village", "kemang"]),
    ("mall_kelapa_gading", "Mal Kelapa Gading", "mall", "Jakarta Utara", -6.1575, 106.9085, ["mkg", "kelapa gading"]),
    ("mall_artha_gading", "Mall Artha Gading", "mall", "Jakarta Utara", -6.1455, 106.8925, ["artha gading"]),
    ("central_park", "Central Park Mall", "mall", "Jakarta Barat", -6.1775, 106.7910, ["cp", "podomoro city"]),
    ("taman_anggrek", "Mal Taman Anggrek", "mall", "Jakarta Barat", -6.1785, 106.7920, ["taman anggrek", "mta"]),
    ("puri_indah_mall", "Puri Indah Mall", "mall", "Jakarta Barat", -6.1875, 106.7340, ["puri mall", "puri indah"]),
    ("mall_ciputra_jakarta", "Mal Ciputra Jakarta", "mall", "Jakarta Barat", -6.1690, 106.7865, ["ciputra grogol"]),
    ("pik_avenue", "PIK Avenue", "mall", "Jakarta Utara", -6.1095, 106.7400, ["pik", "pantai indah kapuk"]),
    ("baywalk_pluit", "Baywalk Mall Pluit", "mall", "Jakarta Utara", -6.1075, 106.7795, ["pluit", "emporium pluit"]),
    ("mangga_dua_square", "Mangga Dua Square", "belanja", "Jakarta Utara", -6.1315, 106.8320, ["mangga dua", "itc mangga dua"]),
    ("glodok", "Glodok (Pecinan)", "belanja", "Jakarta Barat", -6.1445, 106.8140, ["pecinan glodok"]),
    ("pasar_baru", "Pasar Baru", "belanja", "Jakarta Pusat", -6.1650, 106.8340, []),
    ("atrium_senen", "Plaza Atrium Senen", "mall", "Jakarta Pusat", -6.1770, 106.8410, ["atrium"]),
    ("tamini_square", "Tamini Square", "mall", "Jakarta Timur", -6.2925, 106.8810, ["tamini"]),
    ("mall_cijantung", "Mall Cijantung", "mall", "Jakarta Timur", -6.3155, 106.8605, []),
    ("buaran_plaza", "Buaran Plaza", "mall", "Jakarta Timur", -6.2165, 106.9265, []),
    ("pejaten_village", "Pejaten Village", "mall", "Jakarta Selatan", -6.2780, 106.8285, []),
    ("margo_city", "Margo City", "mall", "Kota Depok", -6.3725, 106.8345, ["margonda", "margocity"]),
    ("depok_town_square", "Depok Town Square", "mall", "Kota Depok", -6.3720, 106.8320, ["detos"]),
    ("cibubur_junction", "Cibubur Junction", "mall", "Jakarta Timur", -6.3685, 106.8935, ["cibubur"]),
    ("living_world_kota_wisata", "Living World Kota Wisata Cibubur", "mall", "Kabupaten Bogor", -6.3720, 106.9230, ["kota wisata"]),
    ("botani_square", "Botani Square", "mall", "Kota Bogor", -6.6015, 106.8065, ["botsquare"]),
    ("bogor_trade_mall", "Bogor Trade Mall", "mall", "Kota Bogor", -6.6045, 106.7975, ["btm"]),
    ("cibinong_city_mall", "Cibinong City Mall", "mall", "Kabupaten Bogor", -6.4815, 106.8540, ["ccm"]),
    ("grand_metropolitan", "Grand Metropolitan Mall Bekasi", "mall", "Kota Bekasi", -6.2485, 106.9920, ["grand metropolitan", "gramet"]),
    ("metropolitan_mall_bekasi", "Metropolitan Mall Bekasi", "mall", "Kota Bekasi", -6.2490, 106.9900, ["mega bekasi", "metmall"]),
    ("grand_galaxy_park", "Grand Galaxy Park", "mall", "Kota Bekasi", -6.2700, 106.9720, ["galaxy"]),
    ("bekasi_cyber_park", "Bekasi Cyber Park", "mall", "Kota Bekasi", -6.2475, 107.0050, ["bcp"]),
    ("lippo_cikarang_mall", "Lippo Mall Cikarang", "mall", "Kabupaten Bekasi", -6.3325, 107.1385, ["lippo cikarang", "maxxbox"]),
    ("kawasan_industri_jababeka", "Kawasan Industri Jababeka", "kantor", "Kabupaten Bekasi", -6.2975, 107.1555, ["jababeka"]),
    ("kawasan_mm2100", "Kawasan Industri MM2100", "kantor", "Kabupaten Bekasi", -6.2985, 107.0675, ["mm2100"]),
    ("universitas_indonesia", "Universitas Indonesia (Depok)", "kampus", "Kota Depok", -6.3620, 106.8270, ["ui", "kampus ui"]),
    ("ui_salemba", "Universitas Indonesia Salemba", "kampus", "Jakarta Pusat", -6.1950, 106.8485, ["ui salemba", "fk ui"]),
    ("binus_alam_sutera", "BINUS University Alam Sutera", "kampus", "Kota Tangerang Selatan", -6.2235, 106.6490, ["binus alsut"]),
    ("binus_kemanggisan", "BINUS University Kemanggisan (Anggrek)", "kampus", "Jakarta Barat", -6.2015, 106.7820, ["binus anggrek", "binus syahdan", "binus"]),
    ("umn_gading_serpong", "Universitas Multimedia Nusantara", "kampus", "Kabupaten Tangerang", -6.2565, 106.6185, ["umn"]),
    ("prasetiya_mulya_bsd", "Universitas Prasetiya Mulya BSD", "kampus", "Kabupaten Tangerang", -6.2985, 106.6645, ["prasmul"]),
    ("swiss_german_university", "Swiss German University", "kampus", "Kabupaten Tangerang", -6.3010, 106.6525, ["sgu"]),
    ("trisakti", "Universitas Trisakti", "kampus", "Jakarta Barat", -6.1675, 106.7905, ["usakti"]),
    ("untar", "Universitas Tarumanagara", "kampus", "Jakarta Barat", -6.1690, 106.7895, ["untar"]),
    ("atma_jaya_semanggi", "Universitas Katolik Atma Jaya", "kampus", "Jakarta Selatan", -6.2185, 106.8155, ["atma jaya", "unika atma jaya"]),
    ("unj_rawamangun", "Universitas Negeri Jakarta", "kampus", "Jakarta Timur", -6.1940, 106.8790, ["unj"]),
    ("upn_veteran_jakarta", "UPN Veteran Jakarta", "kampus", "Kota Depok", -6.3155, 106.7950, ["upnvj"]),
    ("gunadarma_depok", "Universitas Gunadarma Depok", "kampus", "Kota Depok", -6.3685, 106.8325, ["gunadarma"]),
    ("ipb_dramaga", "IPB University Dramaga", "kampus", "Kabupaten Bogor", -6.5575, 106.7255, ["ipb"]),
    ("universitas_pancasila", "Universitas Pancasila", "kampus", "Jakarta Selatan", -6.3385, 106.8335, ["univ pancasila"]),
    ("uin_jakarta", "UIN Syarif Hidayatullah Jakarta", "kampus", "Kota Tangerang Selatan", -6.3065, 106.7555, ["uin ciputat", "uin"]),
    ("president_university", "President University", "kampus", "Kabupaten Bekasi", -6.2850, 107.1700, ["presuniv"]),
    ("universitas_mercu_buana", "Universitas Mercu Buana Meruya", "kampus", "Jakarta Barat", -6.2105, 106.7375, ["mercu buana", "umb"]),
    ("perbanas", "ABFI Institute Perbanas", "kampus", "Jakarta Selatan", -6.2235, 106.8365, ["perbanas kuningan"]),
    ("rscm", "RSUPN Dr. Cipto Mangunkusumo", "rumah_sakit", "Jakarta Pusat", -6.1960, 106.8475, ["rscm", "cipto"]),
    ("rs_fatmawati", "RSUP Fatmawati", "rumah_sakit", "Jakarta Selatan", -6.2925, 106.7930, ["fatmawati"]),
    ("rs_persahabatan", "RSUP Persahabatan", "rumah_sakit", "Jakarta Timur", -6.2035, 106.8865, ["persahabatan"]),
    ("rs_harapan_kita", "RS Jantung Harapan Kita", "rumah_sakit", "Jakarta Barat", -6.1855, 106.7980, ["harapan kita"]),
    ("rs_dharmais", "RS Kanker Dharmais", "rumah_sakit", "Jakarta Barat", -6.1865, 106.7975, ["dharmais"]),
    ("rspad_gatot_soebroto", "RSPAD Gatot Soebroto", "rumah_sakit", "Jakarta Pusat", -6.1755, 106.8355, ["rspad"]),
    ("rs_pondok_indah", "RS Pondok Indah", "rumah_sakit", "Jakarta Selatan", -6.2835, 106.7815, ["rspi"]),
    ("rsud_tangerang", "RSUD Kota Tangerang", "rumah_sakit", "Kota Tangerang", -6.1855, 106.6380, []),
    ("rsud_bekasi", "RSUD dr. Chasbullah Abdulmadjid Bekasi", "rumah_sakit", "Kota Bekasi", -6.2420, 106.9965, ["rsud bekasi"]),
    ("rsud_depok", "RSUD Kota Depok", "rumah_sakit", "Kota Depok", -6.4125, 106.8080, []),
    ("rs_pmi_bogor", "RS PMI Bogor", "rumah_sakit", "Kota Bogor", -6.5885, 106.7965, ["pmi bogor"]),
    ("monas", "Monumen Nasional (Monas)", "wisata", "Jakarta Pusat", -6.1754, 106.8272, ["monas", "monumen nasional"]),
    ("kota_tua", "Kota Tua Jakarta (Museum Fatahillah)", "wisata", "Jakarta Barat", -6.1350, 106.8133, ["museum fatahillah", "kota tua"]),
    ("ancol", "Taman Impian Jaya Ancol", "wisata", "Jakarta Utara", -6.1235, 106.8440, ["ancol", "dufan"]),
    ("tmii", "Taman Mini Indonesia Indah", "wisata", "Jakarta Timur", -6.3025, 106.8950, ["tmii", "taman mini"]),
    ("ragunan", "Taman Margasatwa Ragunan", "wisata", "Jakarta Selatan", -6.3125, 106.8205, ["kebun binatang ragunan", "ragunan"]),
    ("gbk", "Gelora Bung Karno (GBK)", "wisata", "Jakarta Pusat", -6.2185, 106.8020, ["gbk", "senayan", "stadion gbk"]),
    ("jis", "Jakarta International Stadium", "wisata", "Jakarta Utara", -6.1240, 106.8635, ["jis"]),
    ("jiexpo", "JIExpo Kemayoran", "wisata", "Jakarta Pusat", -6.1460, 106.8460, ["jiexpo", "prj", "kemayoran"]),
    ("tim_cikini", "Taman Ismail Marzuki", "wisata", "Jakarta Pusat", -6.1895, 106.8390, ["tim", "cikini"]),
    ("istiqlal", "Masjid Istiqlal", "wisata", "Jakarta Pusat", -6.1700, 106.8310, ["istiqlal"]),
    ("katedral_jakarta", "Gereja Katedral Jakarta", "wisata", "Jakarta Pusat", -6.1690, 106.8330, ["katedral"]),
    ("kebun_raya_bogor", "Kebun Raya Bogor", "wisata", "Kota Bogor", -6.5975, 106.7995, ["kebun raya", "istana bogor"]),
    ("taman_safari", "Taman Safari Bogor", "wisata", "Kabupaten Bogor", -6.7175, 106.9505, ["taman safari"]),
    ("scientia_square_park", "Scientia Square Park", "wisata", "Kabupaten Tangerang", -6.2555, 106.6160, ["sqp"]),
    ("bandara_soetta", "Bandara Soekarno-Hatta", "transportasi", "Kota Tangerang", -6.1256, 106.6559, ["soetta", "cgk", "bandara"]),
    ("bandara_halim", "Bandara Halim Perdanakusuma", "transportasi", "Jakarta Timur", -6.2665, 106.8910, ["halim"]),
    ("stasiun_gambir", "Stasiun Gambir", "transportasi", "Jakarta Pusat", -6.1767, 106.8306, ["gambir"]),
    ("stasiun_pasar_senen", "Stasiun Pasar Senen (kereta jarak jauh)", "transportasi", "Jakarta Pusat", -6.1745, 106.8450, []),
    ("whoosh_halim", "Stasiun Kereta Cepat Whoosh Halim", "transportasi", "Jakarta Timur", -6.2465, 106.8840, ["whoosh", "kereta cepat"]),
    ("pelabuhan_tanjung_priok", "Pelabuhan Tanjung Priok", "transportasi", "Jakarta Utara", -6.1045, 106.8830, ["pelabuhan priok"]),
    ("terminal_kampung_rambutan", "Terminal Kampung Rambutan", "transportasi", "Jakarta Timur", -6.3090, 106.8820, ["kampung rambutan"]),
    ("terminal_pulo_gebang", "Terminal Pulo Gebang", "transportasi", "Jakarta Timur", -6.2120, 106.9530, ["pulo gebang"]),
    ("terminal_kalideres", "Terminal Kalideres", "transportasi", "Jakarta Barat", -6.1545, 106.7065, ["kalideres"]),
    ("terminal_baranangsiang", "Terminal Baranangsiang Bogor", "transportasi", "Kota Bogor", -6.6025, 106.8065, ["baranangsiang"]),
    ("terminal_poris_plawad", "Terminal Poris Plawad", "transportasi", "Kota Tangerang", -6.1745, 106.6560, ["poris"]),
    ("bundaran_hi", "Bundaran HI", "kantor", "Jakarta Pusat", -6.1950, 106.8230, ["hi", "bundaran hotel indonesia"]),
    ("scbd", "SCBD (Sudirman Central Business District)", "kantor", "Jakarta Selatan", -6.2260, 106.8085, ["scbd"]),
    ("mega_kuningan", "Mega Kuningan", "kantor", "Jakarta Selatan", -6.2310, 106.8255, ["kuningan"]),
    ("rasuna_said", "Jalan H.R. Rasuna Said", "kantor", "Jakarta Selatan", -6.2195, 106.8310, ["rasuna said", "epicentrum"]),
    ("tb_simatupang", "Perkantoran TB Simatupang", "kantor", "Jakarta Selatan", -6.2920, 106.8150, ["simatupang"]),
    ("mangkuluhur_city", "Gatot Subroto · Semanggi", "kantor", "Jakarta Selatan", -6.2280, 106.8155, ["semanggi", "gatot subroto"]),
    ("dpr_mpr", "Gedung DPR/MPR", "kantor", "Jakarta Pusat", -6.2105, 106.7995, ["dpr", "senayan dpr"]),
    ("balai_kota_jakarta", "Balai Kota DKI Jakarta", "kantor", "Jakarta Pusat", -6.1815, 106.8285, ["balai kota", "medan merdeka selatan"]),
    ("kemayoran_bpkp", "Kawasan Kemayoran", "kantor", "Jakarta Pusat", -6.1590, 106.8530, []),
    ("pulogadung_industri", "Kawasan Industri Pulogadung", "kantor", "Jakarta Timur", -6.1955, 106.9165, ["jiep"]),
    ("puspemkot_tangerang", "Pusat Pemerintahan Kota Tangerang", "kantor", "Kota Tangerang", -6.1780, 106.6305, ["puspemkot"]),
    ("puspemkab_tangerang", "Pusat Pemerintahan Kabupaten Tangerang (Tigaraksa)", "kantor", "Kabupaten Tangerang", -6.2635, 106.4805, ["tigaraksa pemkab"]),
    ("pemkot_bekasi", "Kantor Wali Kota Bekasi", "kantor", "Kota Bekasi", -6.2380, 106.9930, ["pemkot bekasi"]),
    ("pemkab_bogor_cibinong", "Kantor Bupati Bogor (Cibinong)", "kantor", "Kabupaten Bogor", -6.4855, 106.8430, ["pemkab bogor"]),
    ("balai_kota_depok", "Balai Kota Depok", "kantor", "Kota Depok", -6.3955, 106.8215, ["pemkot depok"]),
    ("balai_kota_bogor", "Balai Kota Bogor", "kantor", "Kota Bogor", -6.5955, 106.7935, ["pemkot bogor"]),
    ("bsd_green_office_park", "Green Office Park BSD", "kantor", "Kabupaten Tangerang", -6.3010, 106.6600, ["gop bsd"]),
    ("bintaro_sektor_9", "Bintaro Sektor 9", "perumahan", "Kota Tangerang Selatan", -6.2780, 106.7235, ["bintaro"]),
    ("pamulang", "Pamulang", "perumahan", "Kota Tangerang Selatan", -6.3425, 106.7380, []),
    ("ciputat", "Pasar Ciputat", "perumahan", "Kota Tangerang Selatan", -6.3100, 106.7600, ["ciputat"]),
    ("citra_raya", "Citra Raya Cikupa", "perumahan", "Kabupaten Tangerang", -6.2445, 106.5240, ["cikupa"]),
    ("harapan_indah", "Harapan Indah Bekasi", "perumahan", "Kota Bekasi", -6.1820, 106.9790, ["harapan indah"]),
    ("grand_wisata", "Grand Wisata Bekasi", "perumahan", "Kabupaten Bekasi", -6.2850, 107.0270, ["grand wisata"]),
    ("meikarta", "Meikarta / Orange County", "perumahan", "Kabupaten Bekasi", -6.3230, 107.1470, ["orange county"]),
    ("kota_harapan_indah_jatiasih", "Jatiasih", "perumahan", "Kota Bekasi", -6.3020, 106.9600, ["jatiasih"]),
    ("cileungsi", "Cileungsi", "perumahan", "Kabupaten Bogor", -6.3950, 106.9600, []),
    ("sentul_international_convention", "Sentul International Convention Center", "wisata", "Kabupaten Bogor", -6.5630, 106.8555, ["sicc"]),
    ("cinere_bellevue", "Cinere Bellevue Mall", "mall", "Kota Depok", -6.3220, 106.7840, ["cinere"]),
    ("sawangan", "Sawangan Depok", "perumahan", "Kota Depok", -6.4045, 106.7655, ["sawangan"]),
    ("pantai_indah_kapuk_2", "PIK 2", "wisata", "Kabupaten Tangerang", -6.0530, 106.6935, ["pik2", "pik 2"]),
    ("muara_angke", "Pelabuhan Muara Angke", "transportasi", "Jakarta Utara", -6.1065, 106.7745, ["muara angke"]),
]


def dalam_wilayah(lat, lng):
    return BATAS_WILAYAH["lat_min"] <= lat <= BATAS_WILAYAH["lat_max"] and BATAS_WILAYAH["lng_min"] <= lng <= BATAS_WILAYAH["lng_max"]


def geocode(teks):
    parameter = urllib.parse.urlencode({
        "q": teks,
        "format": "jsonv2",
        "limit": 1,
        "countrycodes": "id",
        "viewbox": f"{BATAS_WILAYAH['lng_min']},{BATAS_WILAYAH['lat_max']},{BATAS_WILAYAH['lng_max']},{BATAS_WILAYAH['lat_min']}",
        "bounded": 1,
    })
    permintaan = urllib.request.Request(f"https://nominatim.openstreetmap.org/search?{parameter}", headers={"User-Agent": AGEN_PENGGUNA})
    with urllib.request.urlopen(permintaan, timeout=10) as respons:
        hasil = json.loads(respons.read().decode("utf-8"))
    return (float(hasil[0]["lat"]), float(hasil[0]["lon"])) if hasil else None


def susun_lokasi(cek_osm):
    daftar = []
    kode_terpakai = set()
    for kode, nama, kategori, kota, lat, lng, alias in DAFTAR_LOKASI:
        if kode in kode_terpakai:
            raise ValueError(f"Kode lokasi ganda: {kode}")
        kode_terpakai.add(kode)
        sumber = "manual"
        if cek_osm:
            try:
                hasil = geocode(nama)
                time.sleep(1.1)
            except Exception as galat:
                hasil = None
                print(f"  ! {nama}: {galat}")
            if hasil:
                jarak = mesin_rute.hitung_jarak_haversine_km(lat, lng, *hasil)
                if jarak <= AMBANG_KOREKSI_KM:
                    lat, lng = hasil
                    sumber = "osm"
                else:
                    print(f"  ? {nama}: OSM berjarak {jarak:.1f} km dari koordinat manual, koordinat manual dipakai")
        if not dalam_wilayah(lat, lng):
            raise ValueError(f"{nama} di luar wilayah Jabodetabek")
        daftar.append({"id": kode, "nama": nama, "kategori": kategori, "kota": kota, "lat": round(lat, 6), "lng": round(lng, 6), "alias": alias, "sumber_koordinat": sumber})
    return daftar


def main():
    pengurai = argparse.ArgumentParser()
    pengurai.add_argument("--tanpa-osm", action="store_true")
    argumen = pengurai.parse_args()
    daftar = susun_lokasi(not argumen.tanpa_osm)
    LOKASI_KELUARAN.write_text(json.dumps({"lokasi": daftar}, ensure_ascii=False, indent=1), encoding="utf-8")
    jumlah_osm = sum(1 for item in daftar if item["sumber_koordinat"] == "osm")
    print(f"{len(daftar)} lokasi ditulis ke {LOKASI_KELUARAN.relative_to(FOLDER_PROYEK)} ({jumlah_osm} koordinat dikoreksi/dikonfirmasi OSM)")


if __name__ == "__main__":
    main()
