# ComfyUI-Krea2Studio

[English](README.md) | [简体中文](README_CN.md)

专为 **Krea 2 Turbo & MOSS-Image** 打造的轻量级 **ComfyUI 自定义节点包与全流程工作流套件** —— 集成 13 套 Krea 2 多画师 LoRA 预设 + MOSS 梦幻柔光预设、面向 Qwen3-VL 的**四物理锚点提示词拼装器**，以及专为 **12GB 显存 + 16GB 内存优化防爆的 `1K 一采 → 2K 二采 → 可选 4K 三阶` 与 `MOSS → Krea 2 跨模型接力` 完整工作流**。

## 实拍样图展示（16:9 原生 4K 流水线）

| `inreal_kieed_mugi` — 实景二次元硬光摄影 | `wlop_rella_z3zz4` — 五画师逆光厚涂插画 |
| :---: | :---: |
| ![实景二次元 16:9 4K 样图](assets/showcase_inreal_4k.jpg) | ![五画师厚涂 16:9 4K 样图](assets/showcase_painterly_4k.jpg) |
| **1K → 2K（`70.7s`）→ 4K `4096×2304`（`253.3s`）** | **1K → 2K（`75.1s`）→ 4K `4096×2304`（`243.8s`）** |

| `MOSS Base (moss_softglow_lzzy)` → `Krea 2 (wlop_rella_midj)` — 跨模型极光雪镇 4K 壁纸 |
| :---: |
| ![MOSS 接力 Krea 2 极光雪镇 16:9 4K 壁纸](assets/showcase_moss_aurora_4k.jpg) |
| **MOSS Base 一采（梦幻柔光+Lzzy+杰作）→ 自动 `/free` 清内存 → Krea 2 五画师 MJ 2K → `4x-UltraSharp` 原生 4K `4096×2304`** |

<p align="center">
  <em>两张均为原创角色，在单卡 <strong>RTX 5070 Ti Laptop（12GB 显存 / 16GB 内存，原生 NVFP4）</strong> 本地实跑：四物理锚点提示词 + <code>4x-UltraSharp</code> 4K 分块精修（为加快网页加载，展示图由原生 4096×2304 PNG 导出为 2560×1440，点击可查看大图）。</em>
</p>

<details>
<summary>展开查看两张 4K 样图的一键复现 CLI 命令</summary>

```bash
# 1) 实景二次元·海边黄金时刻电车站（2K -> 4K）
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset inreal_kieed_mugi --aspect 16:9 --scale2 1.6 --mode 4k --seed 2026881 \
  --prompt "Extreme low-angle 14mm ultra-wide candid photograph placed inches above a rain-slicked seaside concrete station platform looking steeply upward during golden hour. An original anime young woman with windswept dark chestnut hair tied in a loose side braid and warm amber eyes, wearing a crisp white summer shirt with a fluttering navy ribbon and open light denim jacket, leaning forward with a bright candid smile while thrusting a cold condensation-beaded glass lemon soda bottle straight toward the foreground lens with explosive foreshortening, sparkling water droplets catching the sun. Weathered concrete seawall barriers, overhead steel railway catenary poles, crisscrossing power lines, weathered blue platform railings, and sparkling ocean waves beneath towering summer cumulus clouds curve dramatically inward along the wide-angle lens. Blazing late-afternoon golden sunlight slashes crisp ink-black hard shadows across her cheek, collarbone, and the wet puddle-covered concrete below, with vivid rainbow prism lens flare streaks welding her hand-drawn cel-shaded figure seamlessly into the photorealistic coastal scene."

# 2) 五画师厚涂·黄昏哥特玻璃穹顶星灯（2K -> 4K）
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset wlop_rella_z3zz4 --aspect 16:9 --scale2 1.6 --mode 4k --seed 2026889 \
  --prompt "Dramatic low-angle 16mm ultra-wide cinematic anime illustration looking upward from inches above a mirror-still flooded marble floor inside a towering gothic glass conservatory at twilight. An original ethereal young woman standing gracefully in shallow rippling water, with flowing pearl-white hair fanning into luminous translucent strands and clear radiant teal-gold eyes gazing softly toward the viewer, dressed in an intricate midnight-blue and ivory embroidered cloak with delicate gold filigree trims; she holds an ornate glowing antique brass-and-crystal star lantern forward toward the bottom-left foreground lens with explosive foreshortening, golden sparks and drifting white flower petals swirling through the air. Soaring arched iron-and-glass dome ribs, suspended antique brass astrolabes, billowing ivory silk drapes, ivy-wrapped stone pillars, and tall gothic arched windows curve dramatically inward toward a glowing indigo-and-amber sunset sky bursting with volumetric light rays. Blinding warm twilight backlight ignites razor-bright golden halo rim light along every loose strand of her hair and cloak edges, casting cool cobalt shadows, vivid chromatic rainbow prism flares, mirror-sharp reflections across the shallow water below, and rich expressive painterly brushwork."

# 3) MOSS Base 梦幻柔光一采 -> Krea 2 五画师 MJ 2K -> 4K 极光雪镇圣诞壁纸
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss --moss-variant base --moss-preset moss_softglow_lzzy --moss-steps 28 --moss-cfg 3.0 \
  --preset wlop_rella_midj --aspect 16:9 --scale2 1.6 --denoise2 0.42 --mode 4k --seed 20261292 \
  --prompt "dreamy healing atmosphere, ethereal luminous painterly anime artbook cover illustration, grand sweeping wide-angle 16:9 desktop wallpaper composition using rule of thirds with breathtaking open fairytale Christmas scenery across the left two-thirds. Across the left two-thirds unfolds a magical snow-blanketed Alpine European fairytale town nestled beneath a deep starry winter night sky painted with subtle glowing emerald-and-violet aurora ribbons, featuring a towering sparkling golden Christmas tree in the distant town square, warm glowing cobblestone cottage windows, snow-dusted spires, and floating golden stardust snow crystals. Positioned gracefully on the right third stands an original ethereal anime girl with flowing golden-blonde wavy hair and bright sky-blue eyes leaning lightly beside a snow-dusted carved stone balcony railing, wearing an elegant ivory-and-crimson velvet winter cloak trimmed with pure snow-white fur and delicate gold trim. In her hands she holds a luminous ornate brass-and-glass glowing star lantern up near her chest, casting bright radiant warm golden light straight onto her porcelain-fair rosy face, sparkling eyes, and fluttering hair strands as she turns toward the viewer with a gentle enchanting Christmas Eve smile."
```

