# 🐄 Pashudhan Breed Identifier
### AI-powered livestock breed recognition for Bharat Pashudhan App (BPA)

Identifies **47 breeds** — 38 cattle + 9 buffalo — from a single field photo using **EfficientNet-B3**.  
Built for Field Level Workers (FLWs) with a bilingual UI (English + Tamil) and offline-friendly design.

---

## Breeds Covered

| Category | Count | Examples |
|----------|-------|---------|
| Cattle   | 38    | Gir, Sahiwal, Kankrej, Ongole, Tharparkar, Holstein Friesian, Jersey … |
| Buffalo  | 9     | Murrah, Surti, Jaffarabadi, Toda, Nili-Ravi … |

---

## File Structure

```
animal/
├── breeds.py          ← Breed list + metadata (region, color, horns, purpose, milk)
├── model.py           ← EfficientNet-B3 builder + singleton model cache
├── train.py           ← Training pipeline with field-condition augmentation
├── predict.py         ← Inference with TTA + low-confidence flagging
├── app.py             ← Flask server: BPA REST API + FLW web UI
├── streamlit_app.py   ← Streamlit UI: animated dashboard + downloadable reports
├── quiz.py            ← FLW training quiz generated from breed database
├── requirements.txt
└── README.md
```

---

## Setup

```bash
pip install -r requirements.txt
```

**Requirements:** Python 3.9+, PyTorch 2.0+, timm, Flask, Streamlit, Pillow, Plotly, Pandas

---

## Dataset Structure

```
data/
  train/
    Gir/          ← folder name must match breed key in breeds.py exactly
    Sahiwal/
    Murrah/
    ...
  val/
    Gir/
    ...
```

- Recommended: **200–500 images per breed**
- Collect images in varied lighting, backgrounds, and poses to match real field conditions
- Folder names must exactly match the keys in `BREEDS` dict inside `breeds.py`

---

## Train

```bash
python train.py
```

- Backbone: EfficientNet-B3 (pretrained ImageNet via `timm`)
- Optimizer: AdamW + CosineAnnealingLR over 15 epochs
- Loss: CrossEntropy with label smoothing (0.1)
- Augmentation: random crop, flip, rotation, color jitter, perspective, blur, erasing
- Saves `best_model.pth` and `class_map.json` on best validation accuracy

---

## Predict (CLI)

```bash
python predict.py path/to/animal.jpg
```

Output:
```
Cattle   | Gir                   91.2%
Cattle   | Kankrej                5.1%
Buffalo  | Murrah                 2.3%
```

Low-confidence predictions are flagged:
```
Cattle   | HF Cross              48.1%  ⚠ LOW CONFIDENCE
```

---

## Streamlit UI (Recommended)

The animated Streamlit dashboard — best for demos and field use.

```bash
streamlit run streamlit_app.py
```

Open `http://localhost:8501` in any browser or mobile device.

### Features

| Feature | Detail |
|---------|--------|
| 📤 Smart Input | Upload or drag-drop · file size + type validation · live preview with file info |
| ⚡ Real-time Progress | 4-step animated progress (Uploading → Processing → AI Model → Result) |
| 📊 Result Dashboard | Breed name · species pill · animated confidence bar · CONFIRM/VERIFY badge · 5 info tiles · ranked alternatives |
| 📥 Download Report | TXT report + PNG image report with the uploaded animal photo embedded |
| 🎨 Animated UI | Gradient header · pulsing upload border · slide-in cards · spring badge pop |
| 🔁 Demo Mode | Works without a trained model — shows random breed for UI testing |

---

## Flask API + Web UI

```bash
python app.py
# or for production:
gunicorn -w 2 -b 0.0.0.0:5000 app:app
```

Open `http://localhost:5000` for the bilingual FLW web UI.

### `POST /api/v1/predict`

```bash
curl -X POST http://localhost:5000/api/v1/predict \
     -F "image=@cow.jpg"
```

Response:
```json
{
  "status": "success",
  "action": "CONFIRM",
  "suggestion": {
    "breed": "Gir",
    "breed_display": "Gir",
    "species": "Cattle",
    "confidence": 91.23,
    "uncertain": false,
    "region": "Gujarat",
    "color": "Red/White spotted",
    "horns": "Curved inward",
    "purpose": "Milk",
    "avg_milk_kg": 1590
  },
  "alternatives": [
    {"breed": "Kankrej", "species": "Cattle", "confidence": 5.10, "region": "Gujarat"},
    {"breed": "Ongole",  "species": "Cattle", "confidence": 2.30, "region": "Andhra Pradesh"}
  ]
}
```

- `action: "CONFIRM"` → BPA can auto-fill the breed field (confidence ≥ 55%)
- `action: "VERIFY"` → BPA prompts FLW to manually confirm (confidence < 55%)

### `GET /api/v1/breeds`

Returns the full breed database as JSON — all 47 breeds with metadata.

---

## Architecture

| Component | Detail |
|-----------|--------|
| Backbone  | EfficientNet-B3 (pretrained ImageNet via `timm`) |
| Input     | 300×300 RGB |
| Output    | 47-class softmax |
| Optimizer | AdamW + CosineAnnealingLR |
| Loss      | CrossEntropy with label smoothing (0.1) |
| Inference | Test-Time Augmentation (3 transforms averaged) |
| Threshold | Confidence < 55% → flagged as uncertain |
| Cache     | Singleton model cache — model loaded once per server process |

---

## FLW Quiz

Tests field workers on breed identification using visual traits.  
Questions are auto-generated from `BREED_INFO` — no hardcoding needed.

```python
from quiz import generate_quiz, score_quiz

questions = generate_quiz(n=10)
# ... present to user ...
result = score_quiz(questions, answers)
# {"score": 8, "total": 10, "percent": 80.0, "passed": True}
```

---

## Demo Mode

If `best_model.pth` is not found (model not trained yet), both the Streamlit app and Flask API fall back to **demo mode** — returning a random breed result so the UI can be tested without training data.  
A blue banner is shown to indicate demo mode is active.

---

## Notes

- Always verify AI predictions with a veterinarian for official livestock records
- Retake photos in good lighting if confidence is low (< 55%)
- For production deployment use `gunicorn` (Flask) or `streamlit run` behind a reverse proxy
