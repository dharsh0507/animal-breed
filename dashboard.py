"""
dashboard.py — Admin Analytics Dashboard
Shows breed distribution, mismatch rates, region-wise stats, sync status.
Run separately on port 5001: python dashboard.py
"""
from flask import Flask, render_template_string, jsonify
from database import get_stats, get_animals

dash = Flask(__name__)

DASH_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>BPA Admin Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Segoe UI', sans-serif; background: #f4f6f9; color: #222; }
  header { background: #1a3c6b; color: white; padding: 18px 28px; display: flex; align-items: center; gap: 12px; }
  header h1 { font-size: 1.2rem; }
  header span { font-size: 0.85rem; opacity: 0.75; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px,1fr)); gap: 16px; padding: 24px; }
  .stat { background: white; border-radius: 10px; padding: 20px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }
  .stat .val { font-size: 2rem; font-weight: 700; color: #1a3c6b; }
  .stat .lbl { font-size: 0.8rem; color: #666; margin-top: 4px; }
  .charts { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; padding: 0 24px 24px; }
  .chart-card { background: white; border-radius: 10px; padding: 20px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }
  .chart-card h3 { font-size: 0.95rem; color: #444; margin-bottom: 14px; }
  .table-wrap { padding: 0 24px 24px; }
  table { width: 100%; background: white; border-radius: 10px; border-collapse: collapse;
          box-shadow: 0 1px 4px rgba(0,0,0,.08); overflow: hidden; }
  th { background: #1a3c6b; color: white; padding: 10px 14px; text-align: left; font-size: 0.85rem; }
  td { padding: 9px 14px; font-size: 0.85rem; border-bottom: 1px solid #f0f0f0; }
  tr:last-child td { border-bottom: none; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 0.75rem; font-weight: 600; }
  .match    { background: #d4edda; color: #155724; }
  .mismatch { background: #f8d7da; color: #721c24; }
  @media(max-width:600px){ .charts { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<header>
  <div>
    <h1>🐄 BPA Breed Intelligence Dashboard</h1>
    <span>Bharat Pashudhan App — Admin Analytics | Tamil Nadu & Pan India</span>
  </div>
</header>

<div class="grid" id="statsGrid">
  <div class="stat"><div class="val" id="sTotal">—</div><div class="lbl">Total Animals Registered</div></div>
  <div class="stat"><div class="val" id="sSynced">—</div><div class="lbl">Synced to BPA</div></div>
  <div class="stat"><div class="val" id="sPending">—</div><div class="lbl">Pending Sync</div></div>
  <div class="stat"><div class="val" id="sMismatch">—</div><div class="lbl">AI vs FLW Mismatches</div></div>
</div>

<div class="charts">
  <div class="chart-card">
    <h3>Top Breeds Identified</h3>
    <canvas id="breedChart" height="220"></canvas>
  </div>
  <div class="chart-card">
    <h3>State-wise Registrations</h3>
    <canvas id="stateChart" height="220"></canvas>
  </div>
</div>

<div class="table-wrap">
  <table>
    <thead>
      <tr><th>Animal ID</th><th>AI Breed</th><th>FLW Breed</th><th>Confidence</th><th>District</th><th>State</th><th>Match</th><th>Registered</th></tr>
    </thead>
    <tbody id="animalTable"></tbody>
  </table>
</div>

<script>
async function load() {
  const [stats, animals] = await Promise.all([
    fetch('/dash/api/stats').then(r => r.json()),
    fetch('/dash/api/animals').then(r => r.json()),
  ]);

  document.getElementById('sTotal').textContent    = stats.total;
  document.getElementById('sSynced').textContent   = stats.synced;
  document.getElementById('sPending').textContent  = stats.pending_sync;
  document.getElementById('sMismatch').textContent = stats.mismatch_count;

  // Breed bar chart
  const breeds = stats.by_breed.slice(0, 12);
  new Chart(document.getElementById('breedChart'), {
    type: 'bar',
    data: {
      labels: breeds.map(b => b.ai_breed),
      datasets: [{ data: breeds.map(b => b.cnt), backgroundColor: '#1a6b3c' }]
    },
    options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
  });

  // State doughnut chart
  const states = stats.by_state.slice(0, 8);
  new Chart(document.getElementById('stateChart'), {
    type: 'doughnut',
    data: {
      labels: states.map(s => s.state || 'Unknown'),
      datasets: [{ data: states.map(s => s.cnt),
        backgroundColor: ['#1a6b3c','#1a3c6b','#e67e22','#8e44ad','#c0392b','#16a085','#d35400','#2980b9'] }]
    },
    options: { plugins: { legend: { position: 'right' } } }
  });

  // Table
  const tbody = document.getElementById('animalTable');
  animals.forEach(a => {
    const match = !a.flw_breed || a.flw_breed === a.ai_breed;
    tbody.innerHTML += `<tr>
      <td><b>${a.id}</b></td>
      <td>${a.ai_breed}</td>
      <td>${a.flw_breed || '—'}</td>
      <td>${a.ai_conf}%</td>
      <td>${a.district || '—'}</td>
      <td>${a.state || '—'}</td>
      <td><span class="badge ${match ? 'match' : 'mismatch'}">${match ? 'Match' : 'Mismatch'}</span></td>
      <td>${a.created_at.slice(0,10)}</td>
    </tr>`;
  });
}
load();
setInterval(load, 30000);  // auto-refresh every 30s
</script>
</body>
</html>
"""


@dash.route("/")
def dashboard():
    return render_template_string(DASH_HTML)


@dash.route("/dash/api/stats")
def api_stats():
    return jsonify(get_stats())


@dash.route("/dash/api/animals")
def api_animals():
    return jsonify(get_animals(limit=200))


if __name__ == "__main__":
    dash.run(debug=False, host="0.0.0.0", port=5001)
