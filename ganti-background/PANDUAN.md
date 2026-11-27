# Ganti Background Video — Panduan

Ganti background video manusia asli ke lokasi mana pun, 100% gratis dan open-source:
**RVM** / **MatAnyone** (memisahkan orang) + **IC-Light** (menyamakan cahaya) + **FFmpeg**.
Jalan di CPU (tanpa GPU).

## Instalasi (sekali per mesin/sesi baru, ±10–15 menit, ±8 GB)
Butuh: Python 3, git, curl, ffmpeg, dan akses ke github.com, PyPI, serta Hugging Face.
```bash
cd ganti-background
bash setup.sh
```
`setup.sh` meng-clone RVM, MatAnyone, IC-Light (commit yang sudah dites), memasang patch di folder
`patches/`, membuat `venv/`, lalu mengunduh semua model.

## Aktifkan dulu (setiap buka terminal baru)
```bash
cd ganti-background && source venv/bin/activate
```

## Pemakaian
```bash
# RVM: cepat, semua orang di video dipertahankan
python ganti_bg.py video_saya.mp4 background.jpg

# Background berupa video (otomatis di-loop)
python ganti_bg.py video_saya.mp4 jalanan_tokyo.mp4

# RVM model akurat (lebih lambat)
python ganti_bg.py video_saya.mp4 background.jpg --rvm-model resnet50

# MatAnyone: tepi rambut paling halus, fokus 1 orang (mask frame pertama dibuat otomatis)
python ganti_bg.py video_saya.mp4 background.jpg --engine matanyone

# MatAnyone dengan mask sendiri (PNG hitam-putih, putih = orang yang dipilih)
python ganti_bg.py video_saya.mp4 background.jpg --engine matanyone --mask mask.png

# Hanya orangnya, background transparan (.mov ProRes 4444) untuk diedit di CapCut/Premiere/DaVinci
python ganti_bg.py video_saya.mp4 --transparan

# + Relight: samakan cahaya & warna orang dengan lokasi baru (IC-Light)
python ganti_bg.py video_saya.mp4 pantai_sunset.jpg --relight --relight-prompt "warm sunset light"
#   --relight-strength 0.5   (lebih halus; default 0.8, maksimal 1.0)

# IC-Light untuk FOTO (relight penuh, termasuk arah cahaya)
python relight.py orang.png background.jpg -o hasil.png --prompt "soft window light from left"
```

**Cara kerja `--relight` di video:** IC-Light dijalankan pada satu frame kunci (frame tengah).
Tone warna/cahaya hasilnya lalu ditransfer ke semua frame. Ini sengaja: menjalankan IC-Light per frame
membuat video berkedip, detail wajah rusak, dan di CPU butuh ±1 menit per frame.
Konsekuensinya, yang ikut adalah warna dan kecerahan keseluruhan, bukan bayangan atau arah cahaya per bagian tubuh.

Hasil disimpan di folder `output/`. Audio asli ikut terbawa.

## Kecepatan (CPU, tanpa GPU, video 720p)
| Engine | Kecepatan | 1 menit video (30fps) |
|---|---|---|
| RVM mobilenetv3 | ~4 frame/detik | ± 8 menit |
| MatAnyone | ~0,4 frame/detik | ± 75 menit |
| + `--relight` | +1–2 menit (sekali saja) | +1–2 menit |

Tips: tes dulu pakai potongan pendek, atau turunkan resolusi ke 720p.

## Isi folder (setelah setup.sh)
- `RobustVideoMatting/` beserta bobot model di `weights/` (mobilenetv3 & resnet50)
- `MatAnyone/` beserta bobot model di `pretrained_models/matanyone.pth`
- `rembg` (u2net_human_seg) untuk membuat mask otomatis
- `ffmpeg` untuk menggabungkan video
- `IC-Light/` beserta model di `IC-Light/models/iclight_sd15_fbc.safetensors`, base model Stable Diffusion 1.5
  (`realistic-vision-v51`) di `~/.cache/huggingface`
- `relight.py`: IC-Light versi CPU (dipakai otomatis oleh `--relight`)
- `venv/`: Python + PyTorch (CPU)

## Patch (`patches/`, dipasang otomatis oleh setup.sh) (supaya jalan di PyTorch/PyAV versi baru)
- RVM `inference_utils.py`: perbaikan frame rate & ukuran writer untuk PyAV baru, bitrate dinaikkan ke 8 Mbps
- MatAnyone: pembaca video diganti ke PyAV (`torchvision.io.read_video` sudah dihapus), backbone ImageNet tidak diunduh lagi saat inference

## Lisensi tool pihak ketiga
- RobustVideoMatting: GPL-3.0 (boleh komersial)
- IC-Light: Apache-2.0 (boleh komersial). Model dasar realistic-vision-v51 mengikuti lisensi Stable Diffusion (CreativeML OpenRAIL-M).
- **MatAnyone: S-Lab License 1.0, hanya untuk non-komersial.** Untuk konten berbayar/klien, pakai engine RVM.
