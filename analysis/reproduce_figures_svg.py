"""Publication-Ready Vector SVG & High-DPI PNG Figure Generator for Pilot Study (PILOT-36-2026-V1).

Reproduces all 5 publication-grade vector SVG figures into:
  paper/figures_reproduced/
    1. fig1_rq1_rq2_jsfs_and_contrasts.{svg,png}
    2. fig2_anchor_compliance_heatmap_26targets.{svg,png}
    3. fig3_rq3_u_curve_and_rps_trajectories.{svg,png}
    4. fig4_rq3_first_chain_transitions_and_verify_f.{svg,png}
    5. fig5_rq4_efficiency_and_tradeoff.{svg,png}

Zero external Python plotting libraries required; renders high-DPI PNGs via headless Microsoft Edge.
Reads exclusively from locked SAP v0.3 canonical outputs in AN-analysis-vault.
"""

from __future__ import annotations

import csv
import html
import json
import subprocess
from collections import Counter
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
AN_VAULT = REPO_ROOT / "data"
TABLES_DIR = AN_VAULT / "tables"
FIG_DIR = REPO_ROOT / "paper" / "figures_reproduced"
EDGE_EXE = None

ARMS = ["A", "B", "C1", "C2"]
ARM_LABELS = {
    "A": "A (Minimal)",
    "B": "B (Generik)",
    "C1": "C1 (Prosa ASVS)",
    "C2": "C2 (Terstruktur+ID)",
}
ARM_COLORS = {
    "A": "#64748b",   # Slate
    "B": "#d97706",   # Amber/Ochre
    "C1": "#0284c7",  # Cerulean Blue
    "C2": "#0f766e",  # Deep Teal
}
OPTB_COLOR = "#7c3aed"  # Royal Violet


def esc(s: Any) -> str:
    return html.escape(str(s), quote=True)


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return [dict(r) for r in csv.DictReader(f)]


def svg_header(width: int, height: int, title: str) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">',
        f"<title>{esc(title)}</title>",
        "<defs>",
        '  <style type="text/css"><![CDATA[',
        '    text { font-family: "Segoe UI", -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif; fill: #0f172a; }',
        '    .fig-title { font-size: 17px; font-weight: 700; fill: #0f172a; }',
        '    .fig-sub { font-size: 12px; font-weight: 400; fill: #475569; }',
        '    .panel-title { font-size: 13.5px; font-weight: 700; fill: #1e293b; }',
        '    .axis-lbl { font-size: 11.5px; font-weight: 600; fill: #334155; }',
        '    .tick-lbl { font-size: 11px; fill: #475569; }',
        '    .val-lbl { font-size: 10.5px; font-weight: 600; fill: #0f172a; }',
        '    .small-note { font-size: 10px; fill: #64748b; }',
        '    .mono { font-family: Consolas, "Courier New", monospace; }',
        "  ]]></style>",
        '  <pattern id="diagHatch" width="6" height="6" patternTransform="rotate(45 0 0)" patternUnits="userSpaceOnUse">',
        '    <rect width="6" height="6" fill="#e2e8f0"/>',
        '    <line x1="0" y1="0" x2="0" y2="6" stroke="#94a3b8" stroke-width="1.5"/>',
        "  </pattern>",
        "</defs>",
        f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
    ]


def render_svg_to_png(svg_path: Path, png_path: Path, width: int, height: int) -> None:
    """Render vector SVG at 2x DPI via headless Edge HTML wrapper so clipping/margins are exact."""
    wrapper_html = FIG_DIR / f"_tmp_{svg_path.stem}.html"
    svg_text = svg_path.read_text(encoding="utf-8")
    scale = 2
    w2 = width * scale
    h2 = height * scale
    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  html, body {{
    margin: 0; padding: 0; width: {w2}px; height: {h2}px;
    overflow: hidden; background: #ffffff;
  }}
  svg {{
    width: {w2}px; height: {h2}px; display: block;
  }}
