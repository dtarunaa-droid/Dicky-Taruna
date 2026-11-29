# Cari Pelanggan dari Google Maps

Ketik jenis usaha dan area, hasilnya file Excel/CSV berisi daftar calon pelanggan:
nama usaha, kategori, alamat, telepon, **link WhatsApp** (khusus nomor HP), website,
rating, jumlah ulasan, status buka/tutup, dan link Google Maps.

Memakai **Google Places API (New)** yang resmi, jadi stabil dan tidak melanggar aturan Google.

## 1. Buat API key (sekali saja, ±10 menit)

1. Buka https://console.cloud.google.com/ dan login dengan akun Google.
2. Buat project baru (mis. "cari-pelanggan").
3. Menu **Billing**: hubungkan kartu kredit/debit. Ini wajib walau pemakaian kecil masuk kuota gratis.
4. Menu **APIs & Services → Library**: cari **Places API (New)** lalu klik **Enable**.
5. Menu **APIs & Services → Credentials → Create credentials → API key**. Salin key-nya.
6. (Disarankan) Klik key tersebut → **API restrictions** → pilih hanya *Places API (New)*.
7. (Disarankan) Menu **Billing → Budgets & alerts**: pasang batas, mis. Rp100.000/bulan, supaya tidak kebobolan.

Biaya: Google memberi kuota gratis bulanan per jenis pemakaian. Data telepon dan website
termasuk kelas harga tertinggi, jadi cek angka terbaru di https://developers.google.com/maps/billing-and-pricing/pricing
sebelum menarik ribuan data.

## 2. Pasang

```bash
cd cari-pelanggan
pip install -r requirements.txt
export GOOGLE_MAPS_API_KEY=key_anda        # Windows (PowerShell): $env:GOOGLE_MAPS_API_KEY="key_anda"
```

## 3. Pakai

```bash
# Satu kata kunci (maks 60 hasil, batas dari Google)
python cari_pelanggan.py "klinik gigi di Bandung"

# Banyak area sekaligus: tiap area dicari terpisah, duplikat otomatis dibuang
python cari_pelanggan.py "bengkel motor" --area "Bekasi Barat" --area "Bekasi Timur" --area "Tambun"

# Hanya yang punya telepon dan rating minimal 4
python cari_pelanggan.py "laundry di Depok" --wajib-telepon --min-rating 4

# Tentukan nama file
python cari_pelanggan.py "toko bangunan di Bogor" --output prospek_bogor
```

| Opsi | Fungsi |
|---|---|
| `--area` | Area/kota, bisa diulang. Cara mendapat lebih dari 60 hasil: pecah per kecamatan. |
| `--maks` | Maks hasil per kata kunci (default dan batas atas 60). |
| `--min-rating` | Buang usaha dengan rating di bawah angka ini. |
| `--wajib-telepon` | Hanya simpan usaha yang punya nomor telepon. |
| `--termasuk-tutup` | Ikutkan usaha yang tutup permanen (default dibuang). |
| `--output` | Nama file hasil, tanpa ekstensi. |

Hasilnya `.xlsx` (header berwarna, filter aktif, link bisa diklik) dan `.csv`.

## Tips

- Kolom **Link WhatsApp** hanya terisi untuk nomor HP (+628...). Nomor kantor (021, 022, ...) biasanya tidak punya WhatsApp.
- Google Maps tidak menyediakan **email**. Untuk email, buka website usahanya (kolom Website).
- Usaha dengan ulasan sedikit dan tanpa website sering jadi target bagus untuk jasa
  pemasaran, pembuatan website, atau sistem kasir.

## Etika & aturan

Data ini memang dipajang publik oleh pemilik usaha, jadi boleh dipakai untuk prospek.
Tapi hubungi secara wajar: perkenalan yang relevan, bukan pesan massal berulang.
Perhatikan **UU PDP (UU 27/2022)**, sediakan cara berhenti dihubungi, dan jangan
spam WhatsApp, karena nomor Anda bisa diblokir.
