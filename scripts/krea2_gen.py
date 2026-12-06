#!/usr/bin/env python3
"""
ComfyUI-Krea2Studio — Cross-Platform Agent-First CLI Runner
===========================================================
Drives a local ComfyUI server via REST API using the exact same presets.json
as the ComfyUI custom nodes. Enforces 16GB-RAM-safe 1K -> 2K -> 4K execution.

Examples:
    python scripts/krea2_gen.py --list-presets
    python scripts/krea2_gen.py --preset inreal_kieed_mugi --aspect 9:16 --mode 2k --prompt "..."
    python scripts/krea2_gen.py --preset wlop_rella_z3zz4 --aspect 16:9 --mode 1k --prompt "..."
    python scripts/krea2_gen.py --upscale-image output/foo.png --upscale-by 2.0 --preset inreal_kieed_mugi
    python scripts/krea2_gen.py --style-ref input/ref.png --aspect 9:16 --prompt "..."
"""

import argparse
import json
import os
import pathlib
import random
import shutil
import subprocess
import sys
import time
import urllib.request

SCRIPT_DIR = pathlib.Path(__file__).resolve().parent
REPO_DIR = SCRIPT_DIR.parent
PRESETS_PATH = REPO_DIR / "presets.json"

ASPECT_MAP = {
    "9:16": (896, 1280),
    "16:9": (1280, 720),
    "1:1": (1024, 1024),
    "3:4": (960, 1280),
    "4:3": (1280, 960),
    "21:9": (1536, 640),
}

DIT_CANDIDATES = [
    "krea2_turbo_nvfp4.safetensors",
    "krea2_turbo_int8_convrot.safetensors",
    "krea2_turbo_fp8_scaled.safetensors",
    "krea2_turbo_bf16.safetensors",
]

TE_CANDIDATES = [
    "qwen3vl_4b_fp8_scaled.safetensors",
    "qwen3vl_4b_int8_convrot.safetensors",
    "qwen3vl_4b_bf16.safetensors",
]

DEFAULT_4K_TEXTURE_PROMPT = (
    "crisp anime cel-shading linework, luminous fine hair strands, delicate skin highlights, "
    "water droplets, weathered concrete and natural surface micro-textures, shimmering reflections, clean sharp edges"
)


def detect_comfy_dir() -> pathlib.Path:
    candidate = REPO_DIR.parent.parent
    if (candidate / "main.py").exists() and (candidate / "models").is_dir():
        return candidate
    cwd = pathlib.Path.cwd()
    if (cwd / "main.py").exists() and (cwd / "models").is_dir():
        return cwd
    return cwd


def pick_installed(folder: pathlib.Path, candidates: list[str], explicit: str | None) -> str:
    if explicit:
        return explicit
    for c in candidates:
        if (folder / c).exists():
            return c
    return candidates[0]


def load_presets():
    return json.loads(PRESETS_PATH.read_text(encoding="utf-8")).get("presets", {})