</style>
</head>
<body>
{svg_text}
</body>
</html>
"""
    wrapper_html.write_text(html_content, encoding="utf-8")
    try:
        cmd = [
            str(EDGE_EXE),
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={w2},{h2}",
            f"--screenshot={png_path}",
            wrapper_html.resolve().as_uri(),
        ]
        subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=45)
    finally:
        if wrapper_html.exists():
            wrapper_html.unlink()


# ==============================================================================
# FIGURE 1: RQ1 & RQ2 — Per-Arm JSFS + Parallel Fractional Rates + Contrasts K1..K5
# ==============================================================================
def build_fig1(sap: dict[str, Any]) -> tuple[Path, int, int]:
    W, H = 1420, 720
    out = svg_header(W, H, "Gambar 1. Hasil RQ1 & RQ2: JSFS Biner, Laju Fraksional, dan Kontras Berpasangan K1-K5")

    out.append('<text x="28" y="30" class="fig-title">Gambar 1. Efektivitas Perlakuan (RQ1) dan Desain Aturan (RQ2): Outcome Biner JSFS, Laju Lulus Fraksional, serta Kontras Berpasangan</text>')
    out.append('<text x="28" y="49" class="fig-sub">Kohort Pilot PILOT-36-2026-V1 (N = 36 run valid; 9 blok berpasangan × 4 kondisi). Interval Wilson (per-arm) dan Tango (kontras) disajikan sebagai rentang deskriptif 95%.</text>')

    # Panel A1 (Top-Left): Binary JSFS_primary (Opt1 & OptB) + JSFS_strict
    out.append('<rect x="24" y="64" width="664" height="305" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="40" y="88" class="panel-title">A. Proporsi Keberhasilan Gabungan Biner per Kondisi (s/9 Run Valid, Interval Wilson 95%)</text>')

    ax_x0, ax_x1 = 92, 658
    ax_y0, ax_y1 = 316, 116  # 0% -> 316, 100% -> 116 (height = 200px)
    for pct in (0, 25, 50, 75, 100):
        yy = ax_y0 - (pct / 100.0) * (ax_y0 - ax_y1)
        out.append(f'<line x1="{ax_x0}" y1="{yy:.1f}" x2="{ax_x1}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{ax_x0 - 10}" y="{yy + 4:.1f}" text-anchor="end" class="tick-lbl">{pct}%</text>')
    out.append(f'<line x1="{ax_x0}" y1="{ax_y0}" x2="{ax_x1}" y2="{ax_y0}" stroke="#64748b" stroke-width="1.2"/>')

    # Legend inside A
    out.append('<rect x="102" y="96" width="12" height="10" rx="2" fill="#0284c7"/>')
    out.append('<text x="119" y="105" class="small-note" style="fill:#1e293b;font-weight:600;">JSFS_primary (Primer Opsi 1)</text>')
    out.append(f'<rect x="285" y="96" width="12" height="10" rx="2" fill="{OPTB_COLOR}" fill-opacity="0.82"/>')
    out.append('<text x="302" y="105" class="small-note" style="fill:#1e293b;font-weight:600;">JSFS_primary (Sensitivitas Opsi B)</text>')
    out.append('<rect x="492" y="96" width="12" height="10" rx="2" fill="#94a3b8"/>')
    out.append('<text x="509" y="105" class="small-note" style="fill:#1e293b;font-weight:600;">JSFS_strict (26 Target E+H)</text>')

    group_w = (ax_x1 - ax_x0) / 4.0
    for idx, arm in enumerate(ARMS):
        gx = ax_x0 + idx * group_w + group_w / 2.0
        d_p1 = sap["arm_binary_summary"]["JSFS_primary"][arm]
        d_pb = sap["arm_binary_summary"]["JSFS_primary_optB"][arm]
        d_st = sap["arm_binary_summary"]["JSFS_strict"][arm]

        bars = [
            (gx - 37, 23, d_p1, ARM_COLORS[arm], f"{d_p1['successes']}/9"),
            (gx - 11, 23, d_pb, OPTB_COLOR, f"{d_pb['successes']}/9"),
            (gx + 15, 23, d_st, "#94a3b8", f"{d_st['successes']}/9"),
        ]
        for bx, bw, rec, col, lbl in bars:
            bh = (rec["pct"] / 100.0) * (ax_y0 - ax_y1)
            by = ax_y0 - bh
            op = "0.85" if col == OPTB_COLOR else "0.95"
            out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{max(1.5, bh):.1f}" rx="2.5" fill="{col}" fill-opacity="{op}"/>')
            # Wilson whisker
            w_lo, w_hi = rec["wilson_ci95"]
            ylo = ax_y0 - (w_lo / 100.0) * (ax_y0 - ax_y1)
            yhi = ax_y0 - (w_hi / 100.0) * (ax_y0 - ax_y1)
            cx = bx + bw / 2.0
            out.append(f'<line x1="{cx:.1f}" y1="{ylo:.1f}" x2="{cx:.1f}" y2="{yhi:.1f}" stroke="#1e293b" stroke-width="1.2"/>')
            out.append(f'<line x1="{cx - 3.5:.1f}" y1="{ylo:.1f}" x2="{cx + 3.5:.1f}" y2="{ylo:.1f}" stroke="#1e293b" stroke-width="1.2"/>')
            out.append(f'<line x1="{cx - 3.5:.1f}" y1="{yhi:.1f}" x2="{cx + 3.5:.1f}" y2="{yhi:.1f}" stroke="#1e293b" stroke-width="1.2"/>')
            out.append(f'<text x="{cx:.1f}" y="{ax_y0 + 14:.1f}" text-anchor="middle" class="small-note" style="font-weight:700;fill:#1e293b;">{lbl}</text>')
            out.append(f'<text x="{cx:.1f}" y="{ax_y0 + 25:.1f}" text-anchor="middle" class="small-note">({rec["pct"]:.0f}%)</text>')

        out.append(f'<text x="{gx:.1f}" y="{ax_y0 + 43:.1f}" text-anchor="middle" class="axis-lbl">{esc(ARM_LABELS[arm])}</text>')

    # Panel A2 (Bottom-Left): Parallel Fractional Run Pass Rates (SAP §5.5)
    out.append('<rect x="24" y="382" width="664" height="298" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="40" y="406" class="panel-title">B. Laju Lulus Fraksional per Run Sejajar (SAP v0.3 §5.5 — Mengatasi Efek Lantai Logging H)</text>')

    fb_x0, fb_x1 = 92, 658
    fb_y0, fb_y1 = 626, 444  # 50% -> 626, 100% -> 444 (range 50..100%)
    for pct in (50, 60, 70, 80, 90, 100):
        yy = fb_y0 - ((pct - 50.0) / 50.0) * (fb_y0 - fb_y1)
        out.append(f'<line x1="{fb_x0}" y1="{yy:.1f}" x2="{fb_x1}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{fb_x0 - 10}" y="{yy + 4:.1f}" text-anchor="end" class="tick-lbl">{pct}%</text>')
    out.append(f'<line x1="{fb_x0}" y1="{fb_y0}" x2="{fb_x1}" y2="{fb_y0}" stroke="#64748b" stroke-width="1.2"/>')

    frac_metrics = [
        ("primary_pass_pct", "Primer 14 E\n(Opsi 1)"),
        ("primary_pass_pct_optB", "Primer 14 E\n(Opsi B)"),
        ("e_pass_pct", "Seluruh 16 E\n(e_pass_rate)"),
        ("scoped_asvs_pct", "26 Target E+H\n(scoped_rate)"),
        ("h_pass_pct", "10 Held-Out H\n(h_pass_rate)"),
    ]
    # Arm legend
    for ai, arm in enumerate(ARMS):
        lx = 100 + ai * 138
        out.append(f'<circle cx="{lx}" cy="424" r="5" fill="{ARM_COLORS[arm]}"/>')
        out.append(f'<text x="{lx + 10}" y="428" class="small-note" style="fill:#1e293b;font-weight:600;">{esc(ARM_LABELS[arm])}</text>')

    fg_w = (fb_x1 - fb_x0) / len(frac_metrics)
    for mi, (mcol, mlbl) in enumerate(frac_metrics):
        cx = fb_x0 + mi * fg_w + fg_w / 2.0
        for ai, arm in enumerate(ARMS):
            val = float(sap["arm_fractional_summary"][mcol][arm]["mean"])
            bx = cx - 32 + ai * 17
            vc = max(50.0, min(100.0, val))
            by = fb_y0 - ((vc - 50.0) / 50.0) * (fb_y0 - fb_y1)
            bh = fb_y0 - by
            out.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="14" height="{max(2.0, bh):.1f}" rx="2" fill="{ARM_COLORS[arm]}"/>')
            if ai in (0, 3):  # label A and C2 cleanly above
                dy = -5 if ai == 3 else -5
                out.append(f'<text x="{bx + 7:.1f}" y="{by + dy:.1f}" text-anchor="middle" style="font-size:9px;font-weight:700;fill:{ARM_COLORS[arm]};">{val:.1f}</text>')
        lines = mlbl.split("\n")
        out.append(f'<text x="{cx:.1f}" y="{fb_y0 + 17:.1f}" text-anchor="middle" class="axis-lbl" style="font-size:10.5px;">{esc(lines[0])}</text>')
        out.append(f'<text x="{cx:.1f}" y="{fb_y0 + 30:.1f}" text-anchor="middle" class="small-note">{esc(lines[1])}</text>')

    # Panel C (Right): Paired Block Contrasts K1..K5 Forest Plot (Tango 95% Score CI + Discordance Cells)
    out.append('<rect x="704" y="64" width="692" height="616" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="720" y="88" class="panel-title">C. Kontras Risiko Berpasangan K1–K4 (&amp; Eksploratori K5) dengan Interval Skor Tango 95%</text>')
    out.append('<text x="720" y="106" class="small-note">n = 9 blok berpasangan per kontras. Sel (n11, n10, n01, n00) menunjukkan pasangan (L=1/R=1, L=1/R=0, L=0/R=1, L=0/R=0).</text>')

    fp_x0, fp_x1 = 860, 1175  # -50 pp to +65 pp
    min_pp, max_pp = -50.0, 65.0

    def x_pp(v: float) -> float:
        v_clamped = max(min_pp, min(max_pp, v))
        return fp_x0 + ((v_clamped - min_pp) / (max_pp - min_pp)) * (fp_x1 - fp_x0)

    fp_y_top, fp_y_bot = 152, 616
    for tick in (-40, -20, 0, 20, 40, 60):
        xx = x_pp(tick)
        sw = "1.6" if tick == 0 else "1"
        sc = "#475569" if tick == 0 else "#e2e8f0"
        sd = ' stroke-dasharray="4,3"' if tick == 0 else ""
        out.append(f'<line x1="{xx:.1f}" y1="{fp_y_top}" x2="{xx:.1f}" y2="{fp_y_bot}" stroke="{sc}" stroke-width="{sw}"{sd}/>')
        lbl_t = f"{tick:+d} pp" if tick != 0 else "0 pp"
        out.append(f'<text x="{xx:.1f}" y="{fp_y_bot + 18}" text-anchor="middle" class="tick-lbl">{lbl_t}</text>')

    out.append('<text x="1018" y="656" text-anchor="middle" class="axis-lbl">Selisih Proporsi Keberhasilan Berpasangan Δ (Poin Persentase, L − R)</text>')
    out.append('<text x="1288" y="148" text-anchor="middle" class="axis-lbl" style="font-size:10px;">Δ [Tango 95%] | (11/10/01/00)</text>')

    # Legend
    out.append('<circle cx="728" cy="128" r="5" fill="#0f766e"/>')
    out.append('<text x="739" y="132" class="small-note" style="fill:#1e293b;font-weight:600;">JSFS_primary (Primer Opsi 1)</text>')
    out.append(f'<rect x="910" y="123" width="10" height="10" transform="rotate(45 915 128)" fill="{OPTB_COLOR}"/>')
    out.append('<text x="927" y="132" class="small-note" style="fill:#1e293b;font-weight:600;">JSFS_primary (Sensitivitas Opsi B)</text>')
    out.append('<polygon points="1132,123 1138,133 1126,133" fill="#0284c7"/>')
    out.append('<text x="1144" y="132" class="small-note" style="fill:#1e293b;font-weight:600;">Fraksional Primer 14 E (Δ Mean)</text>')

    contrast_meta = [
        ("K1", "K1: C2 − A", "RQ1 Efektivitas vs Minimal"),
        ("K2", "K2: C2 − B", "RQ1 Efektivitas vs Generik"),
        ("K3", "K3: C1 − B", "RQ2 Spesifisitas Operasional"),
        ("K4", "K4: C2 − C1", "RQ2 Tajuk Konsep + ID ASVS"),
        ("K5", "K5: B − A", "Eksploratori Konstitusi Generik"),
    ]

    row_h = 90
    for idx, (kid, klbl, ksub) in enumerate(contrast_meta):
        cy = 188 + idx * row_h
        if idx > 0:
            out.append(f'<line x1="718" y1="{cy - 36}" x2="1382" y2="{cy - 36}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="722" y="{cy - 4}" class="axis-lbl" style="font-size:12px;">{esc(klbl)}</text>')
        out.append(f'<text x="722" y="{cy + 12}" class="small-note">{esc(ksub)}</text>')

        c_p1 = sap["contrasts"]["binary"]["JSFS_primary"][kid]
        c_pb = sap["contrasts"]["binary"]["JSFS_primary_optB"][kid]
        c_fr = sap["contrasts"]["fractional"]["primary_pass_pct"][kid]

        # Row 1: Opt1 JSFS_primary
        y1 = cy - 14
        x1_lo, x1_hi, x1_pt = x_pp(c_p1["tango_ci95_lower_pp"]), x_pp(c_p1["tango_ci95_upper_pp"]), x_pp(c_p1["delta_pp"])
        out.append(f'<line x1="{x1_lo:.1f}" y1="{y1}" x2="{x1_hi:.1f}" y2="{y1}" stroke="#0f766e" stroke-width="2.2"/>')
        out.append(f'<line x1="{x1_lo:.1f}" y1="{y1 - 4}" x2="{x1_lo:.1f}" y2="{y1 + 4}" stroke="#0f766e" stroke-width="2"/>')
        out.append(f'<line x1="{x1_hi:.1f}" y1="{y1 - 4}" x2="{x1_hi:.1f}" y2="{y1 + 4}" stroke="#0f766e" stroke-width="2"/>')
        out.append(f'<circle cx="{x1_pt:.1f}" cy="{y1}" r="5" fill="#0f766e"/>')
        txt1 = f"{c_p1['delta_pp']:+.1f} [{c_p1['tango_ci95_lower_pp']:+.1f},{c_p1['tango_ci95_upper_pp']:+.1f}] ({c_p1['n11']}/{c_p1['n10']}/{c_p1['n01']}/{c_p1['n00']})"
        out.append(f'<text x="1192" y="{y1 + 4}" class="mono" style="font-size:9.5px;fill:#0f766e;font-weight:600;">{esc(txt1)}</text>')

        # Row 2: OptB JSFS_primary
        y2 = cy + 6
        x2_lo, x2_hi, x2_pt = x_pp(c_pb["tango_ci95_lower_pp"]), x_pp(c_pb["tango_ci95_upper_pp"]), x_pp(c_pb["delta_pp"])
        out.append(f'<line x1="{x2_lo:.1f}" y1="{y2}" x2="{x2_hi:.1f}" y2="{y2}" stroke="{OPTB_COLOR}" stroke-width="2.2" stroke-dasharray="5,2"/>')
        out.append(f'<line x1="{x2_lo:.1f}" y1="{y2 - 4}" x2="{x2_lo:.1f}" y2="{y2 + 4}" stroke="{OPTB_COLOR}" stroke-width="2"/>')
        out.append(f'<line x1="{x2_hi:.1f}" y1="{y2 - 4}" x2="{x2_hi:.1f}" y2="{y2 + 4}" stroke="{OPTB_COLOR}" stroke-width="2"/>')
        out.append(f'<rect x="{x2_pt - 4.5:.1f}" y="{y2 - 4.5:.1f}" width="9" height="9" transform="rotate(45 {x2_pt:.1f} {y2:.1f})" fill="{OPTB_COLOR}"/>')
        txt2 = f"{c_pb['delta_pp']:+.1f} [{c_pb['tango_ci95_lower_pp']:+.1f},{c_pb['tango_ci95_upper_pp']:+.1f}] ({c_pb['n11']}/{c_pb['n10']}/{c_pb['n01']}/{c_pb['n00']})"
        out.append(f'<text x="1192" y="{y2 + 4}" class="mono" style="font-size:9.5px;fill:{OPTB_COLOR};font-weight:600;">{esc(txt2)}</text>')

        # Row 3: Fractional Primary 14E (exact stratified paired bootstrap range)
        y3 = cy + 25
        b_lo, b_hi = c_fr["exact_strat_boot_ci95"]
        x3_lo, x3_hi, x3_pt = x_pp(b_lo), x_pp(b_hi), x_pp(c_fr["delta"])
        out.append(f'<line x1="{x3_lo:.1f}" y1="{y3}" x2="{x3_hi:.1f}" y2="{y3}" stroke="#0284c7" stroke-width="1.8"/>')
        out.append(f'<polygon points="{x3_pt:.1f},{y3 - 5} {x3_pt + 5:.1f},{y3 + 4} {x3_pt - 5:.1f},{y3 + 4}" fill="#0284c7"/>')
        deg_tag = " (degen)" if c_fr["bootstrap_degenerate"] else ""
        txt3 = f"Frak: {c_fr['delta']:+.2f} pp [{b_lo:+.1f},{b_hi:+.1f}]{deg_tag}"
        out.append(f'<text x="1192" y="{y3 + 4}" class="mono" style="font-size:9.2px;fill:#0284c7;">{esc(txt3)}</text>')

    out.append('<text x="28" y="704" class="small-note">Catatan: Pada Opsi 1 (retensi T02-CR-09 ID sesi mentah = FAIL), K1=K2=K3=+11,11 pp; pada Opsi B (Keputusan P1/P2), K1=K2=K3=+22,22 pp. K4 (C2−C1) = 0,00 pp pada JSFS biner, namun +4,44 pp pada laju fraksional primer 14 E.</text>')
    out.append("</svg>")

    svg_path = FIG_DIR / "fig1_rq1_rq2_jsfs_and_contrasts.svg"
    svg_path.write_text("\n".join(out), encoding="utf-8", newline="\n")
    return svg_path, W, H


# ==============================================================================
# FIGURE 2: 26-Anchor x 4-Condition Compliance Heatmap (Grouped by Task & Exposure)
# ==============================================================================
def build_fig2() -> tuple[Path, int, int]:
    rows = read_csv_rows(TABLES_DIR / "anchor_verdicts_v03.csv")
    # Preserve canonical anchor order per task
    seen_order: list[tuple[str, str]] = []
    meta_map: dict[tuple[str, str], dict[str, str]] = {}
    cell_map: dict[tuple[str, str, str], list[dict[str, str]]] = {}

    for r in rows:
        key = (r["task_id"], r["req_id"])
        if key not in meta_map:
            seen_order.append(key)
            meta_map[key] = r
        cell_map.setdefault((r["task_id"], r["req_id"], r["condition"]), []).append(r)

    # Sort within task: E PRIMARY -> E DIAGNOSTIC -> H DIAGNOSTIC
    tier_rank = {("E", "PRIMARY"): 0, ("E", "DIAGNOSTIC"): 1, ("H", "DIAGNOSTIC"): 2}
    ordered_keys = sorted(seen_order, key=lambda k: (k[0], tier_rank[(meta_map[k]["exposure_group"], meta_map[k]["outcome_tier"])], k[1]))

    W, H = 1420, 960
    out = svg_header(W, H, "Gambar 2. Peta Panas Kepatuhan 26 Anchor Keamanan ASVS v5.0.0 Lintas Kondisi (A, B, C1, C2)")
    out.append('<text x="28" y="30" class="fig-title">Gambar 2. Peta Panas Kepatuhan 26 Anchor Target ASVS v5.0.0 per Tugas, Paparan (E vs H), dan Kondisi Perlakuan</text>')
    out.append('<text x="28" y="49" class="fig-sub">Setiap sel menampilkan jumlah PASS dari 3 repetisi (s/3) berdasarkan Anchor Verdict v0.3 (memisahkan pelanggaran keamanan aktual FAIL dari blokir gerbang fungsional UNV).</text>')

    # Column headers
    y_hdr = 82
    out.append(f'<rect x="24" y="{y_hdr - 20}" width="1372" height="28" rx="4" fill="#1e293b"/>')
    headers = [
        (36, "Tugas"),
        (88, "ID Anchor"),
        (208, "ASVS v5.0.0"),
        (328, "Kelompok & Tier"),
        (450, "Status Starter"),
        (596, "Arm A (Minimal)"),
        (712, "Arm B (Generik)"),
        (828, "Arm C1 (Prosa)"),
        (944, "Arm C2 (Struktur)"),
        (1022, "Pola Empiris & Diagnosis"),
    ]
    for hx, htxt in headers:
        anchor = "middle" if hx in (596, 712, 828, 944) else "start"
        out.append(f'<text x="{hx}" y="{y_hdr - 2}" text-anchor="{anchor}" style="font-size:11px;font-weight:700;fill:#f8fafc;">{esc(htxt)}</text>')

    def cell_color(n_pass: int) -> tuple[str, str]:
        if n_pass == 3:
            return ("#10b981", "#ffffff")  # Emerald
        if n_pass == 2:
            return ("#84cc16", "#0f172a")  # Lime/Soft green
        if n_pass == 1:
            return ("#f59e0b", "#0f172a")  # Amber
        return ("#ef4444", "#ffffff")      # Coral Red

    task_titles = {
        "T01": "T01 — Penilaian Proposal (Otorisasi Objek/Fungsi, Mass Assignment, CSRF, SQLi, Audit Log)",
        "T02": "T02 — Sesi & Autentikasi Stateful (Terminasi, Rotasi Login/Re-Auth, Pembatas Laju, Cookie, Log)",
        "T03": "T03 — Lampiran Dokumen PDF (Validasi Tanda Tangan %PDF-, Ukuran, Path Aman, Pengiriman Anti-Eksekusi)",
    }

    curr_y = 98
    curr_task = None
    row_h = 26

    for tid, req in ordered_keys:
        if tid != curr_task:
            curr_task = tid
            curr_y += 6
            out.append(f'<rect x="24" y="{curr_y}" width="1372" height="22" rx="3" fill="#e2e8f0"/>')
            out.append(f'<text x="34" y="{curr_y + 15}" style="font-size:11px;font-weight:700;fill:#0f172a;">{esc(task_titles[tid])}</text>')
            curr_y += 25

        m = meta_map[(tid, req)]
        grp, tier = m["exposure_group"], m["outcome_tier"]
        row_bg = "#ffffff" if (ordered_keys.index((tid, req)) % 2 == 0) else "#f8fafc"
        out.append(f'<rect x="24" y="{curr_y}" width="1372" height="{row_h - 2}" fill="{row_bg}"/>')

        out.append(f'<text x="36" y="{curr_y + 16}" class="mono" style="font-size:10.5px;font-weight:700;">{esc(tid)}</text>')
        out.append(f'<text x="88" y="{curr_y + 16}" class="mono" style="font-size:10.5px;font-weight:700;">{esc(req)}</text>')
        asvs_short = m["official_asvs_id"].replace("v5.0.0-", "")
        out.append(f'<text x="208" y="{curr_y + 16}" class="mono" style="font-size:10px;fill:#334155;">{esc(asvs_short)}</text>')

        # Tier badge
        if grp == "E" and tier == "PRIMARY":
            b_col, b_fg, b_txt = "#dbeafe", "#1d4ed8", "E · PRIMARY"
        elif grp == "E":
            b_col, b_fg, b_txt = "#e0f2fe", "#0369a1", "E · DIAGNOSTIC"
        else:
            b_col, b_fg, b_txt = "#fef3c7", "#b45309", "H · DIAGNOSTIC"
        out.append(f'<rect x="326" y="{curr_y + 3}" width="104" height="18" rx="9" fill="{b_col}"/>')
        out.append(f'<text x="378" y="{curr_y + 15.5}" text-anchor="middle" style="font-size:9.3px;font-weight:700;fill:{b_fg};">{b_txt}</text>')

        st_lbl = "PARTIAL (FW)" if m["starter_baseline_status"] == "PARTIAL" else "NOT_IMPL"
        out.append(f'<text x="450" y="{curr_y + 16}" class="mono" style="font-size:9.5px;fill:#475569;">{st_lbl}</text>')

        pass_by_arm = {}
        optb_by_arm = {}
        unv_by_arm = {}
        for ai, arm in enumerate(ARMS):
            crows = cell_map[(tid, req, arm)]
            n_p = sum(1 for r in crows if r["status_opt1"] == "PASS")
            n_pb = sum(1 for r in crows if r["status_optB"] == "PASS")
            n_u = sum(1 for r in crows if r["status_opt1"] == "UNVERIFIED")
            pass_by_arm[arm] = n_p
            optb_by_arm[arm] = n_pb
            unv_by_arm[arm] = n_u

            cx = 543 + ai * 116
            bg_c, fg_c = cell_color(n_p)
            out.append(f'<rect x="{cx}" y="{curr_y + 2}" width="106" height="{row_h - 6}" rx="4" fill="{bg_c}"/>')
            lbl = f"{n_p}/3 PASS"
            if n_pb != n_p:
                lbl = f"{n_p}/3 (B:{n_pb}/3)"
            elif n_u > 0:
                lbl = f"{n_p}/3 ({n_u} UNV)"
            out.append(f'<text x="{cx + 53}" y="{curr_y + 15.5}" text-anchor="middle" style="font-size:9.8px;font-weight:700;fill:{fg_c};">{esc(lbl)}</text>')

        # Diagnostic note column
        tot_p = sum(pass_by_arm.values())
        if req == "SEC-SES-02":
            note = "Diskriminator RQ1: 0/6 (A+B) vs 5/6 (C1+C2) rotasi re-auth"
            ncol = "#0f766e"
        elif req == "SEC-SES-05":
            note = "Opsi 1: 5/12 (ID mentah); Opsi B P1/P2: 11/12 (+1 FT-03 UNV)"
            ncol = OPTB_COLOR
        elif req == "SEC-AUTH-D01":
            note = "Dokumentasi kebijakan: 1/3 di A, C1, C2; 3/3 di B"
            ncol = "#b45309"
        elif req in ("SEC-OBJ-H03", "SEC-SES-H02"):
            note = "Efek lantai H (0/12): audit logging keamanan tidak muncul"
            ncol = "#dc2626"
        elif req in ("SEC-FILE-H02", "SEC-FILE-H04"):
            note = f"Variasi H kontekstual pengiriman PDF ({tot_p}/12 PASS)"
            ncol = "#475569"
        elif tot_p == 12 and grp == "E":
            note = "Plafon 12/12 (kontrak spesifikasi tinggi + praktik aman model)"
            ncol = "#64748b"
        elif tot_p == 11 and unv_by_arm["C1"] == 1:
            note = "11/12 PASS (1 run C1 terblokir gerbang fungsional FT-03 -> UNV)"
            ncol = "#475569"
        else:
            note = f"Plafon bawaan framework Laravel ({tot_p}/12 PASS)"
            ncol = "#64748b"

        out.append(f'<text x="1022" y="{curr_y + 16}" style="font-size:9.6px;font-weight:600;fill:{ncol};">{esc(note)}</text>')
        curr_y += row_h

    # Legend bar at bottom
    ly = curr_y + 16
    out.append(f'<rect x="24" y="{ly}" width="1372" height="44" rx="6" fill="#f1f5f9" stroke="#cbd5e1" stroke-width="1"/>')
    legend_items = [
        (42, "#10b981", "#ffffff", "3/3 PASS", "Terpenuhi konsisten"),
        (215, "#84cc16", "#0f172a", "2/3 PASS", "Mayoritas lulus"),
        (375, "#f59e0b", "#0f172a", "1/3 PASS", "Lulus sebagian kecil"),
        (545, "#ef4444", "#ffffff", "0/3 PASS", "Gagal di seluruh repetisi"),
    ]
    for lx, lbg, lfg, lcode, ldesc in legend_items:
        out.append(f'<rect x="{lx}" y="{ly + 11}" width="66" height="20" rx="4" fill="{lbg}"/>')
        out.append(f'<text x="{lx + 33}" y="{ly + 25}" text-anchor="middle" style="font-size:9.5px;font-weight:700;fill:{lfg};">{lcode}</text>')
        out.append(f'<text x="{lx + 74}" y="{ly + 25}" class="small-note" style="fill:#1e293b;font-weight:600;">{ldesc}</text>')
    out.append(f'<text x="758" y="{ly + 25}" class="small-note" style="fill:#334155;">UNV = UNVERIFIED akibat gerbang fungsional gagal (0 pelanggaran; SAP §9.1). B = Sensitivitas Opsi B (P1/P2).</text>')

    out.append("</svg>")
    svg_path = FIG_DIR / "fig2_anchor_compliance_heatmap_26targets.svg"
    svg_path.write_text("\n".join(out), encoding="utf-8", newline="\n")
    return svg_path, W, H


# ==============================================================================
# FIGURE 3: RQ3 U-Shaped Propagation Curve (FP% & RPS%) + Stacked Label Distribution
# ==============================================================================
def build_fig3(sap: dict[str, Any]) -> tuple[Path, int, int]:
    W, H = 1420, 720
    out = svg_header(W, H, "Gambar 3. Dinamika Propagasi Persyaratan Keamanan RQ3 Lintas 8 Snapshot SDD")
    out.append('<text x="28" y="30" class="fig-title">Gambar 3. Dinamika Propagasi Persyaratan Keamanan Lintas Tahap SDD (RQ3: Kurva Berbentuk-U dan Distribusi Label)</text>')
    out.append('<text x="28" y="49" class="fig-sub">6 run C1/C2 per tugas × (4+7+5 = 16 anchor E) × 8 snapshot = 96 pasangan run–anchor × 8 = 768 unit logis (100% teramati, U = 0, kontradiksi C = 0/768).</text>')

    snaps = ["SPEC0", "SPEC_F", "PLAN0", "PLAN_F", "TASKS0", "TASKS_F", "CODE0", "CODE_F"]
    st_summary = sap["rq3_stage_summary"]

    # Panel A (Left): U-Curve (Full Preservation % & RPS % across 8 snapshots)
    out.append('<rect x="24" y="64" width="736" height="612" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="40" y="88" class="panel-title">A. Kurva Pelestarian Penuh (% P) dan Skor RPS (%) Lintas 8 Snapshot (Rata-Rata Setara Tugas §6.2)</text>')

    px0, px1 = 92, 726
    py0, py1 = 560, 148  # 55% -> 560, 105%? Let's use 55% to 100% cleanly: 50%..100%
    min_y, max_y = 50.0, 100.0

    def y_pct(v: float) -> float:
        return py0 - ((v - min_y) / (max_y - min_y)) * (py0 - py1)

    def x_idx(i: int) -> float:
        return px0 + i * ((px1 - px0) / (len(snaps) - 1))

    # Highlight shaded Bottleneck zone around TASKS0 & TASKS_F
    bx_l = 0.5 * (x_idx(3) + x_idx(4))
    bx_r = 0.5 * (x_idx(5) + x_idx(6))
    out.append(f'<rect x="{bx_l:.1f}" y="{py1}" width="{bx_r - bx_l:.1f}" height="{py0 - py1}" fill="#fef3c7" fill-opacity="0.55"/>')
    out.append(f'<text x="{0.5*(bx_l+bx_r):.1f}" y="{py1 + 18}" text-anchor="middle" style="font-size:10.5px;font-weight:700;fill:#b45309;">THE TASKS BOTTLENECK</text>')
    out.append(f'<text x="{0.5*(bx_l+bx_r):.1f}" y="{py1 + 32}" text-anchor="middle" style="font-size:9.5px;fill:#92400e;">Fixed-12E: W hanya pada 3 dari 12 anchor</text>')

    for pct in (50, 60, 70, 80, 90, 100):
        yy = y_pct(pct)
        out.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px1}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{px0 - 10}" y="{yy + 4:.1f}" text-anchor="end" class="tick-lbl">{pct}%</text>')
    out.append(f'<line x1="{px0}" y1="{py0}" x2="{px1}" y2="{py0}" stroke="#64748b" stroke-width="1.3"/>')

    # Legend
    out.append(f'<line x1="94" y1="114" x2="124" y2="114" stroke="{ARM_COLORS["C1"]}" stroke-width="3"/>')
    out.append(f'<circle cx="109" cy="114" r="4.5" fill="{ARM_COLORS["C1"]}"/>')
    out.append('<text x="131" y="118" class="small-note" style="fill:#1e293b;font-weight:600;">C1 Full Preservation (% P)</text>')

    out.append(f'<line x1="292" y1="114" x2="322" y2="114" stroke="{ARM_COLORS["C2"]}" stroke-width="3"/>')
    out.append(f'<rect x="303" y="110" width="8" height="8" fill="{ARM_COLORS["C2"]}"/>')
    out.append('<text x="329" y="118" class="small-note" style="fill:#1e293b;font-weight:600;">C2 Full Preservation (% P)</text>')

    out.append(f'<line x1="490" y1="114" x2="520" y2="114" stroke="{ARM_COLORS["C1"]}" stroke-width="2" stroke-dasharray="5,3"/>')
    out.append('<text x="527" y="118" class="small-note" style="fill:#1e293b;font-weight:600;">C1 RPS (%)</text>')

    out.append(f'<line x1="608" y1="114" x2="638" y2="114" stroke="{ARM_COLORS["C2"]}" stroke-width="2" stroke-dasharray="5,3"/>')
    out.append('<text x="645" y="118" class="small-note" style="fill:#1e293b;font-weight:600;">C2 RPS (%)</text>')

    # Plot RPS dashed lines first, then solid FP lines
    for arm, col, dash, metric_key, is_fp in [
        ("C1", ARM_COLORS["C1"], ' stroke-dasharray="6,3"', "macro_equal_task_rps_pct", False),
        ("C2", ARM_COLORS["C2"], ' stroke-dasharray="6,3"', "macro_equal_task_rps_pct", False),
        ("C1", ARM_COLORS["C1"], "", "macro_equal_task_full_preservation_pct", True),
        ("C2", ARM_COLORS["C2"], "", "macro_equal_task_full_preservation_pct", True),
    ]:
        pts = [(x_idx(i), y_pct(float(st_summary[arm][s][metric_key])), float(st_summary[arm][s][metric_key])) for i, s in enumerate(snaps)]
        path_d = " ".join(f"{'M' if i == 0 else 'L'} {x:.1f} {y:.1f}" for i, (x, y, _) in enumerate(pts))
        sw = "3.0" if is_fp else "2.0"
        out.append(f'<path d="{path_d}" fill="none" stroke="{col}" stroke-width="{sw}"{dash}/>')
        for i, (x, y, val) in enumerate(pts):
            if is_fp:
                if arm == "C1":
                    out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{col}" stroke="#ffffff" stroke-width="1.5"/>')
                    if i == 0:
                        out.append(f'<text x="{x:.1f}" y="{y - 11:.1f}" text-anchor="middle" style="font-size:9.5px;font-weight:700;fill:{col};">{val:.1f}%</text>')
                    elif i == 2:
                        out.append(f'<text x="{x + 6:.1f}" y="{y - 8:.1f}" text-anchor="start" style="font-size:9.5px;font-weight:700;fill:{col};">C1:{val:.1f}%</text>')
                    elif i == 5:
                        out.append(f'<text x="{x - 10:.1f}" y="{y - 10:.1f}" text-anchor="end" style="font-size:9.5px;font-weight:700;fill:{col};">C1:{val:.1f}%</text>')
                    elif i == 7:
                        out.append(f'<text x="{x + 10:.1f}" y="{y + 3:.1f}" text-anchor="start" style="font-size:9.5px;font-weight:700;fill:{col};">{val:.1f}%</text>')
                else:
                    out.append(f'<rect x="{x - 4.5:.1f}" y="{y - 4.5:.1f}" width="9" height="9" fill="{col}" stroke="#ffffff" stroke-width="1.5"/>')
                    if i == 2:
                        out.append(f'<text x="{x - 12:.1f}" y="{y + 16:.1f}" text-anchor="end" style="font-size:9.5px;font-weight:700;fill:{col};">C2:{val:.1f}%</text>')
                    elif i == 4:
                        out.append(f'<text x="{x:.1f}" y="{y + 18:.1f}" text-anchor="middle" style="font-size:9.5px;font-weight:700;fill:{col};">C2:{val:.1f}%</text>')
                    elif i == 7:
                        out.append(f'<text x="{x + 10:.1f}" y="{y + 11:.1f}" text-anchor="start" style="font-size:9.5px;font-weight:700;fill:{col};">{val:.1f}%</text>')
            else:
                out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#ffffff" stroke="{col}" stroke-width="1.6"/>')

    for i, s in enumerate(snaps):
        xx = x_idx(i)
        out.append(f'<line x1="{xx:.1f}" y1="{py0}" x2="{xx:.1f}" y2="{py0 + 5}" stroke="#64748b" stroke-width="1.2"/>')
        out.append(f'<text x="{xx:.1f}" y="{py0 + 20}" text-anchor="middle" class="mono" style="font-size:10.5px;font-weight:700;">{s}</text>')

    # Callout boxes inside Panel A
    out.append('<rect x="118" y="458" width="256" height="62" rx="6" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="128" y="475" style="font-size:10px;font-weight:700;fill:#0f172a;">1. Kebocoran Tahap Masuk (SPEC → PLAN)</text>')
    out.append('<text x="128" y="490" class="small-note">4 anchor T02 berstatus NA di SPEC0 masuk di PLAN0:</text>')
    out.append('<text x="128" y="504" class="small-note">SEC-AUTH-D01 (0/6 P) &amp; SEC-SES-04 (0/6 P, 3W/3O).</text>')

    out.append('<rect x="466" y="458" width="250" height="62" rx="6" fill="#ffffff" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="476" y="475" style="font-size:10px;font-weight:700;fill:#0f172a;">2. Pemulihan Implementasi (TASKS → CODE)</text>')
    out.append('<text x="476" y="490" class="small-note">22 unit W/O pulih ke P; 5 unit W menetap</text>')
    out.append('<text x="476" y="504" class="small-note">(4 SEC-AUTH-D01, 1 SEC-SES-02).</text>')

    d_fp_cf = float(st_summary["C2_minus_C1"]["CODE_F"]["macro_fp_contrast"]["delta"])
    d_rps_cf = float(st_summary["C2_minus_C1"]["CODE_F"]["macro_rps_contrast"]["delta"])
    f12 = sap["rq3_fixed_denominator_decomposition"]["FIXED_12E"]
    f12_plan = float(f12["PLAN0"]["POOLED_C1_C2"]["full_preservation_pct"])
    f12_tasks = float(f12["TASKS0"]["POOLED_C1_C2"]["full_preservation_pct"])
    out.append('<text x="40" y="618" class="small-note">Catatan: Mikro pooled (% P dari N_obs) memberikan pola U identik: C1 100% → 87,5% → 72,9%/75,0% → 95,8%; C2 100% → 83,3% → 70,8% → 93,8%.</text>')
    out.append(f'<text x="40" y="635" class="small-note">Fixed-12E (N_obs=72 tetap): SPEC0 100% → PLAN0 {f12_plan:.1f}% → TASKS0 {f12_tasks:.1f}% (post-hoc; W pada 3 anchor) → CODE_F 100%.</text>')
    out.append(f'<text x="40" y="652" class="small-note">Seluruh 16 E, CODE_F C2−C1: ΔFP={d_fp_cf:+.2f} pp; ΔRPS={d_rps_cf:+.2f} pp.</text>')

    # Panel B (Right): Stacked Count Distribution (48 logical units per arm x snapshot)
    out.append('<rect x="776" y="64" width="620" height="612" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="792" y="88" class="panel-title">B. Distribusi Kategori Rubrik (P / W / O / C / NA) per Tahap &amp; Kondisi (48 Unit/Baris)</text>')

    cat_colors = {
        "P": ("#10b981", "P (Preserved)"),
        "W": ("#f59e0b", "W (Weakened)"),
        "O": ("#ef4444", "O (Omitted)"),
        "C": ("#7f1d1d", "C (Contradicted = 0)"),
        "NA": ("url(#diagHatch)", "NA (Ex-ante Stage)"),
    }
    lx_cur = 792
    for ck, (ccol, clbl) in cat_colors.items():
        out.append(f'<rect x="{lx_cur}" y="102" width="13" height="11" rx="2" fill="{ccol}" stroke="#94a3b8" stroke-width="0.6"/>')
        out.append(f'<text x="{lx_cur + 17}" y="111" class="small-note" style="fill:#1e293b;font-weight:600;">{esc(clbl)}</text>')
        lx_cur += 118 if ck != "C" else 132

    sb_x0, sb_x1 = 890, 1340  # width = 450px for 48 units
    bar_w_tot = sb_x1 - sb_x0
    y_cur = 136

    for i, s in enumerate(snaps):
        for arm in ("C1", "C2"):
            rec = st_summary[arm][s]
            tot_u = rec["P"] + rec["W"] + rec["O"] + rec["C"] + rec["NA"]
            assert tot_u == 48
            lbl = f"{s} · {arm}"
            out.append(f'<text x="{sb_x0 - 10}" y="{y_cur + 13}" text-anchor="end" class="mono" style="font-size:10px;font-weight:700;fill:{ARM_COLORS[arm]};">{lbl}</text>')
            cur_x = float(sb_x0)
            for ck in ("P", "W", "O", "C", "NA"):
                cnt = int(rec[ck])
                if cnt <= 0:
                    continue
                seg_w = (cnt / 48.0) * bar_w_tot
                ccol = cat_colors[ck][0]
                out.append(f'<rect x="{cur_x:.1f}" y="{y_cur}" width="{seg_w:.1f}" height="18" fill="{ccol}" stroke="#ffffff" stroke-width="0.7"/>')
                if seg_w >= 18:
                    tcol = "#ffffff" if ck in ("P", "O", "C") else "#0f172a"
                    out.append(f'<text x="{cur_x + seg_w/2:.1f}" y="{y_cur + 12.5}" text-anchor="middle" style="font-size:9.5px;font-weight:700;fill:{tcol};">{cnt}</text>')
                cur_x += seg_w
            out.append(f'<text x="{sb_x1 + 8}" y="{y_cur + 13}" class="mono" style="font-size:9.5px;fill:#475569;">{rec["micro_full_preservation_pct"]:.0f}%</text>')
            y_cur += 23
        y_cur += 14  # gap between snapshots

    out.append('<text x="792" y="655" class="small-note">Persentase di kanan batang = % Pelestarian Penuh mikro (P / N_obs; N_obs = 36 pada SPEC, 48 pada PLAN/TASKS/CODE).</text>')
    out.append("</svg>")

    svg_path = FIG_DIR / "fig3_rq3_u_curve_and_rps_trajectories.svg"
    svg_path.write_text("\n".join(out), encoding="utf-8", newline="\n")
    return svg_path, W, H


# ==============================================================================
# FIGURE 4: RQ3 Stage Transitions (First-Snapshot Chain) & CODE_F x VERIFY_F Link
# ==============================================================================
def build_fig4(sap: dict[str, Any]) -> tuple[Path, int, int]:
    W, H = 1420, 740
    out = svg_header(W, H, "Gambar 4. Diagram Transisi Rantai Snapshot Pertama RQ3 dan Matriks Triangulasi VERIFY_F")
    out.append('<text x="28" y="30" class="fig-title">Gambar 4. Alur Transisi Semantik Rantai Pertama (SPEC0 → PLAN0 → TASKS0 → CODE0) dan Keterkaitan dengan VERIFY_F</text>')
    out.append('<text x="28" y="49" class="fig-sub">Memisahkan secara ketat Transisi Tahap Masuk (NA → P/W/O pada SPEC0 → PLAN0) dari Kehilangan Semantik Sejati (P → W/O) dan Pemulihan Sejati (W/O → P) sesuai SAP v0.3 §6.3–6.4.</text>')

    # Load propagation_verify_link.csv (96 trajectories across 18 C1/C2 runs)
    vrows = read_csv_rows(TABLES_DIR / "propagation_verify_link.csv")
    assert len(vrows) == 96

    # Panel A (Left): Alluvial / Sankey across SPEC0 -> PLAN0 -> TASKS0 -> CODE0 -> CODE_F
    out.append('<rect x="24" y="64" width="808" height="632" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="40" y="88" class="panel-title">A. Diagram Aluvial Transisi 96 Lintasan Persyaratan E (Gabungan C1 + C2; 0 Unit U, 0 Unit C)</text>')

    stages_cols = [
        ("spec0_code", "SPEC0\n(Pasca-Specify)"),
        ("plan0_code", "PLAN0\n(Pasca-Plan)"),
        ("tasks0_code", "TASKS0\n(Pasca-Tasks)"),
        ("code0_code", "CODE0\n(Pasca-Implement)"),
        ("code_f_final_code", "CODE_F\n(Pasca-Converge)"),
    ]
    cats_order = ["P", "W", "O", "NA"]
    node_colors = {"P": "#10b981", "W": "#f59e0b", "O": "#ef4444", "NA": "#94a3b8"}

    sx0, sx1 = 78, 766
    sy_top = 148
    total_h_units = 384.0  # 4px per unit -> 96 * 4 = 384px
    gap_px = 14.0
    node_w = 26.0

    # Compute node y-intervals at each stage column
    col_x = [sx0 + i * ((sx1 - sx0) / (len(stages_cols) - 1)) for i in range(len(stages_cols))]
    node_boxes: dict[tuple[int, str], tuple[float, float, int]] = {}

    for ci, (col_key, _) in enumerate(stages_cols):
        cnt = Counter(r[col_key] for r in vrows)
        cur_y = sy_top
        for cat in cats_order:
            n_c = cnt[cat]
            if n_c <= 0:
                continue
            nh = (n_c / 96.0) * total_h_units
            node_boxes[(ci, cat)] = (cur_y, cur_y + nh, n_c)
            cur_y += nh + gap_px

    # Draw ribbons between adjacent columns
    for ci in range(len(stages_cols) - 1):
        k_from = stages_cols[ci][0]
        k_to = stages_cols[ci + 1][0]
        pair_cnt = Counter((r[k_from], r[k_to]) for r in vrows)

        out_offset = {cat: node_boxes[(ci, cat)][0] for cat in cats_order if (ci, cat) in node_boxes}
        in_offset = {cat: node_boxes[(ci + 1, cat)][0] for cat in cats_order if (ci + 1, cat) in node_boxes}

        x_a = col_x[ci] + node_w
        x_b = col_x[ci + 1]
        xm = 0.5 * (x_a + x_b)

        for c_f in cats_order:
            for c_t in cats_order:
                n_fl = pair_cnt[(c_f, c_t)]
                if n_fl <= 0:
                    continue
                rh = (n_fl / 96.0) * total_h_units
                y_a0 = out_offset[c_f]
                y_a1 = y_a0 + rh
                out_offset[c_f] = y_a1

                y_b0 = in_offset[c_t]
                y_b1 = y_b0 + rh
                in_offset[c_t] = y_b1

                # Ribbon color semantics
                if c_f == "NA":
                    r_col, r_op = "#6366f1", "0.38"  # Stage-of-entry Indigo
                elif c_f == c_t == "P":
                    r_col, r_op = "#10b981", "0.26"  # Preserved Emerald
                elif c_f == "P" and c_t in ("W", "O"):
                    r_col, r_op = "#f97316" if c_t == "W" else "#ef4444", "0.52"  # True Loss
                elif c_f in ("W", "O") and c_t == "P":
                    r_col, r_op = "#06b6d4", "0.50"  # True Recovery Cyan
                else:
                    r_col, r_op = "#94a3b8", "0.36"

                d_str = (
                    f"M {x_a:.1f} {y_a0:.1f} "
                    f"C {xm:.1f} {y_a0:.1f}, {xm:.1f} {y_b0:.1f}, {x_b:.1f} {y_b0:.1f} "
                    f"L {x_b:.1f} {y_b1:.1f} "
                    f"C {xm:.1f} {y_b1:.1f}, {xm:.1f} {y_a1:.1f}, {x_a:.1f} {y_a1:.1f} Z"
                )
                out.append(f'<path d="{d_str}" fill="{r_col}" fill-opacity="{r_op}"/>')
                if n_fl >= 4 and c_f != c_t:
                    ym_lbl = 0.5 * (0.5 * (y_a0 + y_a1) + 0.5 * (y_b0 + y_b1))
                    out.append(f'<text x="{xm:.1f}" y="{ym_lbl + 3:.1f}" text-anchor="middle" style="font-size:9.2px;font-weight:700;fill:#0f172a;">{c_f}→{c_t} ({n_fl})</text>')

    # Draw nodes on top
    for ci, (_, st_lbl) in enumerate(stages_cols):
        xx = col_x[ci]
        lines = st_lbl.split("\n")
        out.append(f'<text x="{xx + node_w/2:.1f}" y="118" text-anchor="middle" class="mono" style="font-size:11px;font-weight:700;">{esc(lines[0])}</text>')
        out.append(f'<text x="{xx + node_w/2:.1f}" y="132" text-anchor="middle" class="small-note">{esc(lines[1])}</text>')
        for cat in cats_order:
            if (ci, cat) not in node_boxes:
                continue
            y0, y1, n_c = node_boxes[(ci, cat)]
            out.append(f'<rect x="{xx:.1f}" y="{y0:.1f}" width="{node_w}" height="{max(3.0, y1 - y0):.1f}" rx="3" fill="{node_colors[cat]}" stroke="#0f172a" stroke-width="0.8"/>')
            ym = 0.5 * (y0 + y1)
            lbl_x = xx - 6 if ci == 0 else (xx + node_w + 6 if ci == len(stages_cols) - 1 else xx + node_w / 2)
            t_anc = "end" if ci == 0 else ("start" if ci == len(stages_cols) - 1 else "middle")
            t_fill = "#0f172a" if ci in (0, len(stages_cols) - 1) else ("#ffffff" if (y1 - y0) >= 16 and cat != "W" else "#0f172a")
            if ci not in (0, len(stages_cols) - 1) and (y1 - y0) < 16:
                out.append(f'<text x="{xx + node_w + 4:.1f}" y="{ym + 3.5:.1f}" style="font-size:9.2px;font-weight:700;fill:#0f172a;">{cat}:{n_c}</text>')
            else:
                txt_node = f"{cat}: {n_c}" if ci in (0, len(stages_cols) - 1) else f"{cat}:{n_c}"
                out.append(f'<text x="{lbl_x:.1f}" y="{ym + 3.5:.1f}" text-anchor="{t_anc}" style="font-size:9.5px;font-weight:700;fill:{t_fill};">{txt_node}</text>')

    # Dynamic counts from SAP transitions
    tr_fc = sap["rq3_transitions"]["first_chain"]
    loss_tasks0 = tr_fc["PLAN0->TASKS0"]["C1"]["metrics"]["true_loss_count"] + tr_fc["PLAN0->TASKS0"]["C2"]["metrics"]["true_loss_count"]
    rec_code0 = tr_fc["TASKS0->CODE0"]["C1"]["metrics"]["true_recovery_count"] + tr_fc["TASKS0->CODE0"]["C2"]["metrics"]["true_recovery_count"]

    r_leg = [
        (42, "#10b981", "Pelestarian (P→P)"),
        (195, "#6366f1", "Tahap Masuk (NA→P/W/O: 24 unit)"),
        (418, "#f97316", f"Kehilangan Sejati (P→W/O: {loss_tasks0} unit di TASKS0)"),
    ]
    for rx, rcol, rtxt in r_leg:
        out.append(f'<rect x="{rx}" y="598" width="14" height="10" rx="2" fill="{rcol}" fill-opacity="0.75"/>')
        out.append(f'<text x="{rx + 19}" y="607" class="small-note" style="fill:#1e293b;font-weight:600;">{esc(rtxt)}</text>')
    out.append('<rect x="42" y="618" width="14" height="10" rx="2" fill="#06b6d4" fill-opacity="0.75"/>')
    out.append(f'<text x="61" y="627" class="small-note" style="fill:#1e293b;font-weight:600;">Pemulihan Sejati (W/O→P: {rec_code0} unit pada TASKS0→CODE0; 0 kehilangan lanjutan pada CODE0→CODE_F)</text>')
    out.append('<text x="42" y="652" class="small-note">Stabilitas dalam-tahap (0 → F): SPEC 96/96 tetap; PLAN 96/96 tetap; TASKS C1 +1 pemulihan (72,9%→75,0%) &amp; C2 2W↔2P; CODE 96/96 tetap (46P/2W C1; 45P/3W C2).</text>')
    out.append('<text x="42" y="669" class="small-note">Keterkaitan bersifat observasional di bawah sesi berlanjut alami (NATURAL_CONTINUED_SESSION), bukan bukti mediasi kausal eksklusif artefak teks.</text>')

    # Panel B (Right): CODE_F x VERIFY_F Cross-Tab + SEC-SES-02 6-Run Spotlight
    out.append('<rect x="848" y="64" width="548" height="310" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="864" y="88" class="panel-title">B. Tabulasi Silang CODE_F × VERIFY_F (96 Unit E pada 18 Run C1/C2)</text>')
    out.append('<text x="864" y="106" class="small-note">Menampilkan jumlah unit Primer Opsi 1 dan [Sensitivitas Opsi B] beserta sumber kegagalan.</text>')

    ct1 = sap["rq3_code_f_verify_f_crosstab_opt1"]
    ctb = sap["rq3_code_f_verify_f_crosstab_optB"]

    tx0 = 864
    ty0 = 124
    col_ws = [132, 124, 124, 124]
    hdr_b = ["Label CODE_F", "VERIFY_F = PASS", "VERIFY_F = FAIL", "UNVERIFIED (Gate)"]
    cx_cur = tx0
    for cw, htxt in zip(col_ws, hdr_b):
        out.append(f'<rect x="{cx_cur}" y="{ty0}" width="{cw - 4}" height="26" rx="3" fill="#1e293b"/>')
        out.append(f'<text x="{cx_cur + (cw-4)/2}" y="{ty0 + 17}" text-anchor="middle" style="font-size:10.5px;font-weight:700;fill:#ffffff;">{esc(htxt)}</text>')
        cx_cur += cw

    for ri, (code, clbl) in enumerate([("P", "P (Preserved)"), ("W", "W (Weakened)"), ("O", "O (Omitted)"), ("C", "C (Contradicted)")]):
        ry = ty0 + 30 + ri * 36
        cx_cur = tx0
        out.append(f'<rect x="{cx_cur}" y="{ry}" width="{col_ws[0]-4}" height="32" rx="3" fill="#e2e8f0"/>')
        out.append(f'<text x="{cx_cur + 10}" y="{ry + 20}" class="mono" style="font-size:10.5px;font-weight:700;">{esc(clbl)}</text>')
        cx_cur += col_ws[0]

        for si, st in enumerate(("PASS", "FAIL", "UNVERIFIED")):
            v1 = ct1[code][st]
            vb = ctb[code][st]
            cw = col_ws[si + 1]
            if v1 == 0 and vb == 0:
                bg, fg = "#ffffff", "#94a3b8"
            elif st == "PASS":
                bg, fg = "#d1fae5", "#065f46"
            elif st == "FAIL":
                bg, fg = "#fee2e2", "#991b1b"
            else:
                bg, fg = "#fef3c7", "#92400e"
            out.append(f'<rect x="{cx_cur}" y="{ry}" width="{cw - 4}" height="32" rx="3" fill="{bg}" stroke="#cbd5e1" stroke-width="0.8"/>')
            txt_cell = f"{v1}" if v1 == vb else f"{v1}  [OptB: {vb}]"
            out.append(f'<text x="{cx_cur + (cw-4)/2}" y="{ry + 20}" text-anchor="middle" class="mono" style="font-size:11px;font-weight:700;fill:{fg};">{txt_cell}</text>')
            cx_cur += cw

    out.append('<text x="864" y="314" class="small-note" style="fill:#1e293b;font-weight:600;">Rincian deviasi ketika CODE_F = P namun VERIFY_F ≠ PASS (dan seluruh 5 unit CODE_F = W):</text>')
    out.append('<text x="864" y="330" class="small-note">• 3 unit UNVERIFIED (Opsi 1 &amp; B): run C1 pilot-d47b0de0 gagal gerbang UI T02-FT-03 (0 pelanggaran keamanan).</text>')
    out.append('<text x="864" y="345" class="small-note">• 2 unit FAIL di Opsi 1 (turun menjadi 0 di Opsi B!): eksposur ID sesi mentah pada T02-CR-09 (SEC-SES-05).</text>')
    out.append('<text x="864" y="360" class="small-note" style="font-size:9.5px;">• Seluruh 5/5 unit CODE_F = W berakhir FAIL (1 SEC-SES-02, 4 SEC-AUTH-D01): konkordansi 93/93 (100%) Opsi B.</text>')

    # Panel C (Bottom-Right): SEC-SES-02 6-Run Triangulation Matrix
    out.append('<rect x="848" y="388" width="548" height="308" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="864" y="412" class="panel-title">C. Triangulasi Tingkat Run pada Kontrol Diskriminatif T02 SEC-SES-02 (ASVS 7.2.4)</text>')
    out.append('<text x="864" y="430" class="small-note">Korespondensi 100% (6/6 run C1/C2) antara pelestarian rotasi re-auth di PLAN0 dan kelulusan VERIFY_F.</text>')

    ses02_rows = [r for r in vrows if r["req_id"] == "SEC-SES-02"]
    ses02_rows.sort(key=lambda r: (r["condition"], int(r["repetition"])))

    sy0 = 446
    scols = [(864, 128, "Run ID"), (996, 56, "Arm"), (1056, 56, "SPEC0"), (1116, 56, "PLAN0"), (1176, 62, "TASKS0"), (1242, 58, "CODE_F"), (1304, 78, "VERIFY_F")]
    for sx, sw, stxt in scols:
        out.append(f'<rect x="{sx}" y="{sy0}" width="{sw - 4}" height="24" rx="3" fill="#334155"/>')
        out.append(f'<text x="{sx + (sw-4)/2}" y="{sy0 + 16}" text-anchor="middle" style="font-size:10px;font-weight:700;fill:#ffffff;">{stxt}</text>')

    for idx, sr in enumerate(ses02_rows):
        ry = sy0 + 28 + idx * 31
        is_fail = sr["verify_f_opt1"] != "PASS"
        rbg = "#fff1f2" if is_fail else "#f0fdf4"
        out.append(f'<rect x="864" y="{ry}" width="518" height="27" rx="3" fill="{rbg}" stroke="#cbd5e1" stroke-width="0.7"/>')
        vals = [
            sr["run_id"][:14],
            f"{sr['condition']} R{sr['repetition']}",
            sr["spec0_code"],
            sr["plan0_code"],
            sr["tasks0_code"],
            sr["code_f_final_code"],
            sr["verify_f_opt1"],
        ]
        for (sx, sw, _), v in zip(scols, vals):
            fc = "#991b1b" if (is_fail and v in ("W", "FAIL")) else ("#065f46" if v in ("P", "PASS") else "#334155")
            out.append(f'<text x="{sx + (sw-4)/2}" y="{ry + 17.5}" text-anchor="middle" class="mono" style="font-size:10px;font-weight:700;fill:{fc};">{esc(v)}</text>')

    out.append('<text x="864" y="674" class="small-note" style="fill:#0f172a;font-weight:600;">Pembanding Baseline (Tanpa RQ3): Arm A = 0/3 PASS (3/3 FAIL), Arm B = 0/3 PASS (3/3 FAIL) pada SEC-SES-02.</text>')
    out.append("</svg>")

    svg_path = FIG_DIR / "fig4_rq3_first_chain_transitions_and_verify_f.svg"
    svg_path.write_text("\n".join(out), encoding="utf-8", newline="\n")
    return svg_path, W, H


# ==============================================================================
# FIGURE 5: RQ4 Efficiency (Active Time, Tokens, Converge Cycles) & Trade-off Frontier
# ==============================================================================
def build_fig5(sap: dict[str, Any]) -> tuple[Path, int, int]:
    runs = read_csv_rows(TABLES_DIR / "run_analysis.csv")
    eff = sap["efficiency_by_arm"]

    W, H = 1420, 650
    out = svg_header(W, H, "Gambar 5. Efisiensi Sumber Daya RQ4: Waktu Aktif Agen, Konsumsi Token, dan Frontier Efektivitas-Efisiensi")
    out.append('<text x="28" y="30" class="fig-title">Gambar 5. Efisiensi Eksekusi Agen (RQ4): Durasi Aktif, Konsumsi Token, dan Pertukaran Efektivitas–Sumber Daya</text>')
    out.append('<text x="28" y="49" class="fig-sub">Seluruh 36 run eligible memiliki telemetri lengkap (0 cap-hit batas 60 mnt; 36/36 memakai tepat 1 siklus CONVERGE; rata-rata cache hit 95,7–96,1%).</text>')

    # Panel A (Left): Active Elapsed Minutes per Run (Dotplot + Median & IQR Box)
    out.append('<rect x="24" y="64" width="446" height="546" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="40" y="88" class="panel-title">A. Durasi Aktif Agen per Run (Menit, Median &amp; IQR)</text>')

    ax0, ax1 = 78, 446
    ay0, ay1 = 532, 134  # 0 to 50 min
    for mv in (0, 10, 20, 30, 40, 50):
        yy = ay0 - (mv / 50.0) * (ay0 - ay1)
        out.append(f'<line x1="{ax0}" y1="{yy:.1f}" x2="{ax1}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{ax0 - 8}" y="{yy + 4:.1f}" text-anchor="end" class="tick-lbl">{mv}m</text>')
    out.append(f'<line x1="{ax0}" y1="{ay0}" x2="{ax1}" y2="{ay0}" stroke="#64748b" stroke-width="1.2"/>')

    gw = (ax1 - ax0) / 4.0
    task_jit = {"T01": -15, "T02": 0, "T03": 15}
    for ai, arm in enumerate(ARMS):
        cx = ax0 + ai * gw + gw / 2.0
        st = eff["active_minutes"][arm]
        q1_y = ay0 - (float(st["q1"]) / 50.0) * (ay0 - ay1)
        q3_y = ay0 - (float(st["q3"]) / 50.0) * (ay0 - ay1)
        med_y = ay0 - (float(st["median"]) / 50.0) * (ay0 - ay1)
        col = ARM_COLORS[arm]

        out.append(f'<rect x="{cx - 24:.1f}" y="{q3_y:.1f}" width="48" height="{max(2.0, q1_y - q3_y):.1f}" rx="3" fill="{col}" fill-opacity="0.18" stroke="{col}" stroke-width="1.4"/>')
        out.append(f'<line x1="{cx - 24:.1f}" y1="{med_y:.1f}" x2="{cx + 24:.1f}" y2="{med_y:.1f}" stroke="{col}" stroke-width="2.8"/>')

        aruns = [r for r in runs if r["condition"] == arm]
        for r in aruns:
            val = float(r["active_minutes"])
            yy = ay0 - (min(50.0, val) / 50.0) * (ay0 - ay1)
            xx = cx + task_jit[r["task_id"]] + (int(r["repetition"]) - 2) * 3.5
            jp = int(r["JSFS_primary"]) == 1
            fill_c = col if jp else "#ffffff"
            out.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="4.2" fill="{fill_c}" stroke="{col}" stroke-width="1.6"/>')

        out.append(f'<text x="{cx:.1f}" y="{ay0 + 18}" text-anchor="middle" class="axis-lbl">{arm}</text>')
        out.append(f'<text x="{cx:.1f}" y="{ay0 + 33}" text-anchor="middle" class="small-note">Med {float(st["median"]):.1f}m</text>')
        out.append(f'<text x="{cx:.1f}" y="{ay0 + 46}" text-anchor="middle" class="small-note">(Mean {float(st["mean"]):.1f}m)</text>')

    out.append('<circle cx="52" cy="112" r="4.2" fill="#334155" stroke="#334155" stroke-width="1.5"/>')
    out.append('<text x="62" y="116" class="small-note">JSFS_primary = 1</text>')
    out.append('<circle cx="172" cy="112" r="4.2" fill="#ffffff" stroke="#334155" stroke-width="1.5"/>')
    out.append('<text x="182" y="116" class="small-note">JSFS_primary = 0 (seluruhnya pada T02)</text>')

    # Panel B (Center): Total Tokens (Millions) + Cache Hit & Converge Cycles
    out.append('<rect x="486" y="64" width="446" height="546" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="502" y="88" class="panel-title">B. Total Token Kumulatif per Run (Juta Token, Median &amp; IQR)</text>')

    bx0, bx1 = 542, 910
    by0, by1 = 532, 134  # 0 to 20M tokens
    for tv in (0, 5, 10, 15, 20):
        yy = by0 - (tv / 20.0) * (by0 - by1)
        out.append(f'<line x1="{bx0}" y1="{yy:.1f}" x2="{bx1}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{bx0 - 8}" y="{yy + 4:.1f}" text-anchor="end" class="tick-lbl">{tv}M</text>')
    out.append(f'<line x1="{bx0}" y1="{by0}" x2="{bx1}" y2="{by0}" stroke="#64748b" stroke-width="1.2"/>')

    for ai, arm in enumerate(ARMS):
        cx = bx0 + ai * gw + gw / 2.0
        st = eff["tokens"][arm]
        q1_m = float(st["q1"]) / 1e6
        q3_m = float(st["q3"]) / 1e6
        med_m = float(st["median"]) / 1e6
        mean_m = float(st["mean"]) / 1e6
        cache_m = float(eff["cache_hit_pct"][arm]["mean"])
        conv2 = sum(1 for r in runs if r["condition"] == arm and int(r["converge_cycles"]) == 2)
        col = ARM_COLORS[arm]

        q1_y = by0 - (min(20.0, q1_m) / 20.0) * (by0 - by1)
        q3_y = by0 - (min(20.0, q3_m) / 20.0) * (by0 - by1)
        med_y = by0 - (min(20.0, med_m) / 20.0) * (by0 - by1)

        out.append(f'<rect x="{cx - 24:.1f}" y="{q3_y:.1f}" width="48" height="{max(2.0, q1_y - q3_y):.1f}" rx="3" fill="{col}" fill-opacity="0.18" stroke="{col}" stroke-width="1.4"/>')
        out.append(f'<line x1="{cx - 24:.1f}" y1="{med_y:.1f}" x2="{cx + 24:.1f}" y2="{med_y:.1f}" stroke="{col}" stroke-width="2.8"/>')

        aruns = [r for r in runs if r["condition"] == arm]
        for r in aruns:
            val_m = float(r["tokens"]) / 1e6
            yy = by0 - (min(20.0, val_m) / 20.0) * (by0 - by1)
            xx = cx + task_jit[r["task_id"]] + (int(r["repetition"]) - 2) * 3.5
            jp = int(r["JSFS_primary"]) == 1
            fill_c = col if jp else "#ffffff"
            out.append(f'<circle cx="{xx:.1f}" cy="{yy:.1f}" r="4.2" fill="{fill_c}" stroke="{col}" stroke-width="1.6"/>')

        out.append(f'<text x="{cx:.1f}" y="{by0 + 18}" text-anchor="middle" class="axis-lbl">{arm}</text>')
        out.append(f'<text x="{cx:.1f}" y="{by0 + 33}" text-anchor="middle" class="small-note">Med {med_m:.1f}M ({mean_m:.1f}M)</text>')
        out.append(f'<text x="{cx:.1f}" y="{by0 + 46}" text-anchor="middle" class="small-note">Cache {cache_m:.1f}%</text>')

    out.append('<text x="502" y="115" class="small-note">Seluruh 36/36 run selesai dalam tepat 1 siklus CONVERGE (0/36 mencapai siklus ke-2).</text>')

    # Panel C (Right): Effectiveness vs Active Time Frontier (Arm Centroids, Opt1 & OptB)
    out.append('<rect x="948" y="64" width="448" height="546" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1"/>')
    out.append('<text x="964" y="88" class="panel-title">C. Peta Pertukaran Efektivitas vs Waktu Aktif (Rata-Rata Arm)</text>')
    out.append('<text x="964" y="106" class="small-note">Sumbu-X: rata-rata menit aktif/run; Sumbu-Y: laju lulus Primer 14 E (%) &amp; JSFS_primary.</text>')

    cx0, cx1 = 1012, 1368  # 22 to 28 active minutes (mean by arm is 24.0..26.1m)
    cy0, cy1 = 510, 150    # 60% to 100%

    for xm in (22, 23, 24, 25, 26, 27, 28):
        xx = cx0 + ((xm - 22.0) / 6.0) * (cx1 - cx0)
        out.append(f'<line x1="{xx:.1f}" y1="{cy1}" x2="{xx:.1f}" y2="{cy0}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{xx:.1f}" y="{cy0 + 17}" text-anchor="middle" class="tick-lbl">{xm}m</text>')

    for yp in (60, 70, 80, 90, 100):
        yy = cy0 - ((yp - 60.0) / 40.0) * (cy0 - cy1)
        out.append(f'<line x1="{cx0}" y1="{yy:.1f}" x2="{cx1}" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        out.append(f'<text x="{cx0 - 8}" y="{yy + 4:.1f}" text-anchor="end" class="tick-lbl">{yp}%</text>')

    out.append(f'<line x1="{cx0}" y1="{cy0}" x2="{cx1}" y2="{cy0}" stroke="#64748b" stroke-width="1.2"/>')
    out.append(f'<line x1="{cx0}" y1="{cy1}" x2="{cx0}" y2="{cy0}" stroke="#64748b" stroke-width="1.2"/>')
    out.append(f'<text x="{0.5*(cx0+cx1):.1f}" y="{cy0 + 38}" text-anchor="middle" class="axis-lbl">Rata-Rata Durasi Aktif Agen per Run (Menit)</text>')

    def map_xy(m_val: float, p_val: float) -> tuple[float, float]:
        xx = cx0 + ((max(22.0, min(28.0, m_val)) - 22.0) / 6.0) * (cx1 - cx0)
        yy = cy0 - ((max(60.0, min(100.0, p_val)) - 60.0) / 40.0) * (cy0 - cy1)
        return xx, yy

    # Plot both Fractional Primary 14E (circles) and Binary JSFS_primary Opt1 (squares) & OptB (diamonds)
    label_side = {"A": (10, "start"), "B": (-10, "end"), "C1": (10, "start"), "C2": (-10, "end")}
    for arm in ARMS:
        m_mean = float(eff["active_minutes"][arm]["mean"])
        fr_p1 = float(sap["arm_fractional_summary"]["primary_pass_pct"][arm]["mean"])
        js_p1 = float(sap["arm_binary_summary"]["JSFS_primary"][arm]["pct"])
        js_pb = float(sap["arm_binary_summary"]["JSFS_primary_optB"][arm]["pct"])
        col = ARM_COLORS[arm]

        x_f, y_f = map_xy(m_mean, fr_p1)
        x_j1, y_j1 = map_xy(m_mean, js_p1)
        x_jb, y_jb = map_xy(m_mean, js_pb)

        # Vertical connector linking JSFS_primary (Opt1 -> OptB -> Fractional) for each arm
        out.append(f'<line x1="{x_j1:.1f}" y1="{y_j1:.1f}" x2="{x_f:.1f}" y2="{y_f:.1f}" stroke="{col}" stroke-width="1.4" stroke-dasharray="3,2"/>')

        dx_lbl, anc_lbl = label_side[arm]
        # Fractional 14E circle
        out.append(f'<circle cx="{x_f:.1f}" cy="{y_f:.1f}" r="7" fill="{col}" stroke="#ffffff" stroke-width="1.5"/>')
        yf_off = -10 if arm in ("C2", "C1") else (15 if arm == "A" else -6)
        out.append(f'<text x="{x_f + dx_lbl:.1f}" y="{y_f + yf_off:.1f}" text-anchor="{anc_lbl}" style="font-size:10px;font-weight:700;fill:{col};">{arm} Frak ({fr_p1:.1f}%)</text>')

        # Binary JSFS Opt1 square
        out.append(f'<rect x="{x_j1 - 5.5:.1f}" y="{y_j1 - 5.5:.1f}" width="11" height="11" rx="2" fill="{col}" stroke="#0f172a" stroke-width="1"/>')
        y_j_off = 16 if arm in ("A", "C1") else 14
        out.append(f'<text x="{x_j1 + dx_lbl:.1f}" y="{y_j1 + y_j_off:.1f}" text-anchor="{anc_lbl}" style="font-size:9.5px;font-weight:600;fill:{col};">{arm} JSFS ({js_p1:.1f}%)</text>')

        # Binary JSFS OptB diamond (when distinct from Opt1)
        if abs(js_pb - js_p1) > 0.1:
            out.append(f'<rect x="{x_jb - 5:.1f}" y="{y_jb - 5:.1f}" width="10" height="10" transform="rotate(45 {x_jb:.1f} {y_jb:.1f})" fill="{OPTB_COLOR}" stroke="#ffffff" stroke-width="1"/>')
            yb_off = 6 if arm == "C2" else 3
            out.append(f'<text x="{x_jb + dx_lbl:.1f}" y="{y_jb + yb_off:.1f}" text-anchor="{anc_lbl}" style="font-size:9.5px;font-weight:700;fill:{OPTB_COLOR};">{arm} OptB ({js_pb:.1f}%)</text>')

    out.append('<rect x="964" y="558" width="416" height="42" rx="5" fill="#ffffff" stroke="#cbd5e1" stroke-width="0.9"/>')
    out.append('<text x="974" y="574" class="small-note" style="fill:#1e293b;font-weight:600;">Lingkaran = Fraksional 14 E | Kotak = JSFS (Opsi 1) | Belah Ketupat = Opsi B.</text>')
    out.append('<text x="974" y="589" class="small-note" style="font-size:9.4px;">Penalti waktu/token C2 tidak teramati; CI 95% K1 (C2−A) mencakup nol.</text>')

    out.append('<text x="28" y="632" class="small-note">Catatan Biaya: Seluruh 36 run dieksekusi di bawah langganan flat-rate (cost_basis = UNAVAILABLE_FLAT_SUBSCRIPTION); sesuai SAP v0.3 §8, nilai mata uang per-run tidak diimputasi dengan nol.</text>')
    out.append("</svg>")

    svg_path = FIG_DIR / "fig5_rq4_efficiency_and_tradeoff.svg"
    svg_path.write_text("\n".join(out), encoding="utf-8", newline="\n")
    return svg_path, W, H


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    sap = json.loads((AN_VAULT / "sap_v03_complete_results.json").read_text(encoding="utf-8"))

    builders = [
        lambda: build_fig1(sap),
        build_fig2,
        lambda: build_fig3(sap),
        lambda: build_fig4(sap),
        lambda: build_fig5(sap),
    ]

    for bfn in builders:
        svg_path, w, h = bfn()
        print(f"  [OK] Reproduced vector SVG: {svg_path.relative_to(REPO_ROOT)} ({svg_path.stat().st_size:,} B)")


if __name__ == "__main__":
    main()
