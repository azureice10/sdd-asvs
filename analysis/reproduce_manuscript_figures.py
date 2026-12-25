"""Regenerate Figures 1-5 of the manuscript as English-language SVG files (standard library only).

Output: figures_manuscript/figure1.svg ... figure5.svg
Numbering and content follow the manuscript. Styling may differ slightly from the typeset version.
Every plotted value is read from data/tables/; Figure 1 is a schematic of the study design.
"""

from __future__ import annotations

import csv
import html
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "data" / "tables"
OUT = ROOT / "figures_manuscript"
ARMS = ["A", "B", "C1", "C2"]
TASKS = ["T01", "T02", "T03"]
BLUE, ORANGE, GREY, INK = "#1f5fa8", "#b85c0e", "#5f5f5f", "#111111"
W = 468.0  # 6.5 inches in points


def rows(name: str) -> list[dict[str, str]]:
    with (TABLES / name).open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class Svg:
    def __init__(self, height: float, title: str) -> None:
        self.h, self.title, self.parts = height, title, []

    def text(self, x, y, s, size=7.5, anchor="start", color=INK, weight="normal", rotate=None) -> None:
        r = f' transform="rotate({rotate} {x:.2f} {y:.2f})"' if rotate is not None else ""
        self.parts.append(
            f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" text-anchor="{anchor}" fill="{color}" '
            f'font-weight="{weight}"{r}>{html.escape(str(s))}</text>')

    def line(self, x1, y1, x2, y2, color=INK, width=0.8, dash=None, arrow=False) -> None:
        extra = (f' stroke-dasharray="{dash}"' if dash else "") + (' marker-end="url(#arrow)"' if arrow else "")
        self.parts.append(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{color}" stroke-width="{width}"{extra}/>')

    def path(self, pts, color=INK, width=0.8, arrow=False) -> None:
        d = " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)
        self.parts.append(f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{width}"' + (' marker-end="url(#arrow)"' if arrow else "") + "/>")

    def rect(self, x, y, w, h, fill="none", stroke=INK, width=0.6, rx=0.0) -> None:
        self.parts.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')

    def mark(self, kind, x, y, color, r=3.0, filled=True) -> None:
        style = f'fill="{color if filled else "none"}" stroke="{color}" stroke-width="1.1"'
        if kind == "circle":
            self.parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r}" {style}/>')
        elif kind == "square":
            self.parts.append(f'<rect x="{x - r:.2f}" y="{y - r:.2f}" width="{2 * r}" height="{2 * r}" {style}/>')
        else:
            self.parts.append(f'<polygon points="{x:.2f},{y - r * 1.15:.2f} {x - r:.2f},{y + r * 0.8:.2f} {x + r:.2f},{y + r * 0.8:.2f}" {style}/>')

    def save(self, name: str) -> Path:
        OUT.mkdir(exist_ok=True)
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:g} {self.h:g}" width="6.5in" height="{self.h / 72:.3f}in" '
                f'font-family="Arial, Helvetica, sans-serif">\n<title>{html.escape(self.title)}</title>\n'
                '<defs><marker id="arrow" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="6" markerHeight="6" orient="auto">'
                f'<path d="M0,0 L8,4 L0,8 z" fill="{INK}"/></marker></defs>\n<rect width="100%" height="100%" fill="#ffffff"/>\n')
        p = OUT / name
        p.write_text(head + "\n".join(self.parts) + "\n</svg>\n", encoding="utf-8", newline="\n")
        return p


def shade(frac: float) -> str:
    """White (0) to mid blue (1); black text stays readable on every step."""
    lo, hi = (255, 255, 255), (122, 168, 214)
    return "#" + "".join(f"{round(a + (b - a) * frac):02x}" for a, b in zip(lo, hi))


