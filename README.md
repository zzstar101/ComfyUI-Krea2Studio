# ComfyUI-Krea2Studio

[English](README.md) | [简体中文](README_CN.md)

A lightweight **ComfyUI custom node pack & full workflow suite** engineered for **Krea 2 Turbo & MOSS-Image** — featuring 13 curated Krea 2 multi-LoRA presets + MOSS softglow presets, a **4-Physical-Anchor prompt builder** tailored for Qwen3-VL, and **16GB-RAM / 12GB-VRAM-safe `1K → 2K → 4K` & `MOSS → Krea 2` cross-model relay workflows**.

## Showcase (16:9 Native 4K Pipeline)

| `inreal_kieed_mugi` — Anime-in-Real Hard-Light Photography | `wlop_rella_z3zz4` — 5-Artist Backlit Painterly Illustration |
| :---: | :---: |
| ![Anime-in-Real 16:9 4K Showcase](assets/showcase_inreal_4k.jpg) | ![5-Artist Painterly 16:9 4K Showcase](assets/showcase_painterly_4k.jpg) |
| **1K → 2K (`70.7s`) → 4K `4096×2304` (`253.3s`)** | **1K → 2K (`75.1s`) → 4K `4096×2304` (`243.8s`)** |

| `MOSS Base (moss_softglow_lzzy)` → `Krea 2 (wlop_rella_midj)` — Cross-Model Aurora Balcony 4K Wallpaper |
| :---: |
| ![MOSS to Krea 2 Aurora Balcony 16:9 4K Wallpaper](assets/showcase_moss_aurora_4k.jpg) |
| **MOSS Base Pass 1 (`moss_softglow_lzzy`) → automatic `/free` unload → Krea 2 `wlop_rella_midj` 2K → `4x-UltraSharp` Native 4K `4096×2304`** |

<p align="center">
  <em>100% original characters rendered locally on a single <strong>RTX 5070 Ti Laptop GPU (12GB VRAM, 16GB RAM, native NVFP4)</strong> via our 4-Physical-Anchor formula + <code>4x-UltraSharp</code> tiled 4K pass. Click either image to inspect full preview (2560×1440 web export from native 4096×2304 PNG).</em>
</p>

<details>
<summary>Reproduce both showcase renders via CLI</summary>

```bash
# 1) Anime-in-Real Seaside Golden Hour (2K -> 4K)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset inreal_kieed_mugi --aspect 16:9 --scale2 1.6 --mode 4k --seed 2026881 \
  --prompt "Extreme low-angle 14mm ultra-wide candid photograph placed inches above a rain-slicked seaside concrete station platform looking steeply upward during golden hour. An original anime young woman with windswept dark chestnut hair tied in a loose side braid and warm amber eyes, wearing a crisp white summer shirt with a fluttering navy ribbon and open light denim jacket, leaning forward with a bright candid smile while thrusting a cold condensation-beaded glass lemon soda bottle straight toward the foreground lens with explosive foreshortening, sparkling water droplets catching the sun. Weathered concrete seawall barriers, overhead steel railway catenary poles, crisscrossing power lines, weathered blue platform railings, and sparkling ocean waves beneath towering summer cumulus clouds curve dramatically inward along the wide-angle lens. Blazing late-afternoon golden sunlight slashes crisp ink-black hard shadows across her cheek, collarbone, and the wet puddle-covered concrete below, with vivid rainbow prism lens flare streaks welding her hand-drawn cel-shaded figure seamlessly into the photorealistic coastal scene."

# 2) 5-Artist Backlit Gothic Conservatory (2K -> 4K)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset wlop_rella_z3zz4 --aspect 16:9 --scale2 1.6 --mode 4k --seed 2026889 \
  --prompt "Dramatic low-angle 16mm ultra-wide cinematic anime illustration looking upward from inches above a mirror-still flooded marble floor inside a towering gothic glass conservatory at twilight. An original ethereal young woman standing gracefully in shallow rippling water, with flowing pearl-white hair fanning into luminous translucent strands and clear radiant teal-gold eyes gazing softly toward the viewer, dressed in an intricate midnight-blue and ivory embroidered cloak with delicate gold filigree trims; she holds an ornate glowing antique brass-and-crystal star lantern forward toward the bottom-left foreground lens with explosive foreshortening, golden sparks and drifting white flower petals swirling through the air. Soaring arched iron-and-glass dome ribs, suspended antique brass astrolabes, billowing ivory silk drapes, ivy-wrapped stone pillars, and tall gothic arched windows curve dramatically inward toward a glowing indigo-and-amber sunset sky bursting with volumetric light rays. Blinding warm twilight backlight ignites razor-bright golden halo rim light along every loose strand of her hair and cloak edges, casting cool cobalt shadows, vivid chromatic rainbow prism flares, mirror-sharp reflections across the shallow water below, and rich expressive painterly brushwork."

# 3) MOSS Base (moss_softglow_lzzy) -> Krea 2 (wlop_rella_midj) 4K Aurora Balcony Wallpaper
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss --moss-variant base --moss-preset moss_softglow_lzzy --moss-steps 28 --moss-cfg 3.0 \
  --preset wlop_rella_midj --aspect 16:9 --scale2 1.6 --denoise2 0.42 --mode 4k --seed 20261292 \
  --prompt "dreamy healing atmosphere, ethereal luminous painterly anime artbook cover illustration, grand sweeping wide-angle 16:9 desktop wallpaper composition using rule of thirds with breathtaking open fairytale Christmas scenery across the left two-thirds. Across the left two-thirds unfolds a magical snow-blanketed Alpine European fairytale town nestled beneath a deep starry winter night sky painted with subtle glowing emerald-and-violet aurora ribbons, featuring a towering sparkling golden Christmas tree in the distant town square, warm glowing cobblestone cottage windows, snow-dusted spires, and floating golden stardust snow crystals. Positioned gracefully on the right third stands an original ethereal anime girl with flowing golden-blonde wavy hair and bright sky-blue eyes leaning lightly beside a snow-dusted carved stone balcony railing, wearing an elegant ivory-and-crimson velvet winter cloak trimmed with pure snow-white fur and delicate gold trim. In her hands she holds a luminous ornate brass-and-glass glowing star lantern up near her chest, casting bright radiant warm golden light straight onto her porcelain-fair rosy face, sparkling eyes, and fluttering hair strands as she turns toward the viewer with a gentle enchanting Christmas Eve smile."
```

