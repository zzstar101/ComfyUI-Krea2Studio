import gc
import json
import logging
import os
import pathlib
import torch

import comfy.model_management
import comfy.sd
import comfy.utils
import folder_paths

logger = logging.getLogger("Krea2Studio")

PRESETS_PATH = pathlib.Path(__file__).parent / "presets.json"


def _load_presets_bundle():
    try:
        data = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
        presets = data.get("presets", {})
        moss_presets = data.get("moss_presets", {"none": {"label": "No MOSS LoRA", "trigger_prefix": "", "trigger_suffix": "", "loras": []}})
        return presets, moss_presets
    except Exception as e:
        logger.warning(f"[Krea2Studio] Failed to load presets.json: {e}")
        fallback = {"none": {"label": "No LoRA", "trigger_prefix": "", "trigger_suffix": "", "loras": []}}
        return fallback, fallback


def _load_presets():
    return _load_presets_bundle()[0]


def _load_moss_presets():
    return _load_presets_bundle()[1]


def _resolve_lora_full_path(fname: str, aliases=None):
    """Resolve a LoRA filename or any of its aliases across all ComfyUI loras subdirectories."""
    candidates = [fname] + list(aliases or [])
    for cand in candidates:
        if not cand:
            continue
        p = folder_paths.get_full_path("loras", cand)
        if p and os.path.exists(p):
            return p, cand

    # Fallback: match by basename (case-insensitive) across all discovered lora files
    available = folder_paths.get_filename_list("loras")
    wanted_names = {os.path.basename(c).lower() for c in candidates if c}
    for rel in available:
        if os.path.basename(rel).lower() in wanted_names:
            p = folder_paths.get_full_path("loras", rel)
            if p and os.path.exists(p):
                return p, rel
    return None, fname


def _apply_preset_loras(model, cfg, strength_scale, extra_lora, extra_strength, cli_hint):
    loras = list(cfg.get("loras", []))
    if extra_lora and extra_lora != "None" and abs(extra_strength) > 1e-4:
        loras.append({"file": extra_lora, "strength": extra_strength})

    m = model
    applied = []
    missing = []
    for item in loras:
        fname = item.get("file", "")
        strength = float(item.get("strength", 0.0)) * float(strength_scale)
        if not fname or abs(strength) < 1e-4:
            continue
        lora_path, resolved_name = _resolve_lora_full_path(fname, item.get("aliases"))
        if not lora_path:
            missing.append(fname)
            logger.warning(
                f"[Krea2Studio] LoRA not found, skipping: {fname}. "
                f"Download with: {cli_hint}"
            )
            continue
        lora_sd = comfy.utils.load_torch_file(lora_path, safe_load=True)
        m, _ = comfy.sd.load_lora_for_models(m, None, lora_sd, strength, 0)
        applied.append(f"{os.path.basename(resolved_name)} ({strength:.2f})")

    return m, applied, missing


