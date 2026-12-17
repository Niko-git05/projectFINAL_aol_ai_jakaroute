const PemilihJamJakaRoute = (() => {
    const JUMLAH = { jam: 24, menit: 60 };
    const GESER_TOMBOL = { ArrowUp: -1, ArrowDown: 1, PageUp: -5, PageDown: 5 };
    const duaAngka = (nilai) => String(nilai).padStart(2, "0");
    const gerakHalus = () => (window.matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth");

    function buat(wadah, { keterangan, sekarang, saatDipilih }) {
        const isian = wadah.querySelector("input");
        const tombol = wadah.querySelector(".tombol-jam");
        const teks = tombol.querySelector(".teks-jam");
        const panel = wadah.querySelector(".panel-jam");
        const nilai = { jam: 0, menit: 0 };
        const tujuanGulir = { jam: null, menit: null };
        let saatDibuka = "";

        panel.innerHTML = `
            <div class="kolom-jam">
                ${["jam", "menit"].map((nama) => `<div class="gulir-jam" data-kolom="${nama}" role="spinbutton" tabindex="0" aria-label="${nama === "jam" ? "Jam" : "Menit"}" aria-valuemin="0" aria-valuemax="${JUMLAH[nama] - 1}">
                    ${Array.from({ length: JUMLAH[nama] }, (_, angka) => `<span class="angka-jam" data-angka="${angka}" aria-hidden="true">${duaAngka(angka)}</span>`).join("")}
                </div>`).join('<span class="pemisah-jam" aria-hidden="true">:</span>')}
            </div>
            <p class="keterangan-jam catatan-kecil"></p>
            <div class="aksi-jam">
                <button type="button" class="tombol-teks" data-aksi="sekarang">Sekarang</button>
                <button type="button" class="tombol-selesai" data-aksi="selesai">Selesai</button>
            </div>`;
        const kolom = Object.fromEntries([...panel.querySelectorAll(".gulir-jam")].map((item) => [item.dataset.kolom, item]));
        const tinggiAngka = (nama) => kolom[nama].firstElementChild.offsetHeight;
        const ambil = () => `${duaAngka(nilai.jam)}:${duaAngka(nilai.menit)}`;

        function segarkan() {
            const catatan = keterangan(nilai.jam + nilai.menit / 60);
            isian.value = ambil();
            teks.textContent = ambil();
            wadah.querySelectorAll(".keterangan-jam").forEach((item) => { item.textContent = catatan; });
            Object.entries(kolom).forEach(([nama, item]) => {
                item.setAttribute("aria-valuenow", nilai[nama]);
                item.setAttribute("aria-valuetext", duaAngka(nilai[nama]));
                const lama = item.querySelector(".terpilih");
                if (lama) lama.classList.remove("terpilih");
                item.children[nilai[nama]].classList.add("terpilih");
            });
        }

        function gulirKe(nama, angka, gerak = gerakHalus()) {
            nilai[nama] = (angka + JUMLAH[nama]) % JUMLAH[nama];
            segarkan();
            if (panel.hidden) return;
            const posisi = nilai[nama] * tinggiAngka(nama);
            tujuanGulir[nama] = Math.abs(kolom[nama].scrollTop - posisi) > 1 ? posisi : null;
            kolom[nama].scrollTo({ top: posisi, behavior: gerak });
        }

        function atur(teksJam) {
            const [jam, menit] = teksJam.split(":").map(Number);
            gulirKe("jam", jam, "auto");
            gulirKe("menit", menit, "auto");
        }

        function buka() {
            saatDibuka = ambil();
            panel.hidden = false;
            tombol.setAttribute("aria-expanded", "true");
            atur(saatDibuka);
            kolom.jam.focus({ preventScroll: true });
            panel.scrollIntoView({ block: "nearest" });
        }

        function tutup(kembalikanFokus = false) {
            if (panel.hidden) return;
            panel.hidden = true;
            tombol.setAttribute("aria-expanded", "false");
            if (kembalikanFokus) tombol.focus();
            if (ambil() !== saatDibuka) saatDipilih(ambil());
        }

        Object.entries(kolom).forEach(([nama, item]) => {
            let ketikan = "";
            let jedaKetik = null;
            item.addEventListener("scroll", () => {
                if (panel.hidden) return;
                if (tujuanGulir[nama] !== null) {
                    if (Math.abs(item.scrollTop - tujuanGulir[nama]) <= 1) tujuanGulir[nama] = null;
                    return;
                }
                const angka = Math.min(JUMLAH[nama] - 1, Math.max(0, Math.round(item.scrollTop / tinggiAngka(nama))));
                if (angka === nilai[nama]) return;
                nilai[nama] = angka;
                segarkan();
            }, { passive: true });
            ["wheel", "touchstart", "pointerdown"].forEach((jenis) => item.addEventListener(jenis, () => { tujuanGulir[nama] = null; }, { passive: true }));
            item.addEventListener("click", (kejadian) => {
                const angka = kejadian.target.closest("[data-angka]");
                if (angka) gulirKe(nama, Number(angka.dataset.angka));
            });
            item.addEventListener("keydown", (kejadian) => {
                if (GESER_TOMBOL[kejadian.key]) gulirKe(nama, nilai[nama] + GESER_TOMBOL[kejadian.key], "auto");
                else if (kejadian.key === "Home") gulirKe(nama, 0, "auto");
                else if (kejadian.key === "End") gulirKe(nama, JUMLAH[nama] - 1, "auto");
                else if (kejadian.key === "ArrowRight") kolom.menit.focus({ preventScroll: true });
                else if (kejadian.key === "ArrowLeft") kolom.jam.focus({ preventScroll: true });
                else if (kejadian.key === "Enter") tutup(true);
                else if (/^\d$/.test(kejadian.key)) {
                    clearTimeout(jedaKetik);
                    ketikan = Number(ketikan + kejadian.key) < JUMLAH[nama] ? (ketikan + kejadian.key).slice(-2) : kejadian.key;
                    jedaKetik = setTimeout(() => { ketikan = ""; }, 1200);
                    gulirKe(nama, Number(ketikan), "auto");
                } else return;
                kejadian.preventDefault();
            });
        });
        tombol.addEventListener("click", () => (panel.hidden ? buka() : tutup()));
        panel.addEventListener("click", (kejadian) => {
            const aksi = kejadian.target.closest("[data-aksi]");
            if (!aksi) return;
            if (aksi.dataset.aksi === "sekarang") atur(sekarang());
            else tutup(true);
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
        return { atur, ambil, segarkan };
    }

    return { buat };
})();