def figure1() -> Path:
    s = Svg(196, "Study workflow")
    s.rect(6, 8, 100, 56, fill="#dce7f2", rx=3)
    for i, t in enumerate(["Randomized blocks", "3 tasks × 3 repetitions", "× 4 constitutions", "(A, B, C1, C2)"]):
        s.text(56, 22 + 11 * i, t, anchor="middle")
    xs = [136 + 67 * i for i in range(5)]
    for i, (x, t) in enumerate(zip(xs, ["Specify", "Plan", "Tasks", "Implement", "Converge"])):
        s.rect(x, 18, 56, 36, rx=3)
        s.text(x + 28, 39, t, anchor="middle", weight="bold")
        s.line(106 if i == 0 else xs[i - 1] + 56, 36, x - 0.5, 36, arrow=True)
    s.path([(136, 58), (136, 66), (412, 66), (412, 58)])
    s.rect(136, 86, 146, 36, rx=3)
    s.text(209, 101, "8 stage snapshots", anchor="middle")
    s.text(209, 112, "(C1 and C2 only, 18 runs)", anchor="middle")
    s.line(209, 66, 209, 85.5, arrow=True)
    s.rect(316, 86, 144, 36, rx=3)
    s.text(388, 101, "Frozen final code", anchor="middle")
    s.text(388, 112, "(all 36 runs)", anchor="middle")
    s.line(432, 54, 432, 85.5, arrow=True)
    s.rect(6, 142, 100, 42, fill="#dce7f2", rx=3)
    for i, t in enumerate(["Six locks sealed,", "then unblinding", "and analysis"]):
        s.text(56, 155 + 11 * i, t, anchor="middle")
    s.rect(136, 142, 146, 42, rx=3)
    s.text(209, 160, "Propagation coding (RQ3)", anchor="middle")
    s.text(209, 171, "16 explicit anchors, 2 raters", anchor="middle")
    s.rect(316, 142, 144, 42, rx=3)
    s.text(388, 160, "Functional tests, security tests", anchor="middle")
    s.text(388, 171, "and code review, 26 anchors", anchor="middle")
    s.line(209, 122, 209, 141.5, arrow=True)
    s.line(388, 122, 388, 141.5, arrow=True)
    s.line(136, 163, 106.5, 163, arrow=True)
    s.path([(388, 184), (388, 191), (56, 191), (56, 184.5)], arrow=True)
    return s.save("figure1.svg")


def signed(v: float) -> str:
    return "0.0" if abs(v) < 0.05 else f"{v:+.1f}".replace("-", "−")


def figure2() -> Path:
    ref = {(r["outcome"], r["contrast_id"]): r for r in rows("contrast_summary.csv")}
    s = Svg(196, "Paired differences in joint success with 95% Tango intervals")
    x0, x1, lo, hi = 92.0, 346.0, -45.0, 65.0
    px = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    s.mark("circle", 128, 9, BLUE)
    s.text(136, 12, "Option 1 (primary)")
    s.mark("square", 232, 9, ORANGE)
    s.text(240, 12, "Option B (sensitivity)")
    s.line(px(0), 18, px(0), 164, color=GREY, dash="3,2")
    for i, (k, lab) in enumerate([("K1", "C2 − A"), ("K2", "C2 − B"), ("K3", "C1 − B"), ("K4", "C2 − C1"), ("K5", "B − A")]):
        y = 34 + 28 * i
        s.text(x0 - 8, y + 2.5, f"{k}: {lab}", anchor="end", size=8)
        for out, dy, col, kind in [("JSFS_primary", -5, BLUE, "circle"), ("JSFS_primary_optB", 5, ORANGE, "square")]:
            r = ref[(out, k)]
            d, a, b = (float(r[c]) for c in ("delta_pp", "tango_ci95_lower_pp", "tango_ci95_upper_pp"))
            s.line(px(a), y + dy, px(b), y + dy, color=col, width=1.5)
            s.mark(kind, px(d), y + dy, col)
            s.text(354, y + dy + 2.6, f"{signed(d)} [{signed(a)}, {signed(b)}]", color=col)
    s.line(x0, 18, x0, 164)
    s.line(x0, 164, x1, 164)
    for v in range(-40, 61, 20):
        s.line(px(v), 164, px(v), 167.5)
        s.text(px(v), 176, str(v).replace("-", "−"), anchor="middle")
    s.text((x0 + x1) / 2, 190, "Paired difference in joint success (percentage points)", anchor="middle", size=8)
    return s.save("figure2.svg")


