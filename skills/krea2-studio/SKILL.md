---
name: krea2-studio
description: >-
  Generate high-aesthetic anime, anime-in-real, or photorealistic 1K/2K/4K images locally using
  ComfyUI-Krea2Studio (Krea 2 Turbo + MOSS-Image Pass 1 relay + curated multi-LoRA presets).
  Use whenever the user asks to draw, generate, refine, style-transfer, or upscale images locally with Krea 2 / MOSS / ComfyUI.
---

# ComfyUI-Krea2Studio Agent Skill

Use the bundled cross-platform CLI runner (`custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py`)
with the ComfyUI Python environment to generate 1K / 2K 2-pass / 4K images directly via ComfyUI's REST API.

## Commands

Run from your `ComfyUI` root directory (or pass `--comfy-dir /path/to/ComfyUI`):

```bash
# 1. List available Krea 2 & MOSS LoRA presets (from presets.json)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py --list-presets

# 2. Recommended Krea 2 default: 2K 2-Pass Highres Fix (1K -> 2K)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset inreal_kieed_mugi \
  --aspect 9:16 \
  --mode 2k \
  --prefix my_art \
  --prompt "<English 4-physical-anchor prompt>"

# 3. Cross-model relay (Best for wallpapers, bilingual text & light-novel lighting):
#    MOSS Base (moss_softglow_lzzy) Pass 1 -> auto /free VRAM/RAM unload -> Krea 2 Multi-LoRA 2K Pass 2
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss \
  --moss-variant base \
  --moss-preset moss_softglow_lzzy \
  --moss-steps 28 \
  --moss-cfg 3.0 \
  --preset wlop_rella_midj \
  --aspect 16:9 \
  --scale2 1.6 \
  --denoise2 0.40 \
  --mode 2k \
  --prefix my_wallpaper \
  --prompt "<MOSS Pass 1 detailed scene prompt>" \
  --pass2-prompt "<Krea 2 Pass 2 refinement prompt>"

# 4. Character LoRA Golden Recipe (preserves exact canon character likeness!)
#    Use --preset none + high-weight character LoRA + light-only bloom LoRAs (never stack 5 heavy artist LoRAs!)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss \
  --moss-variant base \
  --moss-preset moss_softglow_lzzy \
  --moss-steps 28 \
  --moss-cfg 3.0 \
  --preset none \
  --extra-lora "<character_lora>.safetensors:0.92" \
  --extra-lora krea2_aurora_nostalgia_v1.1.safetensors:0.38 \
  --extra-lora light_c1-st2000.safetensors:0.25 \
  --aspect 16:9 \
  --scale2 1.6 \
  --denoise2 0.36 \
  --mode 2k \
  --prompt "<Pass 1 prompt>" \
  --pass2-prompt "<trigger_word>, <Pass 2 prompt>"

# 5. Standalone 4K tiled upscale on a chosen favorite 2K image
#    --upscale-model: 4x-UltraSharp.pth (painterly / anime-in-real / photo) or RealESRGAN_x4plus_anime_6B.pth (clean 2D cel anime)
#    CRITICAL: Keep --texture-prompt 100% noun-free (NO objects, characters, or text!) and --denoise-up 0.18-0.20!
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --upscale-image output/my_art_p2_2k_00001_.png \
  --upscale-by 2.0 \
  --upscale-model 4x-UltraSharp.pth \
  --denoise-up 0.18 \
  --preset wlop_rella_midj \
  --texture-prompt "clean crisp Japanese anime linework, smooth soft tonal gradients, luminous atmospheric light bloom, subtle fine grain, faithful sharp detail enhancement"

# 6. Style reference transfer (requires krea2_style_reference.safetensors)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --style-ref input/ref.png \
  --aspect 9:16 \
  --prompt "<prompt>"
```

## Qwen3-VL 4-Physical-Anchor Prompting Playbook

Krea 2 uses **Qwen3-VL-4B** as its text encoder. Avoid empty quality buzzwords (`8k, ultra detailed, best quality`).
Write concrete English descriptions anchored in camera optics and physical light geometry:

1. **Lock camera focal length & height**:
   - Wide action: `Extreme low-angle 14mm ultra-wide shot placed inches above wet sun-baked concrete looking steeply upward`
   - Portrait / wallpaper: `Cinematic eye-level 50mm medium close-up portrait with balanced natural proportions` or `Expansive wide-angle 16:9 rule-of-thirds desktop wallpaper with scenic breathing room on the left two-thirds and subject on the right third`
2. **Explosive foreground foreshortening** *(for dynamic anime-in-real shots)*:
   - `...thrust straight toward the foreground lens with explosive foreshortening` (cold glass bottle, skateboard deck, retro film camera, clear umbrella rim)
3. **Dense real-world geometry curving inward**:
   - Use `curve dramatically inward` so seawall pillars, utility poles, power lines, train handrails, or street signs warp along the ultra-wide lens.
4. **Weld anime characters to reality & keep anime faces luminous**:
   - **Hard-light style**: `Harsh late-afternoon golden sunlight slices crisp ink-black hard shadows across her cheek, collarbone, and the concrete below, with vivid rainbow prism lens flare streaks`
   - **Front-Lighting Rule for Bright Anime Faces**: Never place a blinding bright sunlit window or wall of bright lights directly behind a character's head without a physical front-side light source (models obey lighting physics and will cast muddy `luma 160-180` backlit grey shadow over the face). Pair deeper evening/night backgrounds with a **real physical warm light source right in front/side-front of the character** (candles, glass lantern, vintage table lamp, glowing shop window) to achieve radiant `luma 230+` translucent anime skin!

## Critical Low-RAM (16GB), Quality & Safety Rules

1. Keep ComfyUI running with `--reserve-vram 2.0 --cache-none` on 16GB RAM systems (auto-applied by `krea2_gen.py`).
2. Never place `4x-UltraSharp` before Pass 2 and never clone a second model chain for Pass 2. When chaining MOSS Pass 1 -> Krea 2 Pass 2, always unload MOSS first (`/free` in CLI or `Krea2MemoryCleaner` with `unload_models=True` in GUI).
3. **Tiled 4K Anti-Hallucination Rule**: NEVER put character names, text strings, or concrete object nouns (flowers, baskets, bottles, droplets, trees) inside `--texture-prompt` during tiled 4K upscaling — Qwen3-VL will paint those objects into sky/water tiles. Use pure abstract medium/light/sharpness wording + `--denoise-up 0.18-0.20`.
4. **Character LoRA Golden Rule**: Never drown a dedicated character LoRA under 5 heavy artist LoRAs (which warp facial identity). Use `--preset none` + `<char_lora>:0.90-0.95` + light/bloom-only polish (`krea2_aurora_nostalgia_v1.1:0.35-0.40` + `light_c1-st2000:0.25`).
5. **Krea 2 Turbo parameters**: strictly keep `steps=8`, `cfg=1.0`, `sampler=euler`, `scheduler=simple`. Avoid negative words like `"no teeth"` or `"zero shadows"` in CFG=1.0 prompts — describe only the positive visual state you want.
6. Visually inspect every generated output (and 1:1 native pixel crops for 4K upscales) before presenting them to the user.
