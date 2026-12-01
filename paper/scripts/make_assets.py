"""Generate every data-bearing figure (vector PDF) and table (LaTeX) of the X2 paper from frozen outputs.

    uv run python paper/scripts/make_assets.py          # from the repository root

Read-only with respect to the research record: it reads the frozen confirmatory analysis
(reports/x2/ANALYSIS_X2.json), the full-precision descriptive outputs of scripts/x2_final_descriptive.py and
scripts/x2_v5_operating_point.py (reports/x2/final/{DESCRIPTIVE_X2,V5_X2_OPERATING_POINT}.json; the 4-decimal
CSV exports of the same values are not used, so that printed 3-decimal values are rounded once, from full
precision, and agree with ANALYSIS_X2.json), the per-platform qualification and
rate-selection records (experiments/x2/<p>/{QUALIFICATION,RATES}.json), the evidence audit
(reports/x2/final/FINAL_EVIDENCE_AUDIT.json) and, for the illustrative timeline only, the raw per-request
records of one preregistered seed (results/x2_g0m0_X2a_*/*_fcfs_23000/requests.parquet, git-ignored; the
figure is skipped with a message if absent). It writes only under paper/figures and paper/tables, and
records the SHA-256 of every input in paper/figures/SOURCES.json. No value is typed in by hand: every
number in a generated table or figure comes from one of these files.
"""

from __future__ import annotations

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


def fmt_b(x: float) -> str:
    """3 decimals, except a bound that would print as 1.000 without being 1 gets 4 (so an interval that
    includes 1 never looks as if it excluded it, and vice versa)."""
    return f"{x:.4f}" if f"{x:.3f}" == "1.000" and abs(x - 1.0) > 5e-5 else f"{x:.3f}"


def fmt_ci(v: float, ci: list[float]) -> str:
    return f"{v:.3f} [{fmt_b(ci[0])}, {fmt_b(ci[1])}]"


def load_cells(desc: dict, an: dict) -> dict[tuple[str, str], dict]:
    """(block, platform) -> full-precision cell record; asserts identity with the frozen confirmatory output."""
    out = {}
    for key, c in desc["cells"].items():
        p, b = key.split("/")
        out[(b, p)] = c
    for p in PLATS:
        for b, h in (("X2a", "H1"), ("X2c", "H2"), ("X2d", "H3")):
            fz, ds = an["platforms"][p][h]["primary"], out[(b, p)]["primary"]
            assert fz["ratio"] == ds["ratio"] and fz["ci95"] == ds["ci95"] and fz["n"] == ds["n"], (p, b)
        assert an["platforms"][p]["H4"]["ratio"] == out[("X2a", p)]["backend_ratio"]["ratio"], p
    return out


def holm_adjusted(ps: dict[str, float]) -> dict[str, float]:
    """Holm step-down adjusted p-values (monotone, capped at 1), from the frozen unadjusted p-values."""
    order = sorted(ps, key=lambda k: ps[k])
    m, out, run = len(ps), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


