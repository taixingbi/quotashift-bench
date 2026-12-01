# X2 AWS closeout: resource inventory, cost audit and cleanup plan

**Date:** 2026-11-30, about 19:00–19:20 EST.
**Authorization:** the owner's "Final Research Closeout", P1.
**Read-only.** Nothing was created, changed or deleted:
- no Cost Explorer call;
- no `terraform apply` or `destroy`;
- no state lock (every plan used `-lock=false`);
- no remote-state write.

Calls used the least-privilege `quotashift-x1-readonly` role, plus `quotashift-x1-operator` for the Terraform reads.
**Step 1 was EXECUTED on 2026-11-30 (owner decision D1, "X2 Final Closeout — Revised Authorization"); see §4. Step 2 is not authorized.**

This document supersedes the cost estimate in `docs/X2_AWS_EVIDENCE_AND_CLEANUP.md` §2, which charged the S3 endpoint
as an interface endpoint; it is a free gateway endpoint.

## 1. Inventory (us-east-1)

### 1.1 QuotaShift resources (Terraform state `research`: 63 resources)

| Resource | State | Chargeable? | Cost basis |
|---|---|---|---|
| NAT gateway (`aws_nat_gateway.this[0]`), public | **available since 2026-11-25 20:37 UTC** | **yes, hourly** | $0.045/h + $0.045/GB processed (idle ≈ 0 GB) |
| Elastic IP (`aws_eip.nat[0]`), attached to the NAT | allocated | **yes, hourly** | public IPv4 $0.005/h |
| VPC endpoint `com.amazonaws.us-east-1.s3` | available, **Gateway** type | no | gateway endpoints are free |
| Auto Scaling group (GPU, g6.xlarge launch template) | min 0 / desired 0 / max 1; **0 instances** | no (at 0) | — |
| ECS cluster `quotashift-research`, services `vllm` and `x2-snapshotd` | desired 0, running 0, 0 container instances | no | — |
| EC2 instances, EBS volumes, snapshots | **none** | — | — |
| Load balancers | none defined in Terraform; the role cannot list load balancers (AccessDenied) | — | — |
| Cloud Map private DNS namespace, which creates a Route 53 private hosted zone | present | **yes, monthly** | $0.50 per hosted zone per month (Price List API) |
| ECR `quotashift-research-runner` | 12 images, 2.82 GB | yes | $0.10/GB-month |
| ECR `quotashift-research-gateway` | 0 images | no | — |
| S3 results bucket (`<results bucket>`) | 3,299 current objects, 83.2 MB; versioning on | yes, negligible | $0.023/GB-month; noncurrent versions cannot be listed with this role |
| CloudWatch log groups (5, retention 14 d) | 19.0 MB stored; last events 2026-11-27 22:13 UTC, already exported | yes, negligible | $0.03/GB-month (Price List API) |
| AWS Budget `quotashift-research-monthly` ($60) | active | no | — |
| VPC, subnets, route tables, IGW, security groups, IAM, task definitions, launch template | present | no | — |

- **Terraform state backend** (separate `state-bootstrap` state): a versioned S3 state bucket. **Must remain.**
- **Drift.** The live stack matches the configuration exactly with
  `research.tfvars + research.x2 + research.m1-mistral + research.az-1c` (`plan -detailed-exitcode` = 0). That
  variable set is required for any plan and for rollback.

### 1.2 Other projects in the same account (not QuotaShift; not in its state; leave untouched)

| Item | Notes |
|---|---|
| ECS cluster `tiny-mipp` (0 services); ECR `tiny-mipp-runner` (3 images, 0.51 GB); Lambda, API Gateway, Step Functions and ECS log groups for tiny-mipp | another project |
| Lambda log group `bedrock-inference-dev` (0.5 MB, **no retention set**) | another project |
| ECR `llm-finetune-dev/training` (0 images); SageMaker pipeline log group | another project |

### 1.3 Gaps in the inventory

