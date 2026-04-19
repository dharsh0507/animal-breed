import os
import tempfile
from flask import Flask, request, jsonify, render_template_string
from predict import predict

app = Flask(__name__)
MAX_SIZE    = 10 * 1024 * 1024
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".webp"}


def allowed(fn):
    return os.path.splitext(fn.lower())[1] in ALLOWED_EXT


# ── API ───────────────────────────────────────────────────────────────────────
@app.route("/api/v1/predict", methods=["POST"])
def api_predict():
    if "image" not in request.files:
        return jsonify({"status": "error", "message": "No image uploaded"}), 400
    f = request.files["image"]
    if not allowed(f.filename):
        return jsonify({"status": "error", "message": "Unsupported file type"}), 415

    with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
        tmp_path = tmp.name
        f.save(tmp_path)
    try:
        results = predict(tmp_path)
    finally:
        os.unlink(tmp_path)

    top = results[0]
    return jsonify({
        "status":     "success",
        "demo_mode":  top.get("demo", False),
        "action":     "VERIFY" if top["uncertain"] else "CONFIRM",
        "suggestion": {
            "breed":       top["breed"],
            "breed_display": top["breed_display"],
            "species":     top["species"],
            "confidence":  top["confidence"],
            "uncertain":   top["uncertain"],
            "region":      top["region"],
            "color":       top["color"],
            "horns":       top["horns"],
            "purpose":     top["purpose"],
            "avg_milk_kg": top["avg_milk_kg"],
        },
        "alternatives": [
            {k: r[k] for k in ("breed","breed_display","species","confidence","region")}
            for r in results[1:]
        ],
    })


@app.route("/api/v1/breeds", methods=["GET"])
def api_breeds():
    from breeds import ALL_BREEDS, BREED_INFO, get_species, display
    return jsonify([
        {"breed": b, "display": display(b), "species": get_species(b), **BREED_INFO.get(b, {})}
        for b in ALL_BREEDS
    ])