</details>

---

## 核心特性

* **两套开箱即用可视化画布工作流**
  * **`workflows/Krea2_Studio_Master_Workflow.json`（Krea 2 三阶 Master 画布）**
    * **一采（1K 定构图）**：Krea 2 Turbo 8 步出图（`CFG = 1.0`，`euler` / `simple`）。
    * **二采（2K 轻量高清修复）**：不加载笨重 4x 超分模型、不在内存克隆第二份大模型；直接 `lanczos 1.5x` + 分块 VAE（`VAEEncodeTiled` / `VAEDecodeTiled`）+ **1K / 2K 滑块左右对比**，16GB 内存稳跑不卡死。
    * **可选三阶（真·4K 分块精修）**：默认通过左上角 `Fast Groups Bypasser` 置灰关闭，抽到神图后点一下开启；单独配备**无具象名词的纯抽象画质光影词 + `denoise 0.18`**，彻底杜绝分块重绘幻觉。
  * **`workflows/MOSS_to_Krea2_Relay_Workflow.json`（MOSS 一采 → Krea 2 二采接力画布）**
    * **一采**：MOSS-Image Base + `MossPresetLoraStack`（`moss_softglow_lzzy` 梦幻柔光栈）28 步出图，大场景构图、精准中英文文字与柔光氛围一步到位。
    * **16GB 内存防爆网关**：内置 `Krea2MemoryCleaner (unload_models = True)`，在画布内自动彻底卸载 MOSS 显存与内存后再拉起 Krea 2。
    * **二采 + 可选三阶 4K**：无缝交给 Krea 2 多画师预设做 2K/4K 精修，并附带 MOSS 1K vs Krea 2 2K 滑块对比。
