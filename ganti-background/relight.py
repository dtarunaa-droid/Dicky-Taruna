#!/usr/bin/env python3
"""IC-Light (background-conditioned) untuk CPU, dipakai oleh ganti_bg.py --relight.

Bisa juga dipakai sendiri untuk foto:
  python relight.py orang.png background.jpg -o hasil.png --prompt "sunset light, warm"
(orang.png sebaiknya PNG transparan; kalau tidak, dipotong otomatis pakai rembg)
"""
import argparse, math
from pathlib import Path

import numpy as np
import torch
import safetensors.torch as sf
from PIL import Image

ROOT = Path(__file__).resolve().parent
IC_DIR = ROOT / "IC-Light"
SD15 = "stablediffusionapi/realistic-vision-v51"
A_PROMPT = "best quality"
N_PROMPT = "lowres, bad anatomy, bad hands, cropped, worst quality"

_pipe = None


def _load():
    global _pipe
    if _pipe is not None:
        return _pipe
    from diffusers import AutoencoderKL, UNet2DConditionModel, StableDiffusionPipeline, DPMSolverMultistepScheduler
    from diffusers.models.attention_processor import AttnProcessor2_0
    from transformers import CLIPTextModel, CLIPTokenizer

    torch.set_num_threads(max(1, torch.get_num_threads()))
    tok = CLIPTokenizer.from_pretrained(SD15, subfolder="tokenizer")
    te = CLIPTextModel.from_pretrained(SD15, subfolder="text_encoder")
    vae = AutoencoderKL.from_pretrained(SD15, subfolder="vae")
    unet = UNet2DConditionModel.from_pretrained(SD15, subfolder="unet")
    te, vae, unet = te.float(), vae.float(), unet.float()  # CPU: semua float32

    with torch.no_grad():  # 4 ch latent + 4 ch foreground + 4 ch background
        conv = torch.nn.Conv2d(12, unet.conv_in.out_channels, unet.conv_in.kernel_size,
                               unet.conv_in.stride, unet.conv_in.padding)
        conv.weight.zero_()
        conv.weight[:, :4].copy_(unet.conv_in.weight)
        conv.bias = unet.conv_in.bias
        unet.conv_in = conv
    offset = sf.load_file(IC_DIR / "models/iclight_sd15_fbc.safetensors")
    sd = unet.state_dict()
    unet.load_state_dict({k: sd[k] + offset[k] for k in sd}, strict=True)
    del offset, sd

    orig_forward = unet.forward

    def hooked(sample, timestep, encoder_hidden_states, **kw):
        c = kw["cross_attention_kwargs"]["concat_conds"].to(sample)
        c = torch.cat([c] * (sample.shape[0] // c.shape[0]), dim=0)
        kw["cross_attention_kwargs"] = {}
        return orig_forward(torch.cat([sample, c], dim=1), timestep, encoder_hidden_states, **kw)

    unet.forward = hooked
    unet.set_attn_processor(AttnProcessor2_0())
    vae.set_attn_processor(AttnProcessor2_0())

    sched = DPMSolverMultistepScheduler(num_train_timesteps=1000, beta_start=0.00085, beta_end=0.012,
                                        algorithm_type="sde-dpmsolver++", use_karras_sigmas=True, steps_offset=1)
    pipe = StableDiffusionPipeline(vae=vae, text_encoder=te, tokenizer=tok, unet=unet, scheduler=sched,
                                   safety_checker=None, requires_safety_checker=False,
                                   feature_extractor=None, image_encoder=None)
    _pipe = pipe
    return pipe


@torch.inference_mode()
def _encode_prompt(pipe, txt):
    tok, te = pipe.tokenizer, pipe.text_encoder
    L = tok.model_max_length
    ids = tok(txt, truncation=False, add_special_tokens=False)["input_ids"]
    chunks = [[tok.bos_token_id] + ids[i:i + L - 2] + [tok.eos_token_id] for i in range(0, max(len(ids), 1), L - 2)]
    chunks = [c[:L] + [tok.eos_token_id] * (L - len(c)) for c in chunks]
    return te(torch.tensor(chunks)).last_hidden_state


@torch.inference_mode()
def _prompt_pair(pipe, pos, neg):
    c, uc = _encode_prompt(pipe, pos), _encode_prompt(pipe, neg)
    n = max(len(c), len(uc))
    c = torch.cat([c] * math.ceil(n / len(c)))[:n]
    uc = torch.cat([uc] * math.ceil(n / len(uc)))[:n]
    return torch.cat(list(c[:, None]), dim=1), torch.cat(list(uc[:, None]), dim=1)


def _to_t(imgs):
    return torch.from_numpy(np.stack(imgs)).float().div(127.0).sub(1.0).movedim(-1, 1)


def _fit(img, w, h):
    """resize + center crop ke w x h"""
    im = Image.fromarray(img)
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    l, t = (im.width - w) // 2, (im.height - h) // 2
    return np.array(im.crop((l, t, l + w, t + h)))


@torch.inference_mode()
def relight(fg_rgb, alpha, bg_rgb, prompt="", steps=20, long_side=512, seed=12345, cfg=7.0):
    """fg_rgb: HxWx3 uint8, alpha: HxW float 0..1, bg_rgb: uint8. Return relit HxWx3 uint8 (ukuran asli)."""
    pipe = _load()
    H, W = fg_rgb.shape[:2]
    k = long_side / max(H, W)
    w, h = max(64, round(W * k / 64) * 64), max(64, round(H * k / 64) * 64)

    fg_in = (127 + (fg_rgb.astype(np.float32) - 127) * alpha[..., None]).clip(0, 255).astype(np.uint8)
    fg, bg = _fit(fg_in, w, h), _fit(bg_rgb, w, h)
    vae = pipe.vae
    cc = vae.encode(_to_t([fg, bg])).latent_dist.mode() * vae.config.scaling_factor
    cc = torch.cat([c[None] for c in cc], dim=1)
    conds, unconds = _prompt_pair(pipe, f"{prompt}, {A_PROMPT}" if prompt else A_PROMPT, N_PROMPT)

    lat = pipe(prompt_embeds=conds, negative_prompt_embeds=unconds, width=w, height=h,
               num_inference_steps=steps, generator=torch.Generator().manual_seed(seed),
               output_type="latent", guidance_scale=cfg,
               cross_attention_kwargs={"concat_conds": cc}).images / vae.config.scaling_factor
    px = vae.decode(lat).sample[0].movedim(0, -1)
    out = (px * 127.5 + 127.5).clamp(0, 255).byte().numpy()
    return np.array(Image.fromarray(out).resize((W, H), Image.LANCZOS))


def lab_stats(rgb, alpha):
    """mean/std warna (ruang LAB) hanya di area orang"""
    import cv2
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    m = alpha > 0.5
    px = lab[m] if m.sum() > 100 else lab.reshape(-1, 3)
    return px.mean(0), px.std(0) + 1e-3


def apply_lab(rgb, src_stats, dst_stats, strength=1.0):
    """pindahkan statistik warna src -> dst (Reinhard color transfer)"""
    import cv2
    (sm, ss), (dm, ds) = src_stats, dst_stats
    lab = cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB).astype(np.float32)
    new = (lab - sm) * (ds / ss) + dm
    new = lab + (new - lab) * strength
    return cv2.cvtColor(new.clip(0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)


def main():
    p = argparse.ArgumentParser(description="IC-Light relight foto (CPU)")
    p.add_argument("foreground")
    p.add_argument("background")
    p.add_argument("-o", "--output", default="relit.png")
    p.add_argument("--prompt", default="")
    p.add_argument("--steps", type=int, default=20)
    p.add_argument("--size", type=int, default=512, help="sisi terpanjang saat proses (512/640/768)")
    p.add_argument("--seed", type=int, default=12345)
    a = p.parse_args()

    im = Image.open(a.foreground)
    if im.mode == "RGBA":
        fg = np.array(im.convert("RGB")); alpha = np.array(im)[..., 3] / 255.0
    else:
        from rembg import new_session, remove
        fg = np.array(im.convert("RGB"))
        alpha = np.array(remove(im, session=new_session("u2net_human_seg"), only_mask=True)) / 255.0
    bg = np.array(Image.open(a.background).convert("RGB"))
    out = relight(fg, alpha, bg, a.prompt, a.steps, a.size, a.seed)
    # tempel di atas background (ukuran foreground)
    bgf = _fit(bg, fg.shape[1], fg.shape[0]).astype(np.float32)
    comp = out * alpha[..., None] + bgf * (1 - alpha[..., None])
    Image.fromarray(comp.clip(0, 255).astype(np.uint8)).save(a.output)
    print("Selesai:", a.output)


if __name__ == "__main__":
    main()
