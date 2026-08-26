"""
backend/app/ml/asl_model.py

Loads the REAL trained ASL checkpoint (models/asl/asl_model_best.pt)
produced by training/train_asl.py, exactly once, as a singleton.
No retraining happens here - this only reconstructs the architecture
and loads the saved weights.
"""

from pathlib import Path

import torch
import torch.nn as nn
from torchvision import models

# ---- EDIT ONLY IF YOUR PROJECT PATH DIFFERS --------------------------
CHECKPOINT_PATH = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2\models\asl\asl_model_best.pt")
# ------------------------------------------------------------------------


class ASLModel:
    def __init__(self, checkpoint_path: Path, device: str = None):
        if not checkpoint_path.exists():
            raise FileNotFoundError(
                f"ASL model checkpoint not found at {checkpoint_path}. "
                f"Run training\\train_asl.py first."
            )

        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = torch.device(device)

        checkpoint = torch.load(str(checkpoint_path), map_location=self.device)
        self.class_names = checkpoint["class_names"]
        self.img_size = checkpoint["img_size"]

        self.model = self._build_model(len(self.class_names))
        self.model.load_state_dict(checkpoint["model_state"])
        self.model.to(self.device)
        self.model.eval()

    @staticmethod
    def _build_model(num_classes: int) -> nn.Module:
        model = models.mobilenet_v3_small(weights=None)
        in_features = model.classifier[-1].in_features
        model.classifier[-1] = nn.Linear(in_features, num_classes)
        return model


_asl_model_instance = None


def get_asl_model():
    """
    Lazily loads the model on first call and memoizes it - the checkpoint
    is read from disk exactly ONCE per server process, never per-request.
    main.py's startup event calls this once so the first real prediction
    isn't slowed down by a cold load.
    """
    global _asl_model_instance
    if _asl_model_instance is None:
        _asl_model_instance = ASLModel(CHECKPOINT_PATH)
        print(f"[ASL] Loaded model. Classes: {len(_asl_model_instance.class_names)}  "
              f"Device: {_asl_model_instance.device}  Img size: {_asl_model_instance.img_size}")
    return _asl_model_instance
