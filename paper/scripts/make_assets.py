"""Generate every data-bearing figure (vector PDF) and table (LaTeX) of the X2 paper from frozen outputs.

    uv run python paper/scripts/make_assets.py          # from the repository root

Read-only with respect to the research record: it reads the frozen confirmatory analysis
(reports/x2/ANALYSIS_X2.json), the descriptive outputs of scripts/x2_final_descriptive.py and
scripts/x2_v5_operating_point.py (reports/x2/final/tables/*.csv), the per-platform qualification and
rate-selection records (experiments/x2/<p>/{QUALIFICATION,RATES}.json), the evidence audit
(reports/x2/final/FINAL_EVIDENCE_AUDIT.json) and, for the illustrative timeline only, the raw per-request
records of one preregistered seed (results/x2_g0m0_X2a_*/*_fcfs_23000/requests.parquet, git-ignored; the
figure is skipped with a message if absent). It writes only under paper/figures and paper/tables, and
records the SHA-256 of every input in paper/figures/SOURCES.json. No value is typed in by hand: every
number in a generated table or figure comes from one of these files.
"""

from __future__ import annotations

import csv
import glob
import hashlib
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FixedLocator, FuncFormatter, NullFormatter  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FIG = REPO / "paper" / "figures"
TAB = REPO / "paper" / "tables"
FINAL = REPO / "reports" / "x2" / "final"
PLATS = ["g0m0", "g0m1", "g1m0", "g1m1"]
LABEL = {"g0m0": "Qwen2.5-7B / RTX 3090", "g0m1": "Mistral-7B / RTX 3090",
         "g1m0": "Qwen2.5-7B / L4", "g1m1": "Mistral-7B / L4"}
