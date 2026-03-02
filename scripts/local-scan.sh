#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo "== DevSecOps local scan =="
echo "Repo: ${ROOT_DIR}"

if ! command -v docker >/dev/null 2>&1; then
  echo "ERROR: docker is required for local scans." >&2
  exit 1
fi

echo
echo "-- Semgrep (Docker) --"
docker run --rm -v "${ROOT_DIR}:/src" -w /src returntocorp/semgrep:latest \
  semgrep scan --config p/security-audit --config p/owasp-top-ten --config p/python --error

echo
echo "-- Gitleaks (Docker) --"
docker run --rm -v "${ROOT_DIR}:/repo" -w /repo zricethezav/gitleaks:latest \
  detect --source . --config security/.gitleaks.toml --verbose

echo
echo "-- Trivy (filesystem) --"
docker run --rm -v "${ROOT_DIR}:/repo" aquasec/trivy:latest \
  fs --severity CRITICAL,HIGH --exit-code 1 --ignore-unfixed /repo/app

echo
echo "-- Checkov (Terraform) --"
docker run --rm -v "${ROOT_DIR}:/repo" bridgecrew/checkov:latest \
  --directory /repo/infra/terraform --framework terraform --quiet

echo
echo "-- tfsec (Terraform) --"
docker run --rm -v "${ROOT_DIR}:/repo" aquasec/tfsec:latest \
  /repo/infra/terraform

echo
echo "OK: local scan completed."

