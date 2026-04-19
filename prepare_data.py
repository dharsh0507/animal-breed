"""
prepare_data.py
Reads 'animal dataset/', merges duplicate breed folders,
then splits 80/20 into data/train/ and data/val/.

Duplicate merges:
  bhadwari + Bhadawari   -> Bhadawari
  Jaffrabadi + Jaffarabadi -> Jaffarabadi
  nili-ravi + Nili_Ravi  -> Nili_Ravi
  gojri                  -> Gojri
  marathwada             -> Marathwada
  (folder names normalised to canonical names below)

Run once before training:
  python prepare_data.py
"""
import os
import shutil
import random

SRC       = "animal dataset"
TRAIN_DIR = "data/train"
VAL_DIR   = "data/val"
VAL_SPLIT = 0.20
SEED      = 42
random.seed(SEED)

# Map every raw folder name -> canonical class name
FOLDER_MAP = {
    "Amritmahal":        "Amritmahal",
    "Ayrshire":          "Ayrshire",
    "banni":             "Banni",
    "bargur":            "Bargur",
    "Bhadawari":         "Bhadawari",
    "bhadwari":          "Bhadawari",       # duplicate -> merge
    "Brown_Swiss":       "Brown_Swiss",
    "Chhattisgarhi":     "Chhattisgarhi",
    "chilika":           "Chilika",
    "Dangi":             "Dangi",
    "Deoni":             "Deoni",
    "Gir":               "Gir",
    "gojri":             "Gojri",
    "Guernsey":          "Guernsey",
    "Hallikar":          "Hallikar",
    "Hariana":           "Hariana",
    "Holstein_Friesian": "Holstein_Friesian",
    "Jaffarabadi":       "Jaffarabadi",
    "Jaffrabadi":        "Jaffarabadi",     # duplicate -> merge
    "Jersey":            "Jersey",
    "kalahandi":         "Kalahandi",
    "Kangayam":          "Kangayam",
    "Kankrej":           "Kankrej",
    "Kasargod":          "Kasargod",
    "Kenkatha":          "Kenkatha",
    "Kherigarh":         "Kherigarh",
    "Khillari":          "Khillari",
    "Krishna_Valley":    "Krishna_Valley",
    "luit":              "Luit",
    "Malnad_gidda":      "Malnad_Gidda",
    "marathwada":        "Marathwada",
    "mehsana":           "Mehsana",
    "murrah":            "Murrah",
    "Nagori":            "Nagori",
    "nagpuri":           "Nagpuri",
    "Nili_Ravi":         "Nili_Ravi",
    "nili-ravi":         "Nili_Ravi",       # duplicate -> merge
    "Nimari":            "Nimari",
    "Ongole":            "Ongole",
    "pandharpuri":       "Pandharpuri",
    "Pulikulam":         "Pulikulam",
    "Rathi":             "Rathi",
    "Red_Dane":          "Red_Dane",
    "Red_Sindhi":        "Red_Sindhi",
    "Sahiwal":           "Sahiwal",
    "surti":             "Surti",
    "Tharparkar":        "Tharparkar",
    "toda":              "Toda",
    "Umblachery":        "Umblachery",
    "Vechur":            "Vechur",
}

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".JPG", ".JPEG", ".PNG"}


def collect_images():
    """Returns dict: canonical_name -> [absolute image paths]"""
    data = {}
    for raw_folder in os.listdir(SRC):
        canonical = FOLDER_MAP.get(raw_folder)
        if canonical is None:
            print(f"  [SKIP] Unknown folder: {raw_folder}")
            continue
        folder_path = os.path.join(SRC, raw_folder)
        imgs = [
            os.path.join(folder_path, f)
            for f in os.listdir(folder_path)
            if os.path.splitext(f)[1] in EXTS
        ]
        data.setdefault(canonical, []).extend(imgs)
    return data


def split_and_copy(data: dict):
    for split in (TRAIN_DIR, VAL_DIR):
        os.makedirs(split, exist_ok=True)

    total_train = total_val = 0
    for canonical, imgs in sorted(data.items()):
        random.shuffle(imgs)
        n_val   = max(1, int(len(imgs) * VAL_SPLIT))
        val_imgs = imgs[:n_val]
        trn_imgs = imgs[n_val:]

        for split_dir, split_imgs in ((TRAIN_DIR, trn_imgs), (VAL_DIR, val_imgs)):
            dest = os.path.join(split_dir, canonical)
            os.makedirs(dest, exist_ok=True)
            for src_path in split_imgs:
                shutil.copy2(src_path, dest)

        total_train += len(trn_imgs)
        total_val   += len(val_imgs)
        print(f"  {canonical:25s}  train={len(trn_imgs):4d}  val={len(val_imgs):3d}")

    print(f"\nDone. Total train={total_train}  val={total_val}")
    print(f"Classes: {len(data)}")


if __name__ == "__main__":
    print(f"Reading from '{SRC}' ...")
    data = collect_images()
    print(f"Found {len(data)} canonical classes.\n")
    print("Splitting and copying ...")
    split_and_copy(data)
    print("\nRun: python train.py")