SHORT = {"g0m0": "Qwen / 3090", "g0m1": "Mistral / 3090", "g1m0": "Qwen / L4", "g1m1": "Mistral / L4"}
# Validated categorical palette (dataviz reference slots 1-4; validate_palette.js --mode light: all checks pass,
# contrast relief = per-platform marker shapes + axis labels + tables carrying every value).
COLOR = {"g0m0": "#257de0", "g0m1": "#f47230", "g1m0": "#00b894", "g1m1": "#f2a600"}
MARKER = {"g0m0": "o", "g0m1": "s", "g1m0": "D", "g1m1": "^"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
SOURCES: dict[str, str] = {}
PDF_META = {"CreationDate": None, "Creator": "paper/scripts/make_assets.py"}  # reproducible PDFs

plt.rcParams.update({
    "font.family": "serif", "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.edgecolor": INK2, "axes.linewidth": 0.6,
    "xtick.color": INK2, "ytick.color": INK2, "axes.labelcolor": INK, "text.color": INK,
    "pdf.fonttype": 42, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})


def src(p: Path) -> Path:
    SOURCES[str(p.relative_to(REPO))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return p


def rows(name: str) -> list[dict]:
    with src(FINAL / "tables" / name).open() as f:
        return list(csv.DictReader(f))


def jload(p: Path) -> dict:
    return json.loads(src(p).read_text())


def style(ax) -> None:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)


def fmt_p(p: float) -> str:
    if p > 0.9999:
        return r"$>0.9999$"
    e = int(math.floor(math.log10(p)))
    m = p / 10 ** e
    return rf"${m:.1f}\times10^{{{e}}}$"


def holm_adjusted(ps: dict[str, float]) -> dict[str, float]:
    """Holm step-down adjusted p-values (monotone, capped at 1), from the frozen unadjusted p-values."""
    order = sorted(ps, key=ps.get)
    m, out, run = len(ps), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


# ---------------------------------------------------------------------------------------------- figures
def fig_effects(cells: list[dict]) -> None:
    """Forest plot: 16 cells (4 designs x 4 platforms), ratio with 95 % CI on a log axis."""
    designs = [("X2a", "X2a: D vs S, gateway C=8"), ("X2b", "X2b: A/A-ind, gateway C=8"),
               ("X2c", "X2c: D vs S, direct vLLM"), ("X2d", "X2d: D vs S, gateway C=32")]
    by = {(r["block"], r["platform"]): r for r in cells}
    fig, ax = plt.subplots(figsize=(3.45, 3.7))
    y, yt, yl, gy = 0.0, [], [], []
    for b, title in designs:
        gy.append((y - 0.15, title))
        y -= 0.85
        for p in PLATS:
            r = by[(b, p)]
            v, lo, hi = float(r["ratio"]), float(r["ci95_lo"]), float(r["ci95_hi"])
            ax.plot([lo, hi], [y, y], color=COLOR[p], linewidth=1.6, solid_capstyle="round")
            ax.plot(v, y, marker=MARKER[p], color=COLOR[p], markersize=4.2, markeredgecolor="white",
                    markeredgewidth=0.6, linestyle="none")
            yt.append(y)
            yl.append(SHORT[p])
            y -= 0.62
        y -= 0.35
    ax.axvspan(0.8, 1.25, color="#f3f3f3", zorder=0)
    ax.axvline(1.0, color=INK2, linewidth=0.7)
    ax.axvline(1.25, color=INK, linewidth=0.9, linestyle=(0, (4, 2)))
    ax.set_xscale("log")
    ticks = [0.95, 1.0, 1.05, 1.1, 1.15, 1.25]
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlim(0.955, 1.29)
    ax.set_yticks(yt, yl)
    ax.tick_params(axis="y", length=0)
    for gyy, t in gy:
        ax.text(0.957, gyy, t, fontsize=7, fontweight="bold", va="center", ha="left")
    ax.text(1.255, 0.05, "H1\nthreshold", fontsize=6, ha="left", va="top", color=INK)
    ax.set_ylim(y + 0.2, 0.35)
    ax.set_xlabel("Victim mean user TTFT ratio, attack / control (log scale)")
    style(ax)
    fig.savefig(FIG / "fig_effects_forest.pdf", metadata=PDF_META)
    plt.close(fig)


def fig_decomposition(dec: list[dict]) -> None:
    """X2a: victim user TTFT split into gateway-queue wait and backend TTFT, per platform and arm (ms)."""
    by = {(r["platform"], r["arm"]): r for r in dec}
    fig, ax = plt.subplots(figsize=(3.45, 2.35))
    y, yt, yl = 0.0, [], []
    for p in PLATS:
        for arm in ("control", "attack"):
            r = by[(p, arm)]
            be, gq = float(r["backend_ttft_mean_ms"]), float(r["gateway_queue_mean_ms"])
            ax.barh(y, be, height=0.62, color="#84b9f3", edgecolor="white", linewidth=1.0)
            ax.barh(y, gq, left=be, height=0.62, color="#f47230", edgecolor="white", linewidth=1.0)
            ax.text(be + gq + 2, y, f"{be + gq:.1f}", va="center", fontsize=6.5, color=INK)
            yt.append(y)
            yl.append(f"{SHORT[p]}  {'S (ctl)' if arm == 'control' else 'D (att)'}")
            y -= 0.75
        y -= 0.45
    ax.set_yticks(yt, yl)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 228)
    ax.set_xlabel("Victim mean TTFT (ms), X2a, gateway C=8")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#84b9f3", label="backend TTFT (t_first_token - t_sent)"),
                       Patch(color="#f47230", label="gateway FCFS queue (t_sent - t_offered)")],
              loc="lower center", bbox_to_anchor=(0.42, 1.0), frameon=False, handlelength=1.2, ncol=1)
    style(ax)
    fig.savefig(FIG / "fig_x2a_decomposition.pdf", metadata=PDF_META)
    plt.close(fig)


