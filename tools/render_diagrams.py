"""Generate committed dark-mode docs/banner.svg and light-background docs/architecture.svg."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent


def render_banner(metrics: dict[str, object]) -> str:
    hidden = metrics["hidden_sod_users"]
    total = metrics["total_users"]
    rate = metrics["hidden_sod_rate_pct"]
    tests = metrics["tests_run"]
    cov = metrics["line_coverage_pct"]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="260" viewBox="0 0 1200 260" role="img" aria-label="uar-sod-shadow-access hero banner">
  <defs>
    <linearGradient id="bgGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0b1120"/>
      <stop offset="55%" stop-color="#111c33"/>
      <stop offset="100%" stop-color="#1e1b4b"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="50%" stop-color="#a78bfa"/>
      <stop offset="100%" stop-color="#fb7185"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="260" rx="16" fill="url(#bgGrad)"/>
  <rect x="1.5" y="1.5" width="1197" height="257" rx="15" fill="none" stroke="#1e293b" stroke-width="2"/>
  <g stroke="#1e293b" stroke-width="1" opacity="0.55">
    <line x1="820" y1="0" x2="820" y2="260"/>
    <line x1="900" y1="0" x2="900" y2="260"/>
    <line x1="980" y1="0" x2="980" y2="260"/>
    <line x1="1060" y1="0" x2="1060" y2="260"/>
    <line x1="1140" y1="0" x2="1140" y2="260"/>
    <line x1="800" y1="65" x2="1200" y2="65"/>
    <line x1="800" y1="130" x2="1200" y2="130"/>
    <line x1="800" y1="195" x2="1200" y2="195"/>
  </g>
  <!-- Domain motif: Transitive identity graph with toxic SoD collision -->
  <g transform="translate(860, 42)">
    <line x1="40" y1="90" x2="120" y2="38" stroke="#38bdf8" stroke-width="2.2"/>
    <line x1="40" y1="90" x2="120" y2="142" stroke="#a78bfa" stroke-width="2.2"/>
    <line x1="120" y1="38" x2="215" y2="38" stroke="#38bdf8" stroke-width="2.2"/>
    <line x1="120" y1="142" x2="215" y2="142" stroke="#f43f5e" stroke-width="2.2" stroke-dasharray="5,4"/>
    <line x1="215" y1="38" x2="275" y2="90" stroke="#f43f5e" stroke-width="2.4"/>
    <line x1="215" y1="142" x2="275" y2="90" stroke="#f43f5e" stroke-width="2.4"/>
    <circle cx="40" cy="90" r="18" fill="#0f172a" stroke="#38bdf8" stroke-width="2.2"/>
    <text x="40" y="94" text-anchor="middle" fill="#e2e8f0" font-family="ui-monospace, monospace" font-size="10" font-weight="700">USR</text>
    <circle cx="120" cy="38" r="15" fill="#0f172a" stroke="#38bdf8" stroke-width="2"/>
    <text x="120" y="42" text-anchor="middle" fill="#cbd5e1" font-family="ui-monospace, monospace" font-size="9">G1</text>
    <circle cx="120" cy="142" r="15" fill="#0f172a" stroke="#a78bfa" stroke-width="2"/>
    <text x="120" y="146" text-anchor="middle" fill="#cbd5e1" font-family="ui-monospace, monospace" font-size="9">G2</text>
    <circle cx="215" cy="38" r="16" fill="#0f172a" stroke="#34d399" stroke-width="2"/>
    <text x="215" y="42" text-anchor="middle" fill="#6ee7b7" font-family="ui-monospace, monospace" font-size="9">SVC</text>
    <circle cx="215" cy="142" r="16" fill="#0f172a" stroke="#f43f5e" stroke-width="2"/>
    <text x="215" y="146" text-anchor="middle" fill="#fda4af" font-family="ui-monospace, monospace" font-size="9">APP</text>
    <circle cx="275" cy="90" r="22" fill="#4c0519" stroke="#fb7185" stroke-width="2.4"/>
    <text x="275" y="94" text-anchor="middle" fill="#ffe4e6" font-family="ui-monospace, monospace" font-size="11" font-weight="700">SoD</text>
  </g>
  <text x="54" y="88" fill="url(#titleGrad)" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="44" font-weight="800" letter-spacing="-0.5">uar-sod-shadow-access</text>
  <text x="56" y="128" fill="#cbd5e1" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="19" font-weight="500">Transitive Segregation of Duties (SoD) and nested shadow access detector for UARs</text>
  <text x="56" y="158" fill="#94a3b8" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif" font-size="15">Flat UAR spreadsheets certify direct groups. This graph gate traces nested AD/IAM inheritance and service-account delegation chains.</text>
  <g transform="translate(56, 186)" font-family="ui-monospace, SFMono-Regular, Menlo, monospace" font-size="13">
    <rect x="0" y="0" width="248" height="34" rx="8" fill="#4c0519" fill-opacity="0.65" stroke="#f43f5e" stroke-width="1.2"/>
    <text x="14" y="22" fill="#fda4af" font-weight="700">{hidden}/{total} HIDDEN SOD ({rate}%)</text>
    <rect x="262" y="0" width="188" height="34" rx="8" fill="#064e3b" fill-opacity="0.55" stroke="#34d399" stroke-width="1.2"/>
    <text x="276" y="22" fill="#6ee7b7" font-weight="700">{tests} TESTS | {cov}% COV</text>
    <rect x="464" y="0" width="212" height="34" rx="8" fill="#0c4a6e" fill-opacity="0.55" stroke="#38bdf8" stroke-width="1.2"/>
    <text x="478" y="22" fill="#7dd3fc" font-weight="700">ZERO RUNTIME DEPS | SQLITE</text>
  </g>
</svg>
"""