</details>

---

## Highlights

* **Two Ready-to-Use ComfyUI Canvas Workflows**
  * **`workflows/Krea2_Studio_Master_Workflow.json` (Krea 2 All-in-One Master Pipeline)**
    * **Pass 1 (1K Base Composition)**: 8-step Krea 2 Turbo (`CFG = 1.0`, `euler` / `simple`).
    * **Pass 2 (2K Highres Fix)**: Lightweight `lanczos 1.5x` upscale + tiled VAE (`VAEEncodeTiled` / `VAEDecodeTiled`) + shared single model chain + interactive **1K vs 2K slider comparison**.
    * **Optional Pass 3 (4K Tiled Refinement)**: Bypassed by default (`Fast Groups Bypasser` to toggle on), using a **noun-free abstract quality/light prompt + `denoise = 0.18`** to prevent tile hallucinations.
  * **`workflows/MOSS_to_Krea2_Relay_Workflow.json` (MOSS Base → Krea 2 Cross-Model Relay)**
    * **Stage 1 (MOSS Base + `MossPresetLoraStack`)**: 28-step MOSS-Image Base Pass 1 (`moss_softglow_lzzy` dreamy softglow stack) for wide desktop wallpaper layouts, crisp Chinese/English text, and light-novel lighting.
    * **16GB RAM Guard**: Built-in `Krea2MemoryCleaner (unload_models = True)` cleanly evicts MOSS + Qwen3.5-9B before Krea 2 loads right inside the browser canvas.
    * **Stage 2 + Optional Stage 3 (2K / 4K)**: Hands off to Krea 2 Multi-LoRA presets with interactive MOSS 1K vs Krea 2 2K slider comparison and optional 4K tiled upscale.
