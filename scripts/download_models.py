#!/usr/bin/env python3
"""
ComfyUI-Krea2Studio Model & LoRA Downloader
===========================================
Downloads base Krea 2 models and/or exact preset LoRAs into your ComfyUI/models directory
with automatic filename alignment, resume support, safetensors header validation, and mirror fallback.

Examples:
    python scripts/download_models.py --list
    python scripts/download_models.py --preset inreal_kieed_mugi
    python scripts/download_models.py --preset inreal_kieed_mugi wlop_rella_z3zz4
    python scripts/download_models.py --preset all --with-base --precision nvfp4
    python scripts/download_models.py --preset inreal_kieed_mugi --with-base --region cn
"""

import argparse
import concurrent.futures
import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys
import time
import urllib.request

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_DIR = SCRIPT_DIR.parent
PRESETS_FILE = REPO_DIR / "presets.json"

# Public, no-login direct download sources for every LoRA referenced in presets.json
# Each entry maps target_filename -> {"global": [urls...], "cn": [urls...], "source": "human page"}
LORA_REGISTRY = {
    "Krea_2_in_real_krea2.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/hdsmlz/Krea_2_in_real_krea2/resolve/master/Krea_2_in_real_krea2_3320272_epoch_20.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/hdsmlz/Krea_2_in_real_krea2/resolve/master/Krea_2_in_real_krea2_3320272_epoch_20.safetensors",
        ],
        "source": "https://civitai.com/models/1979448?modelVersionId=3341474",
    },
    "kieed_v1_epoch20.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/zxcasdwetg15973/kieed_v1_epoch20/resolve/master/kieed_v1_epoch20.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/zxcasdwetg15973/kieed_v1_epoch20/resolve/master/kieed_v1_epoch20.safetensors",
        ],
        "source": "https://www.modelscope.cn/models/zxcasdwetg15973/kieed_v1_epoch20",
    },
    "Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0_c1-st7000.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/Q491791643/Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0/resolve/master/Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0_c1-st7000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/Q491791643/Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0/resolve/master/Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0_c1-st7000.safetensors",
        ],
        "source": "https://www.modelscope.cn/models/Q491791643/Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0",
    },
    "light_c1-st2000.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/bakaff/light/resolve/master/light_c1-st2000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/bakaff/light/resolve/master/light_c1-st2000.safetensors",
        ],
        "source": "https://civitai.com/models/2908126?modelVersionId=3289034",
    },
    "krea2_wlop_v1_000006000.safetensors": {
        "global": [
            "https://huggingface.co/RunningHubAI/rh-krea2-wlop-lora/resolve/main/krea2_wlop_v1_000006000.safetensors",
        ],
        "cn": [
            "https://hf-mirror.com/RunningHubAI/rh-krea2-wlop-lora/resolve/main/krea2_wlop_v1_000006000.safetensors",
            "https://huggingface.co/RunningHubAI/rh-krea2-wlop-lora/resolve/main/krea2_wlop_v1_000006000.safetensors",
        ],
        "source": "https://civitai.com/models/2734525?modelVersionId=3074629",
    },
    "wooupp_c1-st8000.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/zixin666/wooupp/resolve/master/wooupp_c1-st8000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/zixin666/wooupp/resolve/master/wooupp_c1-st8000.safetensors",
        ],
        "source": "https://www.modelscope.cn/models/zixin666/wooupp",
    },
    "Krea2Rella_c1-st8000.safetensors": {
        "global": [
            "https://huggingface.co/RunningHubAI/rh-krea2-rella-style-lora/resolve/main/Krea2Rella_c1-st8000.safetensors",
            "https://www.modelscope.cn/models/shijingyuan0186/Krea2Rella/resolve/master/Krea2Rella_c1-st8000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/shijingyuan0186/Krea2Rella/resolve/master/Krea2Rella_c1-st8000.safetensors",
            "https://hf-mirror.com/RunningHubAI/rh-krea2-rella-style-lora/resolve/main/Krea2Rella_c1-st8000.safetensors",
        ],
        "source": "https://civitai.com/models/2752705?modelVersionId=3096998",
    },
    "z3zz4-k2-4_c1-st5000.safetensors": {
        "global": [
            "https://civitai.com/api/download/models/3120222",
            "https://www.modelscope.cn/models/storyaura/z3zz4-k2-4/resolve/master/z3zz4-k2-4_c1-st5000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/storyaura/z3zz4-k2-4/resolve/master/z3zz4-k2-4_c1-st5000.safetensors",
            "https://civitai.com/api/download/models/3120222",
        ],
        "source": "https://civitai.com/models/2771337?modelVersionId=3120222",
    },
    "krea2-midj_c1-st3000.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/fengmu/krea2-midj/resolve/master/krea2-midj_c1-st3000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/fengmu/krea2-midj/resolve/master/krea2-midj_c1-st3000.safetensors",
        ],
        "source": "https://www.modelscope.cn/models/fengmu/krea2-midj",
    },
    "krea2_bold_inked_anime_realism.safetensors": {
        "global": [
            "https://huggingface.co/ilkerzgi/krea-2-bold-inked-anime-realism-lora/resolve/main/bold-inked-anime-realism-comfy.safetensors",
        ],
        "cn": [
            "https://hf-mirror.com/ilkerzgi/krea-2-bold-inked-anime-realism-lora/resolve/main/bold-inked-anime-realism-comfy.safetensors",
            "https://huggingface.co/ilkerzgi/krea-2-bold-inked-anime-realism-lora/resolve/main/bold-inked-anime-realism-comfy.safetensors",
        ],
        "source": "https://huggingface.co/ilkerzgi/krea-2-bold-inked-anime-realism-lora",
    },
    "krea2_luminous_anime_film.safetensors": {
        "global": [
            "https://huggingface.co/ilkerzgi/krea-2-luminous-anime-film-lora/resolve/main/luminous-anime-film-comfy.safetensors",
        ],
        "cn": [
            "https://hf-mirror.com/ilkerzgi/krea-2-luminous-anime-film-lora/resolve/main/luminous-anime-film-comfy.safetensors",
            "https://huggingface.co/ilkerzgi/krea-2-luminous-anime-film-lora/resolve/main/luminous-anime-film-comfy.safetensors",
        ],
        "source": "https://huggingface.co/ilkerzgi/krea-2-luminous-anime-film-lora",
    },
    "krea2_cel_shaded_daytime_anime.safetensors": {
        "global": [
            "https://huggingface.co/ilkerzgi/krea-2-cel-shaded-daytime-anime-lora/resolve/main/cel-shaded-daytime-anime-comfy.safetensors",
        ],
        "cn": [
            "https://hf-mirror.com/ilkerzgi/krea-2-cel-shaded-daytime-anime-lora/resolve/main/cel-shaded-daytime-anime-comfy.safetensors",
            "https://huggingface.co/ilkerzgi/krea-2-cel-shaded-daytime-anime-lora/resolve/main/cel-shaded-daytime-anime-comfy.safetensors",
        ],
        "source": "https://huggingface.co/ilkerzgi/krea-2-cel-shaded-daytime-anime-lora",
    },
    "krea2_anime_neon_crystal.safetensors": {
        "global": [
            "https://huggingface.co/WarmBloodAban/Krea2-Anime-Style-Collection/resolve/main/Krea2_AnimeColor_NeonCrystalArt.safetensors",
        ],
        "cn": [
            "https://hf-mirror.com/WarmBloodAban/Krea2-Anime-Style-Collection/resolve/main/Krea2_AnimeColor_NeonCrystalArt.safetensors",
            "https://huggingface.co/WarmBloodAban/Krea2-Anime-Style-Collection/resolve/main/Krea2_AnimeColor_NeonCrystalArt.safetensors",
        ],
        "source": "https://huggingface.co/WarmBloodAban/Krea2-Anime-Style-Collection",
    },
    "krea2_retroanime.safetensors": {
        "global": [
            "https://huggingface.co/Comfy-Org/Krea-2/resolve/main/loras/krea2_retroanime.safetensors",
            "https://www.modelscope.cn/models/Comfy-Org/Krea-2/resolve/master/loras/krea2_retroanime.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/Comfy-Org/Krea-2/resolve/master/loras/krea2_retroanime.safetensors",
            "https://hf-mirror.com/Comfy-Org/Krea-2/resolve/main/loras/krea2_retroanime.safetensors",
        ],
        "source": "https://huggingface.co/Comfy-Org/Krea-2",
    },
    "krea2_detail_slider.safetensors": {
        "global": [
            "https://civitai.com/api/download/models/3068874",
        ],
        "cn": [
            "https://civitai.com/api/download/models/3068874",
        ],
        "source": "https://civitai.com/models/2729908?modelVersionId=3068874",
    },
    "krea2_realism_slider.safetensors": {
        "global": [
            "https://civitai.com/api/download/models/3132956",
        ],
        "cn": [
            "https://civitai.com/api/download/models/3132956",
        ],
        "source": "https://civitai.com/models/2781697?modelVersionId=3132956",
    },
    "z3zz4-k2-5_c1-st6000.safetensors": {
        "global": [
            "https://civitai.com/api/download/models/3270971",
            "https://www.modelscope.cn/models/storyaura/z3zz4-k2-5/resolve/master/z3zz4-k2-5_c1-st6000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/storyaura/z3zz4-k2-5/resolve/master/z3zz4-k2-5_c1-st6000.safetensors",
            "https://civitai.com/api/download/models/3270971",
        ],
        "source": "https://civitai.com/models/2771337?modelVersionId=3270971",
    },
    "light_c1-st7000.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/bakaff/light/resolve/master/light_c1-st7000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/bakaff/light/resolve/master/light_c1-st7000.safetensors",
        ],
        "source": "https://www.modelscope.cn/models/bakaff/light",
    },
    "krea2_aurora_nostalgia_v1.1.safetensors": {
        "global": [
            "https://civitai.com/api/download/models/3428650",
        ],
        "cn": [
            "https://civitai.com/api/download/models/3428650",
        ],
        "source": "https://civitai.com/models/3001800?modelVersionId=3428650",
    },
    "krea2_snlg_niji7.v2_c1-st6000.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/putata404/krea2_snlg_niji7.v2/resolve/master/krea2_snlg_niji7.v2_c1-st6000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/putata404/krea2_snlg_niji7.v2/resolve/master/krea2_snlg_niji7.v2_c1-st6000.safetensors",
        ],
        "source": "https://www.modelscope.cn/models/putata404/krea2_snlg_niji7.v2",
    },
    "krea2_fyyc_niji7_c1-st6000.safetensors": {
        "global": [
            "https://www.modelscope.cn/models/putata404/krea2_fyyc_niji7/resolve/master/krea2_fyyc_niji7_c1-st6000.safetensors",
        ],
        "cn": [
            "https://www.modelscope.cn/models/putata404/krea2_fyyc_niji7/resolve/master/krea2_fyyc_niji7_c1-st6000.safetensors",
        ],
        "source": "https://www.modelscope.cn/models/putata404/krea2_fyyc_niji7",
    },
    # ---- MOSS-Image LoRAs (free on Civitai; requires CIVITAI_TOKEN env var or browser download) ----
    "moss_softglow_nai5_v2.safetensors": {
        "global": ["https://civitai.com/api/download/models/3509469"],
        "cn": ["https://civitai.com/api/download/models/3509469"],
        "source": "https://civitai.com/models/3006622?modelVersionId=3509469",
    },
    "Lzzyv1.2_c1-st10000_fixed.safetensors": {
        "global": ["https://civitai.com/api/download/models/3470288"],
        "cn": ["https://civitai.com/api/download/models/3470288"],
        "source": "https://civitai.com/models/3045511?modelVersionId=3470288",
    },
    "moss-masterpieces-moss-timestep.safetensors": {
        "global": ["https://civitai.com/api/download/models/3462001"],
        "cn": ["https://civitai.com/api/download/models/3462001"],
        "source": "https://civitai.com/models/929497?modelVersionId=3462001",
    },
}