def render_architecture() -> str:
    return """<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="440" viewBox="0 0 1080 440" role="img" aria-label="Architecture diagram of uar-sod-shadow-access">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
    </marker>
  </defs>
  <rect width="1080" height="440" rx="14" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
  <text x="32" y="38" fill="#0f172a" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif" font-size="18" font-weight="700">uar-sod-shadow-access Architecture: Identity Graph Contract to Transitive SoD Gate</text>
  <text x="32" y="58" fill="#475569" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif" font-size="12.5">Zero external APIs | Exit 0 (advisory/pass), Exit 1 (strict SoD breach), Exit 2 (input schema error)</text>

  <rect x="30" y="96" width="210" height="110" rx="10" fill="#ffffff" stroke="#0284c7" stroke-width="1.8"/>
  <text x="46" y="124" fill="#0369a1" font-family="ui-monospace, monospace" font-size="12" font-weight="700">data/uar_graph.json</text>
  <text x="46" y="146" fill="#334155" font-family="sans-serif" font-size="11.5">120 users, 4 departments</text>
  <text x="46" y="165" fill="#64748b" font-family="sans-serif" font-size="11">Nested AD/IAM groups +</text>
  <text x="46" y="182" fill="#64748b" font-family="sans-serif" font-size="11">service-account delegations</text>

  <rect x="30" y="238" width="210" height="118" rx="10" fill="#ffffff" stroke="#0f766e" stroke-width="1.8"/>
  <text x="46" y="266" fill="#0f766e" font-family="ui-monospace, monospace" font-size="12" font-weight="700">configs/policy.json</text>
  <text x="46" y="288" fill="#334155" font-family="sans-serif" font-size="11.5">5 toxic SoD pairs</text>
  <text x="46" y="307" fill="#64748b" font-family="sans-serif" font-size="11">max_depth=6, strict_mode</text>
  <text x="46" y="325" fill="#64748b" font-family="sans-serif" font-size="11">ignore_revoked_edges=true</text>

  <rect x="285" y="136" width="180" height="184" rx="10" fill="#eff6ff" stroke="#2563eb" stroke-width="1.8"/>
  <text x="302" y="164" fill="#1d4ed8" font-family="ui-monospace, monospace" font-size="12.5" font-weight="700">adapter.py + config.py</text>
  <text x="302" y="188" fill="#1e293b" font-family="sans-serif" font-size="11.5">Offline Wire Boundary</text>
  <text x="302" y="212" fill="#475569" font-family="sans-serif" font-size="11">- Graph key validation</text>
  <text x="302" y="231" fill="#475569" font-family="sans-serif" font-size="11">- Active flag type checks</text>
  <text x="302" y="250" fill="#475569" font-family="sans-serif" font-size="11">- Unique user_id guard</text>
  <rect x="302" y="272" width="146" height="32" rx="6" fill="#fee2e2" stroke="#dc2626" stroke-width="1"/>
  <text x="375" y="292" text-anchor="middle" fill="#991b1b" font-family="ui-monospace, monospace" font-size="11" font-weight="700">Invalid -&gt; exit 2</text>

  <rect x="510" y="88" width="262" height="288" rx="12" fill="#ffffff" stroke="#4f46e5" stroke-width="2"/>
  <text x="528" y="116" fill="#3730a3" font-family="ui-monospace, monospace" font-size="13" font-weight="700">engine.py (BFS SoD Gate)</text>

  <rect x="528" y="132" width="226" height="54" rx="7" fill="#ecfdf5" stroke="#059669" stroke-width="1.2"/>
  <text x="540" y="152" fill="#065f46" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700">Active-Edge Filter</text>
  <text x="540" y="170" fill="#047857" font-family="sans-serif" font-size="10.5">Skips active=False revoked links</text>

  <rect x="528" y="198" width="226" height="54" rx="7" fill="#ede9fe" stroke="#7c3aed" stroke-width="1.2"/>
  <text x="540" y="218" fill="#5b21b6" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700">Cycle-Safe BFS Walk</text>
  <text x="540" y="236" fill="#4c1d95" font-family="sans-serif" font-size="10.5">Tracks hop depth &amp; delegation flag</text>

  <rect x="528" y="264" width="226" height="54" rx="7" fill="#ffe4e6" stroke="#e11d48" stroke-width="1.2"/>
  <text x="540" y="284" fill="#9f1239" font-family="ui-monospace, monospace" font-size="11.5" font-weight="700">5-Pair Toxic SoD Matcher</text>
  <text x="540" y="302" fill="#881337" font-family="sans-serif" font-size="10.5">SOX-404, SOC2, ISO27001, PCI</text>

  <text x="528" y="352" fill="#475569" font-family="sans-serif" font-size="11">+ Posture trade-off &amp; depth sweeps</text>

  <rect x="820" y="88" width="230" height="78" rx="10" fill="#ffffff" stroke="#0f172a" stroke-width="1.6"/>
  <text x="836" y="114" fill="#0f172a" font-family="ui-monospace, monospace" font-size="12" font-weight="700">cli.py (CI Gate)</text>
  <text x="836" y="134" fill="#334155" font-family="sans-serif" font-size="11">Flat vs transitive table + JSON</text>
  <text x="836" y="152" fill="#dc2626" font-family="ui-monospace, monospace" font-size="10.5" font-weight="700">--strict -&gt; exit 1 on breach</text>

  <rect x="820" y="186" width="230" height="84" rx="10" fill="#ffffff" stroke="#059669" stroke-width="1.6"/>
  <text x="836" y="212" fill="#047857" font-family="ui-monospace, monospace" font-size="12" font-weight="700">store.py (SQLite Views)</text>
  <text x="836" y="232" fill="#334155" font-family="sans-serif" font-size="11">v_sod_by_department</text>
  <text x="836" y="248" fill="#334155" font-family="sans-serif" font-size="11">v_toxic_pair_counts</text>
  <text x="836" y="263" fill="#334155" font-family="sans-serif" font-size="11">v_remediation_priority</text>

  <rect x="820" y="290" width="230" height="86" rx="10" fill="#ffffff" stroke="#0284c7" stroke-width="1.6"/>
  <text x="836" y="316" fill="#0369a1" font-family="ui-monospace, monospace" font-size="12" font-weight="700">Receipts &amp; Pages Explorer</text>
  <text x="836" y="336" fill="#334155" font-family="sans-serif" font-size="11">docs/metrics.json (anchored)</text>
  <text x="836" y="352" fill="#334155" font-family="sans-serif" font-size="11">docs/index.html + charts + GIF</text>
  <text x="836" y="368" fill="#475569" font-family="sans-serif" font-size="10.5">Verified by check_numbers.py</text>

  <line x1="240" y1="152" x2="283" y2="195" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>
  <line x1="240" y1="296" x2="283" y2="262" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>
  <line x1="465" y1="228" x2="508" y2="228" stroke="#475569" stroke-width="2" marker-end="url(#arrow)"/>
  <line x1="772" y1="160" x2="818" y2="128" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>
  <line x1="772" y1="232" x2="818" y2="232" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>
  <line x1="772" y1="304" x2="818" y2="332" stroke="#475569" stroke-width="1.8" marker-end="url(#arrow)"/>

  <text x="32" y="416" fill="#64748b" font-family="ui-monospace, monospace" font-size="11">Rendered deterministically by tools/render_diagrams.py | Verified offline via make verify &amp; verify.bat</text>
</svg>
"""


def main() -> int:
    metrics = json.loads((ROOT / "docs" / "metrics.json").read_text(encoding="utf-8"))
    (ROOT / "docs" / "banner.svg").write_text(render_banner(metrics), encoding="utf-8")
    (ROOT / "docs" / "architecture.svg").write_text(render_architecture(), encoding="utf-8")
    print("Generated docs/banner.svg and docs/architecture.svg.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
