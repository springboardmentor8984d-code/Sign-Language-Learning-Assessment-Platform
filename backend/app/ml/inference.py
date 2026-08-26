"""
backend/app/ml/inference.py

Runs REAL inference using the loaded ASLModel. No mocked outputs.
"""

import io

import torch
from torchvision import transforms
from PIL import Image, UnidentifiedImageError

from app.ml.asl_model import get_asl_model

IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]


def _build_transform(img_size: int):
    return transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(IMAGENET_MEAN, IMAGENET_STD),
    ])


def predict_asl_image(image_bytes: bytes, top_k: int = 5) -> dict:
    """
    Takes raw image bytes (e.g. from an uploaded file or a webcam frame),
    runs the REAL trained MobileNetV3-Small model, and returns:
      {
        "prediction": "A",
        "confidence": 0.964,
        "top_predictions": [{"label": "A", "confidence": 0.964}, ...]
      }
    """
    asl = get_asl_model()

    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except UnidentifiedImageError as e:
        raise ValueError(f"Could not decode image: {e}")

    transform = _build_transform(asl.img_size)
    tensor = transform(img).unsqueeze(0).to(asl.device)

    with torch.no_grad():
        outputs = asl.model(tensor)
        probs = torch.softmax(outputs, dim=1)[0]

    k = min(top_k, len(asl.class_names))
    top_probs, top_idx = torch.topk(probs, k=k)

    top_predictions = [
        {"label": asl.class_names[idx.item()], "confidence": round(prob.item(), 4)}
        for prob, idx in zip(top_probs, top_idx)
    ]

    return {
        "prediction": top_predictions[0]["label"],
        "confidence": top_predictions[0]["confidence"],
        "top_predictions": top_predictions,
    }
