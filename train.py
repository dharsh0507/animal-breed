"""
train.py — Training pipeline
Run prepare_data.py first, then: python train.py
"""
import warnings
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from torchvision import datasets, transforms
from PIL import Image
from model import build_model

warnings.filterwarnings("ignore")  # suppress palette/symlink/pin_memory warnings

TRAIN_DIR = "data/train"
VAL_DIR   = "data/val"
EPOCHS    = 15
BATCH     = 16
LR        = 1e-4
DEVICE    = "cuda" if torch.cuda.is_available() else "cpu"

# Safely convert palette/RGBA/LA PNGs to RGB
def safe_loader(path):
    img = Image.open(path)
    if img.mode not in ("RGB",):
        img = img.convert("RGBA").convert("RGB") if img.mode in ("P","RGBA","LA") else img.convert("RGB")
    return img

train_tf = transforms.Compose([
    transforms.RandomResizedCrop(300, scale=(0.6, 1.0)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomVerticalFlip(p=0.1),
    transforms.RandomRotation(20),
    transforms.ColorJitter(brightness=0.5, contrast=0.5, saturation=0.3, hue=0.1),
    transforms.RandomGrayscale(p=0.05),
    transforms.RandomPerspective(distortion_scale=0.3, p=0.3),
    transforms.GaussianBlur(kernel_size=3, sigma=(0.1, 2.0)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
    transforms.RandomErasing(p=0.2, scale=(0.02, 0.15)),
])

val_tf = transforms.Compose([
    transforms.Resize(320),
    transforms.CenterCrop(300),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def train():
    train_ds = datasets.ImageFolder(TRAIN_DIR, transform=train_tf, loader=safe_loader)
    val_ds   = datasets.ImageFolder(VAL_DIR,   transform=val_tf,   loader=safe_loader)

    # Verify class count matches breeds.py
    from breeds import NUM_CLASSES
    assert len(train_ds.classes) == NUM_CLASSES, (
        f"Dataset has {len(train_ds.classes)} classes but breeds.py has {NUM_CLASSES}. "
        f"Re-run prepare_data.py."
    )
    print(f"Classes: {len(train_ds.classes)}  Train: {len(train_ds)}  Val: {len(val_ds)}")

    # Save the exact class->index mapping ImageFolder used during training.
    # predict.py loads this so indices always match — fixes wrong predictions.
    import json
    with open("class_map.json", "w") as f:
        json.dump(train_ds.class_to_idx, f, indent=2)
    print("Saved class_map.json")

    train_dl = DataLoader(train_ds, batch_size=BATCH, shuffle=True,  num_workers=0, pin_memory=False)
    val_dl   = DataLoader(val_ds,   batch_size=BATCH, shuffle=False, num_workers=0, pin_memory=False)

    model     = build_model().to(DEVICE)
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=EPOCHS)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.1)

    best_acc = 0.0
    for epoch in range(1, EPOCHS + 1):
        model.train()
        running_loss = 0.0
        for imgs, labels in train_dl:
            imgs, labels = imgs.to(DEVICE), labels.to(DEVICE)
            optimizer.zero_grad()
            loss = criterion(model(imgs), labels)
            loss.backward()
            optimizer.step()
            running_loss += loss.item()
        scheduler.step()

        model.eval()
        correct = total = 0
        with torch.no_grad():
            for imgs, labels in val_dl:
                imgs, labels = imgs.to(DEVICE), labels.to(DEVICE)
                preds = model(imgs).argmax(1)
                correct += (preds == labels).sum().item()
                total   += labels.size(0)
        acc      = correct / total
        avg_loss = running_loss / len(train_dl)
        print(f"Epoch {epoch:02d}/{EPOCHS}  loss={avg_loss:.4f}  val_acc={acc:.4f}  ({correct}/{total})")

        if acc > best_acc:
            best_acc = acc
            torch.save(model.state_dict(), "best_model.pth")
            print(f"  → Saved best_model.pth  (acc={best_acc:.4f})")

    print(f"\nTraining complete. Best val accuracy: {best_acc*100:.2f}%")


if __name__ == "__main__":
    train()
