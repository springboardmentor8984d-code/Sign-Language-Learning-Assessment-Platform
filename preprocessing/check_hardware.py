"""
check_hardware.py

Detects CPU / GPU / CUDA / VRAM / RAM on THIS machine and prints a report.
Run this first, before any training.

Usage:
    python preprocessing/check_hardware.py
"""

import platform
import subprocess
import sys


def section(title):
    print("\n" + "=" * 60)
    print(title)
    print("=" * 60)


def get_ram_gb():
    try:
        import psutil
        return round(psutil.virtual_memory().total / (1024 ** 3), 2)
    except ImportError:
        return "psutil not installed (pip install psutil for RAM info)"


def main():
    section("SYSTEM")
    print(f"OS:              {platform.system()} {platform.release()}")
    print(f"Python version:  {sys.version.split()[0]}")
    print(f"Machine:         {platform.machine()}")
    print(f"Processor:       {platform.processor()}")
    print(f"RAM (total):     {get_ram_gb()} GB")

    section("NVIDIA / CUDA (via nvidia-smi)")
    try:
        result = subprocess.run(
            ["nvidia-smi"],
            capture_output=True, text=True, timeout=10
        )
        if result.returncode == 0:
            print(result.stdout)
        else:
            print("nvidia-smi found but returned an error:")
            print(result.stderr)
    except FileNotFoundError:
        print("nvidia-smi not found on PATH -> no NVIDIA driver installed, "
              "or you don't have an NVIDIA GPU.")
    except Exception as e:
        print(f"Could not run nvidia-smi: {e}")

    section("PYTORCH GPU CHECK")
    try:
        import torch
        print(f"PyTorch version:     {torch.__version__}")
        print(f"CUDA available:      {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"CUDA version (torch build): {torch.version.cuda}")
            n = torch.cuda.device_count()
            print(f"GPU count:           {n}")
            for i in range(n):
                props = torch.cuda.get_device_properties(i)
                vram_gb = round(props.total_memory / (1024 ** 3), 2)
                print(f"  [{i}] {props.name} - {vram_gb} GB VRAM")
        else:
            print("No CUDA device visible to PyTorch. Will train on CPU.")
    except ImportError:
        print("PyTorch not installed yet.")
        print("Install with (pick ONE depending on your hardware):")
        print("  GPU (CUDA 12.1): pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121")
        print("  CPU only:        pip install torch torchvision")

    section("TENSORFLOW GPU CHECK (only relevant if we end up using TF/Keras)")
    try:
        import tensorflow as tf
        print(f"TensorFlow version:  {tf.__version__}")
        gpus = tf.config.list_physical_devices("GPU")
        print(f"GPUs visible to TF:  {len(gpus)}")
        for g in gpus:
            print(f"  {g}")
    except ImportError:
        print("TensorFlow not installed (that's fine, we'll likely use PyTorch instead).")

    section("RECOMMENDATION")
    try:
        import torch
        if torch.cuda.is_available():
            print("-> GPU detected. Training will use CUDA with a normal batch size (e.g. 32-64).")
        else:
            print("-> No GPU detected. Training will run on CPU with a reduced batch size (e.g. 8-16) "
                  "and a lighter model (MobileNetV3-Small).")
    except ImportError:
        print("-> Install PyTorch first (see above), then re-run this script.")


if __name__ == "__main__":
    main()
