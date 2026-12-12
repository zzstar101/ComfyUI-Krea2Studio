---
name: krea2-studio
description: >-
  Generate high-aesthetic anime, anime-in-real, or photorealistic 1K/2K/4K images locally using
  ComfyUI-Krea2Studio (Krea 2 Turbo + curated multi-LoRA presets + 4-physical-anchor Qwen3-VL prompts).
  Use whenever the user asks to draw, generate, refine, style-transfer, or upscale images locally with Krea 2 / ComfyUI.
---

# ComfyUI-Krea2Studio Agent Skill

Use the bundled cross-platform CLI runner (`custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py`)
with the ComfyUI Python environment to generate 1K / 2K 2-pass / 4K images directly via ComfyUI's REST API.

## Commands

Run from your `ComfyUI` root directory (or pass `--comfy-dir /path/to/ComfyUI`):

```bash
# 1. List available LoRA presets (from presets.json)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py --list-presets

# 2. Recommended default: 2K 2-Pass Highres Fix (1K -> 2K)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset inreal_kieed_mugi \
  --aspect 9:16 \
  --mode 2k \
  --prefix my_art \
  --prompt "<English 4-physical-anchor prompt>"

# 3. 16:9 widescreen desktop wallpaper (1280x720 -> 2048x1152)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset inreal_kieed_mugi \
  --aspect 16:9 \
  --scale2 1.6 \
  --mode 2k \
  --prompt "<prompt>"

# 4. Standalone 4K tiled upscale on a chosen favorite image
# Available --upscale-model: 4x-UltraSharp.pth (anime-in-real/photo) or RealESRGAN_x4plus_anime_6B.pth (pure 2D cel)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --upscale-image output/my_art_p2_2k_00001_.png \
  --upscale-by 2.0 \
  --upscale-model 4x-UltraSharp.pth \
  --preset inreal_kieed_mugi \
  --texture-prompt "crisp anime cel-shading linework, fine hair strands, water droplets, natural surface textures, shimmering reflections"

# 5. Style reference transfer (requires krea2_style_reference.safetensors)
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --style-ref input/ref.png \
  --aspect 9:16 \
  --prompt "<prompt>"

# 6. Optional MOSS-Image Pass 1 -> Krea 2 Pass 2 relay (for crisp Chinese/English text, posters, or MOSS LoRA stacks)
# Supports --moss-preset moss_softglow_lzzy (梦幻柔光 v2 + Lzzyv1.2 + masterpieces) and --moss-lora file.safetensors:0.8
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss \
  --moss-preset none \
  --preset inreal_kieed_mugi \
  --aspect 16:9 \
  --scale2 1.6 \
  --denoise2 0.36 \
  --mode 2k \
  --prompt "<detailed prompt with verbatim quoted Chinese/English text>"
```

## Qwen3-VL 4-Physical-Anchor Prompting Playbook

Krea 2 uses **Qwen3-VL-4B** as its text encoder. Avoid empty quality buzzwords (`8k, ultra detailed, best quality`).
Write concrete English descriptions anchored in camera optics and physical space:

1. **Lock camera focal length & height**:
   `Extreme low-angle 14mm ultra-wide shot placed inches above wet sun-baked concrete looking steeply upward`
2. **Explosive foreground foreshortening**:
   `...thrust straight toward the foreground lens with explosive foreshortening` (cold glass bottle, skateboard deck, retro film camera, clear umbrella rim, steaming drink cup)
3. **Dense real-world geometry curving inward**:
   Use `curve dramatically inward` so seawall pillars, utility poles, power lines, train handrails, or street signs warp along the ultra-wide lens.
4. **Weld anime characters to reality with hard shadows or glass reflections**:
   - Hard-light style: `Harsh late-afternoon golden sunlight slices crisp ink-black hard shadows across her cheek, collarbone, and the concrete below, with vivid rainbow prism lens flare streaks`
   - Window-reflection style: `with a soft realistic reflection of her face and hand on the rain-beaded glass, vivid rainbow prism lens flare streaks`

## Critical Low-RAM (16GB) & Krea 2 Turbo Rules

1. Keep ComfyUI running with `--reserve-vram 2.0 --cache-none` on 16GB RAM systems (auto-applied by `krea2_gen.py`).
2. Never place `4x-UltraSharp` before Pass 2 and never clone a second model chain for Pass 2.
3. Never put character names or specific text strings inside `--texture-prompt` during tiled 4K upscaling (prevents tile hallucinations).
4. Keep Krea 2 Turbo sampling at `steps=8`, `cfg=1.0`, `sampler=euler`, `scheduler=simple`.
5. Visually inspect generated outputs before presenting them to the user.