- **Other regions.** Both least-privilege roles are restricted to us-east-1, so the other regions could not be
  inventoried. QuotaShift's Terraform creates nothing outside us-east-1.
- **Billing data.** The budget reports $0.00 actual spend for November, which is implausible after the about $36 G1
  campaign. The likely cause is a tag-filtered budget without the cost-allocation tag activated. Actual billing was
  therefore **not verified**; Cost Explorer is approval-gated and billed per request.
- **Root credentials.** The default AWS CLI credentials on this Mac are the account **root** user. They were not used.
  See the owner decisions.

## 2. Costs (from configuration and pinned prices; `configs/infrastructure/prices.us-east-1.2026-11-24.yaml` plus the Price List API)

| | Per day | Per month (730 h) |
|---|---|---|
| NAT gateway, hourly | $1.08 | $32.85 |
| Public IPv4 (EIP) | $0.12 | $3.65 |
| **Removable now (NAT + EIP)** | **$1.20** | **$36.50** |
| Route 53 hosted zone (Cloud Map) | $0.016 | $0.50 |
| ECR runner images (2.82 GB) | $0.009 | $0.28 |
| S3 results (83 MB current) + CloudWatch logs (19 MB) | < $0.001 | about $0.003 |
| **Remaining after the targeted removal** | **about $0.03** | **about $0.78** |
| Remaining after the optional full cleanup (keep S3 and the runner ECR) | about $0.01 | about $0.28 |

- **Idle spend so far.** The NAT and EIP have been idle since G1 ended (2026-11-27 22:13 UTC), about 3.1 days or about
  **$3.7** to date.
- **Ongoing.** $1.20 per day until removed.

## 3. Proposed cleanup (NOT executed; owner approval of the exact plan required)

### Step 0: preconditions

- ✅ The off-machine evidence backup is done and verified (`reports/backup/EVIDENCE_BACKUP_20261130.md`).
- ✅ CloudWatch is fully exported: the last events (11-27 22:13 UTC) predate the export (11-27 23:15 UTC).
- **Owner, before step 1:** a fresh state backup (read-only): `AWS_PROFILE=quotashift-x1-operator scripts/aws_ops.sh
  state-backup research`. The newest local copy is dated 2026-11-27 14:35 UTC.

### Step 1: targeted removal of the cost-bearing network path (3 resources)

```sh
V="-var-file=envs/research.tfvars -var-file=envs/research.x2.tfvars -var-file=envs/research.m1-mistral.tfvars -var-file=envs/research.az-1c.tfvars"
AWS_PROFILE=quotashift-x1-operator terraform -chdir=infra/terraform plan -destroy $V \
  -target='aws_nat_gateway.this[0]' -target='aws_eip.nat[0]' -out=nat-removal.tfplan
#   review: exactly  aws_nat_gateway.this[0], aws_eip.nat[0], aws_route.private_nat[0]  "will be destroyed"; Plan: 0/0/3
AWS_PROFILE=quotashift-x1-operator terraform -chdir=infra/terraform apply nat-removal.tfplan   # OWNER-APPROVED ONLY
```

A non-destructive preview, run today with exactly this variable set, shows **Plan: 0 to add, 0 to change, 3 to
destroy**, and only those three resources.

**Dependencies:**
- `aws_route.private_nat[0]` is the only dependent resource, and it is in the plan.
- Nothing is running: ASG 0/0, ECS services 0/0. The private subnets keep S3 access through the free gateway endpoint.
- No resource of another project references this VPC.

**Why not the `network_mode` switch:** previewed and rejected. It touches 18 resources (4 to add, 4 to change, 10 to
destroy, including subnets and task definitions), and it violates the repository's private-network check.

**Verify afterwards:**
- `aws ec2 describe-nat-gateways` and `describe-addresses` show none;
- a full `plan -destroy` with the same variables shows 60 resources.

**Rollback:** about 3–5 minutes, with no data impact; the new NAT gets a new public IP.

