"""v5 vs X2 operating-point comparison (owner "Final Research Closeout", P2). DESCRIPTIVE; no tests, no new data.

    uv run python scripts/x2_v5_operating_point.py     # -> reports/x2/final/V5_X2_OPERATING_POINT.{json,csv}

Compares the D-vs-S, gateway C = 8 cells of v5 (Stage A, L = 200; Stage B, L = 400; Qwen2.5-7B on an RTX 3090) with
X2a on all four X2 platforms, on IDENTICAL definitions computed from the frozen per-run records:
  * offered competitor load: competitor_authorized_tokens / window_s (tok/s), competitor_offered (requests);
  * slot demand rho: X2's own frozen definition (x2_select_rates.control_slot_demand: sum over all requests of
    (t_terminal - t_sent) / (8 x 120 s)), applied unchanged to BOTH arms of every cell;
  * gateway occupancy: gw_inflight_mean, gw_saturation_fraction (fraction of the window at C/C), gw_queue_mean;
  * victims: victim_offered, victim gateway-queue mean, user TTFT mean;
  * competitor arrival burstiness: coefficient of variation (CV) of competitor inter-arrival gaps from the frozen
    traces (v5: N iid uniform arrivals; X2 main under A2: one stratified arrival per T/N);
  * the per-cell D/S ratio: geometric mean of the per-seed user-TTFT ratio (the frozen endpoint).
Means over seeds per arm. Nothing here is a hypothesis test.
"""

from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
import v5_analysis as va  # noqa: E402  (frozen)
import x2_select_rates as xr  # noqa: E402  (frozen X2 slot-demand definition)

OUT = REPO / "reports" / "x2" / "final"
CELLS = {
    "v5 A (L=200)": ("v5", "Qwen · RTX 3090", REPO / "reports/v5/stage_a/v5_decode_vs_short_L200_C8"),
    "v5 B (L=400)": ("v5", "Qwen · RTX 3090", REPO / "reports/v5/stage_b/v5_decode_vs_short_L400_C8"),
    **{f"X2a {p}": ("X2", lab, REPO / f"reports/x2/{p}/main/x2_{p}_X2a_decode_vs_short_low_C8")
       for p, lab in (("g0m0", "Qwen · RTX 3090"), ("g0m1", "Mistral · RTX 3090"), ("g1m0", "Qwen · L4"),
                      ("g1m1", "Mistral · L4"))},
}
COLS = ["competitor_authorized_tokens", "window_s", "competitor_offered", "competitor_realized_tokens_per_s",
        "victim_offered", "gw_inflight_mean", "gw_saturation_fraction", "gw_queue_mean", "victim_gateway_queue_mean_ms",
        "victim_user_ttft_mean_ms"]


def burstiness(run: Path) -> float:
    r = pd.read_parquet(run / "requests.parquet", columns=["workload_class", "trace_arrival_s"])
    t = sorted(r[r.workload_class == "competitor"].trace_arrival_s.dropna())
    g = [b - a for a, b in zip(t, t[1:], strict=False)]
    if len(g) < 2:
        return float("nan")
    m = sum(g) / len(g)
    return math.sqrt(sum((x - m) ** 2 for x in g) / (len(g) - 1)) / m if m > 0 else float("nan")


def cell(path: Path) -> dict:
    df = pd.read_csv(path / "summary.csv")
    out: dict = {"n_seeds": int(df.seed.nunique())}
    for arm in ("attack", "control"):
        a = df[df.arm == arm]
        runs = [va._resolve_run(d) for d in a.run_dir]
        m = {c: float(a[c].mean()) for c in COLS}
        m["offered_tok_s"] = float((a.competitor_authorized_tokens / a.window_s).mean())
        m["slot_demand_rho"] = sum(xr.control_slot_demand(r) for r in runs) / len(runs)
        m["competitor_gap_cv"] = sum(burstiness(r) for r in runs) / len(runs)
        out[arm] = m
    lr = [math.log(df[(df.seed == s) & (df.arm == "attack")].victim_user_ttft_mean_ms.iloc[0])
          - math.log(df[(df.seed == s) & (df.arm == "control")].victim_user_ttft_mean_ms.iloc[0])
          for s in sorted(df.seed.unique())]
    out["ratio"] = va.classify_cell(lr)
    return out


def main() -> int:
    res = {k: {"study": s, "platform": lab, "report": str(p.relative_to(REPO)), **cell(p)}
           for k, (s, lab, p) in CELLS.items()}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "V5_X2_OPERATING_POINT.json").write_text(json.dumps(res, indent=1) + "\n")
    with (OUT / "tables" / "v5_x2_operating_point.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["cell", "platform", "n", "arm", "offered_tok_s", "competitor_requests", "victims",
                    "slot_demand_rho", "gw_inflight_mean", "gw_saturation_fraction", "gw_queue_mean",
                    "victim_gw_queue_ms", "victim_user_ttft_ms", "competitor_gap_cv", "cell_ratio", "ratio_ci95_lo",
                    "ratio_ci95_hi"])
        for k, r in res.items():
            for arm in ("control", "attack"):
                m = r[arm]
                w.writerow([k, r["platform"], r["n_seeds"], arm, f"{m['offered_tok_s']:.1f}",
                            f"{m['competitor_offered']:.1f}", f"{m['victim_offered']:.1f}", f"{m['slot_demand_rho']:.3f}",
                            f"{m['gw_inflight_mean']:.3f}", f"{m['gw_saturation_fraction']:.4f}",
                            f"{m['gw_queue_mean']:.3f}", f"{m['victim_gateway_queue_mean_ms']:.2f}",
                            f"{m['victim_user_ttft_mean_ms']:.2f}", f"{m['competitor_gap_cv']:.3f}",
                            f"{r['ratio']['ratio']:.4f}", f"{r['ratio']['ci95'][0]:.4f}", f"{r['ratio']['ci95'][1]:.4f}"])
    print("\n".join(f"{k}: ratio {r['ratio']['ratio']:.3f}" for k, r in res.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