def base_models_for(precision: str, region: str):
    hf_base = "https://huggingface.co/Comfy-Org/Krea-2/resolve/main"
    hf_mirror = "https://hf-mirror.com/Comfy-Org/Krea-2/resolve/main"
    ms_base = "https://www.modelscope.cn/models/Comfy-Org/Krea-2/resolve/master"

    def urls_for(rel):
        if region == "cn":
            return [f"{ms_base}/{rel}", f"{hf_mirror}/{rel}", f"{hf_base}/{rel}"]
        return [f"{hf_base}/{rel}", f"{ms_base}/{rel}"]

    if precision == "nvfp4":
        dit = "diffusion_models/krea2_turbo_nvfp4.safetensors"
        te = "text_encoders/qwen3vl_4b_fp8_scaled.safetensors"
    elif precision == "int8":
        dit = "diffusion_models/krea2_turbo_int8_convrot.safetensors"
        te = "text_encoders/qwen3vl_4b_fp8_scaled.safetensors"
    elif precision == "fp8":
        dit = "diffusion_models/krea2_turbo_fp8_scaled.safetensors"
        te = "text_encoders/qwen3vl_4b_fp8_scaled.safetensors"
    elif precision == "bf16":
        dit = "diffusion_models/krea2_turbo_bf16.safetensors"
        te = "text_encoders/qwen3vl_4b_bf16.safetensors"
    else:
        raise ValueError(f"Unsupported precision: {precision}")

    up_urls = (
        [
            "https://hf-mirror.com/Kim2091/UltraSharp/resolve/main/4x-UltraSharp.pth",
            "https://huggingface.co/Kim2091/UltraSharp/resolve/main/4x-UltraSharp.pth",
        ]
        if region == "cn"
        else [
            "https://huggingface.co/Kim2091/UltraSharp/resolve/main/4x-UltraSharp.pth",
        ]
    )

    anime_up_urls = [
        "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth",
    ]

    return [
        (dit, urls_for(dit)),
        (te, urls_for(te)),
        ("vae/qwen_image_vae.safetensors", urls_for("vae/qwen_image_vae.safetensors")),
        ("upscale_models/4x-UltraSharp.pth", up_urls),
        ("upscale_models/RealESRGAN_x4plus_anime_6B.pth", anime_up_urls),
    ]


