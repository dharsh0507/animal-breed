import os
import warnings
import timm
import torch

os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["TRANSFORMERS_VERBOSITY"] = "error"
warnings.filterwarnings("ignore")
from breeds import NUM_CLASSES


def build_model(pretrained=True):
    # EfficientNet-B3: best accuracy/size tradeoff for mobile-edge deployment
    model = timm.create_model("efficientnet_b3", pretrained=pretrained, num_classes=NUM_CLASSES)
    return model


def load_model(checkpoint_path, device="cpu"):
    model = build_model(pretrained=False)
    model.load_state_dict(torch.load(checkpoint_path, map_location=device, weights_only=True))
    model.to(device)
    model.eval()
    return model


# Singleton cache — avoids reloading model on every API request
_cached_model = None
_cached_device = None

def get_model(checkpoint_path="best_model.pth", device=None):
    global _cached_model, _cached_device
    if device is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
    if _cached_model is None:
        if not os.path.exists(checkpoint_path):
            return None, device
        _cached_model = load_model(checkpoint_path, device)
        _cached_device = device
    return _cached_model, _cached_device


def reset_cache():
    """Call after retraining so the new best_model.pth is loaded on next request."""
    global _cached_model, _cached_device
    _cached_model  = None
    _cached_device = None