def figure3() -> Path:
    n1, nb, unv, meta = defaultdict(int), defaultdict(int), defaultdict(int), {}
    for r in rows("anchor_verdicts_v03.csv"):
        k = (r["task_id"], r["req_id"], r["condition"])
        n1[k] += r["status_opt1"] == "PASS"
        nb[k] += r["status_optB"] == "PASS"
        unv[k] += r["status_opt1"] == "UNVERIFIED"
        group = "held-out" if r["exposure_group"] == "H" else "explicit" if r["outcome_tier"] == "PRIMARY" else "explicit, diagnostic"
        meta[k[:2]] = (["explicit", "explicit, diagnostic", "held-out"].index(group), group, r["official_asvs_id"].replace("v5.0.0-", "").replace("|", ", "))
    s = Svg(404, "Runs passing each anchor, out of three per arm")
    x0, cw, rh, y = 214.0, 62.0, 13.6, 22.0
    for i, a in enumerate(ARMS):
        s.text(x0 + cw * (i + 0.5), 15, a, anchor="middle", weight="bold", size=8.5)
    for t in TASKS:
        for req in sorted((k[1] for k in meta if k[0] == t), key=lambda q: (meta[(t, q)][0], q)):
            _, group, ids = meta[(t, req)]
            s.text(x0 - 5, y + 9.6, f"{t}  {req}  [{ids}]  {group}", anchor="end", size=7.2)
            for i, a in enumerate(ARMS):
                k = (t, req, a)
                s.rect(x0 + cw * i, y, cw, rh, fill=shade(n1[k] / 3), stroke="#8a8a8a", width=0.5)
                lab = f"{n1[k]}/3" + (f" → {nb[k]}/3" if nb[k] != n1[k] else "") + ("†" if unv[k] else "")
                s.text(x0 + cw * (i + 0.5), y + 9.6, lab, anchor="middle")
            y += rh
        y += 8
    return s.save("figure3.svg")


def figure4() -> Path:
    s = Svg(338, "Propagation under C1 and C2 combined")
    pooled = {(r["cohort_subset"], r["snapshot_id"]): r for r in rows("propagation_fixed_12e_summary.csv") if r["condition_group"] == "POOLED_C1_C2"}
    snaps = ["SPEC0", "SPEC_F", "PLAN0", "PLAN_F", "TASKS0", "TASKS_F", "CODE0", "CODE_F"]
    nice = lambda t: t.replace("_F", " F") if "_F" in t else t[:-1] + " 0"
    x0, x1, yb, yt = 38.0, 202.0, 292.0, 24.0
    px = lambda i: x0 + 8 + i * (x1 - x0 - 16) / 7
    py = lambda v: yb - v / 108 * (yb - yt)
    s.text(x0, 12, "(a)", weight="bold", size=9)
    s.line(x0, yt, x0, yb)
    s.line(x0, yb, x1, yb)
    for v in range(0, 101, 20):
        s.line(x0 - 3.5, py(v), x0, py(v))
        s.text(x0 - 5.5, py(v) + 2.6, v, anchor="end")
    s.text(11, (yt + yb) / 2, "Fully preserved (%)", anchor="middle", size=8, rotate=-90)
    for i, t in enumerate(snaps):
        s.line(px(i), yb, px(i), yb + 3.5)
        s.text(px(i) + 3, yb + 11, nice(t), anchor="end", rotate=-60)
    for cohort, col, kind, labels in [
        ("FIXED_12E", BLUE, "circle", {0: (4, -7), 2: (0, -7), 4: (-4, 12), 5: (6, 12), 7: (-2, -7)}),
        ("ENTRY_4E", ORANGE, "square", {2: (0, 12), 4: (-4, 12), 5: (6, 12), 7: (-2, 12)}),
    ]:
        pts = [(i, float(pooled[(cohort, t)]["full_preservation_pct"])) for i, t in enumerate(snaps) if int(pooled[(cohort, t)]["n_observable"])]
        s.path([(px(i), py(v)) for i, v in pts], color=col, width=1.5)
        for i, v in pts:
            s.mark(kind, px(i), py(v), col)
            if i in labels:
                dx, dy = labels[i]
                s.text(px(i) + dx, py(v) + dy, f"{v:.1f}", color=col, anchor="middle")
    s.text(x0 + 6, py(72), "12 anchors traced from", color=BLUE)
    s.text(x0 + 6, py(72) + 9.5, "the specification (n = 72)", color=BLUE)
    s.text(x0 + 6, py(24), "4 anchors entering at", color=ORANGE)
    s.text(x0 + 6, py(24) + 9.5, "the plan (n = 24)", color=ORANGE)

    link = rows("propagation_verify_link.csv")
    cols = [("SPEC 0", "spec0_code"), ("PLAN 0", "plan0_code"), ("TASKS 0", "tasks0_code"), ("CODE F", "code_f_final_code"), ("Verified", "verify_f_optB")]
    cnt, na, unv, tier = defaultdict(int), set(), set(), {}
    for r in link:
        k = (r["task_id"], r["req_id"])
        tier[k] = r["outcome_tier"] != "PRIMARY"
        for lab, c in cols:
            cnt[(k, lab)] += r[c] in ("P", "PASS")
            if r[c] == "NA":
                na.add((k, lab))
        if r["verify_f_optB"] == "UNVERIFIED":
            unv.add(k)
    gx, cw, rh, y = 304.0, 31.0, 15.4, 24.0
    s.text(gx, 12, "(b)", weight="bold", size=9)
    cx = [gx + cw * i + (5 if i == 4 else 0) for i in range(5)]
    for t in TASKS:
        for k in sorted((k for k in tier if k[0] == t), key=lambda q: (tier[q], q[1])):
            s.text(gx - 4, y + 10.4, f"{t} {k[1]}", anchor="end", size=7.2)
            for (lab, _), x in zip(cols, cx):
                missing = (k, lab) in na
                n = cnt[(k, lab)]
                s.rect(x, y, cw, rh, fill="#e4e4e4" if missing else shade(n / 6), stroke="#8a8a8a", width=0.5)
                s.text(x + cw / 2, y + 10.4, "n/a" if missing else f"{n}" + ("†" if lab == "Verified" and k in unv else ""), anchor="middle")
            y += rh
        y += 8
    for (lab, _), x in zip(cols, cx):
        s.text(x + cw / 2 + 3, y + 4, lab, anchor="end", rotate=-60)
    return s.save("figure4.svg")


