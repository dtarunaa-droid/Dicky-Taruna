#!/usr/bin/env python3
"""Ganti background video manusia asli.

Contoh:
  python ganti_bg.py video.mp4 pantai.jpg                    # RVM (cepat), hasil -> output/
  python ganti_bg.py video.mp4 kota.mp4 --engine matanyone   # MatAnyone (lebih halus, lambat)
  python ganti_bg.py video.mp4 pantai.jpg --relight          # + samakan cahaya dengan lokasi (IC-Light)
  python ganti_bg.py video.mp4 --transparan                  # hanya orang, background transparan (.mov ProRes 4444)
"""
import argparse, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RVM_DIR = ROOT / "RobustVideoMatting"
MAT_DIR = ROOT / "MatAnyone"


def run_rvm(video, out_dir, model):
    sys.path.insert(0, str(RVM_DIR))
    import torch
    from model import MattingNetwork
    from inference import convert_video
    m = MattingNetwork(model).eval()
    m.load_state_dict(torch.load(RVM_DIR / f"weights/rvm_{model}.pth", map_location="cpu"))
    fgr, pha = out_dir / "fgr.mp4", out_dir / "pha.mp4"
    convert_video(m, input_source=str(video), output_type="video",
                  output_foreground=str(fgr), output_alpha=str(pha),
                  downsample_ratio=None, seq_chunk=12)
    return fgr, pha


def first_frame_mask(video, mask_path):
    """Buat mask orang di frame pertama otomatis pakai rembg (dibutuhkan MatAnyone)."""
    import av, numpy as np
    from PIL import Image
    from rembg import new_session, remove
    with av.open(str(video)) as c:
        frame = next(c.decode(video=0)).to_image()
    alpha = remove(frame, session=new_session("u2net_human_seg"), only_mask=True)
    a = (np.array(alpha) > 127).astype("uint8") * 255
    Image.fromarray(a).save(mask_path)


def run_matanyone(video, out_dir, mask):
    if mask is None:
        mask = out_dir / "mask_frame0.png"
        print("Membuat mask frame pertama otomatis (rembg)...")
        first_frame_mask(video, mask)
    subprocess.run([sys.executable, "inference_matanyone.py", "-i", str(video), "-m", str(mask),
                    "-o", str(out_dir)], cwd=MAT_DIR, check=True)
    stem = Path(video).stem
    return out_dir / f"{stem}_fgr.mp4", out_dir / f"{stem}_pha.mp4"


def relight_fgr(fgr, pha, bg, out_path, prompt, strength, work):
    """IC-Light di frame tengah -> transfer tone warna (LAB) ke semua frame foreground."""
    import av, numpy as np
    from fractions import Fraction
    from PIL import Image
    import relight as R

    def frames(path):
        with av.open(str(path)) as c:
            for f in c.decode(video=0):
                yield f.to_ndarray(format="rgb24")

    fg_all = list(frames(fgr))
    pha_all = [f[..., 0] / 255.0 for f in frames(pha)]
    k = len(fg_all) // 2
    is_img = Path(bg).suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
    if is_img:
        bg_img = np.array(Image.open(bg).convert("RGB"))
    else:
        with av.open(str(bg)) as c:
            bg_img = next(c.decode(video=0)).to_ndarray(format="rgb24")

    print(f"  IC-Light pada frame kunci #{k} (CPU, sekitar 1 menit)...")
    relit = R.relight(fg_all[k], pha_all[k], bg_img, prompt)
    Image.fromarray(relit).save(work / "relit_keyframe.png")
    dst = R.lab_stats(relit, pha_all[k])

    with av.open(str(fgr)) as c:
        rate = c.streams.video[0].average_rate or Fraction(30)
    out = av.open(str(out_path), mode="w")
    st = out.add_stream("libx264", rate=Fraction(rate).limit_denominator(1001))
    st.width, st.height = fg_all[0].shape[1], fg_all[0].shape[0]
    st.pix_fmt, st.options = "yuv420p", {"crf": "14"}
    for img, a in zip(fg_all, pha_all):
        new = R.apply_lab(img, R.lab_stats(img, a), dst, strength)
        out.mux(st.encode(av.VideoFrame.from_ndarray(new, format="rgb24")))
    out.mux(st.encode())
    out.close()
    return out_path