# ── UI ────────────────────────────────────────────────────────────────────────
UI = r"""<!DOCTYPE html>
<html lang="ta">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>பசுமாடு இன அடையாளம் | BPA Breed Identifier</title>
<style>
:root{
  --green:#1b6b3a;--green-dark:#134f2b;--green-light:#e8f5ee;
  --amber:#e67e22;--blue:#1a3c6b;--red:#c0392b;
  --bg:#f0f4f1;--card:#fff;--text:#1a1a1a;--muted:#6b7280;
  --radius:14px;--shadow:0 4px 20px rgba(0,0,0,.08);
}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:'Segoe UI',system-ui,sans-serif;background:var(--bg);color:var(--text);min-height:100vh}

/* ── Header ── */
header{
  background:linear-gradient(135deg,var(--green) 0%,var(--green-dark) 100%);
  color:#fff;padding:0 20px;
  display:flex;align-items:center;justify-content:space-between;
  height:64px;position:sticky;top:0;z-index:100;
  box-shadow:0 2px 12px rgba(0,0,0,.2);
}
.logo{display:flex;align-items:center;gap:10px}
.logo-icon{font-size:1.8rem;line-height:1}
.logo-text h1{font-size:1rem;font-weight:700;letter-spacing:.3px}
.logo-text p{font-size:.72rem;opacity:.8;margin-top:1px}
.header-badge{background:rgba(255,255,255,.15);border:1px solid rgba(255,255,255,.3);
  border-radius:20px;padding:4px 12px;font-size:.72rem;font-weight:600}

/* ── Layout ── */
.page{max-width:520px;margin:0 auto;padding:20px 16px 40px}

/* ── Card ── */
.card{background:var(--card);border-radius:var(--radius);
  box-shadow:var(--shadow);margin-bottom:16px;overflow:hidden}
.card-header{padding:14px 18px;border-bottom:1px solid #f0f0f0;
  display:flex;align-items:center;gap:8px}
.card-header .icon{font-size:1.1rem}
.card-header h2{font-size:.9rem;font-weight:700;color:var(--blue)}
.card-header span{font-size:.78rem;color:var(--muted);margin-left:auto}
.card-body{padding:18px}

/* ── Upload zone ── */
.upload-zone{
  border:2.5px dashed #c8ddd0;border-radius:10px;
  padding:28px 20px;text-align:center;cursor:pointer;
  transition:all .2s;background:#fafcfb;position:relative;
}
.upload-zone:hover,.upload-zone.drag{border-color:var(--green);background:var(--green-light)}
.upload-zone input{display:none}
.upload-zone .uz-icon{font-size:2.8rem;margin-bottom:8px;display:block}
.upload-zone .uz-main{font-size:.95rem;font-weight:700;color:var(--green);margin-bottom:3px}
.upload-zone .uz-sub{font-size:.8rem;color:var(--muted)}
.upload-zone .uz-hint{font-size:.72rem;color:#aaa;margin-top:6px}
#preview-wrap{margin-top:14px;display:none;position:relative}
#preview-wrap img{width:100%;border-radius:8px;max-height:240px;object-fit:cover;display:block}
.preview-remove{position:absolute;top:6px;right:6px;background:rgba(0,0,0,.55);
  color:#fff;border:none;border-radius:50%;width:26px;height:26px;
  font-size:.85rem;cursor:pointer;display:flex;align-items:center;justify-content:center}

/* ── Buttons ── */
.btn{width:100%;padding:14px;border:none;border-radius:10px;
  font-size:1rem;font-weight:700;cursor:pointer;transition:all .2s;
  display:flex;align-items:center;justify-content:center;gap:8px;margin-top:12px}
.btn-primary{background:linear-gradient(135deg,var(--green),var(--green-dark));color:#fff}
.btn-primary:hover:not(:disabled){transform:translateY(-1px);box-shadow:0 6px 18px rgba(27,107,58,.35)}
.btn-primary:disabled{background:#c5d5c9;cursor:not-allowed;transform:none;box-shadow:none}
.btn-outline{background:#fff;color:var(--green);border:2px solid var(--green);margin-top:8px}
.btn-outline:hover{background:var(--green-light)}

/* ── Spinner ── */
.spinner-wrap{display:none;text-align:center;padding:32px}
.spinner{width:44px;height:44px;border:4px solid #e0ece4;
  border-top-color:var(--green);border-radius:50%;
  animation:spin .7s linear infinite;margin:0 auto 12px}
@keyframes spin{to{transform:rotate(360deg)}}
.spinner-wrap p{font-size:.85rem;color:var(--muted)}

/* ── Result card ── */
#result-card{display:none}
.result-top{padding:20px 18px 0}
.breed-row{display:flex;align-items:flex-start;justify-content:space-between;gap:8px}
.breed-name{font-size:1.6rem;font-weight:800;color:var(--green);line-height:1.1}
.breed-tamil{font-size:.82rem;color:var(--muted);margin-top:3px}
.species-pill{
  display:inline-flex;align-items:center;gap:4px;
  padding:5px 12px;border-radius:20px;font-size:.78rem;font-weight:700;
  white-space:nowrap;flex-shrink:0;margin-top:4px
}
.pill-cattle {background:#fff8e1;color:#b45309}
.pill-buffalo{background:#e0f2fe;color:#0369a1}

/* Confidence bar */
.conf-section{padding:14px 18px 0}
.conf-label{display:flex;justify-content:space-between;
  font-size:.78rem;color:var(--muted);margin-bottom:6px}
.conf-label strong{color:var(--text);font-size:.9rem}
.conf-track{background:#e9ecef;border-radius:6px;height:12px;overflow:hidden}
.conf-fill{height:100%;border-radius:6px;transition:width .6s cubic-bezier(.4,0,.2,1)}
.conf-fill.high{background:linear-gradient(90deg,#27ae60,#2ecc71)}
.conf-fill.mid {background:linear-gradient(90deg,#f39c12,#f1c40f)}
.conf-fill.low {background:linear-gradient(90deg,var(--amber),#e74c3c)}

/* Warn / demo banners */
.banner{border-radius:8px;padding:10px 14px;font-size:.82rem;margin:12px 18px 0;display:flex;gap:8px;align-items:flex-start}
.banner-warn{background:#fff8e1;border:1px solid #fcd34d;color:#92400e}
.banner-demo{background:#eff6ff;border:1px solid #93c5fd;color:#1e40af}
.banner-icon{font-size:1rem;flex-shrink:0;margin-top:1px}

/* Info grid */
.info-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:14px 18px}
.info-tile{background:#f8faf9;border-radius:8px;padding:10px 12px}
.info-tile .lbl{font-size:.68rem;color:var(--muted);text-transform:uppercase;letter-spacing:.5px}
.info-tile .val{font-size:.88rem;font-weight:700;margin-top:3px;color:var(--text)}

/* Alternatives */
.alt-section{padding:0 18px 18px}
.alt-title{font-size:.78rem;font-weight:700;color:var(--muted);
  text-transform:uppercase;letter-spacing:.5px;margin-bottom:10px}
.alt-item{display:flex;align-items:center;gap:10px;
  padding:9px 0;border-bottom:1px solid #f3f4f6}
.alt-item:last-child{border-bottom:none}
.alt-rank{width:22px;height:22px;border-radius:50%;background:var(--green-light);
  color:var(--green);font-size:.72rem;font-weight:800;
  display:flex;align-items:center;justify-content:center;flex-shrink:0}
.alt-info{flex:1}
.alt-breed{font-size:.88rem;font-weight:700}
.alt-meta{font-size:.72rem;color:var(--muted);margin-top:1px}
.alt-conf{font-size:.82rem;font-weight:700;color:var(--muted)}
.alt-bar{height:4px;background:#e9ecef;border-radius:2px;margin-top:4px}
.alt-bar-fill{height:100%;border-radius:2px;background:var(--green);opacity:.5}

/* Error */
.error-box{background:#fef2f2;border:1px solid #fca5a5;border-radius:8px;
  padding:12px 16px;color:var(--red);font-size:.88rem;display:none;margin-bottom:12px}

/* Breed list */
.breed-list-grid{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:14px 18px}
.breed-chip{background:#f8faf9;border-radius:8px;padding:8px 10px;cursor:pointer;
  border:1.5px solid transparent;transition:all .15s}
.breed-chip:hover{border-color:var(--green);background:var(--green-light)}
.breed-chip .bc-name{font-size:.82rem;font-weight:700}
.breed-chip .bc-meta{font-size:.7rem;color:var(--muted);margin-top:2px}
.bc-cattle {border-left:3px solid #f59e0b}
.bc-buffalo{border-left:3px solid #0ea5e9}

/* Tabs */
.tabs{display:flex;gap:0;border-bottom:2px solid #e9ecef;padding:0 18px;margin-bottom:0}
.tab{padding:10px 16px;font-size:.82rem;font-weight:600;color:var(--muted);
  cursor:pointer;border-bottom:2.5px solid transparent;margin-bottom:-2px;transition:all .15s}
.tab.active{color:var(--green);border-bottom-color:var(--green)}
.tab-panel{display:none}
.tab-panel.active{display:block}

/* Footer */
footer{text-align:center;font-size:.72rem;color:#aaa;padding:20px 0 8px}
footer a{color:var(--green);text-decoration:none}

@media(max-width:400px){
  .breed-name{font-size:1.3rem}
  .info-grid,.breed-list-grid{grid-template-columns:1fr}
}
</style>
</head>
<body>

<header>
  <div class="logo">
    <span class="logo-icon">🐄</span>
    <div class="logo-text">
      <h1>Pashudhan Breed Identifier</h1>
      <p>பசுமாடு இன அடையாளம் | Bharat Pashudhan App</p>
    </div>
  </div>
  <span class="header-badge">47 Breeds</span>
</header>

<div class="page">

  <!-- Upload card -->
  <div class="card">
    <div class="card-header">
      <span class="icon">📷</span>
      <h2>Upload Animal Photo</h2>
      <span>படம் பதிவேற்றவும்</span>
    </div>
    <div class="card-body">
      <div class="upload-zone" id="dropZone" onclick="document.getElementById('imgInput').click()">
        <input type="file" id="imgInput" accept="image/*" capture="environment">
        <span class="uz-icon">📸</span>
        <div class="uz-main">Tap to capture or upload</div>
        <div class="uz-sub">படம் எடுக்கவும் அல்லது பதிவேற்றவும்</div>
        <div class="uz-hint">JPG · PNG · WEBP &nbsp;·&nbsp; Max 10 MB</div>
      </div>
      <div id="preview-wrap">
        <img id="preview" alt="preview">
        <button class="preview-remove" onclick="clearImage()" title="Remove">✕</button>
      </div>
      <div class="error-box" id="errorBox"></div>
      <button class="btn btn-primary" id="submitBtn" disabled onclick="submitImage()">
        <span>🔍</span> Identify Breed &nbsp;|&nbsp; இனம் அடையாளம் காண்க
      </button>
    </div>
  </div>

  <!-- Spinner -->
  <div class="spinner-wrap" id="spinnerWrap">
    <div class="spinner"></div>
    <p>Analysing image… &nbsp;|&nbsp; படம் பகுப்பாய்வு செய்கிறது…</p>
  </div>

  <!-- Result card -->
  <div class="card" id="result-card">
    <div class="card-header">
      <span class="icon">✅</span>
      <h2>Breed Identified</h2>
      <span id="actionBadge"></span>
    </div>

    <div class="result-top">
      <div class="breed-row">
        <div>
          <div class="breed-name" id="breedName"></div>
          <div class="breed-tamil" id="breedRegion"></div>
        </div>
        <span class="species-pill" id="speciesPill"></span>
      </div>
    </div>

    <div class="conf-section">
      <div class="conf-label">
        <span>Confidence &nbsp;|&nbsp; நம்பகத்தன்மை</span>
        <strong id="confPct"></strong>
      </div>
      <div class="conf-track"><div class="conf-fill" id="confFill"></div></div>
    </div>

    <div id="demoBanner" class="banner banner-demo" style="display:none">
      <span class="banner-icon">ℹ️</span>
      <div><b>Demo Mode</b> — No trained model found. Run <code>python train.py</code> to enable real predictions.<br>
      <small>டெமோ பயன்முறை — பயிற்சி மாதிரி இல்லை.</small></div>
    </div>
    <div id="warnBanner" class="banner banner-warn" style="display:none">
      <span class="banner-icon">⚠️</span>
      <div><b>Low Confidence</b> — Please verify manually or retake in better lighting.<br>
      <small>நம்பகத்தன்மை குறைவு — சிறந்த வெளிச்சத்தில் மீண்டும் படம் எடுக்கவும்.</small></div>
    </div>

    <div class="info-grid" id="infoGrid"></div>

    <div class="alt-section">
      <div class="alt-title">Other Possibilities &nbsp;|&nbsp; பிற வாய்ப்புகள்</div>
      <div id="altList"></div>
    </div>

    <div class="card-body" style="padding-top:0">
      <button class="btn btn-outline" onclick="clearImage()">
        📷 &nbsp;Identify Another &nbsp;|&nbsp; மற்றொரு படம்
      </button>
    </div>
  </div>

  <!-- Breed knowledge base -->
  <div class="card">
    <div class="card-header">
      <span class="icon">📚</span>
      <h2>Breed Knowledge Base</h2>
      <span>இன தரவுத்தளம்</span>
    </div>
    <div class="tabs">
      <div class="tab active" onclick="switchTab('cattle')">🐂 Cattle (38)</div>
      <div class="tab" onclick="switchTab('buffalo')">🐃 Buffalo (9)</div>
    </div>
    <div class="tab-panel active" id="tab-cattle">
      <div class="breed-list-grid" id="cattleGrid"></div>
    </div>
    <div class="tab-panel" id="tab-buffalo">
      <div class="breed-list-grid" id="buffaloGrid"></div>
    </div>
  </div>

</div>

<footer>
  AI உதவி கருவி &nbsp;·&nbsp; AI-assisted tool &nbsp;·&nbsp;
  Always verify with a veterinarian for official records &nbsp;·&nbsp;
  <a href="/api/v1/breeds">API</a>
</footer>

<script>
const imgInput  = document.getElementById('imgInput');
const preview   = document.getElementById('preview');
const previewW  = document.getElementById('preview-wrap');
const submitBtn = document.getElementById('submitBtn');
const dropZone  = document.getElementById('dropZone');

// Drag-and-drop
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('drag'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('drag'));
dropZone.addEventListener('drop', e => {
  e.preventDefault(); dropZone.classList.remove('drag');
  const f = e.dataTransfer.files[0];
  if (f) setFile(f);
});

imgInput.addEventListener('change', () => { if (imgInput.files[0]) setFile(imgInput.files[0]); });

function setFile(file) {
  preview.src = URL.createObjectURL(file);
  previewW.style.display = 'block';
  submitBtn.disabled = false;
  hide('result-card'); hide('errorBox');
}

function clearImage() {
  imgInput.value = '';
  preview.src = '';
  previewW.style.display = 'none';
  submitBtn.disabled = true;
  hide('result-card'); hide('errorBox');
}

async function submitImage() {
  const file = imgInput.files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append('image', file);
  submitBtn.disabled = true;
  show('spinnerWrap'); hide('result-card'); hide('errorBox');
  try {
    const res  = await fetch('/api/v1/predict', { method: 'POST', body: fd });
    const data = await res.json();
    if (data.status !== 'success') throw new Error(data.message || 'Prediction failed');
    renderResult(data);
  } catch(e) {
    const eb = document.getElementById('errorBox');
    eb.textContent = '❌ ' + e.message;
    eb.style.display = 'block';
  } finally {
    hide('spinnerWrap');
    submitBtn.disabled = false;
  }
}

function renderResult(data) {
  const s = data.suggestion;

  document.getElementById('breedName').textContent = s.breed_display;
  document.getElementById('breedRegion').textContent = '📍 ' + s.region;

  const pill = document.getElementById('speciesPill');
  pill.textContent = (s.species === 'Buffalo' ? '🐃 ' : '🐂 ') + s.species;
  pill.className = 'species-pill ' + (s.species === 'Buffalo' ? 'pill-buffalo' : 'pill-cattle');

  const pct  = s.confidence;
  const fill = document.getElementById('confFill');
  fill.style.width = pct + '%';
  fill.className   = 'conf-fill ' + (pct >= 70 ? 'high' : pct >= 55 ? 'mid' : 'low');
  document.getElementById('confPct').textContent = pct.toFixed(1) + '%';

  const badge = document.getElementById('actionBadge');
  badge.textContent = data.action;
  badge.style.cssText = data.action === 'CONFIRM'
    ? 'color:#166534;background:#dcfce7;padding:3px 10px;border-radius:12px;font-size:.75rem;font-weight:700'
    : 'color:#92400e;background:#fef3c7;padding:3px 10px;border-radius:12px;font-size:.75rem;font-weight:700';

  document.getElementById('demoBanner').style.display = data.demo_mode ? 'flex' : 'none';
  document.getElementById('warnBanner').style.display = s.uncertain && !data.demo_mode ? 'flex' : 'none';

  document.getElementById('infoGrid').innerHTML = [
    ['🎨 Color / நிறம்',       s.color       || '—'],
    ['🦌 Horns / கொம்பு',      s.horns       || '—'],
    ['🎯 Purpose / நோக்கம்',   s.purpose     || '—'],
    ['🥛 Avg Milk / சராசரி பால்', s.avg_milk_kg ? s.avg_milk_kg + ' kg/yr' : '—'],
  ].map(([l,v]) => `
    <div class="info-tile">
      <div class="lbl">${l}</div>
      <div class="val">${v}</div>
    </div>`).join('');

  document.getElementById('altList').innerHTML = data.alternatives.map((a, i) => `
    <div class="alt-item">
      <div class="alt-rank">${i + 2}</div>
      <div class="alt-info">
        <div class="alt-breed">${a.breed_display}</div>
        <div class="alt-meta">${a.species} &nbsp;·&nbsp; 📍 ${a.region}</div>
        <div class="alt-bar"><div class="alt-bar-fill" style="width:${a.confidence}%"></div></div>
      </div>
      <div class="alt-conf">${a.confidence.toFixed(1)}%</div>
    </div>`).join('');

  show('result-card');
  document.getElementById('result-card').scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ── Breed knowledge base ──────────────────────────────────────────────────────
async function loadBreeds() {
  try {
    const breeds = await fetch('/api/v1/breeds').then(r => r.json());
    const cattle  = breeds.filter(b => b.species === 'Cattle');
    const buffalo = breeds.filter(b => b.species === 'Buffalo');
    document.getElementById('cattleGrid').innerHTML  = cattle.map(breedChip).join('');
    document.getElementById('buffaloGrid').innerHTML = buffalo.map(breedChip).join('');
  } catch(e) { /* silent */ }
}

function breedChip(b) {
  return `<div class="breed-chip bc-${b.species.toLowerCase()}">
    <div class="bc-name">${b.display}</div>
    <div class="bc-meta">📍 ${b.region || '—'} &nbsp;·&nbsp; ${b.purpose || '—'}</div>
  </div>`;
}

function switchTab(type) {
  document.querySelectorAll('.tab').forEach((t,i) => t.classList.toggle('active', i === (type==='cattle'?0:1)));
  document.getElementById('tab-cattle').classList.toggle('active', type === 'cattle');
  document.getElementById('tab-buffalo').classList.toggle('active', type === 'buffalo');
}

function show(id){ document.getElementById(id).style.display = 'block'; }
function hide(id){ document.getElementById(id).style.display = 'none';  }

loadBreeds();
</script>
</body>
</html>"""


@app.route("/")
def ui():
    return render_template_string(UI)


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=5000)