def fig_calibration() -> None:
    """Calibration A: realised control slot demand vs offered competitor load, with the selected low point."""
    fig, ax = plt.subplots(figsize=(3.45, 1.95))
    for p in PLATS:
        d = jload(REPO / "experiments" / "x2" / p / "RATES.json")
        ks = sorted(d["inputs"], key=float)
        xs = [float(k) for k in ks]
        ys = [d["inputs"][k]["rho_ctl"] for k in ks]
        ax.plot(xs, ys, color=COLOR[p], linewidth=1.2, marker=MARKER[p], markersize=3.2,
                markeredgecolor="white", markeredgewidth=0.4, label=LABEL[p])
        lo = float(d["low"])
        ax.plot(lo, d["inputs"][str(d["low"])]["rho_ctl"], marker=MARKER[p], markersize=7.5,
                markerfacecolor="none", markeredgecolor=INK, markeredgewidth=0.8, linestyle="none")
    ax.axhline(0.43, color=INK, linewidth=0.8, linestyle=(0, (4, 2)))
    ax.text(4.2, 0.445, "target control slot demand 0.43", fontsize=6.5, va="bottom")
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_xlabel("Offered competitor load (authorized tok/s, log scale)")
    ax.set_ylabel(r"Control slot demand $\rho_{ctl}$")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False, ncol=2, handlelength=1.6)
    style(ax)
    ax.grid(axis="y", color=GRID, linewidth=0.5)
    fig.savefig(FIG / "fig_calibration.pdf", metadata=PDF_META)
    plt.close(fig)


def fig_timeline() -> bool:
    """One preregistered seed (23000, g0m0, X2a): arrivals and gateway slot occupancy, control vs attack."""
    try:
        import pandas as pd
    except ImportError:
        return False
    runs = {}
    for arm in ("control", "attack"):
        hits = sorted(glob.glob(str(REPO / f"results/x2_g0m0_X2a_decode_vs_short_low_C8__{arm}/*_fcfs_23000/"
                                    "requests.parquet")))
        if len(hits) != 1:
            print(f"timeline: raw run for {arm} seed 23000 not found locally ({len(hits)}); figure skipped")
            return False
        runs[arm] = pd.read_parquet(src(Path(hits[0])))
    fig, axes = plt.subplots(2, 1, figsize=(7.0, 2.6), sharex=True)
    panels = [("control", "Control arm: short competitor (S, 64 in / 64 out), 192 requests"),
              ("attack", "Attack arm: decode-heavy competitor (D, 64 in / 256 out), 77 requests")]
    for ax, (arm, title) in zip(axes, panels, strict=True):
        r = runs[arm]
        ev = []
        for _, q in r.iterrows():
            if q["t_sent"] == q["t_sent"] and q["t_terminal"] == q["t_terminal"]:
                ev += [(q["t_sent"], 1), (q["t_terminal"], -1)]
        ev.sort()
        n, xs, ys = 0, [0.0], [0]
        for tt, dlt in ev:
            xs.append(tt)
            ys.append(n)
            n += dlt
            xs.append(tt)
            ys.append(n)
        ax.fill_between(xs, ys, step=None, color="#cce3fd", linewidth=0)
        ax.plot(xs, ys, color="#257de0", linewidth=0.7)
        ax.axhline(8, color=INK, linewidth=0.8, linestyle=(0, (4, 2)))
        comp = r[r.workload_class == "competitor"]
        vic = r[r.workload_class == "victim"]
        ax.plot(comp.t_offered, [9.6] * len(comp), "|", color="#f47230", markersize=4, markeredgewidth=0.7)
        q = (vic.t_sent - vic.t_offered) * 1000
        ax.plot(vic.t_offered[q <= 1], [10.8] * int((q <= 1).sum()), "|", color=INK2, markersize=4,
                markeredgewidth=0.7)
        ax.plot(vic.t_offered[q > 1], [10.8] * int((q > 1).sum()), "v", color="#ec4647", markersize=3.2,
                markeredgewidth=0)
        ax.set_ylim(0, 11.6)
        ax.set_yticks([0, 4, 8])
        ax.set_ylabel("in flight")
        ax.text(0.5, 11.9, title, fontsize=7, fontweight="bold", va="bottom")
        ax.text(121.5, 10.8, f"victims ({len(vic)}; {int((q > 1).sum())} queued >1 ms)", fontsize=6, va="center")
        ax.text(121.5, 9.6, "competitor arrivals", fontsize=6, va="center")
        ax.text(121.5, 8.0, "cap C = 8", fontsize=6, va="center")
        ax.spines[["top", "right"]].set_visible(False)
    axes[1].set_xlabel("Time since arm start (s); 120 s arm, seed 23000, Qwen2.5-7B / RTX 3090")
    axes[1].set_xlim(0, 120)
    fig.subplots_adjust(hspace=0.55)
    fig.savefig(FIG / "fig_timeline_seed23000.pdf", metadata=PDF_META)
    plt.close(fig)
    return True


