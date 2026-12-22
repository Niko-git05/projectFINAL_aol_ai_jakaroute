const RiwayatJakaRoute = (() => {
    const KUNCI = "jakaroute-riwayat";
    const BATAS = 30;

    function ambil() {
        try {
            const isi = JSON.parse(localStorage.getItem(KUNCI));
            return Array.isArray(isi) ? isi : [];
        } catch {
            return [];
        }
    }

    function tulis(daftar) {
        try {
            localStorage.setItem(KUNCI, JSON.stringify(daftar.slice(0, BATAS)));
        } catch {
            return false;
        }
        return true;
    }

    function ringkasModa(tahap, jenis) {
        const nama = tahap.flatMap((item) => item[jenis].langkah).filter((langkah) => langkah.line !== "JALAN" || langkah.akses).map((langkah) => langkah.nama_line);
        return nama.length ? nama.join(" → ") : "Jalan kaki";
    }

    function tungguSampaiPagi(tahap, jenis) {
        const info = tahap.map((item) => item[jenis].tunggu_lama).find((item) => JakaRoute.tungguSampaiPagi(item));
        return info ? { jam: info.jam_berangkat, besok: Boolean(info.besok) } : null;
    }

    function simpan(hasil, tanggal, parameterRute) {
        const tahap = hasil.detail_tahap || [hasil];
        const jumlahWaktu = (jenis) => tahap.reduce((total, item) => total + item[jenis].waktu_total_menit, 0);
        const permintaan = hasil.permintaan;
        const parameter = new URLSearchParams(parameterRute);
        parameter.set("jam", permintaan.jam_teks);
        parameter.delete("tanggal");
        parameter.set("hari", permintaan.akhir_pekan ? "akhir_pekan" : "hari_kerja");
        const kunci = `${hasil.titik.map((titik) => titik.kode).join("|")}#${tanggal}`;
        const baru = {
            id: Date.now(),
            kunci,
            asal: permintaan.nama_asal,
            tujuan: permintaan.nama_tujuan,
            singgah: hasil.titik.length - 2,
            tanggal,
            jam: permintaan.jam_teks,
            baseline_waktu: jumlahWaktu("baseline"),
            ai_waktu: jumlahWaktu("ai"),
            moda_baseline: ringkasModa(tahap, "baseline"),
            moda_ai: ringkasModa(tahap, "ai"),
            tunda_standar: tungguSampaiPagi(tahap, "baseline"),
            tunda_ai: tungguSampaiPagi(tahap, "ai"),
            parameter: parameter.toString(),
            sebenarnya: null,
        };
        const daftar = ambil();
        if (daftar.some((item) => item.kunci === kunci && item.sebenarnya && item.jam === baru.jam)) return;
        tulis([baru, ...daftar.filter((item) => item.kunci !== kunci || item.sebenarnya)]);
    }

    return {
        ambil,
        simpan,
        catatWaktu: (id, menit) => tulis(ambil().map((item) => (item.id === id ? { ...item, sebenarnya: menit } : item))),
        kosongkan: () => localStorage.removeItem(KUNCI),
    };
})();
