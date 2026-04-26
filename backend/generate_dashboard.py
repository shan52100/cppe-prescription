#!/usr/bin/env python3
"""Reads MLflow SQLite and writes a self-contained HTML dashboard."""
import sqlite3, json, os, webbrowser

DB   = "C:/project/prescription-voice-assistant/backend/mlflow.db"
OUT  = "C:/project/prescription-voice-assistant/backend/medivoice_mlflow_dashboard.html"

conn = sqlite3.connect(DB)
def q(sql): return conn.execute(sql).fetchall()

# ── pull data ─────────────────────────────────────────────────────────────────
ocr_rows = q("""
  SELECT p.value, m.value
  FROM runs r
  JOIN params  p ON r.run_uuid=p.run_uuid AND p.key='ocr_provider'
  JOIN metrics m ON r.run_uuid=m.run_uuid AND m.key='ocr_latency_ms'
  WHERE r.experiment_id=1
""")
chars_rows = q("""
  SELECT p.value, m.value
  FROM runs r
  JOIN params  p ON r.run_uuid=p.run_uuid AND p.key='ocr_provider'
  JOIN metrics m ON r.run_uuid=m.run_uuid AND m.key='chars_extracted'
  WHERE r.experiment_id=1
""")
parse_lat = q("""
  SELECT p.value, m.value
  FROM runs r
  JOIN params  p ON r.run_uuid=p.run_uuid AND p.key='parse_method'
  JOIN metrics m ON r.run_uuid=m.run_uuid AND m.key='parse_latency_ms'
  WHERE r.experiment_id=2
""")
parse_meds = q("""
  SELECT p.value, m.value
  FROM runs r
  JOIN params  p ON r.run_uuid=p.run_uuid AND p.key='parse_method'
  JOIN metrics m ON r.run_uuid=m.run_uuid AND m.key='medicines_extracted'
  WHERE r.experiment_id=2
""")
pipeline = q("""
  SELECT
    MAX(CASE WHEN m.key='ocr_latency_ms'     THEN m.value END),
    MAX(CASE WHEN m.key='parse_latency_ms'   THEN m.value END),
    MAX(CASE WHEN m.key='storage_latency_ms' THEN m.value END),
    MAX(CASE WHEN m.key='total_latency_ms'   THEN m.value END)
  FROM runs r JOIN metrics m ON r.run_uuid=m.run_uuid
  WHERE r.experiment_id=3
  GROUP BY r.run_uuid ORDER BY r.start_time
""")
all_runs = q("""
  SELECT e.name, r.run_uuid, r.status, r.start_time,
         (r.end_time - r.start_time)
  FROM runs r JOIN experiments e ON r.experiment_id=e.experiment_id
  WHERE r.experiment_id IN (1,2,3)
  ORDER BY r.start_time DESC
""")
conn.close()

# ── aggregate ─────────────────────────────────────────────────────────────────
def avg_by_key(rows):
    d = {}
    for k, v in rows:
        d.setdefault(k, []).append(v)
    return {k: sum(vs)/len(vs) for k, vs in d.items()}

ocr_lat   = avg_by_key(ocr_rows)
ocr_chars = avg_by_key(chars_rows)
p_lat     = avg_by_key(parse_lat)
p_meds    = avg_by_key(parse_meds)

LABELS_OCR  = list(ocr_lat.keys())
VALS_LAT    = [round(ocr_lat[k],1)   for k in LABELS_OCR]
VALS_CHARS  = [round(ocr_chars.get(k,0),1) for k in LABELS_OCR]

LABELS_PAR  = list(p_lat.keys())
VALS_PLAT   = [round(p_lat[k],1)  for k in LABELS_PAR]
VALS_PMEDS  = [round(p_meds.get(k,0),2) for k in LABELS_PAR]

PIP_OCR  = [round(r[0] or 0,1) for r in pipeline]
PIP_PAR  = [round(r[1] or 0,1) for r in pipeline]
PIP_STO  = [round(r[2] or 0,1) for r in pipeline]
PIP_TOT  = [round(r[3] or 0,1) for r in pipeline]
PIP_LABS = [f"Run {i+1}" for i in range(len(pipeline))]

RUNS_JSON = json.dumps([{
    "exp": r[0], "id": r[1][:8], "status": r[2],
    "dur": round((r[4] or 0)/1000, 2)
} for r in all_runs])