class Krea2PresetLoraStack:
    """One-click LoRA preset stack loader for Krea 2 with automatic trigger word output."""

    @classmethod
    def INPUT_TYPES(cls):
        presets = _load_presets()
        preset_keys = list(presets.keys())
        lora_files = ["None"] + folder_paths.get_filename_list("loras")
        return {
            "required": {
                "model": ("MODEL",),
                "preset": (preset_keys, {"default": preset_keys[0]}),
                "strength_scale": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 2.0, "step": 0.05}),
            },
            "optional": {
                "extra_lora": (lora_files, {"default": "None"}),
                "extra_strength": ("FLOAT", {"default": 0.0, "min": -2.0, "max": 2.0, "step": 0.05}),
            },
        }

    RETURN_TYPES = ("MODEL", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("model", "trigger_prefix", "trigger_suffix", "preset_summary")
    FUNCTION = "apply_preset"
    CATEGORY = "Krea2 Studio"

    def apply_preset(self, model, preset, strength_scale=1.0, extra_lora="None", extra_strength=0.0):
        presets = _load_presets()
        cfg = presets.get(preset, {})
        m, applied, missing = _apply_preset_loras(
            model,
            cfg,
            strength_scale,
            extra_lora,
            extra_strength,
            f"python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --preset {preset}",
        )
        prefix = cfg.get("trigger_prefix", "")
        suffix = cfg.get("trigger_suffix", "")
        summary = f"[{preset}] " + (", ".join(applied) if applied else "No LoRAs")
        if missing:
            summary += f" | Missing: {', '.join(missing)}"
        return (m, prefix, suffix, summary)


class MossPresetLoraStack:
    """One-click MOSS-Image Pass 1 LoRA preset loader (e.g. moss_softglow_lzzy) with trigger-aware prompt output."""

    @classmethod
    def INPUT_TYPES(cls):
        moss_presets = _load_moss_presets()
        preset_keys = list(moss_presets.keys())
        default_key = "moss_softglow_lzzy" if "moss_softglow_lzzy" in preset_keys else preset_keys[0]
        lora_files = ["None"] + folder_paths.get_filename_list("loras")
        return {
            "required": {
                "model": ("MODEL",),
                "moss_preset": (preset_keys, {"default": default_key}),
                "strength_scale": ("FLOAT", {"default": 1.0, "min": 0.0, "max": 2.0, "step": 0.05}),
            },
            "optional": {
                "extra_lora": (lora_files, {"default": "None"}),
                "extra_strength": ("FLOAT", {"default": 0.0, "min": -2.0, "max": 2.0, "step": 0.05}),
                "prompt": ("STRING", {"multiline": True, "default": ""}),
            },
        }

    RETURN_TYPES = ("MODEL", "STRING", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("model", "final_prompt", "trigger_prefix", "trigger_suffix", "preset_summary")
    FUNCTION = "apply_moss_preset"
    CATEGORY = "Krea2 Studio"

    def apply_moss_preset(self, model, moss_preset, strength_scale=1.0, extra_lora="None", extra_strength=0.0, prompt=""):
        moss_presets = _load_moss_presets()
        cfg = moss_presets.get(moss_preset, {})
        m, applied, missing = _apply_preset_loras(
            model,
            cfg,
            strength_scale,
            extra_lora,
            extra_strength,
            f"python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --moss-preset {moss_preset}",
        )
        prefix = (cfg.get("trigger_prefix") or "").strip()
        suffix = (cfg.get("trigger_suffix") or "").strip()
        text = (prompt or "").strip()
        if prefix and prefix.lower() not in text.lower():
            text = f"{prefix}, {text}" if text else prefix
        if suffix and suffix.lower() not in text.lower():
            text = f"{text}. {suffix}" if text else suffix
        summary = f"[MOSS:{moss_preset}] " + (", ".join(applied) if applied else "No LoRAs")
        if missing:
            summary += f" | Missing: {', '.join(missing)}"
        return (m, text, prefix, suffix, summary)


CAMERA_ANCHORS = {
    "自定义 (仅用下方文本)": "",
    "14mm 贴地超广角仰拍": "Extreme low-angle 14mm ultra-wide shot placed inches above sun-baked concrete looking steeply upward",
    "24mm 窗边平拍近景": "Intimate 24mm wide-angle eye-level shot photographed closely from just outside a rain-beaded windowpane",
    "35mm 街头俯拍动感": "Dynamic 35mm high-angle street photography shot looking diagonally down from an elevated overpass",
    "50mm 电影浅景深特写": "Cinematic 50mm f/1.4 medium close-up shot at eye level with natural shallow depth of field",
}

FOREGROUND_ANCHORS = {
    "无 / 自定义": "",
    "冰镇汽水瓶怼镜头": "holding an icy condensation-beaded crimson glass soda bottle thrust straight toward the foreground lens with explosive foreshortening, cold water droplets glistening inches from the camera glass",
    "滑板底破壁透视": "extending a scuffed graphic skateboard deck thrust straight toward the foreground lens with explosive foreshortening",
    "复古胶片机怼镜头": "holding a brushed-metal 35mm retro film camera thrust straight toward the foreground lens with explosive foreshortening",
    "透明雨伞边缘入镜": "holding a dripping clear vinyl umbrella rim pushed close to the foreground lens with explosive foreshortening and clinging rain beads",
}

ENV_ANCHORS = {
    "无 / 自定义": "",
    "海堤桥墩电线杆向心弯曲": "Weathered porous concrete seawall pillars, salt-rusted steel railings, coastal utility poles with tangled power lines, and towering golden-lit summer cumulonimbus clouds curve dramatically inward toward the vivid deep cobalt sky",
    "城市高架霓虹向心压迫": "Dense urban concrete overpass pillars, glowing neon signboards, overhead tangled cables, and glass tower facades curve dramatically inward toward the twilight sky",
    "便利店货架纵深弯曲": "Tightly packed glowing convenience store beverage aisles, fluorescent ceiling tubes, and colorful Japanese packaging curve dramatically inward around the frame",
    "校园走廊窗框透视": "Sunlit school corridor window frames, weathered wooden floors, overhead ceiling beams, and billowing white curtains curve dramatically inward",
}

LIGHTING_ANCHORS = {
    "无 / 自定义": "",
    "烈日硬光流 (墨黑硬影 + 棱镜炫光)": "Harsh late-afternoon golden sunlight slices crisp ink-black hard shadows across her face, collarbone, and the textured ground below, with vivid rainbow prism lens flare streaks catching the air",
    "窗景反光流 (玻璃倒影 + 柔光炫彩)": "with a soft realistic reflection of her face and hand on the window glass, warm golden indoor light contrasting cool dusk outside, vivid rainbow prism lens flare streaks",
    "雨夜霓虹流 (湿面镜面反射 + 电影冷暖光)": "Wet rain-slicked pavement acts like a dark mirror reflecting vibrant cyan and amber neon signs, crisp rim lighting catching wet hair strands and falling rain streaks",
}


class Krea2FourAnchorPrompt:
    """Combines LoRA trigger words + subject + the 4 physical spatial/lighting anchors for Qwen3-VL."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "subject_and_outfit": ("STRING", {"multiline": True, "default": ""}),
                "camera_anchor": (list(CAMERA_ANCHORS.keys()), {"default": "14mm 贴地超广角仰拍"}),
                "foreground_anchor": (list(FOREGROUND_ANCHORS.keys()), {"default": "无 / 自定义"}),
                "environment_anchor": (list(ENV_ANCHORS.keys()), {"default": "海堤桥墩电线杆向心弯曲"}),
                "lighting_anchor": (list(LIGHTING_ANCHORS.keys()), {"default": "烈日硬光流 (墨黑硬影 + 棱镜炫光)"}),
                "extra_details": ("STRING", {"multiline": True, "default": ""}),
            },
            "optional": {
                "trigger_prefix": ("STRING", {"default": "", "forceInput": True}),
                "trigger_suffix": ("STRING", {"default": "", "forceInput": True}),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("prompt",)
    FUNCTION = "build_prompt"
    CATEGORY = "Krea2 Studio"

    def build_prompt(
        self,
        subject_and_outfit,
        camera_anchor,
        foreground_anchor,
        environment_anchor,
        lighting_anchor,
        extra_details,
        trigger_prefix="",
        trigger_suffix="",
    ):
        parts = []
        if trigger_prefix and trigger_prefix.strip():
            parts.append(trigger_prefix.strip())
        cam = CAMERA_ANCHORS.get(camera_anchor, "").strip()
        subj = subject_and_outfit.strip()
        if cam and subj:
            parts.append(f"{cam}, featuring {subj}")
        elif cam:
            parts.append(cam)
        elif subj:
            parts.append(subj)

        fg = FOREGROUND_ANCHORS.get(foreground_anchor, "").strip()
        if fg:
            parts.append(fg)
        env = ENV_ANCHORS.get(environment_anchor, "").strip()
        if env:
            parts.append(env)
        lit = LIGHTING_ANCHORS.get(lighting_anchor, "").strip()
        if lit:
            parts.append(lit)
        if extra_details and extra_details.strip():
            parts.append(extra_details.strip())

        prompt = ". ".join(p.rstrip("., ") for p in parts if p)
        if trigger_suffix and trigger_suffix.strip():
            prompt = f"{prompt}. {trigger_suffix.strip()}"
        return (prompt,)


RESOLUTION_PRESETS = {
    "9:16 竖屏电影 (896x1280)": (896, 1280),
    "16:9 横屏电影 (1280x720)": (1280, 720),
    "1:1 正方形 (1024x1024)": (1024, 1024),
    "3:4 竖版插画 (960x1280)": (960, 1280),
    "4:3 横版插画 (1280x960)": (1280, 960),
    "21:9 超宽银幕 (1536x640)": (1536, 640),
}


class Krea2ResolutionPreset:
    """Curated Krea 2 1MP sweet-spot resolution presets outputting width, height, and empty latent."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "aspect": (list(RESOLUTION_PRESETS.keys()), {"default": "9:16 竖屏电影 (896x1280)"}),
                "batch_size": ("INT", {"default": 1, "min": 1, "max": 8}),
            }
        }

    RETURN_TYPES = ("INT", "INT", "LATENT")
    RETURN_NAMES = ("width", "height", "latent")
    FUNCTION = "make_latent"
    CATEGORY = "Krea2 Studio"

    def make_latent(self, aspect, batch_size=1):
        w, h = RESOLUTION_PRESETS.get(aspect, (896, 1280))
        latent = torch.zeros(
            [batch_size, 4, h // 8, w // 8],
            device=comfy.model_management.intermediate_device(),
            dtype=comfy.model_management.intermediate_dtype(),
        )
        return (w, h, {"samples": latent, "downscale_ratio_spacial": 8})


class Krea2SeedControl:
    """Unified seed controller for Pass 1 & Pass 2."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "seed": ("INT", {"default": 202609, "min": 0, "max": 0xFFFFFFFFFFFFFFFF}),
                "pass2_offset": ("INT", {"default": 0, "min": 0, "max": 10000}),
            }
        }

    RETURN_TYPES = ("INT", "INT")
    RETURN_NAMES = ("seed_pass1", "seed_pass2")
    FUNCTION = "get_seeds"
    CATEGORY = "Krea2 Studio"

    def get_seeds(self, seed, pass2_offset=0):
        return (seed, seed + pass2_offset)


class Krea2MemoryCleaner:
    """Pass-through IMAGE node that triggers Python GC + CUDA soft cache cleanup between passes (16GB RAM guard)."""

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "unload_models": ("BOOLEAN", {"default": False}),
            }
        }

    RETURN_TYPES = ("IMAGE",)
    RETURN_NAMES = ("image",)
    FUNCTION = "clean"
    CATEGORY = "Krea2 Studio"

    def clean(self, image, unload_models=False):
        if unload_models:
            comfy.model_management.unload_all_models()
        comfy.model_management.soft_empty_cache()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        return (image,)


NODE_CLASS_MAPPINGS = {
    "Krea2PresetLoraStack": Krea2PresetLoraStack,
    "MossPresetLoraStack": MossPresetLoraStack,
    "Krea2FourAnchorPrompt": Krea2FourAnchorPrompt,
    "Krea2ResolutionPreset": Krea2ResolutionPreset,
    "Krea2SeedControl": Krea2SeedControl,
    "Krea2MemoryCleaner": Krea2MemoryCleaner,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "Krea2PresetLoraStack": "Krea2 LoRA 预设切换器",
    "MossPresetLoraStack": "MOSS LoRA 预设切换器",
    "Krea2FourAnchorPrompt": "Krea2 四物理锚点提示词",
    "Krea2ResolutionPreset": "Krea2 分辨率预设",
    "Krea2SeedControl": "Krea2 统一主种子",
    "Krea2MemoryCleaner": "Krea2 阶段间内存清理",
}
