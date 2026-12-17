const KalenderJakaRoute = (() => {
    const NAMA_BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"];
    const HARI_SINGKAT = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"];
    const GESER_TOMBOL = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 };
    const duaAngka = (nilai) => String(nilai).padStart(2, "0");

    function buat(wadah, saatDipilih) {
        const pilih = wadah.querySelector("select");
        const tombol = wadah.querySelector(".tombol-kalender");
        const teks = tombol.querySelector(".teks-tanggal");
        const panel = wadah.querySelector(".panel-kalender");
        const opsi = [...pilih.options];
        const opsiPerTanggal = new Map(opsi.map((item) => [item.value, item]));
        const daftarBulan = [...new Set(opsi.map((item) => item.value.slice(0, 7)))];
        let bulan = daftarBulan[0];

        function kotakTanggal(tanggal, nomor) {
            const item = opsiPerTanggal.get(tanggal);
            if (!item) return `<button type="button" class="kotak-tanggal" disabled>${nomor}</button>`;
            const terpilih = tanggal === pilih.value;
            const kelas = ["kotak-tanggal", terpilih && "terpilih", item === opsi[0] && "hari-ini", item.dataset.kategori === "akhir_pekan" && "merah", item.dataset.libur && "libur"].filter(Boolean).join(" ");
            return `<button type="button" class="${kelas}" data-tanggal="${tanggal}" aria-pressed="${terpilih}" aria-label="${JakaRoute.amankanHtml(item.textContent)}" tabindex="${terpilih ? 0 : -1}">${nomor}</button>`;
        }

        function gambar() {
            const [tahun, nomorBulan] = bulan.split("-").map(Number);
            const kosong = (new Date(Date.UTC(tahun, nomorBulan - 1, 1)).getUTCDay() + 6) % 7;
            const jumlahHari = new Date(Date.UTC(tahun, nomorBulan, 0)).getUTCDate();
            const posisi = daftarBulan.indexOf(bulan);
            const libur = opsi.filter((item) => item.dataset.libur && item.value.startsWith(bulan));
            panel.innerHTML = `
                <div class="kepala-kalender">
                    <button type="button" data-geser-bulan="-1" aria-label="Bulan sebelumnya"${posisi === 0 ? " disabled" : ""}>‹</button>
                    <strong aria-live="polite">${NAMA_BULAN[nomorBulan - 1]} ${tahun}</strong>
                    <button type="button" data-geser-bulan="1" aria-label="Bulan berikutnya"${posisi === daftarBulan.length - 1 ? " disabled" : ""}>›</button>
                </div>
                <div class="grid-kalender">
                    ${HARI_SINGKAT.map((nama) => `<span class="nama-hari" aria-hidden="true">${nama}</span>`).join("")}
                    ${"<span></span>".repeat(kosong)}
                    ${Array.from({ length: jumlahHari }, (_, indeks) => kotakTanggal(`${bulan}-${duaAngka(indeks + 1)}`, indeks + 1)).join("")}
                </div>
                ${libur.length ? `<ul class="daftar-libur">${libur.map((item) => `<li><strong>${Number(item.value.slice(8))}</strong> ${JakaRoute.amankanHtml(item.dataset.libur)}</li>`).join("")}</ul>` : ""}`;
            if (!panel.querySelector('[tabindex="0"]')) panel.querySelector("[data-tanggal]").tabIndex = 0;
        }

        function fokus(tanggal) {
            const kotak = panel.querySelector(`[data-tanggal="${tanggal}"]`);
            if (kotak) kotak.focus();
        }

        function buka() {
            bulan = pilih.value.slice(0, 7);
            gambar();
            panel.hidden = false;
            tombol.setAttribute("aria-expanded", "true");
            fokus(pilih.value);
            panel.scrollIntoView({ block: "nearest" });
        }

        function tutup(kembalikanFokus = false) {
            if (panel.hidden) return;
            panel.hidden = true;
            tombol.setAttribute("aria-expanded", "false");
            if (kembalikanFokus) tombol.focus();
        }

        function segarkan() {
            teks.textContent = pilih.selectedOptions[0].textContent;
        }

        tombol.addEventListener("click", () => (panel.hidden ? buka() : tutup()));
        panel.addEventListener("click", (kejadian) => {
            const geser = kejadian.target.closest("[data-geser-bulan]");
            if (geser) {
                bulan = daftarBulan[daftarBulan.indexOf(bulan) + Number(geser.dataset.geserBulan)];
                gambar();
                panel.querySelector('[tabindex="0"]').focus();
                return;
            }
            const kotak = kejadian.target.closest("[data-tanggal]");
            if (!kotak) return;
            pilih.value = kotak.dataset.tanggal;
            segarkan();
            tutup(true);
            saatDipilih();
        });
        panel.addEventListener("keydown", (kejadian) => {
            const kotak = kejadian.target.closest("[data-tanggal]");
            const geser = GESER_TOMBOL[kejadian.key];
            if (!kotak || !geser) return;
            kejadian.preventDefault();
            const tujuan = opsi[opsi.indexOf(opsiPerTanggal.get(kotak.dataset.tanggal)) + geser];
            if (!tujuan) return;
            if (!tujuan.value.startsWith(bulan)) {
                bulan = tujuan.value.slice(0, 7);
                gambar();
            }
            fokus(tujuan.value);
        });
        wadah.addEventListener("keydown", (kejadian) => {
            if (kejadian.key === "Escape") tutup(true);
        });
        document.addEventListener("click", (kejadian) => {
            if (!kejadian.composedPath().includes(wadah)) tutup();
        });
        wadah.addEventListener("focusout", (kejadian) => {
            if (kejadian.relatedTarget && !wadah.contains(kejadian.relatedTarget)) tutup();
        });
        segarkan();
        return { segarkan };
    }

    return { buat };
})();