# ── html ──────────────────────────────────────────────────────────────────────
html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<title>MediVoice — MLflow Experiment Dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:#0f0f1a;color:#e0e0e0;font-family:'Segoe UI',sans-serif;padding:24px}}
  h1{{font-size:1.6rem;color:#4cc9f0;margin-bottom:4px}}
  .sub{{color:#888;font-size:.85rem;margin-bottom:28px}}
  .grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:20px}}
  .card{{background:#16213e;border-radius:12px;padding:20px;border:1px solid #1e2d50}}
  .card.full{{grid-column:1/-1}}
  h2{{font-size:1rem;color:#4cc9f0;margin-bottom:14px;font-weight:600}}
  .stat-row{{display:flex;gap:16px;flex-wrap:wrap;margin-bottom:20px}}
  .stat{{background:#1a2744;border-radius:8px;padding:14px 20px;flex:1;min-width:140px;border-left:3px solid #4361ee}}
  .stat .val{{font-size:1.7rem;font-weight:700;color:#fff}}
  .stat .lbl{{font-size:.78rem;color:#888;margin-top:2px}}
  table{{width:100%;border-collapse:collapse;font-size:.82rem}}
  th{{background:#0f3460;color:#4cc9f0;padding:8px 10px;text-align:left}}
  td{{padding:7px 10px;border-bottom:1px solid #1e2d50;color:#ccc}}
  tr:hover td{{background:#1a2744}}
  .badge{{display:inline-block;padding:2px 8px;border-radius:10px;font-size:.72rem;font-weight:600}}
  .FINISHED{{background:#06d6a044;color:#06d6a0}}
  canvas{{max-height:260px}}
</style>
</head>
<body>
<h1>MediVoice — MLflow Experiment Dashboard</h1>
<p class="sub">MediVoice: Serverless Prescription Voice Assistant &nbsp;|&nbsp; 3 experiments &nbsp;|&nbsp; {len(all_runs)} total runs</p>

<div class="stat-row">
  <div class="stat"><div class="val">3</div><div class="lbl">Experiments</div></div>
  <div class="stat"><div class="val">{len(all_runs)}</div><div class="lbl">Total Runs</div></div>
  <div class="stat"><div class="val">{round(sum(VALS_LAT)/len(VALS_LAT),0):.0f} ms</div><div class="lbl">Avg OCR Latency</div></div>
  <div class="stat"><div class="val">{round(sum(PIP_TOT)/len(PIP_TOT),0):.0f} ms</div><div class="lbl">Avg Pipeline Total</div></div>
  <div class="stat"><div class="val">{round(VALS_PMEDS[LABELS_PAR.index(min(LABELS_PAR, key=lambda k: -p_meds.get(k,0)))],1)}</div><div class="lbl">Avg Medicines Extracted (LLM)</div></div>
</div>

<div class="grid">
  <div class="card">
    <h2>OCR Latency Comparison (ms)</h2>
    <canvas id="c1"></canvas>
  </div>
  <div class="card">
    <h2>OCR Quality — Characters Extracted</h2>
    <canvas id="c2"></canvas>
  </div>
  <div class="card">
    <h2>Parsing Latency — LLM vs Regex (ms)</h2>
    <canvas id="c3"></canvas>
  </div>
  <div class="card">
    <h2>Medicines Extracted — LLM vs Regex</h2>
    <canvas id="c4"></canvas>
  </div>
  <div class="card full">
    <h2>End-to-End Pipeline Latency Breakdown (ms)</h2>
    <canvas id="c5"></canvas>
  </div>
  <div class="card full">
    <h2>All Runs</h2>
    <table>
      <thead><tr><th>Experiment</th><th>Run ID</th><th>Status</th><th>Duration (s)</th></tr></thead>
      <tbody id="runs-body"></tbody>
    </table>
  </div>
</div>

<script>
const runs = {RUNS_JSON};
const tbody = document.getElementById('runs-body');
runs.forEach(r => {{
  tbody.innerHTML += `<tr>
    <td>${{r.exp}}</td><td>${{r.id}}…</td>
    <td><span class="badge ${{r.status}}">${{r.status}}</span></td>
    <td>${{r.dur}}</td>
  </tr>`;
}});

const DEF = {{responsive:true,plugins:{{legend:{{display:false}}}},
  scales:{{x:{{ticks:{{color:'#ccc'}},grid:{{color:'#1e2d50'}}}},
           y:{{ticks:{{color:'#ccc'}},grid:{{color:'#2a2a4a'}}}}}}}};

new Chart('c1',{{type:'bar',data:{{
  labels:{json.dumps(LABELS_OCR)},
  datasets:[{{data:{json.dumps(VALS_LAT)},
    backgroundColor:['#4cc9f0','#4361ee','#f77f00'],borderRadius:6}}]
}},options:{{...DEF,plugins:{{...DEF.plugins,tooltip:{{callbacks:{{label:c=>c.raw+' ms'}}}}}}}}}});

new Chart('c2',{{type:'bar',data:{{
  labels:{json.dumps(LABELS_OCR)},
  datasets:[{{data:{json.dumps(VALS_CHARS)},
    backgroundColor:['#06d6a0','#4361ee','#e63946'],borderRadius:6}}]
}},options:DEF}});

new Chart('c3',{{type:'bar',data:{{
  labels:{json.dumps(LABELS_PAR)},
  datasets:[{{data:{json.dumps(VALS_PLAT)},
    backgroundColor:['#7209b7','#06d6a0'],borderRadius:6}}]
}},options:{{...DEF,plugins:{{...DEF.plugins,tooltip:{{callbacks:{{label:c=>c.raw+' ms'}}}}}}}}}});

new Chart('c4',{{type:'bar',data:{{
  labels:{json.dumps(LABELS_PAR)},
  datasets:[{{data:{json.dumps(VALS_PMEDS)},
    backgroundColor:['#7209b7','#06d6a0'],borderRadius:6}}]
}},options:DEF}});

new Chart('c5',{{type:'bar',data:{{
  labels:{json.dumps(PIP_LABS)},
  datasets:[
    {{label:'OCR (Groq Vision)',   data:{json.dumps(PIP_OCR)}, backgroundColor:'#4361ee',borderRadius:4}},
    {{label:'Parse (Cerebras LLM)',data:{json.dumps(PIP_PAR)}, backgroundColor:'#7209b7',borderRadius:4}},
    {{label:'Storage',             data:{json.dumps(PIP_STO)}, backgroundColor:'#06d6a0',borderRadius:4}},
  ]
}},options:{{...DEF,plugins:{{legend:{{display:true,labels:{{color:'#ccc'}}}}}},scales:{{x:{{stacked:true,ticks:{{color:'#ccc'}},grid:{{color:'#1e2d50'}}}},y:{{stacked:true,ticks:{{color:'#ccc'}},grid:{{color:'#2a2a4a'}}}}}}}}}});
</script>
</body></html>"""

with open(OUT, "w") as f:
    f.write(html)
print("Dashboard saved:", OUT)
webbrowser.open(f"file:///{OUT.replace(chr(92),'/')}")
