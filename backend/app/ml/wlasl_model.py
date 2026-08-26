"""
backend/app/ml/wlasl_model.py

Loads the REAL trained WLASL LSTM checkpoint
(models/wlasl/wlasl_model_best.pt), exactly once, as a singleton.
Also loads deployable_classes.json (from select_deployable_classes.py)
so the API can flag which of the model's 20 output classes actually
tested SOLID - the frontend only lets users practice those.
"""

import json
from pathlib import Path

import torch
import torch.nn as nn

CHECKPOINT_PATH = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2\models\wlasl\wlasl_model_best.pt")
DEPLOYABLE_PATH = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2\processed\wlasl\deployable_classes.json")


class LandmarkLSTM(nn.Module):
    def __init__(self, input_size, hidden_size, num_layers, num_classes, dropout=0.0):
        super().__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.dropout = nn.Dropout(dropout)
        self.classifier = nn.Linear(hidden_size, num_classes)

    def forward(self, x):
        _, (h_n, _) = self.lstm(x)
        return self.classifier(self.dropout(h_n[-1]))


class WLASLModel:
    def __init__(self, checkpoint_path: Path, deployable_path: Path, device: str = None):
        if not checkpoint_path.exists():
            raise FileNotFoundError(
                f"WLASL checkpoint not found at {checkpoint_path}. Run training\\train_wlasl.py first."
            )
        if device is None:
            device = "cuda" if torch.cuda.is_available() else "cpu"
        self.device = torch.device(device)

        checkpoint = torch.load(str(checkpoint_path), map_location=self.device)
        self.class_names = checkpoint["class_names"]
        self.sequence_length = checkpoint["sequence_length"]
        self.feature_dim = checkpoint["feature_dim"]

        self.model = LandmarkLSTM(
            checkpoint["feature_dim"], checkpoint["hidden_size"],
            checkpoint["num_layers"], len(self.class_names)
        )
        self.model.load_state_dict(checkpoint["model_state"])
        self.model.to(self.device)
        self.model.eval()

        if deployable_path.exists():
            with open(deployable_path, "r", encoding="utf-8") as f:
                self.deployable_classes = set(json.load(f)["deployable_classes"])
        else:
            print(f"[WLASL] WARNING: {deployable_path} not found - treating ALL classes as deployable. "
                  f"Run select_deployable_classes.py.")
            self.deployable_classes = set(self.class_names)


_wlasl_model_instance = None


def get_wlasl_model():
    global _wlasl_model_instance
    if _wlasl_model_instance is None:
        _wlasl_model_instance = WLASLModel(CHECKPOINT_PATH, DEPLOYABLE_PATH)
        print(f"[WLASL] Loaded model. Classes: {len(_wlasl_model_instance.class_names)}  "
              f"Deployable: {len(_wlasl_model_instance.deployable_classes)}  "
              f"Device: {_wlasl_model_instance.device}")
    return _wlasl_model_instance
