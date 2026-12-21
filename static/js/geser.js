(() => {
    const JEDA = 6000;
    document.querySelectorAll("[data-geser]").forEach((kartu) => {
        const jalur = kartu.querySelector(".jalur-geser");
        const slide = [...jalur.children];
        const titik = [...kartu.querySelectorAll(".titik-geser button")];
        const tombolJeda = kartu.querySelector("[data-jeda]");
        const gerakHalus = !window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        let aktif = 0;
        let berjalan = gerakHalus;
        let ditahan = false;
        let pengatur = null;

        function tandai(indeks) {
            aktif = indeks;
            titik.forEach((tombol, nomor) => tombol.setAttribute("aria-current", String(nomor === indeks)));
        }

        function jadwalkan() {
            clearTimeout(pengatur);
            if (berjalan && !ditahan && !document.hidden) pengatur = setTimeout(() => buka(aktif + 1), JEDA);
        }

        function buka(indeks) {
            const sasaran = (indeks + slide.length) % slide.length;
            jalur.scrollTo({ left: slide[sasaran].offsetLeft - slide[0].offsetLeft, behavior: gerakHalus ? "smooth" : "auto" });
            tandai(sasaran);
            jadwalkan();
        }

        function aturBerjalan(nyala) {
            berjalan = nyala;
            tombolJeda.classList.toggle("berhenti", !nyala);
            const label = nyala ? "Hentikan geser otomatis" : "Jalankan geser otomatis";
            tombolJeda.setAttribute("aria-label", label);
            tombolJeda.title = label;
            jadwalkan();
        }

        function tahan(nilai) {
            ditahan = nilai;
            jadwalkan();
        }

        let akhirGeser = null;
        jalur.addEventListener("scroll", () => {
            clearTimeout(akhirGeser);
            akhirGeser = setTimeout(() => {
                const indeks = Math.round(jalur.scrollLeft / jalur.clientWidth);
                if (indeks !== aktif) {
                    tandai(indeks);
                    jadwalkan();
                }
            }, 140);
        }, { passive: true });
        kartu.querySelector("[data-arah='-1']").addEventListener("click", () => buka(aktif - 1));
        kartu.querySelector("[data-arah='1']").addEventListener("click", () => buka(aktif + 1));
        titik.forEach((tombol, nomor) => tombol.addEventListener("click", () => buka(nomor)));
        tombolJeda.addEventListener("click", () => aturBerjalan(!berjalan));
        kartu.addEventListener("pointerenter", (kejadian) => { if (kejadian.pointerType === "mouse") tahan(true); });
        kartu.addEventListener("pointerleave", (kejadian) => { if (kejadian.pointerType === "mouse") tahan(false); });
        kartu.addEventListener("focusin", (kejadian) => { if (kejadian.target.matches(":focus-visible")) tahan(true); });
        kartu.addEventListener("focusout", () => tahan(kartu.matches(":hover")));
        document.addEventListener("visibilitychange", jadwalkan);
        window.addEventListener("resize", () => { jalur.scrollLeft = slide[aktif].offsetLeft - slide[0].offsetLeft; });
        tandai(0);
        aturBerjalan(berjalan);
    });
})();