* **6 个零额外依赖的轻量自研节点**
  * `Krea2PresetLoraStack`（Krea 2 LoRA 预设切换器）：下拉框一键切换 **13 套多画师/二次元/实景配方**，支持子目录与别名自动识别、自动输出对应触发词，缺失 LoRA 自动跳过不崩图。
  * `MossPresetLoraStack`（MOSS LoRA 预设切换器）：下拉框一键挂载 MOSS 一采画风栈（如 `moss_softglow_lzzy`），自动拼接触发词（`@softglow_anime, masterpiece, very aesthetic`）输出到编码器。
  * `Krea2FourAnchorPrompt`（四物理锚点拼装器）：把 Qwen3-VL 最吃的那套物理镜头提示词做成可视化下拉模块：
    1. **写死机位（焦段 + 离地高度）**
    2. **破壁前景强透视**（冰镇汽水瓶 / 滑板底 / 胶片机 / 透明雨伞）
    3. **高密度实景向心弯曲压迫**（`curve dramatically inward`）
    4. **物理硬影 / 玻璃倒影 / 湿面反射**（把二次元角色自然“焊”进真实光影）
  * `Krea2ResolutionPreset`：内置 6 种 Krea 2 1MP 甜点画幅（`896×1280`、`1280×720`、`1024×1024` 等）。
  * `Krea2SeedControl`：统一主种子控制，同步一采与二采。
  * `Krea2MemoryCleaner`：阶段间自动执行 Python GC + CUDA 显存缓存清理，护航 16GB 内存机器。
* **按预设一键下载脚本（`scripts/download_models.py`）**
  * 支持**按预设只下需要的几个 LoRA**，同时支持 `nvfp4 / int8 / fp8 / bf16` 底座以及 `4x-UltraSharp` + `RealESRGAN_x4plus_anime_6B` 双超分模型；自动校验 `.safetensors` 文件头、断点续传、自动重命名，并内置国内魔搭 / `hf-mirror` 镜像分流。
* **Agent 优先单命令 CLI 与全局 Skill（`scripts/krea2_gen.py` + `skills/krea2-studio/SKILL.md`）**
  * 专为习惯在 **Antigravity / Claude Code / Codex** 里让 AI 写提示词并直接生图的用户打造：一条命令驱动 `1k / 2k二采 / 4k精修 / 参考图风格迁移 / 已有图超分`，自动共用 `presets.json`，且 ComfyUI 未启动时自动以 16GB 安全模式拉起。

---

## 安装与上手

### 1. 环境准备
* 最新版 **ComfyUI**（内置 `comfy-kitchen` 和 `comfy-aimdo`）。
  * **RTX 50 系显卡（Blackwell / `sm_120`）**：请使用 **PyTorch CUDA 13.0 (`cu130`)** 以开启原生硬件 `NVFP4` 加速，且**不要安装 `xformers`**（会降级 PyTorch 导致 `sm_120` 报错）。
