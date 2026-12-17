"""Generate zero-CDN interactive GitHub Pages explorer at docs/index.html."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    metrics = json.loads((ROOT / "docs/metrics.json").read_text(encoding="utf-8"))
    exp1 = json.loads((ROOT / "docs/experiments/exp1_flat_vs_transitive.json").read_text("utf-8"))
    exp2 = json.loads((ROOT / "docs/experiments/exp2_posture_tradeoff.json").read_text("utf-8"))
    exp3 = json.loads((ROOT / "docs/experiments/exp3_depth_limit_sweep.json").read_text("utf-8"))
    payload = json.dumps({"metrics": metrics, "exp1": exp1, "exp2": exp2, "exp3": exp3})

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>uar-sod-shadow-access | Interactive Transitive SoD Explorer</title>
<style>
  :root {{ --bg: #0b1120; --card: #111c33; --border: #1e293b; --text: #e2e8f0; --muted: #94a3b8; --accent: #38bdf8; --danger: #fb7185; --ok: #34d399; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; background: var(--bg); color: var(--text); line-height: 1.5; }}
  .wrap {{ max-width: 1080px; margin: 0 auto; padding: 28px 20px 56px; }}
  h1 {{ margin: 0 0 6px; font-size: 28px; color: #f8fafc; }}
  .sub {{ color: var(--muted); margin: 0 0 22px; font-size: 15px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 24px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px; }}
  .kpi .lbl {{ font-size: 11px; letter-spacing: 0.08em; color: var(--muted); font-weight: 700; text-transform: uppercase; }}
  .kpi .val {{ font-size: 24px; font-weight: 800; margin-top: 6px; font-family: ui-monospace, monospace; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 20px; margin-bottom: 20px; }}
  .card h2 {{ margin: 0 0 12px; font-size: 18px; color: #f8fafc; }}
  .controls {{ display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }}
  button {{ background: #1e293b; color: var(--text); border: 1px solid #334155; border-radius: 8px; padding: 8px 14px; cursor: pointer; font-weight: 600; }}
  button.active {{ background: #0284c7; border-color: #38bdf8; color: #ffffff; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ text-align: left; padding: 10px 12px; border-bottom: 1px solid var(--border); }}
  th {{ color: var(--accent); font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em; }}
  .num {{ text-align: right; font-family: ui-monospace, monospace; }}
  .bad {{ color: var(--danger); font-weight: 700; }}
  .good {{ color: var(--ok); font-weight: 700; }}
  input[type=range] {{ width: 240px; vertical-align: middle; }}
  a {{ color: var(--accent); text-decoration: none; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>uar-sod-shadow-access</h1>
  <p class="sub">Zero-CDN offline interactive explorer for flat UAR vs. transitive Segregation of Duties (SoD) audits. <a href="https://github.com/DivyaSekar123/uar-sod-shadow-access">View on GitHub</a></p>
  <div class="kpis" id="kpis"></div>
  <div class="card">
    <h2>1. Department Breakdown (Flat UAR vs. Transitive SoD)</h2>
    <div class="controls" id="deptFilters"></div>
    <table>
      <thead><tr><th>Department</th><th class="num">Users</th><th class="num">Flat UAR Pass</th><th class="num">Transitive Pass</th><th class="num">Hidden SoD</th><th class="num">Hidden Rate</th></tr></thead>
      <tbody id="deptBody"></tbody>
    </table>
  </div>
  <div class="card">
    <h2>2. Interactive Depth-Limit Sweep Simulator</h2>
    <p class="sub">Adjust graph traversal depth cap: <input type="range" id="depthSlider" min="1" max="6" value="2"> <strong id="depthVal">Depth 2</strong></p>
    <div id="depthOut" style="font-family: ui-monospace, monospace; font-size: 15px;"></div>
  </div>
  <div class="card">
    <h2>3. Governance Posture Trade-Off</h2>
    <table>
      <thead><tr><th>Posture</th><th class="num">Flagged Users</th><th class="num">Conflicts Leaked</th><th class="num">Benign False Pos</th><th class="num">Review Load</th></tr></thead>
      <tbody id="postureBody"></tbody>
    </table>
  </div>
</div>
<script>
const DATA = {payload};
const m = DATA.metrics;
document.getElementById("kpis").innerHTML = [
  ["Hidden SoD Users", m.hidden_sod_users + " / " + m.total_users + " (" + m.hidden_sod_rate_pct + "%)", "var(--danger)"],
  ["Benign False Pos", m.active_benign_fp + " / " + m.benign_users + " (0.0%)", "var(--ok)"],
  ["Delegation Chains", m.delegation_chain_findings + " findings", "#fbbf24"],
  ["Verified Suite", m.tests_run + " tests | " + m.line_coverage_pct + "%", "var(--accent)"]
].map(([l, v, c]) => `<div class="kpi"><div class="lbl">${{l}}</div><div class="val" style="color:${{c}}">${{v}}</div></div>`).join("");

let selectedDept = "ALL";
const depts = DATA.exp1.departments;
function renderDepts() {{
  const filters = ["ALL", ...depts.map(d => d.department)];
  document.getElementById("deptFilters").innerHTML = filters.map(f =>
    `<button class="${{f === selectedDept ? "active" : ""}}" onclick="setDept('${{f}}')">${{f}}</button>`
  ).join("");
  const rows = selectedDept === "ALL" ? depts : depts.filter(d => d.department === selectedDept);
  document.getElementById("deptBody").innerHTML = rows.map(d =>
    `<tr><td>${{d.department}}</td><td class="num">${{d.total_users}}</td><td class="num">${{d.flat_uar_passes}}</td><td class="num">${{d.transitive_passes}}</td><td class="num bad">${{d.hidden_sod_users}}</td><td class="num bad">${{d.hidden_sod_rate_pct.toFixed(2)}}%</td></tr>`
  ).join("");
}}
window.setDept = function(d) {{ selectedDept = d; renderDepts(); }};
renderDepts();

const slider = document.getElementById("depthSlider");
function updateDepth() {{
  const d = Number(slider.value);
  const row = DATA.exp3.sweep.find(s => s.depth_limit === d);
  document.getElementById("depthVal").textContent = "Depth " + d;
  document.getElementById("depthOut").innerHTML =
    `Caught: <span class="good">${{row.conflicts_caught}} / ${{DATA.exp3.total_true_conflicts}}</span> | Missed: <span class="${{row.conflicts_missed > 0 ? "bad" : "good"}}">${{row.conflicts_missed}} (${{row.miss_rate_pct.toFixed(2)}}% miss rate)</span>`;
}}
slider.addEventListener("input", updateDepth);
updateDepth();

document.getElementById("postureBody").innerHTML = DATA.exp2.postures.map(p =>
  `<tr><td>${{p.posture}}</td><td class="num">${{p.flagged_users}}</td><td class="num ${{p.conflicts_leaked > 0 ? "bad" : "good"}}">${{p.conflicts_leaked}}</td><td class="num ${{p.benign_false_positives > 0 ? "bad" : "good"}}">${{p.benign_false_positives}}</td><td class="num">${{p.review_hours.toFixed(2)}}h</td></tr>`
).join("");
</script>
</body>
</html>
"""
    (ROOT / "docs" / "index.html").write_text(html, encoding="utf-8")
    print("Generated zero-CDN docs/index.html.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
