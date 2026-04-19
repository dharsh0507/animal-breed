"""
evaluate.py — Model Evaluation
Runs the trained model on the validation set and reports:
  - Overall accuracy
  - Per-class precision / recall / F1
  - Confusion matrix (saved as confusion_matrix.png)
"""
import torch
import torch.nn.functional as F
from torchvision import datasets, transforms
from torch.utils.data import DataLoader
from sklearn.metrics import classification_report, confusion_matrix
import numpy as np
import json

VAL_DIR  = "data/val"
BATCH    = 32
DEVICE   = "cuda" if torch.cuda.is_available() else "cpu"

val_tf = transforms.Compose([
    transforms.Resize(320),
    transforms.CenterCrop(300),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def evaluate(checkpoint="best_model.pth"):
    from model import load_model
    model  = load_model(checkpoint, DEVICE)
    val_ds = datasets.ImageFolder(VAL_DIR, transform=val_tf)
    val_dl = DataLoader(val_ds, batch_size=BATCH, shuffle=False, num_workers=2)
    class_names = val_ds.classes

    all_preds, all_labels = [], []
    model.eval()
    with torch.no_grad():
        for imgs, labels in val_dl:
            imgs = imgs.to(DEVICE)
            preds = model(imgs).argmax(1).cpu().tolist()
            all_preds  += preds
            all_labels += labels.tolist()

    acc = sum(p == l for p, l in zip(all_preds, all_labels)) / len(all_labels)
    print(f"\nOverall Accuracy: {acc*100:.2f}%\n")
    print(classification_report(all_labels, all_preds, target_names=class_names))

    # Save confusion matrix as PNG
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        cm = confusion_matrix(all_labels, all_preds)
        fig, ax = plt.subplots(figsize=(16, 14))
        im = ax.imshow(cm, cmap="Blues")
        ax.set_xticks(range(len(class_names)))
        ax.set_yticks(range(len(class_names)))
        ax.set_xticklabels(class_names, rotation=90, fontsize=7)
        ax.set_yticklabels(class_names, fontsize=7)
        ax.set_xlabel("Predicted")
        ax.set_ylabel("True")
        ax.set_title("Confusion Matrix — Breed Classification")
        plt.colorbar(im, ax=ax)
        plt.tight_layout()
        plt.savefig("confusion_matrix.png", dpi=150)
        print("Confusion matrix saved → confusion_matrix.png")
    except ImportError:
        print("matplotlib not installed — skipping confusion matrix plot")

    # Save metrics JSON
    report = classification_report(
        all_labels, all_preds, target_names=class_names, output_dict=True
    )
    with open("eval_metrics.json", "w") as f:
        json.dump({"accuracy": acc, "report": report}, f, indent=2)
    print("Metrics saved → eval_metrics.json")
    return acc


if __name__ == "__main__":
    evaluate()