def probe_size(video):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                   "-show_entries", "stream=width,height", "-of", "csv=p=0", str(video)])
    w, h = out.decode().strip().split(",")[:2]
    return int(w), int(h)


def composite(video, fgr, pha, bg, out, transparan):
    w, h = probe_size(fgr)
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(fgr), "-i", str(pha)]
    if transparan:
        cmd += ["-i", str(video), "-filter_complex", "[1:v]format=gray[a];[0:v][a]alphamerge,format=yuva444p10le[v]",
                "-map", "[v]", "-map", "2:a?", "-c:v", "prores_ks", "-profile:v", "4444", "-c:a", "pcm_s16le", str(out)]
    else:
        is_img = Path(bg).suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
        cmd += (["-loop", "1"] if is_img else ["-stream_loop", "-1"]) + ["-i", str(bg), "-i", str(video)]
        flt = (f"[1:v]format=gray[a];[0:v][a]alphamerge[fg];"
               f"[2:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[bg];"
               f"[bg][fg]overlay=shortest=1,format=yuv420p[v]")
        cmd += ["-filter_complex", flt, "-map", "[v]", "-map", "3:a?", "-c:v", "libx264", "-crf", "18",
                "-preset", "medium", "-c:a", "aac", "-shortest", str(out)]
    subprocess.run(cmd, check=True)


def main():
    p = argparse.ArgumentParser(description="Ganti background video manusia (RVM / MatAnyone)")
    p.add_argument("video")
    p.add_argument("background", nargs="?", help="gambar (.jpg/.png) atau video background")
    p.add_argument("--engine", choices=["rvm", "matanyone"], default="rvm")
    p.add_argument("--rvm-model", choices=["mobilenetv3", "resnet50"], default="mobilenetv3",
                   help="resnet50 = lebih akurat, lebih lambat")
    p.add_argument("--mask", help="(MatAnyone) mask frame pertama; kalau kosong dibuat otomatis")
    p.add_argument("--transparan", action="store_true", help="output .mov dengan alpha, tanpa background")
    p.add_argument("--relight", action="store_true",
                   help="sesuaikan cahaya/warna orang dengan background (IC-Light)")
    p.add_argument("--relight-prompt", default="", help='mis. "warm sunset light from left"')
    p.add_argument("--relight-strength", type=float, default=0.8, help="0..1, default 0.8")
    p.add_argument("-o", "--output", help="file hasil")
    a = p.parse_args()
    if not a.transparan and not a.background:
        p.error("isi background, atau pakai --transparan")

    video = Path(a.video).resolve()
    (ROOT / "output").mkdir(exist_ok=True)
    out = Path(a.output) if a.output else ROOT / "output" / (
        f"{video.stem}_{a.engine}" + (".mov" if a.transparan else f"_{Path(a.background).stem}.mp4"))
    work = Path(tempfile.mkdtemp(prefix="gbg_", dir=ROOT / "output"))

    print(f"[1/2] Memisahkan orang dari background ({a.engine})...")
    if a.engine == "rvm":
        fgr, pha = run_rvm(video, work, a.rvm_model)
    else:
        fgr, pha = run_matanyone(video, work, Path(a.mask).resolve() if a.mask else None)

    if a.relight:
        if not a.background:
            p.error("--relight butuh background")
        print("[1b] Relight (IC-Light)...")
        fgr = relight_fgr(fgr, pha, Path(a.background).resolve(), work / "fgr_relit.mp4",
                          a.relight_prompt, a.relight_strength, work)

    print("[2/2] Menggabungkan dengan background baru...")
    composite(video, fgr, pha, Path(a.background).resolve() if a.background else None, out, a.transparan)
    print(f"Selesai: {out}\n(file perantara foreground/alpha ada di {work})")


if __name__ == "__main__":
    main()
