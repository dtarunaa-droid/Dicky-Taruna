# Pantau Threads Wedding

Skrip gratis untuk memantau tag wedding di Threads dan mencari calon pengantin yang minta rekomendasi WO/vendor.

- `ambil-threads.js` — membaca halaman tag Threads publik (tanpa login) dengan Chromium/Playwright. Output JSON `{tag: [{url, waktu, teks, prospek, kata_kunci, sebut_vendor}]}`.
  - `prospek=true` jika teks memuat kata kunci seperti **vendor**, **WO**, **Wedding Organizer**, **Wedding Planner**, cari, rekomendasi, spill, tanya, butuh, looking for.
  - `sebut_vendor=true` jika postingan menyebut kata "vendor"; `sebut_wo=true` jika menyebut WO, Wedding Organizer, atau Wedding Planner.
- `md2pdf.js` — ubah laporan Markdown ke PDF A4 landscape (pandoc + Chromium).

```bash
node ambil-threads.js > hasil.json
node md2pdf.js laporan-2026-11-29.md
```

Butuh akses jaringan ke `www.threads.com` dan `*.cdninstagram.com`. Hanya untuk membaca postingan publik; jangan menghubungi akun secara otomatis.
