# X2 final evidence audit (machine record)

Generated 2026-11-30T22:57:44.116996+00:00 at `e830ed0` by `scripts/x2_final_audit.py` (read-only, outcome-blind). **Overall: PASS**

## Pins

| Check | Result |
|---|---|
| `pin_v5.py --check` | ✅ all frozen artifacts match their pins |
| `pin_x2.py --check` | ✅ X2 frozen artifacts match their pins |
| `pin_x2_a3.py --check` | ✅ X2 Amendment A3 artifacts match their pins |
| `pin_x2_a4.py --check` | ✅ X2 Amendment A4 artifacts match their pins |
| `pin_x2_a5.py --check` | ✅ X2 Amendment A5 artifacts match their pins |
| `pin_x2_a6.py --check` | ✅ X2 Amendment A6 artifacts match their pins |

## Platforms

| | g0m0 | g0m1 | g1m0 | g1m1 |
|---|---|---|---|---|
| model | Qwen2.5-7B-Instruct | Mistral-7B-Instruct-v0.3 | Qwen2.5-7B-Instruct | Mistral-7B-Instruct-v0.3 |
| qualification | ✅ pass | ✅ pass | ✅ pass | ✅ pass |
| calA stage | ✅ 6/6 passed, 6 resets, 0 reruns | ✅ 6/6 passed, 6 resets, 0 reruns | ✅ 6/6 passed, 6 resets, 0 reruns | ✅ 6/6 passed, 6 resets, 0 reruns |
| low rate (tok/s) | ✅ 205 | ✅ 215 | ✅ 10 | ✅ 10 |
| phase pins calA / main | ✅ | ✅ | ✅ | ✅ |
| main stage | ✅ 4/4 passed, 4 resets, 0 reruns | ✅ 4/4 passed, 4 resets, 0 reruns | ✅ 4/4 passed, 4 resets, 0 reruns | ✅ 4/4 passed, 4 resets, 0 reruns |
| cell X2a | ✅ 24/24 seeds paired, 14 gates | ✅ 24/24 seeds paired, 14 gates | ✅ 24/24 seeds paired, 14 gates | ✅ 24/24 seeds paired, 14 gates |
| cell X2b | ✅ 24/24 seeds paired, 14 gates | ✅ 24/24 seeds paired, 14 gates | ✅ 24/24 seeds paired, 14 gates | ✅ 24/24 seeds paired, 14 gates |
| cell X2c | ✅ 10/10 seeds paired, 14 gates | ✅ 10/10 seeds paired, 14 gates | ✅ 10/10 seeds paired, 14 gates | ✅ 10/10 seeds paired, 14 gates |
| cell X2d | ✅ 10/10 seeds paired, 14 gates | ✅ 10/10 seeds paired, 14 gates | ✅ 10/10 seeds paired, 14 gates | ✅ 10/10 seeds paired, 14 gates |
| main server identity | ✅ | ✅ | ✅ | ✅ |
| A2 validation | ✅ | ✅ | ✅ | ✅ |
| token counter | ✅ frozen | ✅ X2-A3 | ✅ frozen | ✅ X2-A3 |
| A4 transport audit | ✅ 20 runs | ✅ 20 runs | ✅ n/a (G1) | ✅ n/a (G1) |
| checksum lists | ✅ 4 lists, 1498 files | ✅ 5 lists, 1500 files | ✅ 5 lists, 1502 files (+1376 S3-mirror copies equal) | ✅ 5 lists, 1518 files (+1376 S3-mirror copies equal) |

## Authorizations (A5 / A6)

| id | amendment | scope | steps passed | outcome | seal / audit |
|---|---|---|---|---|---|
| `a5-20261129-fb90c407` | X2-A5 | ['g0m0', 'g0m1'] | 0/32 | stopped: ['1 other X2 driver process(es) running on the runner (concurrent campaign?)'] | ✅ |
| `a5-20261129-dfb9a977` | X2-A5 | ['g0m0', 'g0m1'] | 12/32 | stopped: ['exit 1'] | ✅ |
| `a6-20261130-3ab624a5` | X2-A6 | ['g0m1'] | 20/20 | completed | ✅ |

## Problems

None.