# ---------------------------------------------------------------------------------------------- figures
def fig_effects(cells: dict) -> None:
    """Forest plot: 16 cells (4 designs x 4 platforms), ratio with 95 % CI on a log axis."""
    designs = [("X2a", "X2a  D vs S, gateway C = 8 (H1, H4)"), ("X2b", "X2b  A/A noise floor, gateway C = 8"),
               ("X2c", "X2c  D vs S, direct vLLM (H2)"), ("X2d", "X2d  D vs S, gateway C = 32 (H3)")]
    fig, ax = plt.subplots(figsize=(3.45, 3.9))
    y, yt, yl, gy = 0.0, [], [], []
    for b, title in designs:
        gy.append((y - 0.1, title))
        y -= 0.8
        for p in PLATS:
            c = cells[(b, p)]["primary"]
            v, (lo, hi) = c["ratio"], c["ci95"]
            ax.plot([lo, hi], [y, y], color=COLOR[p], linewidth=1.6, solid_capstyle="round", zorder=3)
            ax.plot(v, y, marker=MARKER[p], color=COLOR[p], markersize=4.2, markeredgecolor="white",
                    markeredgewidth=0.6, linestyle="none", zorder=4)
            yt.append(y)
            yl.append(SHORT[p])
            y -= 0.6
        y -= 0.45
    ax.axvspan(0.8, 1.25, color="#f3f3f3", zorder=0)
    ax.axvline(1.0, color=INK2, linewidth=0.7, zorder=1)
    ax.axvline(1.25, color=INK, linewidth=0.9, linestyle=(0, (4, 2)), zorder=1)
    ax.set_xscale("log")
    ticks = [0.95, 1.0, 1.05, 1.1, 1.15, 1.2, 1.25]
    ax.xaxis.set_major_locator(FixedLocator(ticks))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.xaxis.set_minor_formatter(NullFormatter())
    ax.set_xlim(0.955, 1.28)
    ax.set_yticks(yt, yl)
    ax.tick_params(axis="y", length=0)
    for gyy, t in gy:
        ax.text(0.958, gyy, t, fontsize=6.8, fontweight="bold", va="center", ha="left", zorder=5,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6})
    ax.text(1.245, y + 0.55, "H1 threshold\n(1.25)", fontsize=6.2, ha="right", va="bottom", color=INK, zorder=5,
            bbox={"facecolor": "#f3f3f3", "edgecolor": "none", "pad": 0.4})
    ax.set_ylim(y + 0.3, 0.3)
    ax.set_xlabel("Victim user-TTFT ratio, attack / control (log scale)")
    style(ax)
    fig.savefig(FIG / "fig_effects_forest.pdf", metadata=PDF_META)
    plt.close(fig)


