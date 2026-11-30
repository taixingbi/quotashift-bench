# Protocol X2: Amendment A6, A5 with a corrected changeover check and a g0m1-only scope

**Status:** FROZEN 2026-11-30. The owner chose "option 1, fix A5 and authorize g0m1" (2026-11-30). It is pinned by
`experiments/x2_a6/AMENDMENT_A6_SHA256.json` (`pin_x2_a6.py --write`, token `x2_amend_a6`).
- A frozen A6 authorizes nothing by itself. Each campaign needs its own sealed authorization manifest.
- No stage had run under A6 at freeze time.

**Identifier:** `X2-A6`. Kind: **operational correction** of X2-A5. It changes no measurement, no scientific parameter
and no analysis. A5 stays frozen and byte-identical. A6 is a separate driver, `scripts/x2_a6.py`, and
`diff scripts/x2_a5.py scripts/x2_a6.py` shows every change.

## 1. Why

- Campaign `a5-20261129-dfb9a977` completed g0m0 (calA 6/6 and main 4/4 blocks passed, evidence and the A4 transport
  audit passed), then stopped at `g0m1.changeover` on 2026-11-30 00:57 EST, before any g0m1 traffic.
- The changeover itself worked. The Qwen server stopped, and Mistral-7B-Instruct-v0.3 @ `c170c708` started from the
  frozen template `scripts/x1_g0_server.sh` with the template environment.
- **The defect was in A5's check.** A5 required the preflight's `flags_equal_g0_template`, but the preflight
  (`x2_g0_host_preflight.template_flags`) parses only the template's **shared** flags. The frozen template adds per-platform
  `EXTRA` flags, and for g0m1 these are `--tokenizer-mode mistral --config-format mistral --load-format mistral` (runbook
  §3.1). A correctly started g0m1 server therefore never matched, so A5 could not pass any g0m1 changeover.
- The A5 offline tests did not exercise this check with the real g0m1 flag set. That gap is fixed here
  (§4).
- A5 failed closed as designed. Its authorization was consumed and is not resumed.

## 2. What changes, and only this

| # | A5 (frozen) | A6 |
|---|---|---|
| 1 | changeover passes if `flags_equal_g0_template` | changeover passes if the running flags equal the template's shared flags **followed by that platform's `EXTRA`**, parsed from the frozen `x1_g0_server.sh` (`template_extra`, `flags_match_template`). For g0m0, `EXTRA=()`, so this is A5's rule. Model, revision, environment, identity and host checks are unchanged |
| 2 | scope `g0m1` alone raises an error | scope `g0m1` alone is allowed **only once g0m0 is complete**: `reports/x2/g0m0/main/STAGE_LOG.json` is `completed` with every block `passed`, and `experiments/x2/g0m0/RATES.json` exists. The completed g0m0 records (qualification, phase pins, calA schedule and traces, rates, both stage logs) become frozen inputs of the authorization, by hash, so any later change stops the campaign |
| 3 | A5 identity | amendment `X2-A6`; `experiments/x2_a6/` (manifest, authorizations); `reports/x2_a6/<id>/` (audit); ids `a6-<date>-<hex>`; tokens `x2_amend_a6` and `x2_a6_authorize_<id>`; lock `~/.quotashift/x2_a6.lock`, refused while `x2_a5.lock` exists; revocation `reports/x2_a6/<id>/REVOKE`, `~/.quotashift/X2_A6_REVOKE` **or** `X2_A5_REVOKE`; raw logs in `reports/x2/<p>/a6/<id>/`; `pin_x2_a5.py --check` and `pin_x2_a6.py --check` join the pin gate; the A5 manifest is an earlier manifest; `x2_a5.py` and `x2_a6.py` processes both count as concurrent campaigns |

Everything else is A5's code unchanged: the plan (a g0m1 plan is exactly the g0m1 slice of A5's two-platform plan,
which is tested), every gate in A5 §4, the exec equivalence with the frozen `main()`s, the A3 setup for g0m1 calA and
main, the evidence checks, the low = 5 stop, no retry, and no interim looks. A5 §2, §4, §5 and §6 apply to A6 verbatim.

## 3. Comparability and preregistration

- **No effect on the measurement apparatus.** Change 1 is a stricter or equal *pre-traffic* check of the server start.
  It accepts exactly the server the frozen template starts and nothing else. Changes 2 and 3 are bookkeeping.
- **g0m0 is untouched.** It ran under A5 and its records are frozen inputs of any g0m1-only A6 authorization.
- **g0m1 runs fresh.**
  - The changeover is repeated from the start (stop, then start from the template), and a new server identity is
    recorded.
  - Qualification, calA and main all run once, under the same frozen drivers and rules as A5 would have used.
- **No outcome was read to make this decision.** The stop happened before any g0m1 request. The decision to continue
  depends only on the defect described in §1, not on any g0m0 result.
- **Inter-platform gap.** g0m0 ended at 00:57 EST and g0m1 starts after this amendment. The protocol fixes no
  inter-platform gap (A5 §6.2), and each platform qualifies on its own server.

## 4. Tests (`tests/unit/test_x2_a6.py`)

- All 33 A5 tests, ported to A6. The plan test now also checks that a g0m1-only plan equals the g0m1 slice.
- `template_extra` against the real frozen start script: g0m0 has none, g0m1 has the three Mistral flags, and an
  unknown platform raises an error.
- `flags_match_template` using the actual flag lists from the preflight record that stopped A5
  (`reports/x2/readiness/2026-11-30T055744_host-preflight-gpu-node-2.json`): accepted. Rejected: missing,
  partial, extra, reordered or altered flags, and Mistral flags on g0m0.
- The changeover step end to end (ssh and preflight faked): passes with the real g0m1 flags, fails otherwise.
- g0m1 alone: refused until g0m0 is complete; the sealed manifest freezes the g0m0 records, and an edit to a git-ignored
  stage log is caught; full 20-step flow in order.
- An A5 lock blocks A6; the A5 manifest still verifies.

## 5. Procedure

1. Implementation and offline tests (A5's 33 tests plus 8 new ones), with ruff and the full suite.
2. A6 freeze: `QUOTASHIFT_APPROVED=x2_amend_a6 uv run python scripts/pin_x2_a6.py --write`, then commit.
3. `x2_a6.py draft --scope g0m1 --expires-h 24 --stop-server-at-end --revert-hygiene-at-end`, then commit.
4. Owner approval ("go with option 1, fix A5 and authorize g0m1", 2026-11-30). Its steps are byte-identical to the g0m1
   steps of the owner-approved A5 authorizations. Then seal (`x2_a6_authorize_<id>`), `check`, then run.
   Launch exactly as the corrected A5 pattern (`docs/X2_G0_RUNBOOK.md`):
   `nohup uv run python scripts/x2_a6.py run --auth <id> > ~/x2_a6_<id>.out 2>&1 < /dev/null & P=$!; disown;
   nohup caffeinate -i -w $P >/dev/null 2>&1 &`