def figure5() -> Path:
    data = rows("run_analysis.csv")
    s = Svg(178, "Resource use of each run by task and arm")
    marks = [("circle", BLUE), ("square", ORANGE), ("triangle", GREY)]
    for letter, x0, x1, col, div, top, step, lab in [
        ("(a)", 38, 222, "active_minutes", 1.0, 38, 10, "Active time (minutes)"),
        ("(b)", 274, 460, "tokens", 1e6, 18, 5, "Total tokens (millions)"),
    ]:
        yb, yt = 140.0, 20.0
        py = lambda v: yb - v / top * (yb - yt)
        s.text(x0, 12, letter, weight="bold", size=9)
        s.line(x0, yt, x0, yb)
        s.line(x0, yb, x1, yb)
        for v in range(0, top + 1, step):
            s.line(x0 - 3.5, py(v), x0, py(v))
            s.text(x0 - 5.5, py(v) + 2.6, v, anchor="end")
        s.text(x0 - 24, (yt + yb) / 2, lab, anchor="middle", size=8, rotate=-90)
        for i, a in enumerate(ARMS):
            c = x0 + (x1 - x0) * (i + 0.5) / 4
            s.text(c, yb + 11, a, anchor="middle", size=8)
            for j, t in enumerate(TASKS):
                for r in data:
                    if r["condition"] == a and r["task_id"] == t:
                        s.mark(marks[j][0], c + (j - 1) * 11, py(float(r[col]) / div), marks[j][1], r=2.6, filled=False)
            m = statistics.mean(float(r[col]) / div for r in data if r["condition"] == a)
            s.line(c - 17, py(m), c + 17, py(m), width=1.6)
    for (kind, col), t, x in zip(marks, TASKS, (132, 182, 232)):
        s.mark(kind, x, 168, col, r=2.6, filled=False)
        s.text(x + 7, 170.8, t)
    s.line(280, 168, 298, 168, width=1.6)
    s.text(303, 170.8, "Arm mean")
    return s.save("figure5.svg")


def main() -> None:
    for build in (figure1, figure2, figure3, figure4, figure5):
        print(f"  [OK] {build().relative_to(ROOT)}")


if __name__ == "__main__":
    main()
