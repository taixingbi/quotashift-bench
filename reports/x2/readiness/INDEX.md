# X2 G0 readiness records (append-only index)

The records below are unchanged; this index only annotates them (docs/PROTOCOL_X2_AMENDMENT_A4.md section 7).
Before X2-A4, `x2_network_readiness.py` read `backend_url` straight from the frozen target file, which is the
gpu-node-2 Wi-Fi address. Every `http_health` block written before 2026-11-29T18:31Z is therefore a **Wi-Fi**
measurement, whatever interface the ICMP and ssh checks used. The wired HTTP figure is the A4 record.

| Record | SHA-256 (first 16) | What it is | HTTP /health caveat |
|---|---|---|---|
| `2026-11-25T154606_baseline-wifi-pre-ethernet.json` | `3fccff981625eb7c` | pre-Ethernet baseline | Wi-Fi at both ends; /health over the frozen Wi-Fi URL (as intended for a Wi-Fi baseline) |
| `2026-11-29T180358_after-ethernet.json` | `88f6b20892d66870` | gpu-node-2 wired; B-X2-1 network_ready=true | ICMP over the wired path. http_health used the FROZEN x2-g0-qwen backend_url = gpu-node-2 Wi-Fi address: a Wi-Fi measurement, not wired |
| `2026-11-29T181340_wired-gpu-node-1.json` | `8e4d3dab8978b2d1` | gpu-node-1 wired (outside the X2 campaign by owner decision) | ICMP over the wired path. http_health used the FROZEN x2-g0-qwen backend_url = gpu-node-2 Wi-Fi address: a Wi-Fi measurement of a DIFFERENT host (gpu-node-2), not of gpu-node-1 |
| `2026-11-29T181424_wired-gpu-node-2.json` | `a338f9ffb104ca2b` | gpu-node-2 wired; B-X2-1 network_ready=true | ICMP over the wired path. http_health used the FROZEN backend_url = gpu-node-2 Wi-Fi address: a Wi-Fi measurement, not wired |
| `2026-11-29T183150_wired-http-a4-gpu-node-2.json` | `b91bca1c0feea6ab` | CORRECTED wired HTTP record (append-only) | http_health on the X2-A4 effective URL (wired); http_path: port-8000 peer on the wired subnet, rx bytes on the wired interface only |
| `2026-11-29T184142_host-preflight-gpu-node-2.json` | `b2f7be676d33900d` | Phase 3 read-only host preflight (`scripts/x2_g0_host_preflight.py`) | vLLM env, running server vs template, cached snapshots, GPU, units, memory/load, ssh snapshot transport |
| `2026-11-29T192644_host-preflight-gpu-node-2.json` | `131b1f4124979f2e` | host preflight after the FRESH g0m0 server start (template flags/env equal) | — |
| `2026-11-29T192655_pre-qual-g0m0.json` | `558bb12f1582d689` | B-X2-1 re-check before g0m0 qualification | http_health on the A4 wired URL; http_on_wired true |
| `2026-11-29T195341_post-k3s-removal.json` | `5331c9ed5e7889ce` | B-X2-1 re-check after the K3s removal (docs/INFRA_K3S_REMOVAL.md) | http_health on the A4 wired URL; http_on_wired true |
| `2026-11-29T195426_host-preflight-gpu-node-2.json` | `a7237da3c9153058` | host preflight after the K3s removal (no k3s-agent) | — |
