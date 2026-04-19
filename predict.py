import os
import json
import torch
import torch.nn.functional as F
from torchvision import transforms
from PIL import Image
from model import get_model
from breeds import BREED_INFO, ALL_BREEDS, get_species, display

LOW_CONF       = 55.0
CLASS_MAP_PATH = "class_map.json"


def _load_idx_to_class():
    if os.path.exists(CLASS_MAP_PATH):
        with open(CLASS_MAP_PATH) as f:
            return {v: k for k, v in json.load(f).items()}
    from breeds import IDX_TO_CLASS
    return IDX_TO_CLASS


base_tf = transforms.Compose([
    transforms.Resize(320),
    transforms.CenterCrop(300),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])

tta_tfs = [
    base_tf,
    transforms.Compose([
        transforms.Resize(320), transforms.CenterCrop(300),
        transforms.RandomHorizontalFlip(p=1.0),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]),
    transforms.Compose([
        transforms.Resize(340), transforms.CenterCrop(300),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    ]),
]


def _make_result(breed: str, conf: float) -> dict:
    info = BREED_INFO.get(breed, {})
    return {
        "breed":         breed,
        "breed_display": display(breed),
        "species":       get_species(breed),
        "confidence":    round(conf, 2),
        "uncertain":     conf < LOW_CONF,
        "region":        info.get("region",      "N/A"),
        "color":         info.get("color",       "N/A"),
        "horns":         info.get("horns",       "N/A"),
        "purpose":       info.get("purpose",     "N/A"),
        "avg_milk_kg":   info.get("avg_milk_kg", "N/A"),
    }


def predict(image_path: str, checkpoint: str = "best_model.pth", top_k: int = 3) -> list:
    model, device = get_model(checkpoint)
    if model is None:
        raise FileNotFoundError("Model not trained yet. Run: python train.py")

    idx_to_class = _load_idx_to_class()
    img          = Image.open(image_path).convert("RGB")
    probs_sum    = None

    for tf in tta_tfs:
        t = tf(img).unsqueeze(0).to(device)
        with torch.no_grad():
            p = F.softmax(model(t), dim=1)[0]
        probs_sum = p if probs_sum is None else probs_sum + p

    probs   = probs_sum / len(tta_tfs)
    top     = probs.topk(top_k)
    results = []
    for prob, idx in zip(top.values.tolist(), top.indices.tolist()):
        breed = idx_to_class.get(idx, f"Unknown_{idx}")
        results.append(_make_result(breed, prob * 100))
    return results


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "test.jpg"
    for r in predict(path):
        flag = "  ⚠ LOW CONFIDENCE" if r["uncertain"] else ""
        print(f"{r['species']:8s} | {r['breed_display']:22s} {r['confidence']:5.1f}%{flag}")
