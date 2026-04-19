"""
streamlit_app.py — Pashudhan Breed Identifier (Streamlit UI)
Run: streamlit run streamlit_app.py
"""
import io, time, tempfile, os, textwrap
from datetime import datetime

import streamlit as st
from PIL import Image, ImageDraw, ImageOps

st.set_page_config(page_title="Pashudhan Breed Identifier", page_icon="🐄", layout="centered")

# ── Animated CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* Animated gradient header */
.app-header {
  background: linear-gradient(270deg, #1b6b3a, #2ecc71, #134f2b, #27ae60);
  background-size: 600% 600%;
  animation: gradientShift 8s ease infinite;
  border-radius: 16px; padding: 28px 24px 20px; margin-bottom: 24px;
  text-align: center; color: white;
  box-shadow: 0 8px 32px rgba(27,107,58,.35);
}
@keyframes gradientShift {
  0%{background-position:0% 50%} 50%{background-position:100% 50%} 100%{background-position:0% 50%}
}
.app-header h1 { font-size: 2rem; font-weight: 800; margin: 0; letter-spacing: -.5px; }
.app-header p  { font-size: .88rem; opacity: .85; margin: 6px 0 0; }

/* Upload zone */
.upload-hint {
  border: 2.5px dashed #a7d9b8; border-radius: 14px;
  padding: 22px; text-align: center; background: #f0faf4;
  animation: borderPulse 3s ease-in-out infinite;
  margin-bottom: 12px;
}
@keyframes borderPulse {
  0%,100%{ border-color:#a7d9b8; box-shadow:none }
  50%{ border-color:#1b6b3a; box-shadow:0 0 12px rgba(27,107,58,.2) }
}
.upload-hint p { color:#1b6b3a; font-weight:700; margin:0; font-size:.95rem }
.upload-hint small { color:#6b7280; font-size:.78rem }

/* File info card */
.file-card {
  background: white; border-radius: 12px; padding: 14px 16px;
  border: 1px solid #e5f0ea;
  box-shadow: 0 2px 12px rgba(27,107,58,.08);
  animation: fadeSlideIn .4s ease;
}
@keyframes fadeSlideIn {
  from { opacity:0; transform:translateY(12px) }
  to   { opacity:1; transform:translateY(0) }
}

/* Step progress */
.steps-wrap {
  background: white; border-radius: 14px; padding: 20px 24px;
  box-shadow: 0 4px 20px rgba(0,0,0,.07);
  animation: fadeSlideIn .3s ease;
}
.step-row { display:flex; align-items:center; gap:12px; padding:8px 0; }
.step-dot {
  width:32px; height:32px; border-radius:50%; flex-shrink:0;
  display:flex; align-items:center; justify-content:center;
  font-size:.85rem; font-weight:700;
}
.step-dot.done    { background:#dcfce7; color:#166534; }
.step-dot.active  { background:#1b6b3a; color:white; animation:dotPulse 1s ease infinite; }
.step-dot.pending { background:#f3f4f6; color:#9ca3af; }
@keyframes dotPulse {
  0%,100%{ box-shadow:0 0 0 0 rgba(27,107,58,.4) }
  50%{ box-shadow:0 0 0 8px rgba(27,107,58,0) }
}
.step-label.done    { color:#166534; font-weight:600; font-size:.9rem; }
.step-label.active  { color:#1b6b3a; font-weight:700; font-size:.9rem; }
.step-label.pending { color:#9ca3af; font-size:.9rem; }

/* Result card */
.result-card {
  background: white; border-radius: 16px; padding: 24px;
  box-shadow: 0 8px 32px rgba(27,107,58,.12);
  border: 1px solid #e5f0ea;
  animation: fadeSlideIn .5s ease;
}
.breed-title { font-size:2rem; font-weight:800; color:#1b6b3a; margin:0; line-height:1.1; }
.species-pill {
  display:inline-block; padding:5px 14px; border-radius:20px;
  font-size:.8rem; font-weight:700; margin-top:8px;
}
.cattle-pill  { background:#fff8e1; color:#b45309; }
.buffalo-pill { background:#e0f2fe; color:#0369a1; }

/* Animated confidence bar */
.conf-track {
  background:#e9ecef; border-radius:8px; height:14px;
  overflow:hidden; margin:8px 0 4px;
}
.conf-fill {
  height:100%; border-radius:8px;
  animation: growBar .8s cubic-bezier(.4,0,.2,1) forwards;
  transform-origin: left;
}
@keyframes growBar { from{width:0%} }
.conf-fill.high { background: linear-gradient(90deg,#27ae60,#2ecc71); }
.conf-fill.mid  { background: linear-gradient(90deg,#f39c12,#f1c40f); }
.conf-fill.low  { background: linear-gradient(90deg,#e67e22,#e74c3c); }

/* Action badge */
.action-badge {
  display:inline-block; padding:6px 16px; border-radius:20px;
  font-size:.8rem; font-weight:800; letter-spacing:.5px;
  animation: badgePop .4s cubic-bezier(.34,1.56,.64,1);
}
@keyframes badgePop { from{transform:scale(0)} to{transform:scale(1)} }
.badge-confirm { background:#dcfce7; color:#166534; }
.badge-verify  { background:#fef3c7; color:#92400e; }

/* Info tiles */
.tile-grid { display:grid; grid-template-columns:1fr 1fr; gap:10px; margin:16px 0; }
.info-tile {
  background:#f8faf9; border-radius:10px; padding:12px 14px;
  border:1px solid #e5f0ea;
  transition: transform .2s, box-shadow .2s;
  animation: fadeSlideIn .5s ease;
}
.info-tile:hover { transform:translateY(-2px); box-shadow:0 4px 16px rgba(27,107,58,.12); }
.tile-label { font-size:.68rem; color:#6b7280; text-transform:uppercase; letter-spacing:.5px; }
.tile-val   { font-size:.92rem; font-weight:700; color:#1a1a1a; margin-top:3px; }

/* Alt item */
.alt-item {
  display:flex; align-items:center; gap:12px;
  padding:10px 0; border-bottom:1px solid #f3f4f6;
  animation: fadeSlideIn .4s ease;
}
.alt-rank {
  width:26px; height:26px; border-radius:50%;
  background:#f0faf4; color:#1b6b3a;
  font-size:.75rem; font-weight:800;
  display:flex; align-items:center; justify-content:center; flex-shrink:0;
}
.alt-bar-track { background:#e9ecef; border-radius:4px; height:5px; margin-top:5px; }
.alt-bar-fill  { height:100%; border-radius:4px; background:#1b6b3a; opacity:.45; }

/* Banners */
.warn-banner {
  background:#fff8e1; border:1px solid #fcd34d; border-radius:10px;
  padding:12px 16px; color:#92400e; font-size:.85rem; margin:12px 0;
  animation: fadeSlideIn .4s ease;
}
.demo-banner {
  background:#eff6ff; border:1px solid #93c5fd; border-radius:10px;
  padding:12px 16px; color:#1e40af; font-size:.85rem; margin:12px 0;
}

/* Download section */
.dl-section {
  background: linear-gradient(135deg,#f0faf4,#e8f5ee);
  border-radius:14px; padding:20px; margin-top:16px;
  border:1px solid #c8ddd0;
}
</style>
""", unsafe_allow_html=True)

# ── Animated Header ───────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
  <h1>🐄 Pashudhan Breed Identifier</h1>
  <p>AI-powered breed recognition &nbsp;·&nbsp; Bharat Pashudhan App &nbsp;·&nbsp; பசுமாடு இன அடையாளம்</p>
</div>
""", unsafe_allow_html=True)

ALLOWED_TYPES = ["jpg", "jpeg", "png", "webp"]
MAX_MB = 10

# ── 1. SMART INPUT ────────────────────────────────────────────────────────────
st.markdown("""
<div class="upload-hint">
  <p>📸 Upload Animal Photo</p>
  <small>JPG · PNG · WEBP &nbsp;·&nbsp; Max 10 MB &nbsp;·&nbsp; படம் பதிவேற்றவும்</small>
</div>
""", unsafe_allow_html=True)

uploaded = st.file_uploader("Upload image", type=ALLOWED_TYPES, label_visibility="collapsed")

if uploaded:
    size_mb = uploaded.size / (1024 * 1024)
    if size_mb > MAX_MB:
        st.error(f"❌ File too large ({size_mb:.1f} MB). Please upload under {MAX_MB} MB.")
        st.stop()

    img = Image.open(uploaded).convert("RGB")
    w, h = img.size

    col1, col2 = st.columns([2, 1])
    with col1:
        st.image(img, caption="📸 Preview", use_column_width=True)
    with col2:
        st.markdown(f"""
<div class="file-card">
  <div style="font-weight:700;color:#1b6b3a;margin-bottom:8px">📄 File Info</div>
  <div style="font-size:.82rem;color:#374151;line-height:1.9">
    <b>Name:</b> {uploaded.name}<br>
    <b>Size:</b> {size_mb:.2f} MB<br>
    <b>Dims:</b> {w} × {h} px<br>
    <b>Type:</b> {uploaded.type or "image"}
  </div>
</div>
""", unsafe_allow_html=True)

    identify = st.button("🔍 Identify Breed  |  இனம் அடையாளம் காண்க", type="primary", use_container_width=True)

    # ── 2. ANIMATED STEP PROGRESS ─────────────────────────────────────────────
    if identify:
        STEPS = [
            ("⬆️", "Uploading image…"),
            ("🔬", "Processing & validating…"),
            ("🧠", "Running AI model…"),
            ("✅", "Result ready!"),
        ]
        step_area = st.empty()
        results, demo_mode, err = None, False, None

        def render_steps(current_idx):
            rows = ""
            for i, (icon, label) in enumerate(STEPS):
                if i < current_idx:
                    state = "done";    dot_icon = "✓"
                elif i == current_idx:
                    state = "active";  dot_icon = icon
                else:
                    state = "pending"; dot_icon = str(i + 1)
                rows += f"""
                <div class="step-row">
                  <div class="step-dot {state}">{dot_icon}</div>
                  <div class="step-label {state}">{label}</div>
                </div>"""
            step_area.markdown(f'<div class="steps-wrap">{rows}</div>', unsafe_allow_html=True)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp:
            img.save(tmp, format="JPEG")
            tmp_path = tmp.name

        try:
            for i in range(len(STEPS)):
                render_steps(i)
                time.sleep(0.5)
                if i == 2:
                    try:
                        from predict import predict as run_predict
                        results = run_predict(tmp_path)
                    except FileNotFoundError:
                        from breeds import ALL_BREEDS, BREED_INFO, get_species, display
                        import random
                        demo_mode = True
                        breed = random.choice(ALL_BREEDS)
                        info  = BREED_INFO.get(breed, {})
                        conf  = round(random.uniform(45, 95), 2)
                        results = [{
                            "breed": breed, "breed_display": display(breed),
                            "species": get_species(breed), "confidence": conf,
                            "uncertain": conf < 55, "demo": True,
                            **{k: info.get(k, "N/A") for k in ("region","color","horns","purpose","avg_milk_kg")},
                        }]
                        for ab in random.sample([b for b in ALL_BREEDS if b != breed], 2):
                            ai = BREED_INFO.get(ab, {})
                            results.append({
                                "breed": ab, "breed_display": display(ab),
                                "species": get_species(ab),
                                "confidence": round(random.uniform(2, 20), 2),
                                "uncertain": True, "demo": True,
                                **{k: ai.get(k, "N/A") for k in ("region","color","horns","purpose","avg_milk_kg")},
                            })
                    except Exception as e:
                        err = str(e)
            render_steps(len(STEPS))
            time.sleep(0.3)
        finally:
            os.unlink(tmp_path)

        step_area.empty()

        if err:
            st.error(f"❌ Prediction failed: {err}")
            st.stop()

        # ── 3. RESULT DASHBOARD ───────────────────────────────────────────────
        top  = results[0]
        conf = top["confidence"]
        action = "CONFIRM" if not top["uncertain"] else "VERIFY"
        conf_cls = "high" if conf >= 70 else ("mid" if conf >= 55 else "low")
        species_pill_cls = "buffalo-pill" if top["species"] == "Buffalo" else "cattle-pill"
        species_icon     = "🐃" if top["species"] == "Buffalo" else "🐂"
        badge_cls        = "badge-confirm" if action == "CONFIRM" else "badge-verify"

        tiles = [
            ("🎨 Color",    top["color"]),
            ("🦌 Horns",    top["horns"]),
            ("📍 Region",   top["region"]),
            ("🎯 Purpose",  top["purpose"]),
            ("🥛 Avg Milk", f"{top['avg_milk_kg']} kg/yr" if top["avg_milk_kg"] != "N/A" else "N/A"),
        ]

        tile_html = "".join(
            f'<div class="info-tile"><div class="tile-label">{l}</div><div class="tile-val">{v}</div></div>'
            for l, v in tiles
        )

        alt_html = ""
        for i, alt in enumerate(results[1:], 2):
            alt_html += f"""
            <div class="alt-item">
              <div class="alt-rank">#{i}</div>
              <div style="flex:1">
                <div style="font-weight:700;font-size:.88rem">{alt["breed_display"]}</div>
                <div style="font-size:.72rem;color:#6b7280">{alt["species"]} &nbsp;·&nbsp; 📍 {alt["region"]}</div>
                <div class="alt-bar-track"><div class="alt-bar-fill" style="width:{alt['confidence']}%"></div></div>
              </div>
              <div style="font-weight:700;font-size:.85rem;color:#6b7280">{alt["confidence"]:.1f}%</div>
            </div>"""

        demo_html = '<div class="demo-banner">ℹ️ <b>Demo Mode</b> — No trained model found. Run <code>python train.py</code> to enable real predictions.</div>' if demo_mode else ""
        warn_html = '<div class="warn-banner">⚠️ <b>Low Confidence</b> — Please retake in better lighting or verify manually.<br><small>நம்பகத்தன்மை குறைவு — மீண்டும் படம் எடுக்கவும்.</small></div>' if top["uncertain"] and not demo_mode else ""

        st.markdown('<div class="result-card">', unsafe_allow_html=True)
        if demo_html:
            st.markdown(demo_html, unsafe_allow_html=True)
        st.markdown(f'<div style="display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:8px"><div><div class="breed-title">{top["breed_display"]}</div><span class="species-pill {species_pill_cls}">{species_icon} {top["species"]}</span></div><span class="action-badge {badge_cls}">{action}</span></div>', unsafe_allow_html=True)
        st.markdown(f'<div style="margin-top:16px"><div style="display:flex;justify-content:space-between;font-size:.82rem;color:#6b7280;margin-bottom:4px"><span>Confidence &nbsp;|&nbsp; நம்பகத்தன்மை</span><b style="color:#1a1a1a">{conf:.1f}%</b></div><div class="conf-track"><div class="conf-fill {conf_cls}" style="width:{conf}%"></div></div></div>', unsafe_allow_html=True)
        if warn_html:
            st.markdown(warn_html, unsafe_allow_html=True)
        st.markdown('<div class="tile-grid">' + tile_html + '</div>', unsafe_allow_html=True)
        st.markdown('<div style="font-size:.78rem;font-weight:700;color:#6b7280;text-transform:uppercase;letter-spacing:.5px;margin-bottom:8px">Other Possibilities &nbsp;|&nbsp; பிற வாய்ப்புகள்</div>', unsafe_allow_html=True)
        st.markdown(alt_html, unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

        # ── 4. DOWNLOAD REPORT (with photo) ──────────────────────────────────
        st.markdown('<div class="dl-section">', unsafe_allow_html=True)
        st.markdown("### 📥 Download Report")

        # ── Build image report with uploaded photo ────────────────────────────
        REPORT_W = 700
        PHOTO_H  = 220
        INFO_H   = 420
        TOTAL_H  = 80 + PHOTO_H + INFO_H

        canvas = Image.new("RGB", (REPORT_W, TOTAL_H), "#f0f4f1")
        draw   = ImageDraw.Draw(canvas)

        # Header bar
        draw.rectangle([0, 0, REPORT_W, 80], fill="#1b6b3a")
        draw.text((20, 16), "Pashudhan Breed Identifier", fill="white")
        draw.text((20, 46), f"Breed Report  ·  {datetime.now().strftime('%Y-%m-%d %H:%M')}  ·  {uploaded.name}", fill="#a7d9b8")

        # Uploaded photo (resized, fitted)
        photo = img.copy()
        photo = ImageOps.fit(photo, (REPORT_W, PHOTO_H), Image.LANCZOS)
        canvas.paste(photo, (0, 80))

        # Semi-transparent overlay strip on photo for breed name
        overlay = Image.new("RGBA", (REPORT_W, 56), (0, 0, 0, 140))
        canvas.paste(Image.new("RGB", (REPORT_W, 56), "#000000"), (0, 80 + PHOTO_H - 56),
                     mask=overlay.split()[3])
        draw.text((16, 80 + PHOTO_H - 46), top["breed_display"], fill="white")
        draw.text((16, 80 + PHOTO_H - 24), f"{top['species']}  ·  {conf:.1f}% confidence  ·  {action}", fill="#a7d9b8")

        # Info section background
        info_y = 80 + PHOTO_H
        draw.rectangle([0, info_y, REPORT_W, TOTAL_H], fill="white")

        # Confidence bar
        by = info_y + 20
        draw.text((20, by), f"Confidence: {conf:.1f}%", fill="#6b7280")
        bx, bw, bh = 20, REPORT_W - 40, 14
        draw.rectangle([bx, by + 20, bx + bw, by + 20 + bh], fill="#e9ecef")
        fill_col = "#27ae60" if conf >= 70 else ("#f39c12" if conf >= 55 else "#e74c3c")
        draw.rectangle([bx, by + 20, bx + int(bw * conf / 100), by + 20 + bh], fill=fill_col)

        # Info tiles (2-column grid)
        ty = by + 52
        col_w = (REPORT_W - 60) // 2
        for idx, (label, val) in enumerate(tiles):
            tx = 20 + (idx % 2) * (col_w + 20)
            if idx % 2 == 0 and idx > 0:
                ty += 52
            draw.rectangle([tx, ty, tx + col_w, ty + 44], fill="#f8faf9", outline="#e5f0ea")
            draw.text((tx + 10, ty + 6),  label, fill="#6b7280")
            draw.text((tx + 10, ty + 24), str(val), fill="#1a1a1a")
        ty += 60

        # Alternatives
        draw.text((20, ty), "Other Possibilities:", fill="#6b7280")
        ty += 22
        for i, alt in enumerate(results[1:], 2):
            draw.text((20, ty), f"#{i}  {alt['breed_display']}  —  {alt['species']}  {alt['confidence']:.1f}%", fill="#374151")
            ty += 22

        # Footer
        draw.rectangle([0, TOTAL_H - 28, REPORT_W, TOTAL_H], fill="#1b6b3a")
        draw.text((20, TOTAL_H - 20), "Always verify with a veterinarian for official records.  |  Bharat Pashudhan App", fill="#a7d9b8")

        buf = io.BytesIO()
        canvas.save(buf, format="PNG")
        buf.seek(0)

        # TXT report
        report_txt = textwrap.dedent(f"""
        PASHUDHAN BREED IDENTIFICATION REPORT
        ======================================
        Generated : {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
        File      : {uploaded.name}
        Mode      : {"Demo (no model)" if demo_mode else "AI Model"}

        TOP RESULT
        ----------
        Breed     : {top["breed_display"]}
        Species   : {top["species"]}
        Confidence: {conf:.1f}%
        Action    : {action}
        Region    : {top["region"]}
        Color     : {top["color"]}
        Horns     : {top["horns"]}
        Purpose   : {top["purpose"]}
        Avg Milk  : {top["avg_milk_kg"]} kg/yr

        ALTERNATIVES
        ------------
        """).lstrip()
        for i, alt in enumerate(results[1:], 2):
            report_txt += f"  #{i}  {alt['breed_display']:22s} {alt['species']:8s}  {alt['confidence']:.1f}%\n"
        report_txt += "\nNote: Always verify with a veterinarian for official records.\n"

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        c1, c2 = st.columns(2)
        with c1:
            st.download_button("📄 Download TXT Report", report_txt.encode(),
                               file_name=f"breed_report_{ts}.txt", mime="text/plain",
                               use_container_width=True)
        with c2:
            st.download_button("🖼️ Download Image Report", buf,
                               file_name=f"breed_report_{ts}.png", mime="image/png",
                               use_container_width=True)

        st.markdown('</div>', unsafe_allow_html=True)

else:
    st.markdown("""
<div style="text-align:center;padding:40px 20px;color:#6b7280">
  <div style="font-size:3rem;margin-bottom:12px">🐄</div>
  <div style="font-size:1rem;font-weight:600">Upload a photo to identify the breed</div>
  <div style="font-size:.82rem;margin-top:6px">படம் பதிவேற்றி இனம் அடையாளம் காணுங்கள்</div>
</div>
""", unsafe_allow_html=True)
