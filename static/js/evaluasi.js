(async () => {
    const J = JakaRoute;
    let data;
    try {
        data = await J.ambilJson("/api/evaluasi");
    } catch (galat) {
        document.getElementById("grid-kpi").innerHTML = `<article class="kartu"><p class="pesan-error">${J.amankanHtml(galat.message)}</p></article>`;
        return;
    }
    const kpi = data.kpi;

    function kartuAkurasi(label, persen, jelaskan) {
        if (persen === null || persen === undefined) return null;
        const teks = Number(persen).toLocaleString("id-ID", { minimumFractionDigits: 1, maximumFractionDigits: 1 });
        return { label, nilai: `${teks}%`, persen, catatan: `Sekitar <strong>${J.formatAngka(persen, 0)} dari 100 kali</strong>, ${jelaskan}` };
    }

    function renderKpi() {
        const kartu = [
            kartuAkurasi("Saran rute yang tepat", kpi.akurasi_keputusan_persen, "JakaRoute benar menentukan kapan perlu pindah rute dan kapan rute standar sudah cukup."),
            kartuAkurasi("Tebakan kepadatan yang tepat", kpi.akurasi_ml_persen, "tebakan Sepi, Sedang, atau Padat sesuai dengan kondisi saat diuji."),
            {
                label: "Rata-rata waktu dihemat",
                nilai: J.formatDurasi(kpi.rata_hemat_menit),
                catatan: `Per perjalanan dibanding rute standar. Lebih cepat di ${kpi.jumlah_skenario_lebih_cepat} dari ${kpi.jumlah_skenario} contoh; sisanya rute standar memang sudah terbaik.`,
            },
            {
                label: "Cakupan Jabodetabek",
                nilai: `${kpi.jumlah_simpul} titik`,
                catatan: `${kpi.jumlah_lin} lin KRL, MRT, LRT, dan bus di ${kpi.jumlah_wilayah} kota/kabupaten. Satu rute dihitung dalam ±${J.formatAngka(kpi.rata_ms_komputasi, 1)} milidetik.`,
            },
        ].filter(Boolean);
        document.getElementById("grid-kpi").innerHTML = kartu.map((item) => `<article class="kartu kartu-kpi"><span class="label-kpi">${item.label}</span><div class="nilai-kpi">${item.nilai}</div>${item.persen !== undefined ? `<div class="meter-kpi" aria-hidden="true"><span style="width: ${Number(item.persen)}%"></span></div>` : ""}<p class="catatan-kecil">${item.catatan}</p></article>`).join("");
    }

    function renderTabel() {
        document.getElementById("tabel-skenario").innerHTML = `
            <thead><tr><th>Skenario</th><th>Rute standar</th><th>Rute JakaRoute</th><th class="angka">Waktu dihemat</th></tr></thead>
            <tbody>${data.skenario.map((baris, indeks) => {
                const skenario = data.daftar_skenario[indeks];
                const tautan = `/?asal=${skenario.asal}&tujuan=${skenario.tujuan}&jam=${skenario.jam}&prioritas=${skenario.prioritas}&ramah=${skenario.ramah_disabilitas ? 1 : 0}&hari=${skenario.akhir_pekan ? "akhir_pekan" : "hari_kerja"}`;
                const hemat = baris.hemat_waktu_menit;
                const teksHemat = hemat > 0.5 ? `<strong class="teks-baik">${J.formatDurasi(hemat)}</strong><span class="catatan-kecil blok">${J.formatAngka(baris.hemat_waktu_persen)}% lebih cepat</span>` : hemat < -0.5 ? `<span class="teks-kedua">+${J.formatDurasi(-hemat)}</span><span class="catatan-kecil blok">lebih lama, tapi lebih sepi</span>` : `<span class="teks-kedua">Rute sama</span>`;
                return `<tr>
                    <td><strong>${baris.kode}</strong> · <a href="${tautan}">${J.amankanHtml(baris.asal)} → ${J.amankanHtml(baris.tujuan)}</a><span class="catatan-kecil blok">${J.amankanHtml(baris.kategori_hari)} ${baris.jam} · ${J.amankanHtml(baris.fokus)}${baris.ramah_disabilitas ? " · ♿" : ""}</span></td>
                    <td><strong>${J.formatDurasi(baris.baseline_waktu)}</strong><span class="catatan-kecil blok">${J.amankanHtml(baris.moda_baseline)}</span></td>
                    <td><strong>${J.formatDurasi(baris.ai_waktu)}</strong><span class="catatan-kecil blok">${J.amankanHtml(baris.moda_ai)}</span></td>
                    <td class="angka">${teksHemat}</td>
                </tr>`;
            }).join("")}</tbody>`;
    }

    renderKpi();
    renderTabel();
})();