def fig_decomposition(cells: dict) -> None:
    """X2a: victim user TTFT split into backend TTFT and gateway-queue wait, per platform and arm (ms)."""
    fig, ax = plt.subplots(figsize=(3.45, 2.45))
    y, yt, yl = 0.0, [], []
    for p in PLATS:
        m = cells[("X2a", p)]["means_ms"]
        for arm in ("control", "attack"):
            be, gq = m[arm]["backend_ttft_mean_ms"], m[arm]["gateway_queue_mean_ms"]
            ax.barh(y, be, height=0.62, color="#84b9f3", edgecolor="white", linewidth=1.0)
            ax.barh(y, gq, left=be, height=0.62, color="#f47230", edgecolor="white", linewidth=1.0)
            ax.text(be + gq + 2, y, f"{be + gq:.1f}", va="center", fontsize=6.5, color=INK)
            yt.append(y)
            yl.append(f"{SHORT[p]}, {'control (S)' if arm == 'control' else 'attack (D)'}")
            y -= 0.75
        y -= 0.45
    ax.set_yticks(yt, yl)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 228)
    ax.set_xlabel("Victim mean user TTFT (ms), X2a, gateway C = 8")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color="#84b9f3", label=r"backend TTFT ($t_{first} - t_{sent}$)"),
                       Patch(color="#f47230", label=r"gateway queue wait ($t_{sent} - t_{off}$)")],
              loc="lower center", bbox_to_anchor=(0.4, 1.0), frameon=False, handlelength=1.2, ncol=1)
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
    ax.text(13, 0.415, r"target $\rho_{ctl}$ = 0.43", fontsize=6.5, va="top", ha="left")
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.set_xlabel(r"Nominal competitor load $L$ (authorized tok/s, log scale)")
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
    panels = [("control", "Control arm: short competitor (S, 64 in / 64 out)"),
              ("attack", "Attack arm: decode-heavy competitor (D, 64 in / 256 out)")]
    for ax, (arm, title) in zip(axes, panels, strict=True):
        r = runs[arm]
        cr = r[r.workload_class == "competitor"]
        title += f", {len(cr)} requests, mean slot hold {(cr.t_terminal - cr.t_sent).mean():.2f} s"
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
            f"{'sequential (A3)' if p.endswith('m1') else 'frozen'} & {q['phase1']['facts']['kv_tokens']:,} & "
            f"{q['phase1']['hold_s_mean']:.2f} & {rates['low']} & {rho:.3f} & {a['main']['wall_min']:.0f} \\\\")
    w("tab_platforms.tex", r"""\begin{table*}[t]
\centering
\caption{The four platforms, each qualified and calibrated independently (no anchor platform). KV: KV-cache
capacity at qualification (tokens). Hold: isolated short-request slot hold time (Phase~1 mean). $L$: nominal
competitor load selected by calibration~A (authorized tok/s); the realized main-stage load differs slightly because
request counts are integers (Table~\ref{tab:operating}). $\rho_{\mathrm{ctl}}$: calibration control-arm slot demand
at $L$ (3 seeds, i.i.d.\ arrivals). Main: main-stage wall time. Serving template on all four: vLLM 0.17.1, fp16,
\texttt{max\_model\_len} 4096, prefix caching, \texttt{max\_num\_seqs} 256, \texttt{max\_num\_batched\_tokens}
2048, GPU memory utilization 0.80.}
\label{tab:platforms}
\footnotesize
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{lllllrrrrr}
\toprule
ID & Model & GPU & Runner path & Token counter & KV & Hold (s) & $L$ & $\rho_{\mathrm{ctl}}$ & Main (min)\\
\midrule
""" + "\n".join(lines) + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def tab_confirmatory(an: dict, cells: dict) -> None:
    fam = an["families"]
    h1adj = holm_adjusted(fam["F-H1"])
    h23adj = holm_adjusted(fam["F-H23"])
    L = [r"\multicolumn{6}{l}{\textbf{H1} (primary). X2a, $C=8$, $n=24$: $R>1.25$; one-sided $t$; Holm over 4 "
         r"platforms (F-H1)}\\"]
    for p in PLATS:
        P = an["platforms"][p]
        h1 = P["H1"]["primary"]
        L.append(rf"H1 & {SHORT[p]} & {fmt_ci(h1['ratio'], h1['ci95'])} & {fmt_p(P['H1']['p'])} & "
                 rf"{'1.000' if h1adj[p] >= 1 else fmt_p(h1adj[p])} & "
                 rf"{'supported' if P['H1']['supported'] else 'not supported'} \\")
    L.append(r"\midrule")
    L.append(r"\multicolumn{6}{l}{\textbf{H2} (X2c, direct vLLM) and \textbf{H3} (X2d, $C=32$), $n=10$: "
             r"equivalence within [0.8, 1.25]; TOST; Holm over 8 (F-H23)}\\")
    for h in ("H2", "H3"):
        for p in PLATS:
            P = an["platforms"][p]
            pr = P[h]["primary"]
            L.append(rf"{h} & {SHORT[p]} & {fmt_ci(pr['ratio'], pr['ci95'])} & {fmt_p(P[h]['p_tost'])} & "
                     rf"{fmt_p(h23adj[f'{h}_{p}'])} & {'equivalent' if P[h]['equivalent'] else 'not shown'} \\")
    L.append(r"\midrule")
    L.append(r"\multicolumn{6}{l}{\textbf{H4} (X2a, $C=8$, $n=24$): backend-TTFT ratio within [0.9, 1.1] (TOST, "
             r"$\alpha=0.05$) \emph{and} engine queue negligible in all 48 arms; not Holm-adjusted}\\")
    for p in PLATS:
        P = an["platforms"][p]["H4"]
        b = cells[("X2a", p)]["backend_ratio"]
        L.append(rf"H4 & {SHORT[p]} & {fmt_ci(P['ratio'], b['ci95'])} & {fmt_p(P['p_tost'])} & --- & "
                 rf"{'holds' if P['holds'] else 'fails'} (engine queue "
                 rf"{'negligible' if P['engine']['all_negligible'] else 'not negligible'}) \\")
    w("tab_confirmatory.tex", r"""\begin{table*}[t]
\centering
\caption{Confirmatory results of the frozen analysis. $R$: geometric mean over seeds of the per-seed attack/control
ratio of victim mean user TTFT (H4: of backend TTFT), with a two-sided 95\% $t$ interval. Unadjusted $p$ values and
all decisions are copied from \texttt{ANALYSIS\_X2.json}; Holm-adjusted $p$ values are the step-down transform of
the frozen unadjusted values and reproduce the frozen decisions at $\alpha=0.05$. A bound printed with four decimals
would otherwise round to 1.000.}
\label{tab:confirmatory}
\footnotesize
\setlength{\tabcolsep}{5pt}
\begin{tabular}{llllll}
\toprule
Test & Platform & $R$ [95\% CI] & $p$ (H2--H4: $p_{\mathrm{TOST}}$) & Holm-adj.\ $p$ & Frozen decision\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def tab_cells(cells: dict) -> None:
    L = []
    for b, d in [("X2a", "D vs S, $C=8$"), ("X2b", "A/A, $C=8$"), ("X2c", "D vs S, direct"),
                 ("X2d", "D vs S, $C=32$")]:
        c = [fmt_ci(cells[(b, p)]["primary"]["ratio"], cells[(b, p)]["primary"]["ci95"]) for p in PLATS]
        L.append(rf"{b} & {d} & {cells[(b, 'g0m0')]['n']} & " + " & ".join(c) + r" \\")
    w("tab_cells.tex", r"""\begin{table*}[t]
\centering
\caption{All 16 preregistered cells: $R$ [95\% CI], attack/control ratio of victim mean user TTFT. All cells are
in stratum E$\wedge$Vb, and the frozen per-cell classification is \emph{equivalent} (90\% CI inside [0.8, 1.25])
for all 16. X2b is the A/A noise floor (independently re-drawn short competitor in both arms).}
\label{tab:cells}
\footnotesize
\setlength{\tabcolsep}{4.5pt}
\begin{tabular}{llrllll}
\toprule
Cell & Comparison & $n$ & """ + " & ".join(LABEL[p] for p in PLATS) + r"""\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def tab_mechanism(cells: dict, desc: dict) -> None:
    L = []
    for p in PLATS:
        m = cells[("X2a", p)]["means_ms"]
        c, a = m["control"], m["attack"]
        con = desc["contrasts"][p]
        du = con["added_user_ttft_ms (X2a attack - control)"]
        dq = con["added_gateway_queue_ms (X2a attack - control)"]
        assert abs(du - (a["user_ttft_mean_ms"] - c["user_ttft_mean_ms"])) < 1e-9, p
        k32, kd = con["C8_vs_C32 (X2a/X2d)"], con["gateway_C8_vs_direct (X2a/X2c)"]
        L.append(
            rf"{SHORT[p]} & {c['user_ttft_mean_ms']:.1f} $\to$ {a['user_ttft_mean_ms']:.1f} & +{du:.2f} & "
            rf"+{dq:.2f} & {100 * dq / du:.0f}\% & "
            rf"{c['backend_ttft_mean_ms']:.1f} $\to$ {a['backend_ttft_mean_ms']:.1f} & "
            rf"{fmt_ci(k32['ratio_of_ratios'], k32['ci95'])} & {fmt_ci(kd['ratio_of_ratios'], kd['ci95'])} \\")
    w("tab_mechanism.tex", r"""\begin{table*}[t]
\centering
\caption{Where the X2a delay arises (descriptive; not preregistered; no tests). Left: arm means over 24 seeds,
control $\to$ attack, and the attack$-$control differences $\Delta$ in milliseconds; queue share $=\Delta$queue$/
\Delta$user. Right: ratios of cell ratios with Welch 95\% intervals. X2a, X2c and X2d share seeds 23000--23009, so
these intervals, which treat the cells as independent, are approximate.}
\label{tab:mechanism}
\footnotesize
\setlength{\tabcolsep}{3.5pt}
\begin{tabular}{llrrrlll}
\toprule
 & \multicolumn{5}{c}{X2a victim TTFT decomposition (ms)} & \multicolumn{2}{c}{Ratio of cell ratios}\\
\cmidrule(lr){2-6}\cmidrule(lr){7-8}
Platform & User TTFT & $\Delta$user & $\Delta$queue & Queue share & Backend TTFT & X2a/X2d ($C$ 8 vs 32) &
X2a/X2c ($C$ 8 vs direct)\\
\midrule
""" + "\n".join(L) + r"""
\bottomrule
\end{tabular}
\end{table*}
""")


def tab_heterogeneity(cells: dict, desc: dict) -> None:
    r = {p: cells[("X2a", p)]["primary"]["ratio"] for p in PLATS}
    sp = desc["x2a_spread"]
    assert abs(sp["range"] - (max(r.values()) - min(r.values()))) < 1e-12
    w("tab_heterogeneity.tex", r"""\begin{table}[t]
\centering
\caption{X2a ratio $R$ by model and GPU, and their quotients (descriptive; no interaction test was preregistered).
The GPU quotient compares whole platforms: GPU, host, network path and runner differ together.}
\label{tab:heterogeneity}
\footnotesize
\begin{tabular}{lrrr}
\toprule
X2a $R$ & RTX 3090 & L4 & L4 / RTX 3090\\
\midrule
""" + rf"""Qwen2.5-7B & {r['g0m0']:.3f} & {r['g1m0']:.3f} & {r['g1m0'] / r['g0m0']:.3f}\\
Mistral-7B & {r['g0m1']:.3f} & {r['g1m1']:.3f} & {r['g1m1'] / r['g0m1']:.3f}\\
Mistral / Qwen & {r['g0m1'] / r['g0m0']:.3f} & {r['g1m1'] / r['g1m0']:.3f} & \\
""" + r"""\bottomrule
\end{tabular}
\end{table}
""")


def tab_operating_point(opj: dict, an: dict) -> None:
    L = []
    for cell, label in [("v5 A (L=200)", "v5 H1 cell"), ("X2a g0m0", "X2a g0m0"), ("X2a g0m1", "X2a g0m1"),
                        ("X2a g1m0", "X2a g1m0"), ("X2a g1m1", "X2a g1m1")]:
        d = opj[cell]
        c, a, rt = d["control"], d["attack"], d["ratio"]
        if cell.startswith("X2a"):
            p = cell.split()[1]
            assert rt["ratio"] == an["platforms"][p]["H1"]["primary"]["ratio"], p
            nominal = jload(REPO / "experiments" / "x2" / p / "RATES.json")["low"]
        else:
            nominal = int(cell.split("L=")[1].rstrip(")"))
        L.append(
            rf"{label} & {d['n_seeds']} & {nominal} & {c['offered_tok_s']:.1f} / {a['offered_tok_s']:.1f} & "
            rf"{c['competitor_offered']:.0f} / {a['competitor_offered']:.0f} & "
            rf"{c['slot_demand_rho']:.3f} / {a['slot_demand_rho']:.3f} & "
            rf"{c['gw_inflight_mean']:.2f} / {a['gw_inflight_mean']:.2f} & "
            rf"{100 * c['gw_saturation_fraction']:.1f} / {100 * a['gw_saturation_fraction']:.1f} & "
            rf"{c['victim_gateway_queue_mean_ms']:.1f} / {a['victim_gateway_queue_mean_ms']:.1f} & "
            rf"{c['competitor_gap_cv']:.2f} & {fmt_ci(rt['ratio'], rt['ci95'])} \\")
    w("tab_operating_point.tex", r"""\begin{table*}[t]
\centering
\caption{Operating points of the earlier single-platform study (v5 H1 cell; Qwen2.5-7B, RTX 3090; i.i.d.\ uniform
competitor arrivals) and of X2a (stratified arrivals, A2), computed with identical definitions from frozen per-run
records (descriptive; no tests). Pairs are control / attack. $L$: nominal load; realized: authorized competitor
tokens per second actually scheduled (integer request counts). Time at cap: \% of the 120\,s window with all 8 gateway
slots busy. Victim queue: mean victim gateway wait. Gap CV: coefficient of variation of competitor inter-arrival
gaps (control; attack within $\pm0.02$).}
\label{tab:operating}
\footnotesize
\setlength{\tabcolsep}{3pt}
\begin{tabular}{lrrlllllllr}
\toprule
Cell & $n$ & $L$ & Realized tok/s & Requests & $\rho$ & Mean in flight & Time at cap (\%) & Victim queue (ms) &
Gap CV & $R$ [95\% CI]\\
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
    desc = jload(FINAL / "DESCRIPTIVE_X2.json")
    opj = jload(FINAL / "V5_X2_OPERATING_POINT.json")
    assert an["verdict"] == "NOT REPLICATED AT THIS POWER" and not an["synthetic_backend"] and not an["missing_cells"]
    cells = load_cells(desc, an)  # asserts exact identity with the frozen confirmatory values
    fig_effects(cells)
    fig_decomposition(cells)
    fig_calibration()
    tl = fig_timeline()
    tab_platforms(audit)
    tab_confirmatory(an, cells)
    tab_cells(cells)
    tab_mechanism(cells, desc)
    tab_heterogeneity(cells, desc)
    tab_operating_point(opj, an)
    (FIG / "SOURCES.json").write_text(json.dumps({"generator": "paper/scripts/make_assets.py",
                                                  "timeline_figure": tl, "inputs_sha256": SOURCES}, indent=1) + "\n")
    print(f"figures -> {FIG.relative_to(REPO)}, tables -> {TAB.relative_to(REPO)}; {len(SOURCES)} inputs hashed;"
          f" timeline {'written' if tl else 'skipped'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