* **6 Lightweight Custom Nodes (Zero Extra Pip Dependencies)**
  * `Krea2PresetLoraStack` — Switch between **13 curated Krea 2 multi-LoRA presets** with recursive filename/alias lookup, automatic trigger-word routing, and graceful skip on missing LoRAs.
  * `MossPresetLoraStack` — Switch MOSS-Image Pass 1 LoRA presets (`moss_softglow_lzzy`, `none`) with alias lookup and automatic trigger-prefixed prompt output.
  * `Krea2FourAnchorPrompt` — Structured prompt builder implementing the **4 physical anchors** that Krea 2's Qwen3-VL text encoder responds to best:
    1. **Locked camera focal length & ground height** (`14mm ultra-wide placed inches above...`)
    2. **Explosive foreground foreshortening** (`thrust straight toward the foreground lens...`)
    3. **Inward-curving dense environment** (`curve dramatically inward...`)
    4. **Physical hard shadows & glass reflections** (anchoring anime characters cleanly into real lighting)
  * `Krea2ResolutionPreset` — 6 curated 1MP sweet-spot aspect ratios (`896×1280`, `1280×720`, `1024×1024`, etc.).
  * `Krea2SeedControl` — Single unified seed controller synced across Pass 1 & Pass 2.
  * `Krea2MemoryCleaner` — Pass-through GC & CUDA cache guard between passes for 16GB RAM setups.
* **Preset Model Downloader (`scripts/download_models.py`)**
  * Download only the exact LoRAs for your chosen preset (or all presets + base weights, `int8` / `fp8` / `nvfp4` / `bf16`, `4x-UltraSharp` + `RealESRGAN_x4plus_anime_6B`), automatically renamed to match `presets.json`, with resume support, `.safetensors` validation, and global/China mirrors.
* **Agent-First CLI & Skill (`scripts/krea2_gen.py` + `skills/krea2-studio/SKILL.md`)**
  * Drive your local ComfyUI from **Claude Code / Antigravity / Codex** or any terminal with a single command (`1k`, `2k` 2-pass, `4k` tiled upscale, `--upscale-image`, `--style-ref`), sharing the exact same `presets.json` and auto-starting ComfyUI in 16GB-RAM-safe mode if stopped.

---

## Installation

### 1. Prerequisites
* Up-to-date **ComfyUI** with native Krea 2 support (`comfy-kitchen` + `comfy-aimdo`).
  * **RTX 50-series (Blackwell, `sm_120`)**: Install **PyTorch CUDA 13.0 (`cu130`)** for native hardware-accelerated `NVFP4`, and **do not install `xformers`** (it can downgrade PyTorch and break `sm_120`).