def style_ref_model_for(region: str):
    hf_base = "https://huggingface.co/Comfy-Org/Krea-2/resolve/main"
    hf_mirror = "https://hf-mirror.com/Comfy-Org/Krea-2/resolve/main"
    ms_base = "https://www.modelscope.cn/models/Comfy-Org/Krea-2/resolve/master"
    rel = "loras/krea2_style_reference.safetensors"
    urls = [f"{ms_base}/{rel}", f"{hf_mirror}/{rel}", f"{hf_base}/{rel}"] if region == "cn" else [f"{hf_base}/{rel}", f"{ms_base}/{rel}"]
    return (rel, urls)


def moss_models_for(region: str, variant: str = "sft"):
    """Official quantized MOSS-Image stack (~12.1 GiB total) for optional Pass 1 composition/text/LoRA workflows."""
    hf_base = "https://huggingface.co/Comfy-Org/MOSS-Image/resolve/main"
    hf_mirror = "https://hf-mirror.com/Comfy-Org/MOSS-Image/resolve/main"
    ms_base = "https://www.modelscope.cn/models/Comfy-Org/MOSS-Image/resolve/master"

    def urls_for(rel: str):
        if region == "cn":
            return [f"{ms_base}/{rel}", f"{hf_mirror}/{rel}", f"{hf_base}/{rel}"]
        return [f"{hf_base}/{rel}", f"{ms_base}/{rel}"]

    dit = (
        "diffusion_models/moss_image_base_int8_convrot.safetensors"
        if variant == "base"
        else "diffusion_models/moss_image_sft_int8_convrot.safetensors"
    )
    files = [
        dit,
        "text_encoders/qwen3.5_9b_w4a8_gptq.safetensors",
        "vae/flux2-vae_small.safetensors",
    ]
    return [(rel, urls_for(rel)) for rel in files]