```sh
AWS_PROFILE=quotashift-x1-operator terraform -chdir=infra/terraform plan $V -out=nat-restore.tfplan   # expect 3 to add
AWS_PROFILE=quotashift-x1-operator terraform -chdir=infra/terraform apply nat-restore.tfplan
```

### Step 2 (optional, later): full teardown, keeping the evidence stores

- **Retain:** the S3 results bucket (`force_destroy = false`) and the ECR runner repository (`force_delete = false`;
  every G1 result cites its image digest). Remove both from state first, which is a **state modification** that needs
  approval:

  ```sh
  terraform -chdir=infra/terraform state rm aws_s3_bucket.results aws_s3_bucket_versioning.results … aws_ecr_repository.runner aws_ecr_lifecycle_policy.runner
  ```

- **Then** run `terraform plan -destroy $V` and review the remaining list (about 50 resources: VPC, networking, ECS,
  ASG, IAM, log groups, Cloud Map, budget), then apply.
- **Keep regardless:** the `state-bootstrap` state bucket, the local state copies, and the other projects' resources.
- **Saving:** a further about $0.50/month (the hosted zone). This step matters more for hygiene than for cost.

**Never proposed:** deleting S3 objects, ECR images, local or remote Terraform state, or changing bucket versioning or
lifecycle.

## 4. Execution record: step 1 (2026-11-30 EST, owner decision D1)

All calls used the `quotashift-x1-operator` role for state and apply, and the `quotashift-x1-readonly` role for
verification. No root credential was used, and no AWS CLI profile was changed. There was no Cost Explorer call and no
cost-allocation tag change.

| Block | Start–end (EST) | Duration | Action | Evidence |
|---|---|---|---|---|
| C01 | 19:20:39–19:21:11 | 0.5 min | `aws_ops.sh state-backup research` (read-only state pull); drift check; saved targeted plan reviewed as JSON; dependency review | state copy `~/QuotaShift-backups/tfstate/research-20261201T002040Z.tfstate` (mode 600, sha256 `0dc08a86…`); drift: "No changes"; plan: exactly `aws_eip.nat[0]`, `aws_nat_gateway.this[0]`, `aws_route.private_nat[0]` = delete, nothing else; the EIP's only ENI is the NAT's; the NAT is referenced only by the QuotaShift private route table |
| C02 | 19:21:11–19:22:44 | 1.6 min | pre-check (GPU ASG 0/0, ECS 0 running and 0 pending); `terraform apply <reviewed plan file>` | apply exit 0; NAT deletion time 2026-12-01T00:21:32Z |
| C03 | 19:23:01–19:23:34 | 0.6 min | verification | `nat-08714c32f4a46174f` = deleted; active NATs 0; EIPs 0; NAT routes in `rtb-0e5c8b513966de05b` 0; S3 gateway endpoint available; Terraform state has no NAT, EIP or route entries; full `plan -destroy` 60 (was 63); other projects unchanged (2 ECS clusters, 4 ECR repositories, 11 log groups) |

**Result:**
- **Removed:** the NAT gateway, the Elastic IP (public IPv4) and the private default route. That saves **$1.20/day,
  about $36.50/month**.
- **Remaining QuotaShift recurring cost:** about $0.78/month (Route 53 hosted zone $0.50, ECR images $0.28, S3 and
  logs ≈ $0).
- **Total idle NAT + EIP spend** from G1's end (2026-11-27 22:13 UTC) to deletion (2026-12-01 00:21 UTC): about 3.09
  days × $1.20 ≈ **$3.7**. This is estimated from configuration; billing was not verified, by owner decision D4.

**Configuration note.** `research.tfvars` still sets `network_mode = "nat"`, so `terraform plan` now shows **3 to
add**: exactly the removed resources. That is the rollback path, and it also means **any routine `terraform apply`
recreates the NAT and its cost**. The configuration was left unchanged because the approval covered removal only.
Before any future apply, review the plan for these three resources.
