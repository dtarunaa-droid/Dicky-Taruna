# Laporan kegiatan Instagram WO kompetitor

`build_deck.py` membuat deck PPTX (16:9) dari data post Instagram publik.

1. Tarik data lewat Supermetrics, sumber `IGPD2`, report `BusinessDiscoveryMedia`, `last_30_days`, akun:
   jevahre.enterprise, alisshabride, premiere_wo, karabrides, luvewedding, ohana_enterprise.
   Field: username, post_timestamp, post_type, post_permalink, post_caption, post_likes, post_comments, post_views.
2. Ubah hasilnya jadi `posts.json` (list objek: user, ts, type, link, cap, likes, com, views).
3. Jalankan `python3 build_deck.py laporan.pptx` lalu `soffice --headless --convert-to pdf laporan.pptx`.

Catatan: angka follower dan teks analisis per WO ditulis langsung di skrip (edisi Nov 2026); perbarui setiap bulan.