def detect_comfy_dir() -> pathlib.Path:
    # If placed inside ComfyUI/custom_nodes/ComfyUI-Krea2Studio/scripts/
    candidate = REPO_DIR.parent.parent
    if (candidate / "main.py").exists() and (candidate / "models").is_dir():
        return candidate
    cwd = pathlib.Path.cwd()
    if (cwd / "main.py").exists() and (cwd / "models").is_dir():
        return cwd
    return cwd


def is_valid_file(path: pathlib.Path) -> bool:
    if not path.exists() or path.stat().st_size < 1_000_000:
        return False
    if path.suffix.lower() == ".safetensors":
        try:
            with open(path, "rb") as f:
                hdr_len = struct.unpack("<Q", f.read(8))[0]
                if hdr_len <= 0 or hdr_len > 100_000_000:
                    return False
                hdr = f.read(min(hdr_len, 4096))
                return hdr.lstrip().startswith(b"{")
        except Exception:
            return False
    # .pth / other binary weights: reject HTML error pages
    try:
        head = path.read_bytes()[:200].lower()
        return b"<html" not in head and b"<!doctype" not in head
    except Exception:
        return False


def attach_civitai_token(url: str, civitai_token: str) -> str:
    if civitai_token and "civitai.com/api/download" in url and "token=" not in url:
        sep = "&" if "?" in url else "?"
        return f"{url}{sep}token={civitai_token}"
    return url


