#!/usr/bin/env bash
# Repeatedly analyze the active Kubernetes context with local Ollama.
set -euo pipefail

K8SGPT_CONFIG_PATH="${K8SGPT_CONFIG_PATH:-${HOME}/.config/k8sgpt/consumesafe.yaml}"
K8SGPT_INTERVAL="${K8SGPT_INTERVAL:-300}"
K8SGPT_NAMESPACE="${K8SGPT_NAMESPACE:-consumesafe}"
K8SGPT_FILTER="${K8SGPT_FILTER:-Pod,Deployment,Service,NetworkPolicy}"
REPORT_DIR="${REPORT_DIR:-reports}"

if ! command -v k8sgpt >/dev/null 2>&1; then
  printf 'ERROR: k8sgpt is not installed or not on PATH.\n' >&2
  exit 1
fi
if [ ! -r "${K8SGPT_CONFIG_PATH}" ]; then
  printf 'ERROR: K8sGPT config is not readable: %s\n' "${K8SGPT_CONFIG_PATH}" >&2
  exit 1
fi
if ! [[ "${K8SGPT_INTERVAL}" =~ ^[1-9][0-9]*$ ]]; then
  printf 'ERROR: K8SGPT_INTERVAL must be a positive number of seconds.\n' >&2
  exit 1
fi

mkdir -p "${REPORT_DIR}"
printf 'Running K8sGPT every %s seconds for namespace %s; stop with Ctrl-C.\n' \
  "${K8SGPT_INTERVAL}" "${K8SGPT_NAMESPACE}"

while true; do
  report="${REPORT_DIR}/k8sgpt-$(date -u +%Y%m%dT%H%M%SZ).txt"
  printf '\n==> %s\n' "$(date -u +%FT%TZ)"
  if k8sgpt --config "${K8SGPT_CONFIG_PATH}" analyze \
    --explain \
    --filter="${K8SGPT_FILTER}" \
    --namespace "${K8SGPT_NAMESPACE}" \
    --with-stat 2>&1 | tee "${report}"; then
    printf 'Report saved to %s\n' "${report}"
  else
    printf 'WARNING: K8sGPT analysis failed; inspect %s and retrying after the interval.\n' "${report}" >&2
  fi
  sleep "${K8SGPT_INTERVAL}"
done
