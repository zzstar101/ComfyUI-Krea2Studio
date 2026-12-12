#!/usr/bin/env python3
"""
ComfyUI-Krea2Studio — Cross-Platform Agent-First CLI Runner
===========================================================
Drives a local ComfyUI server via REST API using the exact same presets.json
as the ComfyUI custom nodes. Enforces 16GB-RAM-safe 1K -> 2K -> 4K execution,
including optional MOSS-Image Pass 1 -> Krea 2 Turbo Pass 2/3 cross-model handoff.

Examples:
    python scripts/krea2_gen.py --list-presets
    python scripts/krea2_gen.py --preset inreal_kieed_mugi --aspect 9:16 --mode 2k --prompt "..."
    python scripts/krea2_gen.py --pass1 moss --preset inreal_kieed_mugi --aspect 16:9 --scale2 1.6 --mode 2k --prompt "..."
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

MOSS_DIT_CANDIDATES = [
    "moss_image_sft_int8_convrot.safetensors",
    "moss_image_base_int8_convrot.safetensors",
    "moss_image_sft_bf16.safetensors",
    "moss_image_base_bf16.safetensors",
]

MOSS_BASE_DIT_CANDIDATES = [
    "moss_image_base_int8_convrot.safetensors",
    "moss_image_base_bf16.safetensors",
    "moss_image_sft_int8_convrot.safetensors",
    "moss_image_sft_bf16.safetensors",
]

MOSS_TE_CANDIDATES = [
    "qwen3.5_9b_w4a8_gptq.safetensors",
    "qwen3.5_9b_int8_convrot.safetensors",
    "qwen3.5_9b_bf16.safetensors",
]

MOSS_VAE_CANDIDATES = [
    "flux2-vae_small.safetensors",
    "flux2-vae.safetensors",
]

DEFAULT_MOSS_NEGATIVE = "nsfw, worst quality, bad anatomy, watermark, jpeg artifact"

DEFAULT_4K_TEXTURE_PROMPT = (
    "clean refined anime illustration linework, crisp sharp edges, soft natural lighting transitions, "
    "smooth tonal gradients, subtle fine analog film grain, faithful detail enhancement"
)


def detect_comfy_dir() -> pathlib.Path:
    for candidate in (SCRIPT_DIR, REPO_DIR.parent.parent, pathlib.Path.cwd()):
        if (candidate / "main.py").exists() and (candidate / "models").is_dir():
            return candidate
    return pathlib.Path.cwd()


def find_presets_path(comfy_dir: pathlib.Path) -> pathlib.Path:
    for p in (
        REPO_DIR / "presets.json",
        comfy_dir / "custom_nodes" / "ComfyUI-Krea2Studio" / "presets.json",
        SCRIPT_DIR / "presets.json",
    ):
        if p.exists():
            return p
    return REPO_DIR / "presets.json"


def pick_installed(folder: pathlib.Path, candidates: list[str], explicit: str | None) -> str:
    if explicit:
        return explicit
    for c in candidates:
        if (folder / c).exists():
            return c
    return candidates[0]


def load_presets_bundle(comfy_dir: pathlib.Path):
    presets_path = find_presets_path(comfy_dir)
    data = json.loads(presets_path.read_text(encoding="utf-8"))
    return data.get("presets", {}), data.get("moss_presets", {})


def resolve_lora_relpath(lora_dir: pathlib.Path, fname: str, aliases: list[str] | None = None) -> str | None:
    """Resolve a LoRA filename (or any alias) in models/loras/ or its subdirectories."""
    names = [fname] + list(aliases or [])
    for n in names:
        if (lora_dir / n).exists():
            return n
    if lora_dir.is_dir():
        lower_targets = {pathlib.Path(n).name.lower() for n in names}
        for p in lora_dir.rglob("*.safetensors"):
            if p.name.lower() in lower_targets:
                rel = p.relative_to(lora_dir)
                return str(rel)
    return None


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
        body = r.read().decode("utf-8").strip()
        return json.loads(body) if body else {}


def free_comfy_memory(base_url: str):
    """Explicitly unloads models & frees VRAM/RAM between distinct model families (16GB-RAM safety guard)."""
    try:
        post_json(base_url, "/free", {"unload_models": True, "free_memory": True}, timeout=20)
        time.sleep(1.0)
    except Exception as e:
        print(f"[WARN] /free call failed (non-fatal): {e}", flush=True)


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


def add_lora_chain(graph, base_model_ref, preset_cfg, lora_dir: pathlib.Path, strength_scale=1.0, extra_loras=None, start_idx=10):
    prev = base_model_ref
    loras = list(preset_cfg.get("loras", []))
    for spec in extra_loras or []:
        if ":" in spec:
            f, s = spec.rsplit(":", 1)
            loras.append({"file": f.strip(), "strength": float(s)})
        else:
            loras.append({"file": spec.strip(), "strength": 0.8})

    applied = []
    idx = start_idx
    for item in loras:
        fname = item["file"]
        strength = round(float(item["strength"]) * float(strength_scale), 3)
        if abs(strength) < 1e-4:
            continue
        resolved = resolve_lora_relpath(lora_dir, fname, item.get("aliases"))
        if not resolved:
            print(f"[WARN] Missing LoRA skipped: {fname}", flush=True)
            continue
        nid = str(idx)
        graph[nid] = {
            "class_type": "LoraLoaderModelOnly",
            "inputs": {"model": prev, "lora_name": resolved, "strength_model": strength},
        }
        prev = [nid, 0]
        applied.append(f"{resolved}@{strength}")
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


def run_moss_to_krea2(args, presets, moss_presets, base_url: str, comfy_dir: pathlib.Path, dit_name: str, te_name: str):
    """
    16GB-RAM-safe two-stage cross-model pipeline:
      Stage 1: MOSS-Image (5B DiT + optional MOSS LoRA preset + Qwen3.5-9B + FLUX.2 VAE)
      [POST /free to unload MOSS completely from VRAM + system RAM]
      Stage 2: Krea 2 Turbo + Multi-LoRA preset -> 2K highres refinement (and optional Pass 3 4K tiled upscale)
    """
    cfg = presets.get(args.preset)
    if cfg is None:
        raise ValueError(f"Unknown preset '{args.preset}'. Available: {list(presets.keys())}")
    moss_cfg = moss_presets.get(args.moss_preset, {"loras": []})
    if args.moss_preset != "none" and args.moss_preset not in moss_presets:
        raise ValueError(f"Unknown MOSS preset '{args.moss_preset}'. Available: {list(moss_presets.keys())}")

    models_dir = comfy_dir / "models"
    use_base_order = (args.moss_variant == "base") or (
        args.moss_variant == "auto" and (args.moss_preset != "none" or bool(args.moss_lora))
    )
    dit_candidates = MOSS_BASE_DIT_CANDIDATES if use_base_order else MOSS_DIT_CANDIDATES
    moss_dit = pick_installed(models_dir / "diffusion_models", dit_candidates, args.moss_dit)
    moss_te = pick_installed(models_dir / "text_encoders", MOSS_TE_CANDIDATES, args.moss_te)
    moss_vae = pick_installed(models_dir / "vae", MOSS_VAE_CANDIDATES, args.moss_vae)

    missing = []
    if not (models_dir / "diffusion_models" / moss_dit).exists():
        missing.append(f"diffusion_models/{moss_dit}")
    if not (models_dir / "text_encoders" / moss_te).exists():
        missing.append(f"text_encoders/{moss_te}")
    if not (models_dir / "vae" / moss_vae).exists():
        missing.append(f"vae/{moss_vae}")
    if missing:
        raise FileNotFoundError(
            "Missing MOSS-Image weights: " + ", ".join(missing) +
            "\nDownload them via: python scripts/download_models.py --with-moss --region cn"
        )

    w, h = (args.width, args.height) if (args.width and args.height) else ASPECT_MAP[args.aspect]
    # MOSS-Image requires positive multiples of 16
    w = max(512, (w // 16) * 16)
    h = max(512, (h // 16) * 16)

    raw_p1_prompt = args.prompt.strip()
    p1_prompt = build_prompt_with_triggers(raw_p1_prompt, moss_cfg, no_trigger=args.no_trigger)
    raw_p2_prompt = args.pass2_prompt.strip() if args.pass2_prompt else raw_p1_prompt
    final_p2_prompt = build_prompt_with_triggers(raw_p2_prompt, cfg, no_trigger=args.no_trigger)
    tex_prompt = args.texture_prompt or DEFAULT_4K_TEXTURE_PROMPT
    denoise2 = args.denoise2 if args.denoise2 is not None else 0.42

    lora_dir = models_dir / "loras"
    input_dir = comfy_dir / "input"
    output_dir = comfy_dir / "output"
    input_dir.mkdir(parents=True, exist_ok=True)

    all_results = []
    base_seed = args.seed if args.seed is not None else random.randint(100000, 999999999)

    for i in range(args.count):
        seed = base_seed + i

        # Clear any previously loaded Krea 2 weights before loading MOSS + Qwen3.5-9B
        free_comfy_memory(base_url)

        # ---- Stage 1: MOSS-Image Pass 1 ----
        moss_graph = {
            "1": {"class_type": "UNETLoader", "inputs": {"unet_name": moss_dit, "weight_dtype": "default"}},
            "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": moss_te, "type": "moss_image", "device": "default"}},
            "3": {"class_type": "VAELoader", "inputs": {"vae_name": moss_vae}},
            "5": {"class_type": "CLIPTextEncode", "inputs": {"text": p1_prompt, "clip": ["2", 0]}},
            "6": {"class_type": "CLIPTextEncode", "inputs": {"text": args.moss_negative, "clip": ["2", 0]}},
            "7": {"class_type": "EmptyFlux2LatentImage", "inputs": {"width": w, "height": h, "batch_size": 1}},
        }
        moss_model_ref, applied_moss_loras = add_lora_chain(
            moss_graph, ["1", 0], moss_cfg, lora_dir, args.moss_strength_scale, args.moss_lora, start_idx=60
        )
        if args.moss_slg:
            moss_graph["4"] = {
                "class_type": "SkipLayerGuidanceDiTSimple",
                "inputs": {
                    "model": moss_model_ref,
                    "double_layers": "",
                    "single_layers": "22",
                    "start_percent": 0.0,
                    "end_percent": 0.5,
                },
            }
            moss_model_ref = ["4", 0]

        moss_graph["8"] = {
            "class_type": "KSampler",
            "inputs": {
                "seed": seed,
                "steps": args.moss_steps,
                "cfg": args.moss_cfg,
                "sampler_name": args.moss_sampler,
                "scheduler": "simple",
                "denoise": 1.0,
                "model": moss_model_ref,
                "positive": ["5", 0],
                "negative": ["6", 0],
                "latent_image": ["7", 0],
            },
        }
        moss_graph["9"] = {"class_type": "VAEDecode", "inputs": {"samples": ["8", 0], "vae": ["3", 0]}}
        moss_graph["10"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": f"{args.prefix}_moss_p1", "images": ["9", 0]}}

        print(
            f"[Krea2Gen] Run {i+1}/{args.count} Stage 1 (MOSS Pass 1) | dit={moss_dit} | moss_preset={args.moss_preset} | "
            f"size={w}x{h} | steps={args.moss_steps} cfg={args.moss_cfg} slg={args.moss_slg} | seed={seed}",
            flush=True,
        )
        p1_files, dt1 = submit_and_wait(base_url, output_dir, moss_graph, timeout_sec=480)

        run_files = list(p1_files)
        dt2 = 0.0
        applied_loras = []

        if args.mode in ("2k", "4k"):
            # Unload MOSS completely before loading Krea 2 (critical on 16GB RAM!)
            print("[Krea2Gen] Unloading MOSS-Image from VRAM/RAM before Krea 2 Pass 2...", flush=True)
            free_comfy_memory(base_url)

            p1_path = pathlib.Path(p1_files[0]["path"])
            staged_name = f"_moss_handoff_{p1_path.name}"
            shutil.copyfile(p1_path, input_dir / staged_name)

            # ---- Stage 2: Krea 2 Turbo Multi-LoRA Pass 2 (+ optional Pass 3 4K) ----
            k2_graph = {
                "1": {"class_type": "UNETLoader", "inputs": {"unet_name": dit_name, "weight_dtype": "default"}},
                "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": te_name, "type": "krea2", "device": "default"}},
                "3": {"class_type": "VAELoader", "inputs": {"vae_name": "qwen_image_vae.safetensors"}},
                "5": {"class_type": "LoadImage", "inputs": {"image": staged_name}},
            }
            model_ref, applied_loras = add_lora_chain(k2_graph, ["1", 0], cfg, lora_dir, args.strength_scale, args.extra_lora)

            k2_graph["20"] = {"class_type": "CLIPTextEncode", "inputs": {"text": final_p2_prompt, "clip": ["2", 0]}}
            k2_graph["21"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["20", 0]}}
            k2_graph["31"] = {
                "class_type": "ImageScaleBy",
                "inputs": {"image": ["5", 0], "upscale_method": "lanczos", "scale_by": args.scale2},
            }
            k2_graph["32"] = {
                "class_type": "VAEEncodeTiled",
                "inputs": {"pixels": ["31", 0], "vae": ["3", 0], "tile_size": 768, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8},
            }
            k2_graph["35"] = {
                "class_type": "KSampler",
                "inputs": {
                    "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": denoise2,
                    "model": model_ref, "positive": ["20", 0], "negative": ["21", 0], "latent_image": ["32", 0],
                },
            }
            k2_graph["36"] = {
                "class_type": "VAEDecodeTiled",
                "inputs": {"samples": ["35", 0], "vae": ["3", 0], "tile_size": 768, "overlap": 64, "temporal_size": 64, "temporal_overlap": 8},
            }
            k2_graph["37"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": f"{args.prefix}_p2_2k", "images": ["36", 0]}}

            if args.mode == "4k":
                k2_graph["4"] = {"class_type": "UpscaleModelLoader", "inputs": {"model_name": args.upscale_model}}
                k2_graph["40"] = {"class_type": "CLIPTextEncode", "inputs": {"text": tex_prompt, "clip": ["2", 0]}}
                k2_graph["41"] = {"class_type": "ConditioningZeroOut", "inputs": {"conditioning": ["40", 0]}}
                k2_graph["42"] = {
                    "class_type": "UltimateSDUpscale",
                    "inputs": {
                        "image": ["36", 0], "model": model_ref, "positive": ["40", 0], "negative": ["41", 0],
                        "vae": ["3", 0], "upscale_model": ["4", 0], "upscale_by": 2.0,
                        "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": 0.20,
                        "mode_type": "Chess", "tile_width": 1024, "tile_height": 1024, "mask_blur": 16, "tile_padding": 64,
                        "seam_fix_mode": "None", "seam_fix_denoise": 0.3, "seam_fix_width": 64, "seam_fix_mask_blur": 8,
                        "seam_fix_padding": 32, "force_uniform_tiles": True, "tiled_decode": True, "batch_size": 1,
                    },
                }
                k2_graph["43"] = {"class_type": "SaveImage", "inputs": {"filename_prefix": f"{args.prefix}_p3_4k", "images": ["42", 0]}}

            print(
                f"[Krea2Gen] Run {i+1}/{args.count} Stage 2 (Krea 2 Pass 2 -> {args.mode}) | dit={dit_name} | "
                f"preset={args.preset} | scale2={args.scale2} denoise2={denoise2} | seed={seed}",
                flush=True,
            )
            p2_files, dt2 = submit_and_wait(base_url, output_dir, k2_graph, timeout_sec=900 if args.mode == "4k" else 300)
            run_files.extend(p2_files)

        all_results.append(
            {
                "seed": seed,
                "pass1": "moss",
                "moss_models": {"dit": moss_dit, "te": moss_te, "vae": moss_vae},
                "moss_loras": applied_moss_loras,
                "moss_elapsed_sec": dt1,
                "krea2_elapsed_sec": dt2,
                "elapsed_sec": round(dt1 + dt2, 1),
                "loras": applied_loras,
                "p1_prompt": p1_prompt,
                "p2_prompt": final_p2_prompt if args.mode in ("2k", "4k") else None,
                "files": run_files,
            }
        )

    print(json.dumps({"ok": True, "runs": all_results}, ensure_ascii=False, indent=2))


def run_t2i(args, presets, moss_presets, base_url: str, comfy_dir: pathlib.Path, dit_name: str, te_name: str):
    if args.pass1 == "moss":
        return run_moss_to_krea2(args, presets, moss_presets, base_url, comfy_dir, dit_name, te_name)

    cfg = presets.get(args.preset)
    if cfg is None:
        raise ValueError(f"Unknown preset '{args.preset}'. Available: {list(presets.keys())}")

    w, h = (args.width, args.height) if (args.width and args.height) else ASPECT_MAP[args.aspect]
    final_prompt = build_prompt_with_triggers(args.prompt, cfg, no_trigger=args.no_trigger)
    tex_prompt = args.texture_prompt or DEFAULT_4K_TEXTURE_PROMPT
    denoise2 = args.denoise2 if args.denoise2 is not None else 0.38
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
                    "seed": seed, "steps": 8, "cfg": 1.0, "sampler_name": "euler", "scheduler": "simple", "denoise": denoise2,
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
    p.add_argument("--pass1", choices=["krea2", "moss"], default="krea2", help="Pass 1 base model: krea2 (fast default) or moss (MOSS-Image 5B for crisp text/layout -> Krea 2 Pass 2)")
    p.add_argument("--dit-model", type=str, default=None, help="Override Krea 2 diffusion model filename (auto-detects nvfp4/int8/fp8/bf16)")
    p.add_argument("--te-model", type=str, default=None, help="Override Krea 2 Qwen3-VL text encoder filename (auto-detected)")
    p.add_argument("--moss-dit", type=str, default=None, help="Override MOSS-Image diffusion model filename (auto-detected)")
    p.add_argument("--moss-variant", choices=["auto", "sft", "base"], default="auto", help="MOSS checkpoint preference (auto prefers base when MOSS LoRAs are used, else sft)")
    p.add_argument("--moss-preset", type=str, default="none", help="MOSS-Image LoRA preset key from moss_presets in presets.json")
    p.add_argument("--moss-lora", action="append", default=[], help="Extra MOSS-Image LoRA in 'filename.safetensors:0.7' format")
    p.add_argument("--moss-strength-scale", type=float, default=1.0, help="Global multiplier for MOSS preset LoRA weights")
    p.add_argument("--moss-te", type=str, default=None, help="Override MOSS-Image Qwen3.5-9B text encoder filename (auto-detected)")
    p.add_argument("--moss-vae", type=str, default=None, help="Override MOSS-Image FLUX.2 VAE filename (auto-detected)")
    p.add_argument("--moss-steps", type=int, default=25, help="MOSS-Image Pass 1 steps (default: 25, official high-detail: 50)")
    p.add_argument("--moss-cfg", type=float, default=2.5, help="MOSS-Image Pass 1 CFG (default: 2.5)")
    p.add_argument("--moss-sampler", type=str, default="er_sde", help="MOSS-Image Pass 1 sampler (default: er_sde)")
    p.add_argument("--moss-slg", action="store_true", help="Enable MOSS SkipLayerGuidance (layer 22); good for posters/photo, can overblow anime")
    p.add_argument("--moss-negative", type=str, default=DEFAULT_MOSS_NEGATIVE, help="MOSS-Image negative prompt")
    p.add_argument("--prompt", type=str, default="", help="Main prompt text (used for Pass 1 and Pass 2 unless --pass2-prompt is set)")
    p.add_argument("--pass2-prompt", type=str, default="", help="Optional separate prompt for Krea 2 Pass 2 when using --pass1 moss")
    p.add_argument("--preset", type=str, default="inreal_kieed_mugi", help="LoRA preset key from presets.json")
    p.add_argument("--strength-scale", type=float, default=1.0, help="Global multiplier for preset LoRA weights")
    p.add_argument("--extra-lora", action="append", default=[], help="Extra LoRA in 'filename.safetensors:0.5' format")
    p.add_argument("--no-trigger", action="store_true", help="Do not auto-insert preset trigger words")
    p.add_argument("--aspect", choices=list(ASPECT_MAP.keys()), default="9:16", help="Aspect ratio preset")
    p.add_argument("--width", type=int, default=None, help="Custom base width")
    p.add_argument("--height", type=int, default=None, help="Custom base height")
    p.add_argument("--mode", choices=["1k", "2k", "4k"], default="2k", help="1k=Pass1 only, 2k=Pass1+2K Pass2 (default), 4k=Pass1+2K+4K")
    p.add_argument("--scale2", type=float, default=1.5, help="Pass 2 scale factor (1.5=2K default, 1.6 for 16:9->2048x1152)")
    p.add_argument("--denoise2", type=float, default=None, help="Pass 2 denoise strength (default: 0.38 for krea2, 0.42 for moss handoff)")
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
    comfy_dir = pathlib.Path(args.comfy_dir).resolve() if args.comfy_dir else detect_comfy_dir()
    presets, moss_presets = load_presets_bundle(comfy_dir)

    if args.list_presets:
        print("=== Krea 2 Presets (--preset) ===")
        for k, v in presets.items():
            loras_str = ", ".join(f"{x['file']}({x['strength']})" for x in v.get("loras", []))
            trig = " / ".join(x for x in [v.get("trigger_prefix"), v.get("trigger_suffix")] if x) or "None"
            print(f"- {k}: {v.get('label')}\n    Desc: {v.get('description')}\n    Trigger: {trig}\n    LoRAs: {loras_str or 'None'}")
        if moss_presets:
            print("\n=== MOSS-Image Pass 1 Presets (--pass1 moss --moss-preset) ===")
            for k, v in moss_presets.items():
                loras_str = ", ".join(f"{x['file']}({x['strength']})" for x in v.get("loras", []))
                trig = " / ".join(x for x in [v.get("trigger_prefix"), v.get("trigger_suffix")] if x) or "None"
                print(f"- {k}: {v.get('label')}\n    Desc: {v.get('description')}\n    Trigger: {trig}\n    LoRAs: {loras_str or 'None'}")
        return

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
        run_t2i(args, presets, moss_presets, base_url, comfy_dir, dit_name, te_name)


if __name__ == "__main__":
    main()