def download_with_curl(url: str, part: pathlib.Path, hf_token: str, civitai_token: str = "") -> bool:
    curl_bin = shutil.which("curl.exe") or shutil.which("curl")
    if not curl_bin:
        return False
    req_url = attach_civitai_token(url, civitai_token)
    cmd = [
        curl_bin,
        "-sS",
        "-L",
        "-C",
        "-",
        "--fail",
        "--connect-timeout",
        "20",
        "--speed-limit",
        "10240",
        "--speed-time",
        "30",
        "-A",
        "Mozilla/5.0",
    ]
    if hf_token and ("huggingface.co" in url or "hf-mirror.com" in url):
        cmd += ["-H", f"Authorization: Bearer {hf_token}"]
    cmd += ["-o", str(part), req_url]
    res = subprocess.run(cmd)
    return res.returncode == 0


def download_with_urllib(url: str, part: pathlib.Path, hf_token: str, civitai_token: str = "") -> bool:
    headers = {"User-Agent": "Mozilla/5.0"}
    if hf_token and ("huggingface.co" in url or "hf-mirror.com" in url):
        headers["Authorization"] = f"Bearer {hf_token}"
    req_url = attach_civitai_token(url, civitai_token)
    req = urllib.request.Request(req_url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as resp, open(part, "wb") as out:
        shutil.copyfileobj(resp, out, length=1024 * 1024)
    return True


def fetch_one(rel_path: str, urls: list[str], models_dir: pathlib.Path, hf_token: str, civitai_token: str, dry_run: bool):
    dst = models_dir / rel_path
    if is_valid_file(dst):
        mb = dst.stat().st_size / (1024 * 1024)
        print(f"[SKIP] {rel_path} (already present, {mb:.1f} MB)", flush=True)
        return (rel_path, True)

    if dry_run:
        print(f"[DRY-RUN] {rel_path}\n          <- {urls[0]}\n          -> {dst}", flush=True)
        return (rel_path, True)

    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_suffix(dst.suffix + ".part")
    has_curl = bool(shutil.which("curl.exe") or shutil.which("curl"))

    for url in urls:
        t0 = time.time()
        print(f"[START] {rel_path} <- {url}", flush=True)
        for attempt in range(1, 4):
            try:
                ok = (
                    download_with_curl(url, part, hf_token, civitai_token)
                    if has_curl
                    else download_with_urllib(url, part, hf_token, civitai_token)
                )
                if ok and is_valid_file(part):
                    if dst.exists():
                        dst.unlink()
                    part.rename(dst)
                    dt = max(time.time() - t0, 0.1)
                    mb = dst.stat().st_size / (1024 * 1024)
                    print(f"[DONE]  {rel_path} ({mb:.1f} MB in {dt:.1f}s, {mb/dt:.1f} MB/s)", flush=True)
                    return (rel_path, True)
            except Exception as e:
                print(f"[WARN]  {rel_path} attempt {attempt} error: {e}", flush=True)
            if part.exists() and part.stat().st_size < 200_000:
                part.unlink(missing_ok=True)
            time.sleep(2)
        print(f"[FALLBACK] Switching mirror for {rel_path}...", flush=True)

    hint = " (requires CIVITAI_TOKEN env var or browser download)" if any("civitai.com" in u for u in urls) and not civitai_token else ""
    print(f"[FAIL]  {rel_path}{hint} — see README.md for source link.", flush=True)
    return (rel_path, False)


def main():
    raw_presets = json.loads(PRESETS_FILE.read_text(encoding="utf-8"))
    presets_data = raw_presets.get("presets", {})
    moss_presets_data = raw_presets.get("moss_presets", {})

    parser = argparse.ArgumentParser(description="Download Krea 2 Studio base models and preset LoRAs.")
    parser.add_argument("--list", action="store_true", help="List available presets and required LoRAs.")
    parser.add_argument(
        "--preset",
        nargs="+",
        default=[],
        help="Krea 2 preset key(s) to download LoRAs for (or 'all').",
    )
    parser.add_argument(
        "--moss-preset",
        nargs="+",
        default=[],
        help="MOSS-Image Pass 1 preset key(s) to download LoRAs for (e.g. moss_softglow_lzzy; set CIVITAI_TOKEN for Civitai login-gated free LoRAs).",
    )
    parser.add_argument("--with-base", action="store_true", help="Also download Krea 2 base DiT, Qwen3-VL, VAE, 4x-UltraSharp, and RealESRGAN_x4plus_anime_6B.")
    parser.add_argument("--with-style-ref", action="store_true", help="Also download official krea2_style_reference.safetensors LoRA.")
    parser.add_argument("--with-moss", action="store_true", help="Also download official quantized MOSS-Image SFT stack (DiT int8 + Qwen3.5-9B w4a8 + flux2-vae_small, ~12.1 GiB) for --pass1 moss.")
    parser.add_argument("--with-moss-base", action="store_true", help="Also download official quantized MOSS-Image Base stack (better for community MOSS LoRAs like moss_softglow_lzzy).")
    parser.add_argument("--precision", choices=["nvfp4", "int8", "fp8", "bf16"], default="nvfp4", help="Base model precision (nvfp4=RTX 50-series, int8/fp8=16GB+, bf16=32GB+).")
    parser.add_argument("--region", choices=["global", "cn"], default="global", help="Mirror preference: 'global' (HuggingFace) or 'cn' (ModelScope/hf-mirror).")
    parser.add_argument("--comfy-dir", type=str, default=None, help="Path to your ComfyUI root directory (auto-detected if omitted).")
    parser.add_argument("--workers", type=int, default=3, help="Concurrent downloads (default: 3).")
    parser.add_argument("--dry-run", action="store_true", help="Preview files and URLs without downloading.")
    args = parser.parse_args()

    if args.list or (not args.preset and not args.moss_preset and not args.with_base and not args.with_style_ref and not args.with_moss and not args.with_moss_base):
        print("Available Krea2 Studio presets (--preset):\n")
        for key, cfg in presets_data.items():
            loras = [x["file"] for x in cfg.get("loras", [])]
            print(f"  {key:<24} | {cfg.get('label', '')}")
            if loras:
                print(f"                           | LoRAs: {', '.join(loras)}")
        if moss_presets_data:
            print("\nAvailable MOSS-Image Pass 1 presets (--moss-preset):\n")
            for key, cfg in moss_presets_data.items():
                loras = [x["file"] for x in cfg.get("loras", [])]
                print(f"  {key:<24} | {cfg.get('label', '')}")
                if loras:
                    print(f"                           | LoRAs: {', '.join(loras)}")
        print("\nExample:")
        print("  python scripts/download_models.py --preset inreal_kieed_mugi --with-base --precision nvfp4")
        return

    comfy_dir = pathlib.Path(args.comfy_dir).resolve() if args.comfy_dir else detect_comfy_dir()
    models_dir = comfy_dir / "models"
    print(f"Target ComfyUI models directory: {models_dir}", flush=True)

    jobs = []
    seen = set()

    if args.with_base:
        for rel, urls in base_models_for(args.precision, args.region):
            if rel not in seen:
                seen.add(rel)
                jobs.append((rel, urls))

    if args.with_style_ref:
        rel, urls = style_ref_model_for(args.region)
        if rel not in seen:
            seen.add(rel)
            jobs.append((rel, urls))

    if args.with_moss:
        for rel, urls in moss_models_for(args.region, variant="sft"):
            if rel not in seen:
                seen.add(rel)
                jobs.append((rel, urls))

    if args.with_moss_base:
        for rel, urls in moss_models_for(args.region, variant="base"):
            if rel not in seen:
                seen.add(rel)
                jobs.append((rel, urls))

    chosen_presets = list(presets_data.keys()) if "all" in args.preset else args.preset
    for pkey in chosen_presets:
        if pkey not in presets_data:
            print(f"[ERROR] Unknown preset: {pkey}. Run --list to see available presets.", file=sys.stderr)
            sys.exit(2)
        for item in presets_data[pkey].get("loras", []):
            fname = item["file"]
            rel = f"loras/{fname}"
            if rel in seen:
                continue
            entry = LORA_REGISTRY.get(fname)
            if not entry:
                print(f"[WARN] No registry URL for {fname}, skipping.", flush=True)
                continue
            seen.add(rel)
            jobs.append((rel, entry[args.region]))

    chosen_moss = list(moss_presets_data.keys()) if "all" in args.moss_preset else args.moss_preset
    for mkey in chosen_moss:
        if mkey not in moss_presets_data:
            print(f"[ERROR] Unknown MOSS preset: {mkey}. Run --list to see available presets.", file=sys.stderr)
            sys.exit(2)
        for item in moss_presets_data[mkey].get("loras", []):
            fname = item["file"]
            rel = f"loras/{fname}"
            if rel in seen:
                continue
            entry = LORA_REGISTRY.get(fname)
            if not entry:
                print(f"[WARN] No registry URL for {fname}, skipping.", flush=True)
                continue
            seen.add(rel)
            jobs.append((rel, entry[args.region]))

    if not jobs:
        print("Nothing to download.")
        return

    hf_token = os.environ.get("HF_TOKEN", "")
    civitai_token = os.environ.get("CIVITAI_TOKEN") or os.environ.get("CIVITAI_API_KEY") or ""
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(fetch_one, rel, urls, models_dir, hf_token, civitai_token, args.dry_run) for rel, urls in jobs]
        for fut in concurrent.futures.as_completed(futs):
            results.append(fut.result())

    ok_cnt = sum(1 for _, ok in results if ok)
    fail_cnt = len(results) - ok_cnt
    print(f"\nFinished: {ok_cnt} succeeded, {fail_cnt} failed.", flush=True)
    if fail_cnt > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
