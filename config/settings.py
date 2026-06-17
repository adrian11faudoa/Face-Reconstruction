"""
Application settings and configuration management.
"""

import json
import logging
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional

logger = logging.getLogger(__name__)

ROOT = Path(__file__).parent.parent
MODELS_DIR = ROOT / "models" / "weights"
CONFIG_FILE = ROOT / "config" / "user_settings.json"


@dataclass
class ProcessingConfig:
    identity_strength: float = 0.85
    realism_strength: float = 0.75
    face_restoration_strength: float = 0.70
    blend_strength: float = 0.80
    use_gpu: bool = True
    num_inference_steps: int = 30
    guidance_scale: float = 7.5
    seed: int = -1  # -1 = random


@dataclass
class ModelConfig:
    # InsightFace
    insightface_model: str = "buffalo_l"
    # GFPGAN
    gfpgan_model: str = "GFPGANv1.4.pth"
    # CodeFormer
    codeformer_model: str = "codeformer.pth"
    # SD / FLUX
    inpaint_model: str = "stabilityai/stable-diffusion-2-inpainting"
    # ControlNet
    controlnet_model: str = "lllyasviel/control_v11p_sd15_openpose"
    # IP-Adapter FaceID
    ip_adapter_model: str = "h94/IP-Adapter-FaceID"


@dataclass
class UIConfig:
    theme: str = "dark"
    last_export_dir: str = str(Path.home())
    last_import_dir: str = str(Path.home())
    window_width: int = 1400
    window_height: int = 900
    show_quality_metrics: bool = True


@dataclass
class AppSettings:
    processing: ProcessingConfig = field(default_factory=ProcessingConfig)
    models: ModelConfig = field(default_factory=ModelConfig)
    ui: UIConfig = field(default_factory=UIConfig)

    def __post_init__(self):
        self._load()

    def _load(self):
        if CONFIG_FILE.exists():
            try:
                data = json.loads(CONFIG_FILE.read_text())
                if "processing" in data:
                    self.processing = ProcessingConfig(**data["processing"])
                if "models" in data:
                    self.models = ModelConfig(**data["models"])
                if "ui" in data:
                    self.ui = UIConfig(**data["ui"])
                logger.info("Settings loaded from %s", CONFIG_FILE)
            except Exception as e:
                logger.warning("Failed to load settings: %s", e)

    def save(self):
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "processing": asdict(self.processing),
            "models": asdict(self.models),
            "ui": asdict(self.ui),
        }
        CONFIG_FILE.write_text(json.dumps(data, indent=2))
        logger.info("Settings saved.")

    @property
    def models_dir(self) -> Path:
        return MODELS_DIR

    @property
    def root_dir(self) -> Path:
        return ROOT