def get_json(base_url: str, path: str, timeout: int = 15):
    with urllib.request.urlopen(base_url + path, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def post_json(base_url: str, path: str, payload: dict, timeout: int = 30):
    req = urllib.request.Request(
        base_url + path,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def ensure_server(base_url: str, comfy_dir: pathlib.Path, host: str, port: int, auto_start: bool = True):
    try:
        get_json(base_url, "/system_stats", timeout=4)
        return
    except Exception:
        if not auto_start:
            raise RuntimeError(f"ComfyUI is not running at {base_url} (start it first or omit --no-auto-start)")

    main_py = comfy_dir / "main.py"
    if not main_py.exists():
        raise RuntimeError(f"Cannot auto-start ComfyUI: {main_py} not found. Pass --comfy-dir /path/to/ComfyUI.")

    print(f"[Krea2Gen] ComfyUI not running; launching in low-RAM safe mode at {base_url}...", flush=True)
    env = os.environ.copy()
    cmd = [
        sys.executable,
        "main.py",
        "--preview-method",
        "auto",
        "--reserve-vram",
        "2.0",
        "--cache-none",
        "--listen",
        host,
        "--port",
        str(port),
    ]
    kwargs = {"cwd": str(comfy_dir), "env": env, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if os.name == "nt":
        kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    else:
        kwargs["start_new_session"] = True

    subprocess.Popen(cmd, **kwargs)
    for _ in range(90):
        try:
            get_json(base_url, "/system_stats", timeout=3)
            print(f"[Krea2Gen] ComfyUI server is READY at {base_url}", flush=True)
            return
        except Exception:
            time.sleep(1)
    raise RuntimeError("Timed out waiting for ComfyUI server to boot")


def add_lora_chain(graph, base_model_ref, preset_cfg, lora_dir: pathlib.Path, strength_scale=1.0, extra_loras=None):
    prev = base_model_ref
    loras = list(preset_cfg.get("loras", []))
    for spec in extra_loras or []:
        if ":" in spec:
            f, s = spec.rsplit(":", 1)
            loras.append({"file": f.strip(), "strength": float(s)})
        else:
            loras.append({"file": spec.strip(), "strength": 0.8})

    applied = []
    idx = 10
    for item in loras:
        fname = item["file"]
        strength = round(float(item["strength"]) * float(strength_scale), 3)
        if abs(strength) < 1e-4:
            continue
        if not (lora_dir / fname).exists():
            print(f"[WARN] Missing LoRA skipped: {fname}", flush=True)
            continue
        nid = str(idx)
        graph[nid] = {
            "class_type": "LoraLoaderModelOnly",
            "inputs": {"model": prev, "lora_name": fname, "strength_model": strength},
        }
        prev = [nid, 0]
        applied.append(f"{fname}@{strength}")
        idx += 1
    return prev, applied


def build_prompt_with_triggers(raw_prompt, preset_cfg, no_trigger=False):
    text = raw_prompt.strip()
    if no_trigger:
        return text
    prefix = (preset_cfg.get("trigger_prefix") or "").strip()
    suffix = (preset_cfg.get("trigger_suffix") or "").strip()
    if prefix and prefix.lower() not in text.lower():
        text = f"{prefix}, {text}"
    if suffix and suffix.lower() not in text.lower():
        text = f"{text}. {suffix}"
    return text


def submit_and_wait(base_url: str, output_dir: pathlib.Path, graph: dict, timeout_sec: int = 600):
    t0 = time.time()
    resp = post_json(base_url, "/prompt", {"prompt": graph})
    pid = resp["prompt_id"]
    deadline = t0 + timeout_sec
    while time.time() < deadline:
        hist = get_json(base_url, f"/history/{pid}")
        if pid in hist:
            entry = hist[pid]
            st = entry.get("status", {})
            dt = time.time() - t0
            if st.get("status_str") != "success":
                raise RuntimeError(f"ComfyUI execution failed after {dt:.1f}s: {st.get('messages')}")
            files = []
            for node_id, out in (entry.get("outputs") or {}).items():
                for img in out.get("images", []):
                    sub = img.get("subfolder") or ""
                    p = (output_dir / sub / img["filename"]) if sub else (output_dir / img["filename"])
                    files.append(
                        {
                            "node": node_id,
                            "path": str(p),
                            "filename": img["filename"],
                            "width": (img.get("metadata") or {}).get("width"),
                            "height": (img.get("metadata") or {}).get("height"),
                        }
                    )
            return files, round(dt, 1)
        time.sleep(1)
    raise TimeoutError(f"ComfyUI prompt {pid} timed out after {timeout_sec}s")


def run_t2i(args, presets, base_url: str, comfy_dir: pathlib.Path, dit_name: str, te_name: str):
    cfg = presets.get(args.preset)
    if cfg is None:
        raise ValueError(f"Unknown preset '{args.preset}'. Available: {list(presets.keys())}")

    w, h = (args.width, args.height) if (args.width and args.height) else ASPECT_MAP[args.aspect]
    final_prompt = build_prompt_with_triggers(args.prompt, cfg, no_trigger=args.no_trigger)
    tex_prompt = args.texture_prompt or DEFAULT_4K_TEXTURE_PROMPT
    lora_dir = comfy_dir / "models" / "loras"
    output_dir = comfy_dir / "output"

    all_results = []
    base_seed = args.seed if args.seed is not None else random.randint(100000, 999999999)

    for i in range(args.count):
        seed = base_seed + i
        graph = {
            "1": {"class_type": "UNETLoader", "inputs": {"unet_name": dit_name, "weight_dtype": "default"}},
            "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": te_name, "type": "krea2", "device": "default"}},
            "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        }
        model_ref, applied_loras = add_lora_chain(graph, ["1", 0], cfg, lora_dir, args.strength_scale, args.extra_lora)

        graph["20"] = {"class_type": "CLIPTextEncode", "inputs": {"text": final_prompt, "clip": ["2", 0]}}
        graph["21"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["20", 0]}}
        graph["22"] = {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}}
        graph["23"] = {
            "class_type": "KSampler",
            "inputs": {
                "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 1.0,
                "model": model_ref, "positive": ["20", 0], "negative": ["21", 0], "latent_image": ["22", 0],
            },
        }
        graph["24"] = {"class_type": "VAEDecode", "inputs": {"samples": ["23", 0], "vae": ["3", 0]}}
        graph["25"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": f"{args.prefix}_p1", "images": ["24", 0]}}

        if args.mode in ("2k", "4k"):
            graph["31"] = {"class_type": "ImageScaleBy", "inputs": {"image": ["24", 0], "upscale_method": "lanczos", "scale_by": args.scale2}}
            graph["32"] = {
                "class_type": "VAEEncodeTiled",
                "inputs": {"pixels": ["31", 0], "vae": ["3", 0], "tile_size": 768, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8},
            }
            graph["35"] = {
                "class_type": "KSampler",
                "inputs": {
                    "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": args.denoise2,
                    "model": model_ref, "positive": ["20", 0], "negative": ["21", 0], "latent_image": ["32", 0],
                },
            }
            graph["36"] = {
                "class_type": "VAEDecodeTiled",
                "inputs": {"samples": ["35", 0], "vae": ["3", 0], "tile_size": 768, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8},
            }
            graph["37"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": f"{args.prefix}_p2_2k", "images": ["36", 0]}}

        if args.mode == "4k":
            graph["4"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": args.upscale_model}}
            graph["40"] = {"class_type": "CLIPTextEncode", "inputs": {"text": tex_prompt, "clip": ["2", 0]}}
            graph["41"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["40", 0]}}
            graph["42"] = {
                "class_type": "UltimateSDUpscale",
                "inputs": {
                    "image": ["36", 0], "model": model_ref, "positive": ["40", 0], "negative": ["41", 0],
                    "vae": ["3", 0], "upscale_model": ["4", 0], "upscale_by": 2.0,
                    "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 0.24,
                    "mode_type": "Chess", "tile_width": 1024, "tile_height": 1024, "mask_blur": 16, "tile_padding": 64,
                    "seam_fix_mode": "None", "seam_fix_denoise": 0.3, "seam_fix_width": 64, "seam_fix_mask_blur": 8,
                    "seam_fix_padding": 32, "force_uniform_tiles": True, "tiled_decode": True, "batch_size": 1,
                },
            }
            graph["43"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": f"{args.prefix}_p3_4k", "images": ["42", 0]}}

        print(f"[Krea2Gen] Run {i+1}/{args.count} | dit={dit_name} | mode={args.mode} | size={w}x{h} | preset={args.preset} | seed={seed}", flush=True)
        files, dt = submit_and_wait(base_url, output_dir, graph, timeout_sec=900 if args.mode == "4k" else 300)
        all_results.append({"seed": seed, "elapsed_sec": dt, "loras": applied_loras, "prompt": final_prompt, "files": files})

    print(json.dumps({"ok": True, "runs": all_results}, ensure_ascii=False, indent=2))


def run_upscale(args, presets, base_url: str, comfy_dir: pathlib.Path, dit_name: str, te_name: str):
    src = pathlib.Path(args.upscale_image)
    if not src.exists():
        raise FileNotFoundError(f"Source image not found: {src}")
    input_dir = comfy_dir / "input"
    output_dir = comfy_dir / "output"
    lora_dir = comfy_dir / "models" / "loras"
    input_dir.mkdir(parents=True, exist_ok=True)
    staged_name = f"_krea2_up_{src.name}"
    shutil.copyfile(src, input_dir / staged_name)

    cfg = presets.get(args.preset, {"loras": []})
    tex_prompt = args.texture_prompt or args.prompt or DEFAULT_4K_TEXTURE_PROMPT
    seed = args.seed if args.seed is not None else random.randint(100000, 999999999)

    graph = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": dit_name, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": te_name, "type": "krea2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        "4": {"class_type": "UpscaleModelLoader", "inputs": {"model_name": args.upscale_model}},
        "5": {"class_type": "LoadImage", "inputs": {"image": staged_name}},
    }
    model_ref, applied_loras = add_lora_chain(graph, ["1", 0], cfg, lora_dir, args.strength_scale, args.extra_lora)
    graph["20"] = {"class_type": "CLIPTextEncode", "inputs": {"text": tex_prompt, "clip": ["2", 0]}}
    graph["21"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["20", 0]}}
    graph["42"] = {
        "class_type": "UltimateSDUpscale",
        "inputs": {
            "image": ["5", 0], "model": model_ref, "positive": ["20", 0], "negative": ["21", 0],
            "vae": ["3", 0], "upscale_model": ["4", 0], "upscale_by": args.upscale_by,
            "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": args.denoise_up,
            "mode_type": "Chess", "tile_width": 1024, "tile_height": 1024, "mask_blur": 16, "tile_padding": 64,
            "seam_fix_mode": "None", "seam_fix_denoise": 0.3, "seam_fix_width": 64, "seam_fix_mask_blur": 8,
            "seam_fix_padding": 32, "force_uniform_tiles": True, "tiled_decode": True, "batch_size": 1,
        },
    }
    graph["43"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": f"{args.prefix}_4k_up", "images": ["42", 0]}}

    print(f"[Krea2Gen] Upscaling {src.name} x{args.upscale_by} (model={args.upscale_model}, denoise={args.denoise_up}, preset={args.preset})...", flush=True)
    files, dt = submit_and_wait(base_url, output_dir, graph, timeout_sec=900)
    print(json.dumps({"ok": True, "elapsed_sec": dt, "loras": applied_loras, "files": files}, ensure_ascii=False, indent=2))


def run_style_ref(args, base_url: str, comfy_dir: pathlib.Path, dit_name: str, te_name: str):
    src = pathlib.Path(args.style_ref)
    if not src.exists():
        raise FileNotFoundError(f"Style reference image not found: {src}")
    input_dir = comfy_dir / "input"
    output_dir = comfy_dir / "output"
    input_dir.mkdir(parents=True, exist_ok=True)
    staged_name = f"_krea2_ref_{src.name}"
    shutil.copyfile(src, input_dir / staged_name)

    w, h = (args.width, args.height) if (args.width and args.height) else ASPECT_MAP[args.aspect]
    seed = args.seed if args.seed is not None else random.randint(100000, 999999999)

    graph = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": dit_name, "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": te_name, "type": "krea2", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
        "4": {"class_type": "LoraLoaderModelOnly", "inputs": {"model": ["1", 0], "lora_name": "krea2_style_reference.safetensors", "strength_model": 1.0}},
        "5": {"class_type": "LoadImage", "inputs": {"image": staged_name}},
        "6": {"class_type": "TextEncodeQwenImageEditPlus", "inputs": {"clip": ["2", 0], "vae": ["3", 0], "image1": ["5", 0], "prompt": args.prompt}},
        "7": {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["6", 0]}},
        "8": {"class_type": "FluxKontextMultiReferenceLatentMethod", "inputs": {"conditioning": ["6", 0], "reference_latents_method": "index_timestep_zero"}},
        "9": {"class_type": "ModelSamplingFlux", "inputs": {"model": ["4", 0], "max_shift": 1.15, "base_shift": 0.5, "width": w, "height": h}},
        "10": {"class_type": "CFGGuider", "inputs": {"model": ["9", 0], "positive": ["8", 0], "negative": ["7", 0], "cfg": 1.0}},
        "11": {"class_type": "KSamplerSelect", "inputs": {"sampler_name": "euler"}},
        "12": {"class_type": "BasicScheduler", "inputs": {"model": ["9", 0], "scheduler": "simple", "steps": 8, "denoise": 1.0}},
        "13": {"class_type": "RandomNoise", "inputs": {"noise_seed": seed}},
        "14": {"class_type": "EmptyLatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        "15": {"class_type": "SamplerCustomAdvanced", "inputs": {"noise": ["13", 0], "guider": ["10", 0], "sampler": ["11", 0], "sigmas": ["12", 0], "latent_image": ["14", 0]}},
        "16": {"class_type": "VAEDecode", "inputs": {"samples": ["15", 0], "vae": ["3", 0]}},
        "17": {"class_type": "SaveImage", "inputs": {"filename_prefix": f"{args.prefix}_styleref", "images": ["16", 0]}},
    }
    print(f"[Krea2Gen] Style Reference from {src.name} | size={w}x{h} | seed={seed}", flush=True)
    files, dt = submit_and_wait(base_url, output_dir, graph, timeout_sec=300)
    print(json.dumps({"ok": True, "elapsed_sec": dt, "seed": seed, "files": files}, ensure_ascii=False, indent=2))


def main():
    p = argparse.ArgumentParser(description="ComfyUI-Krea2Studio Cross-Platform Agent-First CLI Runner")
    p.add_argument("--list-presets", action="store_true", help="List all LoRA presets in presets.json")
    p.add_argument("--comfy-dir", type=str, default=None, help="Path to ComfyUI root directory (auto-detected if omitted)")
    p.add_argument("--host", type=str, default="127.0.0.1", help="ComfyUI host (default: 127.0.0.1)")
    p.add_argument("--port", type=int, default=8188, help="ComfyUI port (default: 8188)")
    p.add_argument("--dit-model", type=str, default=None, help="Override diffusion model filename (auto-detects nvfp4/int8/fp8/bf16)")
    p.add_argument("--te-model", type=str, default=None, help="Override Qwen3-VL text encoder filename (auto-detected)")
    p.add_argument("--prompt", type=str, default="", help="Prompt text")
    p.add_argument("--preset", type=str, default="inreal_kieed_mugi", help="LoRA preset key from presets.json")
    p.add_argument("--strength-scale", type=float, default=1.0, help="Global multiplier for preset LoRA weights")
    p.add_argument("--extra-lora", action="append", default=[], help="Extra LoRA in 'filename.safetensors:0.5' format")
    p.add_argument("--no-trigger", action="store_true", help="Do not auto-insert preset trigger words")
    p.add_argument("--aspect", choices=list(ASPECT_MAP.keys()), default="9:16", help="Aspect ratio preset")
    p.add_argument("--width", type=int, default=None, help="Custom base width")
    p.add_argument("--height", type=int, default=None, help="Custom base height")
    p.add_argument("--mode", choices=["1k", "2k", "4k"], default="2k", help="1k=Pass1 only, 2k=Pass1+2K Pass2 (default), 4k=Pass1+2K+4K")
    p.add_argument("--scale2", type=float, default=1.5, help="Pass 2 scale factor (1.5=2K default, 1.6 for 16:9->2048x1152)")
    p.add_argument("--denoise2", type=float, default=0.38, help="Pass 2 denoise strength (0.32-0.45)")
    p.add_argument("--texture-prompt", type=str, default="", help="Texture-only prompt for 4K tiled upscale (no characters/text!)")
    p.add_argument("--upscale-image", type=str, default="", help="Standalone 4K upscale mode on an existing image path")
    p.add_argument("--upscale-by", type=float, default=2.0, help="Upscale multiplier for --upscale-image")
    p.add_argument("--upscale-model", type=str, default="4x-UltraSharp.pth", help="Upscale model in models/upscale_models")
    p.add_argument("--denoise-up", type=float, default=0.24, help="Denoise strength for --upscale-image")
    p.add_argument("--style-ref", type=str, default="", help="Style reference image path (requires krea2_style_reference.safetensors)")
    p.add_argument("--seed", type=int, default=None, help="Fixed seed")
    p.add_argument("--count", type=int, default=1, help="Number of images to generate")
    p.add_argument("--prefix", type=str, default="krea2_studio", help="Output filename prefix")
    p.add_argument("--no-auto-start", action="store_true", help="Fail instead of auto-launching ComfyUI if not running")

    args = p.parse_args()
    presets = load_presets()

    if args.list_presets:
        for k, v in presets.items():
            loras_str = ", ".join(f"{x['file']}({x['strength']})" for x in v.get("loras", []))
            trig = " / ".join(x for x in [v.get("trigger_prefix"), v.get("trigger_suffix")] if x) or "None"
            print(f"- {k}: {v.get('label')}\n    Desc: {v.get('description')}\n    Trigger: {trig}\n    LoRAs: {loras_str or 'None'}")
        return

    comfy_dir = pathlib.Path(args.comfy_dir).resolve() if args.comfy_dir else detect_comfy_dir()
    base_url = f"http://{args.host}:{args.port}"
    dit_name = pick_installed(comfy_dir / "models" / "diffusion_models", DIT_CANDIDATES, args.dit_model)
    te_name = pick_installed(comfy_dir / "models" / "text_encoders", TE_CANDIDATES, args.te_model)

    ensure_server(base_url, comfy_dir, args.host, args.port, auto_start=not args.no_auto_start)

    if args.upscale_image:
        run_upscale(args, presets, base_url, comfy_dir, dit_name, te_name)
    elif args.style_ref:
        if not args.prompt:
            raise ValueError("--prompt is required with --style-ref")
        run_style_ref(args, base_url, comfy_dir, dit_name, te_name)
    else:
        if not args.prompt:
            raise ValueError("--prompt is required")
        run_t2i(args, presets, base_url, comfy_dir, dit_name, te_name)


if __name__ == "__main__":
    main()