* Required third-party custom nodes (install via **ComfyUI-Manager** or `git clone`):
  * [rgthree-comfy](https://github.com/rgthree/rgthree-comfy) (for `Fast Groups Bypasser`; note that `ImageCompare` is built into ComfyUI natively)
  * [ComfyUI_UltimateSDUpscale](https://github.com/ssitu/ComfyUI_UltimateSDUpscale) (for optional Pass 3 4K tiled upscale)

### 2. Install `ComfyUI-Krea2Studio`

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/zzstar101/ComfyUI-Krea2Studio.git
```

No extra `pip install` needed — `ComfyUI-Krea2Studio` uses only ComfyUI & PyTorch built-ins.

### 3. Download Models & Preset LoRAs

Use the bundled downloader from your `ComfyUI` root directory:

```bash
# Inspect all 13 built-in presets
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --list

# Recommended starter: Base models (NVFP4 + 4x-UltraSharp + RealESRGAN anime) + main anime-in-real preset
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-base --precision nvfp4 --preset inreal_kieed_mugi

# Optional: also pull official style-reference LoRA (for --style-ref) or MOSS-Image stack (for --pass1 moss)
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-style-ref
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-moss

# Download multiple presets (e.g., 5-artist WLOP+Rella+z3zz4 cocktail)
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --preset inreal_kieed_mugi wlop_rella_z3zz4

# China mainland users (uses ModelScope / hf-mirror mirrors)
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-base --precision nvfp4 --preset inreal_kieed_mugi --region cn
```

> **GPU Precision Guide (`--precision`)**:
> * `nvfp4`: Best for **RTX 50-series (12GB+ VRAM)** with PyTorch `cu130` (~7.2 GB DiT).
> * `int8`: Best quality/VRAM balance for **RTX 40-series / 16GB–24GB VRAM** (`krea2_turbo_int8_convrot`, ~13.5 GB DiT).
> * `fp8`: Fast standard 8-bit option for **RTX 40-series / 16GB–24GB VRAM** (~13.1 GB DiT).
> * `bf16`: Best for **32GB+ VRAM** (RTX 5090 / A100 / H100, ~26.3 GB DiT).

### 4. Load the Workflows

Restart ComfyUI, then drag and drop either workflow JSON directly into the browser canvas:
* **`workflows/Krea2_Studio_Master_Workflow.json`** — Fast Krea 2 `1K → 2K → optional 4K` pipeline.
* **`workflows/MOSS_to_Krea2_Relay_Workflow.json`** — `MOSS Base (moss_softglow_lzzy)` Pass 1 → automatic memory unload → `Krea 2 Multi-LoRA 2K / 4K` cross-model relay.

* **16GB RAM tip**: Launch ComfyUI with `--reserve-vram 2.0 --cache-none` if running Pass 1 + Pass 2 continuously on 16GB system RAM.
* **Krea 2 Turbo sweet-spot settings**: Keep **Steps = 8** and **CFG = 1.0–1.5**.
* **Battle-Tested Prompting & QA Rules**:
  1. **Character LoRA Golden Rule**: Never bury a dedicated character LoRA under 5 heavy artist LoRAs (they warp face & hair identity). Use `--preset none` + character LoRA (`0.90–0.95`) + light-only bloom (`krea2_aurora_nostalgia_v1.1:0.35–0.40` + `light_c1-st2000:0.25`).
  2. **Physical Front-Lighting Rule for Bright Anime Faces**: Avoid placing a blinding sunlit window or bright illuminated wall directly behind a character without a front light source (causes muddy backlit face shadows). Pair deeper evening/night backdrops with a physical front-side warm light (candle, lantern, café lamp, glowing shop window).
  3. **Tiled 4K Anti-Hallucination Rule**: Keep `UltimateSDUpscale` prompts strictly free of concrete object nouns, characters, or text, and use **`denoise = 0.18–0.20`** (`4x-UltraSharp.pth` for painterly/anime-in-real, `RealESRGAN_x4plus_anime_6B.pth` for crisp 2D cel anime).

---

## Use with AI Agents (CLI + Skill)

Prefer letting an AI coding agent write 4-physical-anchor prompts and trigger local renders automatically?

1. **Copy the bundled Skill** `skills/krea2-studio/` into your agent's global skills folder (e.g., `~/.agents/skills/krea2-studio/`).
2. **Or call `scripts/krea2_gen.py` directly from any terminal**:

```bash
# List all presets
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py --list-presets

# One-command 2K (Pass 1 1K -> Pass 2 2K) generation (auto-detects nvfp4/int8/fp8/bf16)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset inreal_kieed_mugi --aspect 9:16 --mode 2k \
  --prompt "Extreme low-angle 14mm ultra-wide shot..."

# Upscale any favorite 2K render to 4K cleanly (supports 4x-UltraSharp.pth or RealESRGAN_x4plus_anime_6B.pth)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --upscale-image output/my_render_p2_2k_00001_.png --upscale-by 2.0 \
  --upscale-model 4x-UltraSharp.pth --preset inreal_kieed_mugi
```

### Cross-Model Relay: MOSS-Image Pass 1 → Krea 2 Pass 2 (`--pass1 moss`)

Need **razor-sharp Chinese/English typography, posters, or complex multi-subject layouts** without sacrificing Krea 2's painterly/anime-in-real lighting? Pass `--pass1 moss`! The CLI runs **MOSS-Image SFT** (`5B int8 + Qwen3.5-9B w4a8 + flux2-vae_small`) for Pass 1, automatically calls ComfyUI's `/free` endpoint to **evict MOSS from VRAM/RAM (16GB RAM safe)**, and hands off the image to **Krea 2 Turbo + your chosen Multi-LoRA preset** for 2K/4K refinement.

| Stage 1: MOSS-Image Pass 1 (`1280×720`, `29.2s`) | Stage 2: Krea 2 `inreal_kieed_mugi` Pass 2 (`2048×1152`, `57.5s`) |
| :---: | :---: |
| ![MOSS-Image Pass 1](assets/relay_moss_p1.jpg) | ![Krea 2 Multi-LoRA Pass 2](assets/relay_krea2_p2.jpg) |
| Crisp verbatim `"深夜咖啡"` + `"KREA 2 STUDIO"` signage & layout | Refined cel linework, hair, fabric, puddles & cinema grading (`86.7s` total) |

```bash
# 1. Pull official quantized MOSS-Image stack (~12.1 GiB)
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-moss

# 2. Run MOSS Pass 1 -> automatic /free unload -> Krea 2 Multi-LoRA 2K Pass 2
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss --preset inreal_kieed_mugi --aspect 16:9 --scale2 1.6 --denoise2 0.36 --mode 2k \
  --prompt "Anime-in-real 16mm ultra-wide night street... signboard reading \"深夜咖啡\" and cyan neon \"KREA 2 STUDIO\"..."

# 3. Optional: attach a curated MOSS-Image LoRA stack (e.g. moss_softglow_lzzy: 梦幻柔光 v2 + Lzzyv1.2 + masterpieces)
#    (Civitai free login LoRAs: set CIVITAI_TOKEN env var for download_models.py --moss-preset moss_softglow_lzzy, or drop files in models/loras/)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss --moss-preset moss_softglow_lzzy --preset inreal_kieed_mugi --aspect 16:9 --scale2 1.6 --mode 2k \
  --prompt "..."
```

> **Tip**: Keep `--denoise2` around `0.30–0.36` to lock intricate Chinese/English text tightly, or raise to `0.42–0.48` for stronger Krea 2 stylistic transformation.

---

## Included Presets & Model Credits

All model weights remain hosted at their original creators' repositories (no weights are re-uploaded here):

### Base Models
* **Krea 2 Turbo / Qwen3-VL-4B / Qwen-Image VAE / Style Reference**: [Comfy-Org/Krea-2](https://huggingface.co/Comfy-Org/Krea-2) (original weights by [Krea AI](https://huggingface.co/krea/Krea-2-Turbo))
* **MOSS-Image SFT & Base / Qwen3.5-9B / FLUX.2 VAE** *(optional `--pass1 moss` / `--with-moss-base`)*: [Comfy-Org/MOSS-Image](https://huggingface.co/Comfy-Org/MOSS-Image) (original weights by [OpenMOSS](https://github.com/OpenMOSS/MOSS-Image))
* **4x-UltraSharp**: [Kim2091/UltraSharp](https://huggingface.co/Kim2091/UltraSharp)
* **RealESRGAN_x4plus_anime_6B**: [xinntao/Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN/releases)

### Preset LoRA Reference Table

| Preset Key | Style Focus | Included LoRAs (`models/loras/`) | Original Source |
| :--- | :--- | :--- | :--- |
| `inreal_kieed_mugi` | **Anime character in real lighting** (Default) | `Krea_2_in_real_krea2.safetensors` (`0.75`)<br>`kieed_v1_epoch20.safetensors` (`0.55`)<br>`Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0_c1-st7000.safetensors` (`0.50`)<br>`light_c1-st2000.safetensors` (`0.35`)<br>`krea2_detail_slider.safetensors` (`0.35`) | [Civitai #1979448](https://civitai.com/models/1979448?modelVersionId=3341474) / [ModelScope](https://www.modelscope.cn/models/hdsmlz/Krea_2_in_real_krea2)<br>[ModelScope](https://www.modelscope.cn/models/zxcasdwetg15973/kieed_v1_epoch20)<br>[ModelScope](https://www.modelscope.cn/models/Q491791643/Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0)<br>[Civitai #2908126](https://civitai.com/models/2908126?modelVersionId=3289034) / [ModelScope](https://www.modelscope.cn/models/bakaff/light)<br>[Civitai #2729908](https://civitai.com/models/2729908?modelVersionId=3068874) |
| `wlop_rella_z3zz4` | **5-Artist painterly backlit cocktail** | `krea2_wlop_v1_000006000.safetensors` (`0.40`)<br>`wooupp_c1-st8000.safetensors` (`0.60`)<br>`light_c1-st2000.safetensors` (`0.55`)<br>`Krea2Rella_c1-st8000.safetensors` (`0.40`)<br>`z3zz4-k2-4_c1-st5000.safetensors` (`0.70`) | [Civitai #2734525](https://civitai.com/models/2734525?modelVersionId=3074629) / [HF](https://huggingface.co/RunningHubAI/rh-krea2-wlop-lora)<br>[ModelScope](https://www.modelscope.cn/models/zixin666/wooupp)<br>[ModelScope](https://www.modelscope.cn/models/bakaff/light)<br>[Civitai #2752705](https://civitai.com/models/2752705?modelVersionId=3096998) / [HF](https://huggingface.co/RunningHubAI/rh-krea2-rella-style-lora)<br>[Civitai #2771337](https://civitai.com/models/2771337?modelVersionId=3120222) / [ModelScope](https://www.modelscope.cn/models/storyaura/z3zz4-k2-4) |
| `wlop_rella_midj` | **5-Artist + Midjourney aesthetics** | Same 5 artists + `krea2-midj_c1-st3000.safetensors` (`0.40`) | [ModelScope](https://www.modelscope.cn/models/fengmu/krea2-midj) |
| `aurora_niji_luminous` | **Warm film-light + luminous Niji7** | `z3zz4-k2-5_c1-st6000` (`0.55`)<br>`krea2_snlg_niji7.v2_c1-st6000` (`0.50`)<br>`krea2_aurora_nostalgia_v1.1` (`0.70`)<br>`kieed_v1_epoch20` (`0.40`)<br>`light_c1-st7000` (`0.40`) | [Civitai #2771337](https://civitai.com/models/2771337?modelVersionId=3270971)<br>[ModelScope](https://www.modelscope.cn/models/putata404/krea2_snlg_niji7.v2)<br>[Civitai #3001800](https://civitai.com/models/3001800?modelVersionId=3428650)<br>[ModelScope](https://www.modelscope.cn/models/zxcasdwetg15973/kieed_v1_epoch20)<br>[ModelScope](https://www.modelscope.cn/models/bakaff/light) |
| `aurora_niji_melancholy` | **Warm film-light + atmospheric Niji7** | Same stack with `krea2_fyyc_niji7_c1-st6000` (`0.50`) | [ModelScope](https://www.modelscope.cn/models/putata404/krea2_fyyc_niji7) |
| `inreal_pure` | **Clean anime-in-real photography** | `Krea_2_in_real_krea2` + `light_c1-st2000` + `krea2_detail_slider` | See above |
| `bold_inked_realism` | **Bold inked anime realism** | `krea2_bold_inked_anime_realism.safetensors` + `krea2_detail_slider` | [HF: ilkerzgi](https://huggingface.co/ilkerzgi/krea-2-bold-inked-anime-realism-lora) |
| `luminous_anime_film` | **Luminous anime movie lighting** | `krea2_luminous_anime_film.safetensors` + `krea2_detail_slider` | [HF: ilkerzgi](https://huggingface.co/ilkerzgi/krea-2-luminous-anime-film-lora) |
| `cel_daytime_anime` | **Crisp cel-shaded daytime anime** | `krea2_cel_shaded_daytime_anime.safetensors` | [HF: ilkerzgi](https://huggingface.co/ilkerzgi/krea-2-cel-shaded-daytime-anime-lora) |
| `neon_crystal_anime` | **Modern crystal anime illustration** | `krea2_anime_neon_crystal.safetensors` + `krea2_detail_slider` | [HF: WarmBloodAban](https://huggingface.co/WarmBloodAban/Krea2-Anime-Style-Collection) |
| `retro_90s_anime` | **Official 90s retro anime** | `krea2_retroanime.safetensors` | [HF: Comfy-Org/Krea-2](https://huggingface.co/Comfy-Org/Krea-2) |
| `photoreal_cinema` | **Pure photorealistic cinema** | `krea2_detail_slider` + `krea2_realism_slider` | [Civitai #2729908](https://civitai.com/models/2729908?modelVersionId=3068874) & [Civitai #2781697](https://civitai.com/models/2781697?modelVersionId=3132956) |
| `none` | **Base Krea 2 Turbo (No LoRA)** | None | — |

### MOSS Pass 1 Preset LoRA Table (`--moss-preset` / `MossPresetLoraStack`)

| Preset Key | Style Focus | Included LoRAs (`models/loras/`) | Original Source |
| :--- | :--- | :--- | :--- |
| `moss_softglow_lzzy` | **Dreamy softglow light-novel anime stack** | `moss_softglow_nai5_v2.safetensors` (`0.65`)<br>`Lzzyv1.2_c1-st10000_fixed.safetensors` (`0.80`)<br>`moss-masterpieces-moss-timestep.safetensors` (`0.40`) | [Civitai #3509469](https://civitai.com/model-versions/3509469)<br>[Civitai #3470288](https://civitai.com/model-versions/3470288)<br>[Civitai #3462001](https://civitai.com/model-versions/3462001) *(free Civitai login; `CIVITAI_TOKEN` supported)* |
| `none` | **Base MOSS-Image (No LoRA)** | None (best for strict typography/posters) | — |

You can customize or add your own recipes directly in `presets.json`.

---

## License

Code and workflow JSON are licensed under the [MIT License](LICENSE). Model weights and third-party LoRAs remain governed by their respective licenses.
