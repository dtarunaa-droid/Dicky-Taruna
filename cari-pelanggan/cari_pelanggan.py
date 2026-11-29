#!/usr/bin/env python3
"""Cari calon pelanggan (prospek) dari Google Maps lewat Google Places API (New).

Contoh:
  export GOOGLE_MAPS_API_KEY=xxxx
  python cari_pelanggan.py "bengkel motor" --area "Bekasi Barat" --area "Bekasi Timur"
  python cari_pelanggan.py "klinik gigi di Bandung" --min-rating 4 --wajib-telepon

Hasil: file CSV dan XLSX berisi nama usaha, alamat, telepon, link WhatsApp,
website, rating, jumlah ulasan, dan link Google Maps.
"""
import argparse
import csv
import os
import re
import sys
import time
from datetime import datetime

import requests

ENDPOINT = "https://places.googleapis.com/v1/places:searchText"
FIELDS = [
    "places.id",
    "places.displayName",
    "places.primaryTypeDisplayName",
    "places.formattedAddress",
    "places.nationalPhoneNumber",
    "places.internationalPhoneNumber",
    "places.websiteUri",
    "places.rating",
    "places.userRatingCount",
    "places.businessStatus",
    "places.googleMapsUri",
    "nextPageToken",
]
COLUMNS = [
    ("nama", "Nama usaha"),
    ("kategori", "Kategori"),
    ("alamat", "Alamat"),
    ("telepon", "Telepon"),
    ("whatsapp", "Link WhatsApp"),
    ("website", "Website"),
    ("rating", "Rating"),
    ("ulasan", "Jumlah ulasan"),
    ("status", "Status"),
    ("maps", "Link Google Maps"),
    ("kata_kunci", "Kata kunci"),
]
STATUS = {
    "OPERATIONAL": "Buka",
    "CLOSED_TEMPORARILY": "Tutup sementara",
    "CLOSED_PERMANENTLY": "Tutup permanen",
}


def link_whatsapp(nomor_internasional):
    """+62 812-3456-7890 -> https://wa.me/6281234567890 (hanya nomor HP Indonesia)."""
    if not nomor_internasional:
        return ""
    angka = re.sub(r"\D", "", nomor_internasional)
    # Nomor HP Indonesia diawali 628; nomor kantor (021, 022, ...) tidak punya WhatsApp pribadi.
    return f"https://wa.me/{angka}" if angka.startswith("628") else ""


def cari(query, api_key, maks, bahasa="id", wilayah="ID"):
    """Text Search dengan paginasi. Google membatasi maksimal 60 hasil per kata kunci."""
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": ",".join(FIELDS),
    }
    body = {"textQuery": query, "languageCode": bahasa, "regionCode": wilayah, "pageSize": 20}
    hasil = []
    while len(hasil) < maks:
        r = requests.post(ENDPOINT, json=body, headers=headers, timeout=30)
        if r.status_code != 200:
            try:
                pesan = r.json().get("error", {}).get("message", r.text)
            except ValueError:
                pesan = r.text
            raise SystemExit(f"Gagal ({r.status_code}) untuk '{query}': {pesan}")
        data = r.json()
        hasil.extend(data.get("places", []))
        token = data.get("nextPageToken")
        if not token:
            break
        body["pageToken"] = token
        time.sleep(2)  # token halaman berikutnya butuh jeda singkat sebelum aktif
    return hasil[:maks]


def ubah_baris(p, kata_kunci):
    return {
        "nama": p.get("displayName", {}).get("text", ""),
        "kategori": p.get("primaryTypeDisplayName", {}).get("text", ""),
        "alamat": p.get("formattedAddress", ""),
        "telepon": p.get("nationalPhoneNumber", ""),
        "whatsapp": link_whatsapp(p.get("internationalPhoneNumber", "")),
        "website": p.get("websiteUri", ""),
        "rating": p.get("rating", ""),
        "ulasan": p.get("userRatingCount", ""),
        "status": STATUS.get(p.get("businessStatus", ""), p.get("businessStatus", "")),
        "maps": p.get("googleMapsUri", ""),
        "kata_kunci": kata_kunci,
    }


