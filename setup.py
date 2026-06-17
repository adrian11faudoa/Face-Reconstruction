"""
Optional setup.py for editable install.
pip install -e .
"""

from setuptools import setup, find_packages

setup(
    name="face-reconstruction-studio",
    version="1.0.0",
    description="AI-powered face reconstruction and identity-preserving editing tool",
    packages=find_packages(),
    python_requires=">=3.9",
    install_requires=[
        "PySide6>=6.6.0",
        "numpy>=1.24.0",
        "opencv-python>=4.8.0",
        "Pillow>=10.0.0",
    ],
    extras_require={
        "full": [
            "torch>=2.1.0",
            "torchvision>=0.16.0",
            "diffusers>=0.24.0",
            "transformers>=4.35.0",
            "insightface>=0.7.3",
            "gfpgan>=1.3.8",
            "basicsr>=1.4.2",
            "onnxruntime>=1.16.0",
            "realesrgan>=0.3.0",
        ]
    },
    entry_points={
        "console_scripts": [
            "frs=main:main",
        ]
    },
)