* 两个配套第三方节点（可用 ComfyUI-Manager 安装或直接 `git clone`）：
  * [rgthree-comfy](https://github.com/rgthree/rgthree-comfy)（提供分组一键开关 `Fast Groups Bypasser`；注：滑块对比 `ImageCompare` 为 ComfyUI 原生自带）
  * [ComfyUI_UltimateSDUpscale](https://github.com/ssitu/ComfyUI_UltimateSDUpscale)（仅三阶 4K 分块精修需要）

### 2. 安装本节点包

```bash
cd ComfyUI/custom_nodes
git clone https://github.com/zzstar101/ComfyUI-Krea2Studio.git
```

无需额外 `pip install`，纯 ComfyUI + PyTorch 原生实现。

### 3. 一键下载底座模型与预设 LoRA

在 `ComfyUI` 根目录下执行（国内网络强烈建议加上 `--region cn` 走魔搭/国内镜像高速直连）：

```bash
# 查看全部 13 套内置预设及包含的 LoRA
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --list

# 推荐新手起步：下载 NVFP4 底座（含 4x-UltraSharp 与 RealESRGAN_anime 双超分）+ 主力「实景二次元肖像」预设
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-base --precision nvfp4 --preset inreal_kieed_mugi --region cn

# 可选：顺手拉取官方风格参考 LoRA（--style-ref）或 MOSS-Image 一采全家桶（--pass1 moss）
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-style-ref --region cn
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-moss --region cn

# 同时下载「五画师厚涂光影」预设
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --preset wlop_rella_z3zz4 wlop_rella_midj --region cn

# 一键拉齐全部 13 套预设的 LoRA
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --preset all --region cn
```

> **显存精度选择（`--precision`）**：
> * `nvfp4`：推荐 **RTX 50 系 12GB+ 显存**（需 PyTorch `cu130`，主模型约 7.2 GB）
> * `int8`：推荐 **RTX 40 系 / 16GB–24GB 显存**（`krea2_turbo_int8_convrot`，约 13.5 GB，画质与显存最均衡）
> * `fp8`：标准 8-bit 版，适合 **RTX 40 系 / 16GB–24GB 显存**（主模型约 13.1 GB）
> * `bf16`：推荐 **32GB+ 大显存**（RTX 5090 / A100 / H100，原版无损约 26.3 GB）

### 4. 导入工作流开玩

重启 ComfyUI，按需把以下任意画布 JSON 直接拖进浏览器窗口即可：
* **`workflows/Krea2_Studio_Master_Workflow.json`**：纯 Krea 2 极速 `1K → 2K → 可选 4K` 全流程。
* **`workflows/MOSS_to_Krea2_Relay_Workflow.json`**：`MOSS Base (梦幻柔光 LoRA 栈)` 一采 → 自动卸载显存/内存 → `Krea 2 多画师 2K/4K` 接力全流程。

* **16GB 系统内存防爆建议**：启动 ComfyUI 时推荐加 `--reserve-vram 2.0 --cache-none`，并在 Windows 非系统盘开 24GB–32GB 虚拟内存。
* **Krea 2 Turbo 黄金参数**：保持 **Steps = 8**、**CFG = 1.0–1.5**（切忌把 CFG 拉高）。
* **实测出图避坑三原则**：
  1. **角色 LoRA 不叠重画风**：挂载动漫角色 LoRA 时切勿再叠加 5 个高权画师 LoRA（会把角色脸型发丝洗成通用 AI 脸）；推荐 `--preset none` + 角色 LoRA（`0.90–0.95`）+ 轻量纯光影润色（`极光旧梦 0.35–0.40` + `light 0.25`）。
  2. **正前侧真实暖光提亮人脸**：想出通透白皙的动漫肤色，切勿把超亮窗帘/满屏灯海直接放人物脑后当强逆光；用深色/夜景背景搭配人物正前侧真实暖光源（烛火、台灯、玻璃站灯、暖金橱窗）照亮脸颊。
  3. **4K 分块超分防幻觉**：`UltimateSDUpscale` 的提示词中绝不写人物名、文字或任何具象物体名词（如花朵、篮子、水滴、树木），只写纯抽象画质/光影词并将 `denoise` 控制在 **`0.18–0.20`**（厚涂/实景选 `4x-UltraSharp.pth`，纯 2D 赛璐璐选 `RealESRGAN_x4plus_anime_6B.pth`）。

---

## 配合 AI Agent 自动写词生图（CLI + Skill）

如果你平时更习惯在 **Antigravity / Claude Code / Codex** 里让 AI 自动写 4 物理锚点提示词并生图：

1. 将本仓库里的 `skills/krea2-studio/` 整个目录复制到你的 Agent 全局技能目录（如 `~/.agents/skills/krea2-studio/`）。
2. 或者在终端直接用一条命令调用 `scripts/krea2_gen.py`（自动识别本地已安装的 `nvfp4 / int8 / fp8 / bf16` 底座）：

```bash
# 查看所有配方
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py --list-presets

# 一键生成 2K 二采成片（默认 1K 一采 -> 2K 二采）
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --preset inreal_kieed_mugi --aspect 9:16 --mode 2k \
  --prompt "Extreme low-angle 14mm ultra-wide shot..."

# 把挑好的 2K 满意图精修超分到 4K（支持 4x-UltraSharp.pth 或 RealESRGAN_x4plus_anime_6B.pth）
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --upscale-image output/my_render_p2_2k_00001_.png --upscale-by 2.0 \
  --upscale-model 4x-UltraSharp.pth --preset inreal_kieed_mugi
```

### 跨模型接力：MOSS-Image 一采 → Krea 2 二采（`--pass1 moss`）

遇到需要**清晰中英文招牌/海报排版、复杂多角色布局**的场景，只要加上 `--pass1 moss`：脚本先用 **MOSS-Image SFT**（`5B int8 + Qwen3.5-9B w4a8 + flux2-vae_small`）跑出一采构图与精准文字，再**自动调用 ComfyUI `/free` 接口彻底卸载显存与内存（16GB 内存不爆）**，最后无缝交给 **Krea 2 Turbo + 多画师 LoRA 预设**完成 2K/4K 精修。

| 阶段一：MOSS-Image 一采（`1280×720`，`29.2s`） | 阶段二：Krea 2 `inreal_kieed_mugi` 二采（`2048×1152`，`57.5s`） |
| :---: | :---: |
| ![MOSS-Image 一采](assets/relay_moss_p1.jpg) | ![Krea 2 多画师二采](assets/relay_krea2_p2.jpg) |
| 精准渲染「深夜咖啡」竖牌、咖啡杯文字与「KREA 2 STUDIO」霓虹灯 | 保留双语文字的同时全面升级二次元线条、发丝、衣褶与雨夜电影光影（全程 `86.7s`） |

```bash
# 1. 一键拉取官方量化版 MOSS-Image 三件套（约 12.1 GiB，支持魔搭高速直连）
python custom_nodes/ComfyUI-Krea2Studio/scripts/download_models.py --with-moss --region cn

# 2. 一键执行 MOSS 一采 -> 自动清内存 -> Krea 2 多画师 2K 二采
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss --preset inreal_kieed_mugi --aspect 16:9 --scale2 1.6 --denoise2 0.36 --mode 2k \
  --prompt "Anime-in-real 16mm ultra-wide night street... signboard reading \"深夜咖啡\" and cyan neon \"KREA 2 STUDIO\"..."

# 3. 可选：给 MOSS 一采挂载专属画风 LoRA 预设（如 moss_softglow_lzzy：梦幻柔光 v2 + Lzzyv1.2 + masterpieces）
#    （3 个 MOSS LoRA 在 Civitai 免费但需登录：配置 CIVITAI_TOKEN 环境变量后可用 --moss-preset moss_softglow_lzzy 拉取，或手动丢进 models/loras/）
python custom_nodes/ComfyUI-Krea2Studio/scripts/krea2_gen.py \
  --pass1 moss --moss-preset moss_softglow_lzzy --preset inreal_kieed_mugi --aspect 16:9 --scale2 1.6 --mode 2k \
  --prompt "..."
```

> **重绘建议**：含精细小号中英文时推荐 `--denoise2 0.30–0.36` 锁死字形；若更侧重风格大改造可调到 `0.42–0.48`。

---

## 内置预设与模型原出处致谢

本仓库不包含任何模型权重文件，所有权重均由脚本从原作者公开仓库直连拉取或由用户自行前往原页下载：

* **Krea 2 Turbo / Qwen3-VL-4B / Qwen-Image VAE / 风格参考 LoRA**：[Comfy-Org/Krea-2](https://huggingface.co/Comfy-Org/Krea-2)（原模型作者 [Krea AI](https://huggingface.co/krea/Krea-2-Turbo)）
* **MOSS-Image SFT & Base / Qwen3.5-9B / FLUX.2 VAE** *（可选 `--pass1 moss` / `--with-moss-base`）*：[Comfy-Org/MOSS-Image](https://huggingface.co/Comfy-Org/MOSS-Image)（原模型作者 [OpenMOSS](https://github.com/OpenMOSS/MOSS-Image)）
* **4x-UltraSharp**：[Kim2091/UltraSharp](https://huggingface.co/Kim2091/UltraSharp)
* **RealESRGAN_x4plus_anime_6B**：[xinntao/Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN/releases)

| 预设名称（`--preset`） | 风格定位 | 包含 LoRA 及权重 | 原出处链接 |
| :--- | :--- | :--- | :--- |
| `inreal_kieed_mugi` | **实景二次元肖像（主力默认）** | `Krea_2_in_real_krea2` (`0.75`) + `kieed_v1_epoch20` (`0.55`) + `MTaiArt_Mugi` (`0.50`) + `light_c1-st2000` (`0.35`) + `krea2_detail_slider` (`0.35`) | [Civitai #1979448](https://civitai.com/models/1979448?modelVersionId=3341474) / [魔搭](https://www.modelscope.cn/models/hdsmlz/Krea_2_in_real_krea2) · [kieed](https://www.modelscope.cn/models/zxcasdwetg15973/kieed_v1_epoch20) · [Mugi](https://www.modelscope.cn/models/Q491791643/Krea-2-Turbo_MTaiArt_AnimePortrait_Style_Mugi_v1.0) · [白艺术光影](https://civitai.com/models/2908126?modelVersionId=3289034) · [Detail Slider](https://civitai.com/models/2729908?modelVersionId=3068874) |
| `wlop_rella_z3zz4` | **五画师厚涂逆光调色盘** | `krea2_wlop` (`0.40`) + `wooupp` (`0.60`) + `light` (`0.55`) + `Krea2Rella` (`0.40`) + `z3zz4` (`0.70`) | [WLOP](https://civitai.com/models/2734525?modelVersionId=3074629) · [wooupp](https://www.modelscope.cn/models/zixin666/wooupp) · [白艺术光影](https://www.modelscope.cn/models/bakaff/light) · [Rella](https://civitai.com/models/2752705?modelVersionId=3096998) · [z3zz4](https://civitai.com/models/2771337?modelVersionId=3120222) |
| `wlop_rella_midj` | **五画师 + Midjourney 高质感** | 同上五画师 + `krea2-midj_c1-st3000` (`0.40`) | [krea2-midj](https://www.modelscope.cn/models/fengmu/krea2-midj) |
| `aurora_niji_luminous` | **极光旧梦·水嫩灵光 Niji7** | `z3zz4-k2-5` (`0.55`) + `水嫩灵光 Niji7` (`0.50`) + `极光旧梦 1.1` (`0.70`) + `kieed` (`0.40`) + `light st7000` (`0.40`) | [z3zz4 v2](https://civitai.com/models/2771337?modelVersionId=3270971) · [水嫩灵光](https://www.modelscope.cn/models/putata404/krea2_snlg_niji7.v2) · [极光旧梦 1.1](https://civitai.com/models/3001800?modelVersionId=3428650) · [kieed](https://www.modelscope.cn/models/zxcasdwetg15973/kieed_v1_epoch20) · [白艺术光影](https://www.modelscope.cn/models/bakaff/light) |
| `aurora_niji_melancholy` | **极光旧梦·风郁犹存 Niji7** | 同上配方，将 Niji7 位换为 `风郁犹存 Niji7` (`0.50`) | [风郁犹存](https://www.modelscope.cn/models/putata404/krea2_fyyc_niji7) |
| `inreal_pure` | **实景摄影硬光纯享** | `Krea_2_in_real_krea2` (`0.95`) + `light` (`0.35`) + `krea2_detail_slider` (`0.35`) | 同上 |
| `bold_inked_realism` | **粗墨线实景融合** | `krea2_bold_inked_anime_realism` + `krea2_detail_slider` | [HF: ilkerzgi](https://huggingface.co/ilkerzgi/krea-2-bold-inked-anime-realism-lora) |
| `luminous_anime_film` | **剧场版通透光影** | `krea2_luminous_anime_film` + `krea2_detail_slider` | [HF: ilkerzgi](https://huggingface.co/ilkerzgi/krea-2-luminous-anime-film-lora) |
| `cel_daytime_anime` | **晴日赛璐珞动漫** | `krea2_cel_shaded_daytime_anime` | [HF: ilkerzgi](https://huggingface.co/ilkerzgi/krea-2-cel-shaded-daytime-anime-lora) |
| `neon_crystal_anime` | **现代晶透插画** | `krea2_anime_neon_crystal` + `krea2_detail_slider` | [HF: WarmBloodAban](https://huggingface.co/WarmBloodAban/Krea2-Anime-Style-Collection) |
| `retro_90s_anime` | **90 年代复古胶片动漫** | `krea2_retroanime` | [HF: Comfy-Org/Krea-2](https://huggingface.co/Comfy-Org/Krea-2) |
| `photoreal_cinema` | **纯写实电影摄影** | `krea2_detail_slider` + `krea2_realism_slider` | [Detail Slider](https://civitai.com/models/2729908?modelVersionId=3068874) · [Realism Slider](https://civitai.com/models/2781697?modelVersionId=3132956) |
| `none` | **纯裸模** | 无 LoRA | — |

#### MOSS 一采 LoRA 预设（`--moss-preset` / `MossPresetLoraStack`）

| 预设名称 | 风格定位 | 包含 LoRA 及权重 | 原出处链接 |
| :--- | :--- | :--- | :--- |
| `moss_softglow_lzzy` | **轻小说梦幻柔光二次元栈** | `moss_softglow_nai5_v2` (`0.65`) + `Lzzyv1.2_c1-st10000_fixed` (`0.80`) + `moss-masterpieces-moss-timestep` (`0.40`) | [梦幻柔光 v2](https://civitai.com/model-versions/3509469) · [Lzzy v1.2](https://civitai.com/model-versions/3470288) · [masterpieces](https://civitai.com/model-versions/3462001) *(Civitai 免费登录可下，支持 `CIVITAI_TOKEN`)* |
| `none` | **纯 MOSS 裸模** | 无 LoRA（精准中英文排版首选） | — |

你也可以直接编辑 `presets.json` 自由增删改自己的 LoRA 配方。

---

## 开源协议

本项目代码与工作流 JSON 采用 [MIT License](LICENSE) 开源；引用的基础模型与第三方 LoRA 遵循各自原作者的许可协议。
