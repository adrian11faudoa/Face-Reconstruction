#!/usr/bin/env python3
"""
Environment Check Script
Verifies Python, CUDA, and package availability.
Run: python scripts/check_env.py
"""

import sys
import platform
import importlib
from typing import Tuple

REQUIRED = [
    ("numpy", "numpy"),
    ("cv2", "opencv-python"),
    ("PIL", "Pillow"),
    ("PySide6", "PySide6"),
]

OPTIONAL = [
    ("torch", "torch"),
    ("insightface", "insightface"),
    ("diffusers", "diffusers"),
    ("gfpgan", "gfpgan"),
    ("onnxruntime", "onnxruntime"),
    ("basicsr", "basicsr"),
    ("realesrgan", "realesrgan"),
]


def check_import(module_name: str) -> Tuple[bool, str]:
    try:
        mod = importlib.import_module(module_name)
        version = getattr(mod, "__version__", "?")
        return True, version
    except ImportError:
        return False, "NOT INSTALLED"


def check_cuda() -> Tuple[bool, str]:
    try:
        import torch
        if torch.cuda.is_available():
            n = torch.cuda.device_count()
            name = torch.cuda.get_device_name(0)
            return True, f"{n} device(s) — {name}"
        return False, "CUDA not available (CPU-only mode)"
    except ImportError:
        return False, "torch not installed"


def check_python():
    major, minor = sys.version_info[:2]
    ok = major == 3 and minor >= 9
    return ok, f"{major}.{minor}.{sys.version_info[2]}"


def main():
    print("=" * 60)
    print("  Face Reconstruction Studio — Environment Check")
    print("=" * 60)
    print(f"  Platform: {platform.system()} {platform.machine()}")

    # Python
    ok, ver = check_python()
    mark = "✓" if ok else "⚠"
    req = "" if ok else " (3.9+ required)"
    print(f"\n  Python:     {mark}  {ver}{req}")

    # Required packages
    print("\n  Required packages:")
    all_ok = True
    for module, pkg in REQUIRED:
        ok, ver = check_import(module)
        mark = "✓" if ok else "✗"
        if not ok:
            all_ok = False
        print(f"    {mark}  {pkg:<28} {ver}")

    # Optional packages
    print("\n  Optional packages (enhance functionality):")
    for module, pkg in OPTIONAL:
        ok, ver = check_import(module)
        mark = "✓" if ok else "○"
        print(f"    {mark}  {pkg:<28} {ver}")

    # CUDA
    print("\n  GPU / CUDA:")
    ok, info = check_cuda()
    mark = "✓" if ok else "○"
    print(f"    {mark}  {info}")

    # Model weights
    from pathlib import Path
    weights_dir = Path(__file__).parent.parent / "models" / "weights"
    print(f"\n  Model weights ({weights_dir}):")
    expected = [
        "GFPGANv1.4.pth",
        "codeformer.pth",
        "inswapper_128.onnx",
        "RealESRGAN_x4plus.pth",
    ]
    for fname in expected:
        p = weights_dir / fname
        if p.exists():
            mb = p.stat().st_size / 1e6
            print(f"    ✓  {fname:<32} {mb:.0f} MB")
        else:
            print(f"    ○  {fname:<32} not found")

    print("\n" + "=" * 60)
    if not all_ok:
        print("  ✗  Some required packages missing.")
        print("  Run: pip install -r requirements.txt")
    else:
        print("  ✓  Environment looks good!")
    print("=" * 60)


if __name__ == "__main__":
    main()