def simpan_csv(baris, path):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig agar rapi di Excel
        w = csv.writer(f)
        w.writerow([judul for _, judul in COLUMNS])
        for b in baris:
            w.writerow([b[k] for k, _ in COLUMNS])


def simpan_xlsx(baris, path):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Prospek"
    ws.append([judul for _, judul in COLUMNS])
    for sel in ws[1]:
        sel.font = Font(bold=True, color="FFFFFF")
        sel.fill = PatternFill("solid", fgColor="1F6F50")
    for b in baris:
        ws.append([b[k] for k, _ in COLUMNS])
    link_kolom = {i + 1 for i, (k, _) in enumerate(COLUMNS) if k in ("whatsapp", "website", "maps")}
    for row in ws.iter_rows(min_row=2):
        for sel in row:
            if sel.column in link_kolom and sel.value:
                sel.hyperlink = sel.value
                sel.font = Font(color="0563C1", underline="single")
    lebar = {"nama": 32, "kategori": 18, "alamat": 50, "telepon": 16, "whatsapp": 28,
             "website": 30, "rating": 8, "ulasan": 10, "status": 14, "maps": 30, "kata_kunci": 24}
    for i, (k, _) in enumerate(COLUMNS):
        ws.column_dimensions[ws.cell(1, i + 1).column_letter].width = lebar[k]
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)


def main():
    ap = argparse.ArgumentParser(description="Cari calon pelanggan dari Google Maps.")
    ap.add_argument("query", help='Jenis usaha, mis. "bengkel motor" atau "klinik gigi di Bandung"')
    ap.add_argument("--area", action="append", default=[],
                    help="Area/kota (bisa diulang). Tiap area dicari terpisah, jadi hasil bisa > 60.")
    ap.add_argument("--maks", type=int, default=60, help="Maks hasil per kata kunci (maks 60, default 60)")
    ap.add_argument("--min-rating", type=float, default=0, help="Buang usaha dengan rating di bawah ini")
    ap.add_argument("--wajib-telepon", action="store_true", help="Hanya simpan usaha yang punya nomor telepon")
    ap.add_argument("--termasuk-tutup", action="store_true", help="Ikutkan usaha yang tutup permanen")
    ap.add_argument("--output", help="Nama file tanpa ekstensi (default: prospek_<query>_<waktu>)")
    args = ap.parse_args()

    api_key = os.environ.get("GOOGLE_MAPS_API_KEY")
    if not api_key:
        sys.exit("Isi dulu API key:  export GOOGLE_MAPS_API_KEY=xxxx   (lihat PANDUAN.md)")

    kata_kunci = [f"{args.query} di {a}" for a in args.area] or [args.query]
    semua, sudah = [], set()
    for q in kata_kunci:
        tempat = cari(q, api_key, min(args.maks, 60))
        baru = 0
        for p in tempat:
            if p.get("id") in sudah:
                continue  # usaha yang sama muncul di dua area
            sudah.add(p.get("id"))
            b = ubah_baris(p, q)
            if not args.termasuk_tutup and p.get("businessStatus") == "CLOSED_PERMANENTLY":
                continue
            if args.wajib_telepon and not b["telepon"]:
                continue
            if args.min_rating and (b["rating"] == "" or b["rating"] < args.min_rating):
                continue
            semua.append(b)
            baru += 1
        print(f"  {q}: {len(tempat)} ditemukan, {baru} disimpan")

    if not semua:
        sys.exit("Tidak ada hasil yang cocok. Coba kata kunci lain atau longgarkan filter.")

    nama = args.output or "prospek_{}_{}".format(
        re.sub(r"[^a-z0-9]+", "-", args.query.lower()).strip("-"), datetime.now().strftime("%Y%m%d-%H%M"))
    simpan_csv(semua, nama + ".csv")
    simpan_xlsx(semua, nama + ".xlsx")
    ada_telp = sum(1 for b in semua if b["telepon"])
    ada_wa = sum(1 for b in semua if b["whatsapp"])
    print(f"\nTotal {len(semua)} prospek ({ada_telp} punya telepon, {ada_wa} nomor HP/WhatsApp).")
    print(f"Tersimpan: {nama}.xlsx dan {nama}.csv")


if __name__ == "__main__":
    main()
