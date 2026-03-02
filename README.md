# devsecops-pipeline-github-actions

**A complete, production-ready DevSecOps pipeline that catches security issues before they reach production. Built from real incidents, not blog posts.**

![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI/CD-blue?logo=githubactions)
![Security](https://img.shields.io/badge/Security-Shift_Left-red?logo=owasp)
![Terraform](https://img.shields.io/badge/IaC-Terraform-purple?logo=terraform)

---

## The story behind this

A few years back, I was running cloud infrastructure for a large service provider serving over a million subscribers. We had solid CI/CD — tests passed, deployments were smooth, monitoring was green. What we *didn't* have was automated security scanning in the pipeline.

One Tuesday afternoon, a routine internal audit revealed a Docker image running in production with a critical OpenSSL vulnerability. It had been there for 11 weeks. The image passed all functional tests because the vulnerability had nothing to do with our application logic — it was in a base image dependency nobody was watching.

That experience changed how I build pipelines. This repo is the result: a complete DevSecOps pipeline that scans code, dependencies, containers, infrastructure, and secrets at every stage — with clear gates that prevent known vulnerabilities from reaching production.

## What it does

```
Push → SAST → Dependency Scan → Build → Container Scan → IaC Scan → Secret Detection → Deploy (Canary) → Monitor → Promote/Rollback
```

### Security gates at every stage

| Stage | Tool | What it catches |
|-------|------|-----------------|
| Code analysis | Semgrep | SQL injection, XSS, insecure patterns |
| Dependencies | Trivy (SCA) | CVEs in npm/pip/go packages |
| Container scan | Trivy | OS + app vulnerabilities in images |
| IaC validation | Checkov | Misconfigured Terraform/CloudFormation |
| Secret detection | Gitleaks | API keys, passwords, tokens in code |
| DAST (optional) | OWASP ZAP | Runtime vulnerabilities in staging |
| Policy check | OPA/Conftest | Custom organizational policies |

## Project structure

```
.
├── .github/
│   └── workflows/
│       ├── devsecops-pipeline.yml     # Main pipeline (push to main)
│       ├── pr-security-scan.yml       # PR security checks
│       └── scheduled-scan.yml         # Scheduled security scan
├── app/
│   ├── Dockerfile                     # Multi-stage, hardened
│   ├── src/                           # Sample FastAPI application
│   │   ├── main.py
│   │   └── __init__.py
│   ├── requirements.txt               # App + test deps
│   └── tests/
│       └── test_main.py
├── infra/
│   ├── terraform/                     # EKS + ECR + networking
│       ├── main.tf
│       └── README.md
├── security/
│   ├── semgrep-rules/                 # Custom Semgrep rules
│   ├── .gitleaks.toml                 # Gitleaks configuration
│   └── trivy-ignore.yaml             # Accepted risk exceptions
├── scripts/
│   └── local-scan.sh                  # Run scans locally
```

## Pipeline deep dive

### The main workflow (`.github/workflows/devsecops-pipeline.yml`)

This is the full pipeline that runs on every push to `main`. It's designed to be fast (under 8 minutes for most projects) while being thorough enough to catch real issues.

**Key design decisions:**
- **Parallel scanning**: SAST, dependency scan, and secret detection run simultaneously
- **Fail-fast on criticals**: Pipeline stops immediately on CRITICAL CVEs
- **Accept risk workflow**: Known vulnerabilities can be suppressed via `trivy-ignore.yaml` with mandatory justification
- **Canary deployment**: New code goes to 5% of traffic first, with automated health checks every 30 seconds for 5 minutes before full rollout

## Quick start

### 1. Fork and configure secrets

```bash
# Required GitHub secrets:
AWS_ACCESS_KEY_ID          # IAM user with ECR + EKS access
AWS_SECRET_ACCESS_KEY
AWS_REGION                 # e.g., us-east-1
EKS_CLUSTER_NAME           # Your EKS cluster name
ECR_REPOSITORY             # ECR repo URI
SLACK_WEBHOOK_URL          # For security notifications

# Optional:
PROMETHEUS_URL             # Enables canary error-rate check
```

### 2. Run locally

```bash
# Run security scans locally before pushing
./scripts/local-scan.sh

# Run the app
cd app
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn src.main:app --reload
```

### 3. Trigger the pipeline

Open a PR to run the PR security workflow. Push to `main` to run the full pipeline (deploy steps only run when AWS/EKS/ECR secrets are configured).

## Customization

### Adding custom Semgrep rules

Drop `.yaml` files into `security/semgrep-rules/`. Example:

```yaml
rules:
  - id: no-hardcoded-aws-region
    pattern: region = "us-east-1"
    message: "Use variable for AWS region, not hardcoded value"
    severity: WARNING
    languages: [hcl]
```

### Adjusting severity thresholds

In the workflow file, modify the `TRIVY_SEVERITY` and `SEMGREP_SEVERITY` variables to match your risk tolerance.

## What this won't do

Let me be honest about limitations:

- **It's not a replacement for security engineers.** This pipeline catches known patterns and vulnerabilities. It won't find business logic flaws or novel attack vectors.
- **DAST is lightweight.** The OWASP ZAP integration runs basic scans. For serious web app testing, you still need manual pentesting.
- **It's opinionated.** The tool choices (Semgrep over SonarQube, Trivy over Snyk) reflect my experience and preference for open-source tools. Your mileage may vary.

## Author

Maintained by the community / your team.
