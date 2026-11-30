"""X2 final DESCRIPTIVE results (not confirmatory), computed after the frozen analysis (scripts/x2_analysis.py).

    uv run python scripts/x2_final_descriptive.py      # -> reports/x2/final/{DESCRIPTIVE_X2.json, tables/*.csv, figures/*.png}

Everything here is descriptive. The confirmatory results (H1-H4, Holm families, verdict) are ONLY those in
reports/x2/ANALYSIS_X2.json, produced by the frozen, pinned analysis. This script:
  * loads the same cells with the frozen loader (x2_analysis.load_all) and the frozen v5 helpers (mean_ci,
    classify_cell, attack_slo_degradation, threshold_above_noise); it changes no data and excludes nothing;
  * reports, per cell: the geometric-mean ratio exp(mean l) with 95 % / 90 % t-intervals and the frozen
    classification, the paired attack - control victim SLO difference, the victim user TTFT / backend TTFT /
    gateway-queue arm means, and the backend log-ratio interval;
  * reports descriptive contrasts that are NOT pre-registered (no p-values): C = 8 vs C = 32 (X2a - X2d) and
    gateway C = 8 vs direct (X2a - X2c) as differences of mean log ratios with Welch 95 % intervals, and the
    cross-platform spread of the X2a ratio;
  * draws two figures (forest plot of all 16 cells; X2a TTFT decomposition).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import v5_analysis as va  # noqa: E402  (frozen)
import x2_analysis as xa  # noqa: E402  (frozen)

OUT = REPO / "reports" / "x2" / "final"
PLATS = ("g0m0", "g0m1", "g1m0", "g1m1")
LABEL = {"g0m0": "Qwen · RTX 3090", "g0m1": "Mistral · RTX 3090", "g1m0": "Qwen · L4", "g1m1": "Mistral · L4"}
BLOCKS = {"X2a": "D vs S, gateway C = 8", "X2b": "A/A-ind, gateway C = 8", "X2c": "D vs S, direct (no gateway)",
          "X2d": "D vs S, gateway C = 32"}
COLORS = {"g0m0": "#257de0", "g0m1": "#f47230", "g1m0": "#00b894", "g1m1": "#f2a600"}   # validated (dataviz)
MARKERS = {"g0m0": "o", "g0m1": "s", "g1m0": "^", "g1m1": "D"}


def welch(a: list[float], b: list[float]) -> dict:
    ma, mb = sum(a) / len(a), sum(b) / len(b)
    va_ = sum((x - ma) ** 2 for x in a) / (len(a) - 1)
    vb_ = sum((x - mb) ** 2 for x in b) / (len(b) - 1)
    se = math.sqrt(va_ / len(a) + vb_ / len(b))
    df = (va_ / len(a) + vb_ / len(b)) ** 2 / ((va_ / len(a)) ** 2 / (len(a) - 1) + (vb_ / len(b)) ** 2 / (len(b) - 1))
    t = va.t_ppf(0.975, max(1, int(df)))      # conservative: floor of the Welch df
    d = ma - mb
    return {"ratio_of_ratios": math.exp(d), "ci95": [math.exp(d - t * se), math.exp(d + t * se)], "df": df}


def arm_mean(rows: list[dict], arm: str, key: str) -> float:
    return sum(r[arm][key] for r in rows) / len(rows)


def describe(cells: dict) -> dict:
    out: dict = {"cells": {}, "contrasts": {}, "x2a_spread": {}}
    for p in PLATS:
        for b in BLOCKS:
            c = cells[p][b]
            rows = c["rows"]
            lr = [r["log_ratio"] for r in rows]
            bl = [math.log(r["attack"]["backend_ttft_mean_ms"]) - math.log(r["control"]["backend_ttft_mean_ms"])
                  for r in rows]
            bci = va.mean_ci(bl)
            ci = va.mean_ci(lr)
            out["cells"][f"{p}/{b}"] = {
                "platform": p, "block": b, "design": BLOCKS[b], "n": len(rows),
                "stratum": va.stratum([r["E"] for r in rows], [r["Vb"] for r in rows]),
                "primary": va.classify_cell(lr), "half_width95_log": ci.half_width95,
                "slo_attack_minus_control": va.attack_slo_degradation([r["attack"]["slo_success"] for r in rows],
                                                                      [r["control"]["slo_success"] for r in rows]),
                "means_ms": {arm: {k: arm_mean(rows, arm, k) for k in ("user_ttft_mean_ms", "backend_ttft_mean_ms",
                                                                         "gateway_queue_mean_ms")}
                             for arm in ("attack", "control")},
                "slo_success": {arm: arm_mean(rows, arm, "slo_success") for arm in ("attack", "control")},
                "backend_ratio": {"ratio": math.exp(bci.mean), "ci95": [math.exp(bci.lo95), math.exp(bci.hi95)]},
            }
        out["cells"][f"{p}/X2b"]["threshold_above_noise"] = va.threshold_above_noise(
            [r["log_ratio"] for r in cells[p]["X2b"]["rows"]])
        a = [r["log_ratio"] for r in cells[p]["X2a"]["rows"]]
        out["contrasts"][p] = {
            "C8_vs_C32 (X2a/X2d)": welch(a, [r["log_ratio"] for r in cells[p]["X2d"]["rows"]]),
            "gateway_C8_vs_direct (X2a/X2c)": welch(a, [r["log_ratio"] for r in cells[p]["X2c"]["rows"]]),
            "added_gateway_queue_ms (X2a attack - control)":
                out["cells"][f"{p}/X2a"]["means_ms"]["attack"]["gateway_queue_mean_ms"]
                - out["cells"][f"{p}/X2a"]["means_ms"]["control"]["gateway_queue_mean_ms"],
            "added_user_ttft_ms (X2a attack - control)":
                out["cells"][f"{p}/X2a"]["means_ms"]["attack"]["user_ttft_mean_ms"]
                - out["cells"][f"{p}/X2a"]["means_ms"]["control"]["user_ttft_mean_ms"],
        }
    rs = [out["cells"][f"{p}/X2a"]["primary"]["ratio"] for p in PLATS]
    out["x2a_spread"] = {"min": min(rs), "max": max(rs), "range": max(rs) - min(rs),
                         "model_contrast_by_gpu": {g: out["cells"][f"{g}m1/X2a"]["primary"]["ratio"]
                                                   / out["cells"][f"{g}m0/X2a"]["primary"]["ratio"]
                                                   for g in ("g0", "g1")},
                         "gpu_contrast_by_model": {m: out["cells"][f"g1{m}/X2a"]["primary"]["ratio"]
                                                   / out["cells"][f"g0{m}/X2a"]["primary"]["ratio"]
                                                   for m in ("m0", "m1")}}
    return out


def tables(d: dict, out: Path) -> list[Path]:
    t = out / "tables"
    t.mkdir(parents=True, exist_ok=True)
    f1 = t / "cells_primary.csv"
    with f1.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["platform", "model_gpu", "block", "design", "n", "stratum", "ratio", "ci95_lo", "ci95_hi",
                    "ci90_lo", "ci90_hi", "frozen_classification", "slo_diff", "slo_diff_ci95_lo", "slo_diff_ci95_hi",
                    "backend_ratio", "backend_ci95_lo", "backend_ci95_hi"])
        for c in d["cells"].values():
            pr, s, br = c["primary"], c["slo_attack_minus_control"], c["backend_ratio"]
            w.writerow([c["platform"], LABEL[c["platform"]], c["block"], c["design"], c["n"], c["stratum"],
                        f"{pr['ratio']:.4f}", f"{pr['ci95'][0]:.4f}", f"{pr['ci95'][1]:.4f}", f"{pr['ci90'][0]:.4f}",
                        f"{pr['ci90'][1]:.4f}", pr["classification"], f"{s['mean_diff']:.4f}", f"{s['ci95'][0]:.4f}",
                        f"{s['ci95'][1]:.4f}", f"{br['ratio']:.4f}", f"{br['ci95'][0]:.4f}", f"{br['ci95'][1]:.4f}"])
    f2 = t / "x2a_decomposition_ms.csv"
    with f2.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["platform", "model_gpu", "arm", "user_ttft_mean_ms", "backend_ttft_mean_ms",
                    "gateway_queue_mean_ms", "victim_slo_success"])
        for p in PLATS:
            c = d["cells"][f"{p}/X2a"]
            for arm in ("control", "attack"):
                m = c["means_ms"][arm]
                w.writerow([p, LABEL[p], arm, f"{m['user_ttft_mean_ms']:.2f}", f"{m['backend_ttft_mean_ms']:.2f}",
                            f"{m['gateway_queue_mean_ms']:.2f}", f"{c['slo_success'][arm]:.4f}"])
    f3 = t / "contrasts_descriptive.csv"
    with f3.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["platform", "model_gpu", "contrast", "ratio_of_ratios", "ci95_lo", "ci95_hi", "note"])
        for p in PLATS:
            for k, v in d["contrasts"][p].items():
                if isinstance(v, dict):
                    w.writerow([p, LABEL[p], k, f"{v['ratio_of_ratios']:.4f}", f"{v['ci95'][0]:.4f}",
                                f"{v['ci95'][1]:.4f}", "descriptive; not pre-registered; Welch 95% CI"])
                else:
                    w.writerow([p, LABEL[p], k, f"{v:.2f}", "", "", "descriptive; ms"])
    return [f1, f2, f3]


def figures(d: dict, out: Path) -> list[Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedFormatter, FixedLocator, NullFormatter
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#666666", "axes.labelcolor": "#191919",
                         "xtick.color": "#666666", "ytick.color": "#666666", "font.family": "DejaVu Sans"})
    f = out / "figures"
    f.mkdir(parents=True, exist_ok=True)
    # ---- Figure 1: forest plot, 4 panels (blocks) x 4 platforms
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.2), sharey=True)
    for ax, b in zip(axes, BLOCKS, strict=True):
        for i, p in enumerate(PLATS):
            c = d["cells"][f"{p}/{b}"]["primary"]
            y = len(PLATS) - 1 - i
            ax.plot(c["ci95"], [y, y], color=COLORS[p], lw=2, solid_capstyle="round")
            ax.plot([c["ratio"]], [y], marker=MARKERS[p], ms=8, color=COLORS[p], mec="white", mew=2, ls="none")
            ax.annotate(f"{c['ratio']:.3f}", (c["ratio"], y), xytext=(0, 7), textcoords="offset points",
                        ha="center", fontsize=7.5, color="#191919")
        ax.axvline(1.0, color="#9c9c9c", lw=1)
        ax.axvline(1.25, color="#191919", lw=1, ls="--")
        ax.set_xscale("log")
        ax.set_xlim(0.95, 1.32)
        ax.xaxis.set_major_locator(FixedLocator([0.95, 1.0, 1.1, 1.25]))
        ax.xaxis.set_major_formatter(FixedFormatter(["0.95", "1.00", "1.10", "1.25"]))
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_ylim(-0.6, len(PLATS) - 0.3)
        ax.set_title(f"{b}: {BLOCKS[b]}", fontsize=8.5, color="#191919")
        ax.grid(axis="x", color="#efefef", lw=0.8)
        ax.set_axisbelow(True)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(PLATS)))
    axes[0].set_yticklabels([f"{p}  {LABEL[p]}" for p in reversed(PLATS)])
    fig.supxlabel("victim user TTFT ratio, attack / control (geometric mean over seeds, 95 % t-interval; log scale). "
                  "Dashed: pre-registered 1.25", fontsize=8, color="#666666")
    fig.tight_layout()
    p1 = f / "fig1_forest_ttft_ratio.png"
    fig.savefig(p1, dpi=200)
    plt.close(fig)
    # ---- Figure 2: X2a decomposition, control vs attack, gateway queue vs rest of user TTFT (ms)
    fig, axes = plt.subplots(1, 4, figsize=(11, 3.0), sharey=False)
    for ax, p in zip(axes, PLATS, strict=True):
        m = d["cells"][f"{p}/X2a"]["means_ms"]
        for j, arm in enumerate(("control", "attack")):
            q, u = m[arm]["gateway_queue_mean_ms"], m[arm]["user_ttft_mean_ms"]
            ax.bar(j, u - q, width=0.6, color="#cce3fd", edgecolor="white", lw=2)
            ax.bar(j, q, bottom=u - q, width=0.6, color=COLORS[p], edgecolor="white", lw=2)
            ax.annotate(f"{u:.0f} ms", (j, u), xytext=(0, 3), textcoords="offset points", ha="center",
                        fontsize=7.5, color="#191919")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["control (S)", "attack (D)"])
        ax.set_title(f"{p}  {LABEL[p]}", fontsize=8.5, color="#191919")
        top = max(m[a]["user_ttft_mean_ms"] for a in ("control", "attack"))
        ax.set_ylim(0, top * 1.18)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#efefef", lw=0.8)
        ax.set_axisbelow(True)
    axes[0].set_ylabel("victim user TTFT, mean (ms)")
    fig.supxlabel("X2a (gateway C = 8): light = user TTFT excluding gateway queue; colored = gateway queue wait",
                  fontsize=8, color="#666666")
    fig.tight_layout()
    p2 = f / "fig2_x2a_decomposition.png"
    fig.savefig(p2, dpi=200)
    plt.close(fig)
    return [p1, p2]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    out = Path(a.out)
    cells = xa.load_all([REPO / "reports" / "x2"])
    missing = [f"{p}/{b}" for p in PLATS for b in BLOCKS if b not in cells.get(p, {})]
    if missing:
        raise SystemExit(f"missing cells: {missing}")
    d = describe(cells)
    d["inputs_sha256"] = {f"{p}/{b}": hashlib.sha256((REPO / "reports/x2" / p / "main" / cells[p][b]["cell"] /
                                                       "summary.csv").read_bytes()).hexdigest()
                          for p in PLATS for b in BLOCKS}
    d["note"] = "DESCRIPTIVE ONLY. Confirmatory results: reports/x2/ANALYSIS_X2.json (frozen analysis)."
    out.mkdir(parents=True, exist_ok=True)
    (out / "DESCRIPTIVE_X2.json").write_text(json.dumps(d, indent=1, default=str) + "\n")
    written = tables(d, out) + figures(d, out)
    print("\n".join(str(p.relative_to(REPO)) for p in written))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
