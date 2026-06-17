# Face Reconstruction Studio

A production-ready, fully local AI desktop application for photorealistic face replacement, partial face reconstruction, and complete face generation from reference photos.

---

## Features

| Mode | Description |
|---|---|
| **Face Swap** | Replace an existing face while preserving pose, expression, and lighting |
| **Reconstruction** | Rebuild damaged, cropped, or partially visible faces |
| **Full Generation** | Generate a complete face from scratch when the face is absent |

All processing runs **100% locally** — no internet connection, cloud services, or API keys required after initial model download.

---

## Requirements

- Python 3.9–3.12
- 8 GB RAM (16 GB recommended)
- **GPU**: NVIDIA GPU with 6 GB+ VRAM (highly recommended)
- **CPU fallback**: Supported, significantly slower

---

## Installation

### 1. Clone / download the project

```bash
git clone <repo_url>
cd face_reconstruction_studio
```

### 2. Create a virtual environment

```bash
python -m venv venv

# macOS/Linux
source venv/bin/activate

# Windows
venv\Scripts\activate
```

### 3. Install dependencies

**CPU only:**
```bash
pip install -r requirements.txt
```

**NVIDIA GPU (CUDA 11.8):**
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
pip install -r requirements.txt
```

**NVIDIA GPU (CUDA 12.1):**
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
pip install -r requirements.txt
```

### 4. Download AI model weights

```bash
python scripts/download_models.py
```

This downloads:
- `GFPGANv1.4.pth` — Face restoration (332 MB)
- `CodeFormer.pth` — Advanced face restoration (375 MB)
- `inswapper_128.onnx` — InsightFace swapper (256 MB)
- `RealESRGAN_x4plus.pth` — Upscaling (64 MB)
- InsightFace `buffalo_l` — Auto-downloaded by the library

The Stable Diffusion inpainting model (`stabilityai/stable-diffusion-2-inpainting`, ~4 GB) is downloaded automatically on first use via HuggingFace.

### 5. Verify environment

```bash
python scripts/check_env.py
```

---

## Running the Application

```bash
python main.py
```

---

## Usage Guide

### Basic Workflow

1. **Add Reference Photos** (left panel)
   - Drag-and-drop or click "Add Images"
   - Use 2–5 clear frontal photos of the person for best identity accuracy
   - Multiple angles improve reconstruction quality

2. **Load Target Image** (center-left panel)
   - Drag-and-drop or click "Open"
   - Supports: JPG, PNG, TIFF, WebP, BMP

3. **Select Mode** (right panel)
   - **Face Swap**: Target has a clear face you want to replace
   - **Reconstruct**: Face is partially visible/damaged/cropped
   - **Generate**: Face is completely absent

4. **Adjust Parameters**
   - **Identity Strength**: How closely to match the reference person
   - **Realism Strength**: Photorealism of generated regions
   - **Face Restoration**: Post-processing enhancement intensity
   - **Blend Strength**: How seamlessly to integrate the face

5. **Click ▶ Process**

6. **Review** in the Preview panel (drag the Before/After slider)

7. **Export** your result (PNG, JPG, TIFF, or WebP)

---

## Architecture

```
face_reconstruction_studio/
├── main.py                        # Entry point
├── requirements.txt
├── config/
│   └── settings.py                # App configuration
├── core/
│   ├── pipeline.py                # Main orchestrator
│   ├── detection/
│   │   ├── face_detector.py       # InsightFace / OpenCV detection
│   │   └── pose_estimator.py      # Head pose estimation
│   ├── embedding/
│   │   └── identity_builder.py    # ArcFace embedding + identity profile
│   ├── generation/
│   │   ├── face_generator.py      # SD Inpainting generation
│   │   └── face_swapper.py        # InsightFace inswapper
│   ├── blending/
│   │   └── blend_engine.py        # Seamless clone, color matching
│   └── restoration/
│       └── face_restorer.py       # GFPGAN / CodeFormer
├── ui/
│   ├── main_window.py             # Main window
│   ├── panels/
│   │   ├── reference_panel.py     # Reference photo gallery
│   │   ├── target_panel.py        # Target image viewer
│   │   ├── preview_panel.py       # Before/after comparison
│   │   └── controls_panel.py      # Parameters and run button
│   ├── dialogs/
│   │   └── export_dialog.py       # Export settings
│   └── widgets/
│       └── worker.py              # Background thread management
├── utils/
│   ├── image_utils.py             # I/O, conversion, validation
│   └── metrics.py                 # Quality score computation
├── models/
│   └── weights/                   # Downloaded model files
├── scripts/
│   ├── download_models.py         # Model downloader
│   └── check_env.py               # Environment checker
└── assets/
    └── style.qss                  # Dark UI theme
```

---

## AI Model Stack

| Task | Primary | Fallback |
|---|---|---|
| Face Detection | InsightFace buffalo_l | OpenCV Haar |
| Face Embeddings | ArcFace (InsightFace) | DCT-based |
| Face Swap | inswapper_128.onnx | OpenCV passthrough |
| Inpainting | Stable Diffusion 2 Inpainting | OpenCV TELEA |
| Blending | Poisson Seamless Clone | Alpha blending |
| Restoration | GFPGAN v1.4 | CodeFormer → OpenCV sharpen |
| Upscaling | RealESRGAN | cv2.INTER_LANCZOS4 |

The app is designed to **always function** even when optional models are missing, using progressively simpler fallbacks. Core features (swap, blend, restore) work with InsightFace alone.

---

## Quality Metrics

After processing, four metrics are shown:

| Metric | Measures |
|---|---|
| **Identity** | Cosine similarity between result face and reference embeddings |
| **Quality** | Sharpness / detail level (Laplacian variance) |
| **Lighting** | Luminance consistency between face and scene |
| **Blend** | Seam invisibility at the face boundary |

---

## Troubleshooting

**"No face detected in target image"**
→ Switch to **Full Generation** mode or crop/brighten the target image.

**"Could not extract face identity from references"**
→ Use clearer frontal photos. Avoid heavy sunglasses, masks, or extreme angles.

**Out of GPU memory**
→ Reduce "Steps" to 15–20, or disable GPU in Settings.

**Slow performance on CPU**
→ Reduce Steps to 10, lower Realism Strength. SD inpainting is slow without GPU.

**Stable Diffusion download stuck**
→ Models are cached to `~/.cache/huggingface/`. Check your internet connection.

---

## License

This project is for research and personal use. Commercial use of the underlying models (GFPGAN, InsightFace, Stable Diffusion) is subject to their respective licenses.

**Ethical use reminder**: Always obtain consent before processing images of real people. Do not use for deception, fraud, or non-consensual content.