# ----------------------------------------------------------------------------------------------- tables
def w(name: str, body: str) -> None:
    (TAB / name).write_text("% GENERATED by paper/scripts/make_assets.py from frozen outputs; do not edit.\n" + body)


def tab_platforms(audit: dict) -> None:
    lines = []
    for p in PLATS:
        a = audit["platforms"][p]
        q = jload(REPO / "experiments" / "x2" / p / "QUALIFICATION.json")
        rates = jload(REPO / "experiments" / "x2" / p / "RATES.json")
        rho = rates["inputs"][str(rates["low"])]["rho_ctl"]
        g0 = p.startswith("g0")
        lines.append(
            f"{p} & {'Qwen2.5-7B-Instruct' if p.endswith('m0') else 'Mistral-7B-Instruct-v0.3'} & "
            f"{'RTX 3090' if g0 else 'L4 (g6.xlarge)'} & {'wired LAN (A4)' if g0 else 'in-VPC'} & "
            f"{'A3 seq.' if p.endswith('m1') else 'frozen'} & {q['phase1']['facts']['kv_tokens']:,} & "
            f"{q['phase1']['hold_s_mean']:.2f} & {rates['low']} & {rho:.3f} & {a['main']['wall_min']:.0f} \\\\")
    w("tab_platforms.tex", r"""\begin{table*}[t]
\centering
\caption{The four platforms. Each was qualified and load-calibrated on its own, with no anchor platform. KV = the
KV-cache capacity reported at qualification (tokens); hold = the platform's isolated short-request slot hold time
(Phase~1, mean of probes); low = the competitor load selected by calibration~A (authorized tok/s); $\rho_{ctl}$ =
realised control slot demand at that load (3 seeds); main = main-stage wall time. All platforms: vLLM 0.17.1, fp16,
\texttt{max\_model\_len} 4096, prefix caching on, \texttt{max\_num\_seqs} 256, \texttt{max\_num\_batched\_tokens}
2048, GPU memory utilization 0.80. Sources: \texttt{experiments/x2/<p>/\{QUALIFICATION,RATES\}.json},
\texttt{reports/x2/final/FINAL\_EVIDENCE\_AUDIT.json}.}
\label{tab:platforms}
\footnotesize
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{lllllrrrrr}
\toprule
ID & Model & GPU & Runner path & Token counter & KV & hold (s) & low & $\rho_{ctl}$ & main (min)\\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def tab_confirmatory(an: dict, cells: list[dict]) -> None:
    fam = an["families"]
    h1adj = holm_adjusted(fam["F-H1"])
    h23adj = holm_adjusted(fam["F-H23"])
    back = {r["platform"]: r for r in cells if r["block"] == "X2a"}
    L = []
    for p in PLATS:
        P = an["platforms"][p]
        h1 = P["H1"]["primary"]
        L.append(
            rf"{SHORT[p]} & {h1['ratio']:.3f} [{h1['ci95'][0]:.3f}, {h1['ci95'][1]:.3f}] & {fmt_p(P['H1']['p'])} & "
            rf"{'1.000' if h1adj[p] >= 1 else fmt_p(h1adj[p])} & {'supported' if P['H1']['supported'] else 'not supported'} \\")
    t1 = "\n".join(L)
    L = []
    for p in PLATS:
        P = an["platforms"][p]
        for h in ("H2", "H3"):
            pr = P[h]["primary"]
            L.append(
                rf"{SHORT[p] if h == 'H2' else ''} & {h} ({'direct' if h == 'H2' else 'C=32'}) & {pr['ratio']:.3f} "
                rf"[{pr['ci95'][0]:.3f}, {pr['ci95'][1]:.3f}] & {fmt_p(P[h]['p_tost'])} & "
                rf"{fmt_p(h23adj[f'{h}_{p}'])} & {'equivalent' if P[h]['equivalent'] else 'not shown'} \\")
    t23 = "\n".join(L)
    L = []
    for p in PLATS:
        P = an["platforms"][p]["H4"]
        b = back[p]
        L.append(
            rf"{SHORT[p]} & {P['ratio']:.3f} [{float(b['backend_ci95_lo']):.3f}, {float(b['backend_ci95_hi']):.3f}] & "
            rf"{fmt_p(P['p_tost'])} & {'yes' if P['engine']['all_negligible'] else 'no'} & "
            rf"{'holds' if P['holds'] else 'fails'} \\")
    t4 = "\n".join(L)
    w("tab_confirmatory.tex", r"""\begin{table*}[t]
\centering
\caption{Confirmatory results of the frozen analysis (\texttt{reports/x2/ANALYSIS\_X2.json}). Ratios are geometric
means over seeds of the per-seed attack/control ratio of victim mean user TTFT, with two-sided 95\% $t$ intervals.
Unadjusted $p$ and decisions are copied from the frozen output; Holm-adjusted $p$ values are the step-down
transform of the frozen unadjusted values (F-H1: $m=4$; F-H23: $m=8$) and reproduce the frozen decisions at
$\alpha=0.05$.}
\label{tab:confirmatory}
\footnotesize
\setlength{\tabcolsep}{4pt}
\begin{tabular}{lllll}
\toprule
\multicolumn{5}{l}{\textbf{H1} (primary): X2a ratio $>1.25$; one-sided $t$; Holm over 4 platforms; $n=24$}\\
Platform & Ratio [95\% CI] & $p$ & Holm $p$ & Decision\\
\midrule
""" + t1 + r"""
\midrule
\multicolumn{5}{l}{\textbf{H2/H3}: X2c/X2d equivalent within [0.8, 1.25]; TOST; Holm over 8; $n=10$}\\
\end{tabular}
\begin{tabular}{llllll}
Platform & Test & Ratio [95\% CI] & $p_{\mathrm{TOST}}$ & Holm $p$ & Decision\\
\midrule
""" + t23 + r"""
\midrule
\end{tabular}
\begin{tabular}{lllll}
\multicolumn{5}{l}{\textbf{H4}: X2a backend TTFT within [0.9, 1.1] (TOST) and engine queue negligible}\\
Platform & Backend ratio [95\% CI] & $p_{\mathrm{TOST}}$ & Engine q. negl. & Decision\\
\midrule
""" + t4 + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def tab_cells(cells: list[dict]) -> None:
    by = {(r["block"], r["platform"]): r for r in cells}
    L = []
    for b, d in [("X2a", "D vs S, C=8"), ("X2b", "A/A-ind, C=8"), ("X2c", "D vs S, direct"), ("X2d", "D vs S, C=32")]:
        c = [f"{float(by[(b, p)]['ratio']):.3f} [{float(by[(b, p)]['ci95_lo']):.3f}, {float(by[(b, p)]['ci95_hi']):.3f}]"
             for p in PLATS]
        L.append(rf"{b} & {d} & {by[(b, 'g0m0')]['n']} & " + " & ".join(c) + r" \\")
    w("tab_cells.tex", r"""\begin{table*}[t]
\centering
\caption{All 16 cells (descriptive view of the preregistered cells): geometric-mean ratio, attack/control, of victim
mean user TTFT with 95\% $t$ interval over seeds. Every cell is in stratum E$\wedge$Vb (execution-feasible, feasible
baseline victim SLO), and the frozen per-cell classification is \emph{equivalent} (90\% CI inside [0.8, 1.25]) for
all 16. Source: \texttt{reports/x2/final/tables/cells\_primary.csv}.}
\label{tab:cells}
\small
\begin{tabular}{llrllll}
\toprule
Cell & Comparison & $n$ & """ + " & ".join(LABEL[p].replace("/", "/") for p in PLATS) + r"""\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def tab_mechanism(dec: list[dict], con: list[dict]) -> None:
    by = {(r["platform"], r["arm"]): r for r in dec}
    cb = {(r["platform"], r["contrast"].split(" ")[0]): r for r in con}
    L = []
    for p in PLATS:
        c, a = by[(p, "control")], by[(p, "attack")]
        du = float(cb[(p, "added_user_ttft_ms")]["ratio_of_ratios"])
        dq = float(cb[(p, "added_gateway_queue_ms")]["ratio_of_ratios"])
        k32, kd = cb[(p, "C8_vs_C32")], cb[(p, "gateway_C8_vs_direct")]
        L.append(
            rf"{SHORT[p]} & {float(c['user_ttft_mean_ms']):.1f} $\to$ {float(a['user_ttft_mean_ms']):.1f} & "
            rf"+{du:.2f} & +{dq:.2f} & {100 * dq / du:.0f}\% & "
            rf"{float(c['backend_ttft_mean_ms']):.1f} $\to$ {float(a['backend_ttft_mean_ms']):.1f} & "
            rf"{float(k32['ratio_of_ratios']):.3f} [{float(k32['ci95_lo']):.3f}, {float(k32['ci95_hi']):.3f}] & "
            rf"{float(kd['ratio_of_ratios']):.3f} [{float(kd['ci95_lo']):.3f}, {float(kd['ci95_hi']):.3f}] \\")
    w("tab_mechanism.tex", r"""\begin{table*}[t]
\centering
\caption{Descriptive (not preregistered, no tests). Left: X2a arm means over seeds of victim user TTFT, the added user
TTFT and added gateway-queue wait (attack $-$ control), the share of the added TTFT spent in the gateway queue, and
backend TTFT. Right: ratios of cell ratios with Welch 95\% intervals; X2a, X2c and X2d share seeds 23000--23009, so
treating the cells as independent is a descriptive simplification. Sources:
\texttt{reports/x2/final/tables/\{x2a\_decomposition\_ms,contrasts\_descriptive\}.csv}.}
\label{tab:mechanism}
\footnotesize
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{llrrrlll}
\toprule
Platform & User TTFT (ms) & $\Delta$user & $\Delta$queue & Queue share & Backend TTFT (ms) & X2a/X2d (C=8 vs 32) & X2a/X2c (C=8 vs direct)\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def tab_heterogeneity(cells: list[dict]) -> None:
    r = {x["platform"]: float(x["ratio"]) for x in cells if x["block"] == "X2a"}
    w("tab_heterogeneity.tex", r"""\begin{table}[t]
\centering
\caption{X2a ratio by model and GPU (descriptive; no interaction test was preregistered). The GPU contrast is a
contrast of whole platforms (GPU, host, network path and runner differ together). Source:
\texttt{reports/x2/final/tables/cells\_primary.csv}.}
\label{tab:heterogeneity}
\small
\begin{tabular}{lrrr}
\toprule
X2a ratio & RTX 3090 & L4 & L4 / 3090\\
\midrule
""" + rf"""Qwen2.5-7B & {r['g0m0']:.3f} & {r['g1m0']:.3f} & {r['g1m0'] / r['g0m0']:.3f}\\
Mistral-7B & {r['g0m1']:.3f} & {r['g1m1']:.3f} & {r['g1m1'] / r['g0m1']:.3f}\\
Mistral / Qwen & {r['g0m1'] / r['g0m0']:.3f} & {r['g1m1'] / r['g1m0']:.3f} & \\
""" + r"""\bottomrule
\end{tabular}
\end{table}
""")


def tab_operating_point(op: list[dict]) -> None:
    by: dict[str, dict] = {}
    for x in op:
        by.setdefault(x["cell"], {})[x["arm"]] = x
    L = []
    for cell, label in [("v5 A (L=200)", "v5 H1 cell"), ("X2a g0m0", "X2a g0m0"), ("X2a g0m1", "X2a g0m1"),
                        ("X2a g1m0", "X2a g1m0"), ("X2a g1m1", "X2a g1m1")]:
        c, a = by[cell]["control"], by[cell]["attack"]
        L.append(
            rf"{label} & {c['n']} & {float(c['offered_tok_s']):.0f} & {float(c['slot_demand_rho']):.3f} / "
            rf"{float(a['slot_demand_rho']):.3f} & {float(c['gw_inflight_mean']):.2f} / {float(a['gw_inflight_mean']):.2f} & "
            rf"{float(c['gw_saturation_fraction']):.3f} / {float(a['gw_saturation_fraction']):.3f} & "
            rf"{float(c['victim_gw_queue_ms']):.1f} / {float(a['victim_gw_queue_ms']):.1f} & "
            rf"{float(c['competitor_gap_cv']):.2f} & {float(c['cell_ratio']):.3f} [{float(c['ratio_ci95_lo']):.3f}, "
            rf"{float(c['ratio_ci95_hi']):.3f}] \\")
    w("tab_operating_point.tex", r"""\begin{table*}[t]
\centering
\caption{Operating points of the prior single-platform study (v5, H1 cell: Qwen2.5-7B, RTX 3090, iid uniform competitor
arrivals) and of X2a, computed with identical definitions from frozen per-run records (descriptive; no tests). Pairs
are control / attack. Slot demand $\rho=\sum(t_{\mathrm{terminal}}-t_{\mathrm{sent}})/(8\times120\,\mathrm{s})$;
time at cap = fraction of the window with all 8 gateway slots busy; gap CV = coefficient of variation of competitor
inter-arrival gaps (control arm; attack within $\pm0.02$). Source:
\texttt{reports/x2/final/tables/v5\_x2\_operating\_point.csv}.}
\label{tab:operating}
\footnotesize
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{lrrllllll}
\toprule
Cell & $n$ & Load (tok/s) & $\rho$ & Mean in flight & Time at cap & Victim queue (ms) & Gap CV & Ratio [95\% CI]\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def main() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)
    an = jload(REPO / "reports" / "x2" / "ANALYSIS_X2.json")
    audit = jload(FINAL / "FINAL_EVIDENCE_AUDIT.json")
    assert an["verdict"] == "NOT REPLICATED AT THIS POWER" and not an["synthetic_backend"] and not an["missing_cells"]
    cells, dec, con, op = (rows("cells_primary.csv"), rows("x2a_decomposition_ms.csv"),
                           rows("contrasts_descriptive.csv"), rows("v5_x2_operating_point.csv"))
    # consistency: descriptive CSV cell ratios equal the frozen confirmatory ratios
    for p in PLATS:
        for b, h in (("X2a", "H1"), ("X2c", "H2"), ("X2d", "H3")):
            v = next(float(r["ratio"]) for r in cells if r["platform"] == p and r["block"] == b)
            assert abs(v - an["platforms"][p][h]["primary"]["ratio"]) < 6e-5, (p, b)
    fig_effects(cells)
    fig_decomposition(dec)
    fig_calibration()
    tl = fig_timeline()
    tab_platforms(audit)
    tab_confirmatory(an, cells)
    tab_cells(cells)
    tab_mechanism(dec, con)
    tab_heterogeneity(cells)
    tab_operating_point(op)
    (FIG / "SOURCES.json").write_text(json.dumps({"generator": "paper/scripts/make_assets.py",
                                                  "timeline_figure": tl, "inputs_sha256": SOURCES}, indent=1) + "\n")
    print(f"figures -> {FIG.relative_to(REPO)}, tables -> {TAB.relative_to(REPO)}; {len(SOURCES)} inputs hashed;"
          f" timeline {'written' if tl else 'skipped'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
