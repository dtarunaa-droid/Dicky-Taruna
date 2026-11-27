#!/usr/bin/env bash
# Pasang semua tool ganti-background: RVM, MatAnyone, IC-Light + model.
# Aman dijalankan ulang (langkah yang sudah selesai dilewati).
# Butuh akses jaringan ke github.com, PyPI, dan Hugging Face (huggingface.co + CDN-nya).
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$(pwd)

clone() {  # clone <url> <dir> <commit>
  if [ ! -d "$2/.git" ]; then
    git clone -q "$1" "$2"
    git -C "$2" checkout -q "$3"
  fi
}
fetch() {  # fetch <url> <dest>
  [ -s "$2" ] || { mkdir -p "$(dirname "$2")"; curl -sSL --fail --retry 5 --retry-all-errors --retry-delay 3 -C - -o "$2.part" "$1" && mv "$2.part" "$2"; }
}

echo "[1/5] Clone repo"
clone https://github.com/PeterL1n/RobustVideoMatting.git RobustVideoMatting 53d74c6826735f01f4406b5ca9075eee27bec094
clone https://github.com/pq-yang/MatAnyone.git          MatAnyone          e5ddc534c1fff9bb9e54cf476095d29071b7cb4f
clone https://github.com/lllyasviel/IC-Light.git        IC-Light           bcf3f29ca85be8a4686215f477b546f5030be8b7

echo "[2/5] Patch supaya jalan di PyTorch/PyAV terbaru"
for r in RobustVideoMatting MatAnyone; do
  if git -C "$r" apply --check "$ROOT/patches/$r.patch" 2>/dev/null; then
    git -C "$r" apply "$ROOT/patches/$r.patch"
  fi
done

echo "[3/5] Python venv + paket (CPU)"
[ -d venv ] || python3 -m venv venv
# shellcheck disable=SC1091
. venv/bin/activate
pip install -q --upgrade pip
pip install -q torch==2.15.0 torchvision==0.29.2
pip install -q -e MatAnyone
pip install -q -r requirements.txt

echo "[4/5] Model RVM, MatAnyone, IC-Light"
fetch https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3.pth RobustVideoMatting/weights/rvm_mobilenetv3.pth
fetch https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_resnet50.pth    RobustVideoMatting/weights/rvm_resnet50.pth
fetch https://github.com/pq-yang/MatAnyone/releases/download/v1.0.0/matanyone.pth                MatAnyone/pretrained_models/matanyone.pth
fetch https://huggingface.co/lllyasviel/ic-light/resolve/main/iclight_sd15_fbc.safetensors       IC-Light/models/iclight_sd15_fbc.safetensors

echo "[5/5] Model Stable Diffusion 1.5 + rembg"
HF_HUB_DISABLE_PROGRESS_BARS=1 python - <<'PY'
from huggingface_hub import snapshot_download
snapshot_download("stablediffusionapi/realistic-vision-v51",
                  allow_patterns=["tokenizer/*", "text_encoder/*", "vae/*", "unet/*", "model_index.json", "scheduler/*"])
from rembg import new_session
new_session("u2net_human_seg")
PY

echo "Selesai. Aktifkan dengan:  source $ROOT/venv/bin/activate"
