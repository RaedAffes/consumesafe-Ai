#!/usr/bin/env bash
# ConsumeSafe local demo setup on lightweight k3d.
# Tested on Linux and macOS (including WSL2). Requires Docker, kubectl, helm, k3d, curl, and Python 3.
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

CLUSTER_NAME="${CLUSTER_NAME:-consumesafe-cluster}"
RELEASE_NAME="${RELEASE_NAME:-consumesafe}"
NAMESPACE="${NAMESPACE:-consumesafe}"
APP_IMAGE="${APP_IMAGE:-consumesafe:local}"
OLLAMA_HOST="${OLLAMA_HOST:-http://127.0.0.1:11434}"
K8SGPT_MODEL="${K8SGPT_MODEL:-llama3.2:3b}"
K8SGPT_BASE_URL="${K8SGPT_BASE_URL:-${OLLAMA_HOST%/}/v1}"
K8SGPT_CONFIG_PATH="${K8SGPT_CONFIG_PATH:-${HOME}/.config/k8sgpt/consumesafe.yaml}"
KYVERNO_CHART_VERSION="${KYVERNO_CHART_VERSION:-3.4.1}"
PROMETHEUS_CHART_VERSION="${PROMETHEUS_CHART_VERSION:-96.6.0}"
K8SGPT_VERSION="${K8SGPT_VERSION:-0.4.41}"
FALCO_DRIVER="${FALCO_DRIVER:-modern_ebpf}"
KUBESCAPE_FRAMEWORK_CIS="${KUBESCAPE_FRAMEWORK_CIS:-cis-v1.23-t1.0.1}"
RUN_KUBESCAPE_SCANS="${RUN_KUBESCAPE_SCANS:-false}"
REPORT_DIR="${ROOT_DIR}/reports"
POLICY_FILE="${ROOT_DIR}/k8s/security/kyverno-policies.yaml"
PUB_KEY_FILE="${ROOT_DIR}/k8s/security/cosign.pub"
SERVICE_NAME=""

log() { printf '\n==> %s\n' "$*"; }
warn() { printf 'WARNING: %s\n' "$*" >&2; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

case "${RUN_KUBESCAPE_SCANS}" in
  true|false) ;;
  *) die "RUN_KUBESCAPE_SCANS must be 'true' or 'false'." ;;
esac

case "$(uname -s)" in
  Linux|Darwin) ;;
  *) die "Run this script inside WSL2, Linux, or macOS. Native Windows shells are not supported." ;;
esac

mkdir -p "${REPORT_DIR}"

require_tools() {
  local missing=""
  local tool
  for tool in docker kubectl helm k3d curl tar awk python3; do
    if ! command -v "${tool}" >/dev/null 2>&1; then
      missing="${missing} ${tool}"
    fi
  done

  if [ -n "${missing}" ]; then
    printf 'ERROR: Missing required tools:%s\n\n' "${missing}" >&2
    cat >&2 <<'EOF'
Install hints:
  docker   https://docs.docker.com/engine/install/
  kubectl  https://kubernetes.io/docs/tasks/tools/
  helm     https://helm.sh/docs/intro/install/
  k3d      https://k3d.io/stable/#installation
  python3  https://www.python.org/downloads/
Then open a new terminal and run this script again.
EOF
    exit 1
  fi

  if ! docker info >/dev/null 2>&1; then
    die "Docker is installed, but the Docker daemon is not running. Start Docker Desktop or dockerd first."
  fi
}

ensure_cluster() {
  if k3d cluster list 2>/dev/null | awk 'NR > 1 { print $1 }' | grep -qx "${CLUSTER_NAME}"; then
    log "k3d cluster ${CLUSTER_NAME} already exists. Reusing it."
  else
    log "Creating lightweight k3d cluster ${CLUSTER_NAME} (1 server, 0 agents, Traefik disabled)"
    k3d cluster create "${CLUSTER_NAME}" \
      --servers 1 \
      --agents 0 \
      --k3s-arg "--disable=traefik@server:0" \
      --wait
  fi

  kubectl config use-context "k3d-${CLUSTER_NAME}" >/dev/null
  kubectl cluster-info >/dev/null
}

build_and_import_image() {
  log "Building ConsumeSafe image ${APP_IMAGE} (distroless, non-root)"
  docker build --tag "${APP_IMAGE}" "${ROOT_DIR}/app"

  log "Importing ${APP_IMAGE} into k3d cluster ${CLUSTER_NAME}"
  k3d image import "${APP_IMAGE}" -c "${CLUSTER_NAME}"
}

add_helm_repos() {
  log "Updating Helm repositories"
  helm repo add kyverno https://kyverno.github.io/kyverno/ >/dev/null 2>&1 || true
  helm repo add falcosecurity https://falcosecurity.github.io/charts >/dev/null 2>&1 || true
  helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null 2>&1 || true
  helm repo update >/dev/null
}

install_kyverno() {
  log "Installing Kyverno (policy engine) in namespace kyverno"
  helm upgrade --install kyverno kyverno/kyverno \
    --namespace kyverno \
    --create-namespace \
    --version "${KYVERNO_CHART_VERSION}" \
    --set admissionController.replicas=1 \
    --set policyReportsCleanup.enabled=false \
    --set webhooksCleanup.enabled=false \
    --wait \
    --timeout 6m
}

apply_first_policy_only() {
  local tmp_file
  tmp_file="$(mktemp)"
  awk 'BEGIN { docs = 0 } /^---[[:space:]]*$/ { docs++ } docs == 0 { print }' "${POLICY_FILE}" > "${tmp_file}"
  kubectl apply -f "${tmp_file}"
  rm -f "${tmp_file}"
}

apply_kyverno_policies() {
  log "Applying Kyverno ClusterPolicies"

  if ! grep -q "REPLACE_WITH_YOUR_COSIGN_PUBLIC_KEY" "${POLICY_FILE}"; then
    kubectl apply -f "${POLICY_FILE}"
    return
  fi

  if [ ! -s "${PUB_KEY_FILE}" ]; then
    warn "Skipping the image-signature policy: ${PUB_KEY_FILE} is missing and ${POLICY_FILE} still has the placeholder key."
    warn "The privileged-pod policy is applied now. Add cosign.pub from 'cosign generate-key-pair', then re-run this script."
    apply_first_policy_only
    return
  fi

  local tmp_file
  tmp_file="$(mktemp)"
  awk -v keyfile="${PUB_KEY_FILE}" '
    /REPLACE_WITH_YOUR_COSIGN_PUBLIC_KEY/ {
      while ((getline line < keyfile) > 0) {
        gsub(/\r$/, "", line)
        print "                      " line
      }
      close(keyfile)
      next
    }
    { print }
  ' "${POLICY_FILE}" > "${tmp_file}"
  kubectl apply -f "${tmp_file}"
  rm -f "${tmp_file}"
  log "Applied the privileged-pod policy and the Cosign image-signature policy."
  log "Only ghcr.io/*/consumesafe* images are signature-checked; the local consumesafe:local image is not matched."
}

deploy_consumesafe() {
  mkdir -p "${ROOT_DIR}/charts/consumesafe/files"
  cp "${ROOT_DIR}/app/data/products.json" "${ROOT_DIR}/charts/consumesafe/files/products.json"

  if [ "${APP_IMAGE}" = "${APP_IMAGE%:*}" ]; then
    die "APP_IMAGE must include a tag, for example consumesafe:local"
  fi
  local repo="${APP_IMAGE%:*}"
  local tag="${APP_IMAGE##*:}"

  log "Deploying ConsumeSafe Helm chart (with NetworkPolicy and read-only catalog ConfigMap)"
  helm upgrade --install "${RELEASE_NAME}" "${ROOT_DIR}/charts/consumesafe" \
    --namespace "${NAMESPACE}" \
    --create-namespace \
    --set "image.repository=${repo}" \
    --set "image.tag=${tag}" \
    --set "image.pullPolicy=IfNotPresent" \
    --atomic \
    --wait \
    --timeout 4m

  kubectl rollout status deployment \
    -l "app.kubernetes.io/instance=${RELEASE_NAME}" \
    -n "${NAMESPACE}" \
    --timeout=120s

  SERVICE_NAME="$(kubectl get service -n "${NAMESPACE}" -l "app.kubernetes.io/instance=${RELEASE_NAME}" -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true)"
  SERVICE_NAME="${SERVICE_NAME:-${RELEASE_NAME}}"

  kubectl get pods,service,networkpolicy -n "${NAMESPACE}"
}

ensure_k8sgpt() {
  if command -v k8sgpt >/dev/null 2>&1; then
    return 0
  fi
  if [ -x "${HOME}/.local/bin/k8sgpt" ]; then
    export PATH="${HOME}/.local/bin:${PATH}"
    return 0
  fi

  local os_name arch asset tmp_dir
  case "$(uname -s)" in
    Linux) os_name="Linux" ;;
    Darwin) os_name="Darwin" ;;
    *) warn "Unsupported operating system for automatic K8sGPT install."; return 1 ;;
  esac
  case "$(uname -m)" in
    x86_64|amd64) arch="x86_64" ;;
    arm64|aarch64) arch="arm64" ;;
    *) warn "Unsupported CPU architecture $(uname -m). Install k8sgpt manually and re-run."; return 1 ;;
  esac

  asset="k8sgpt_${os_name}_${arch}.tar.gz"
  tmp_dir="$(mktemp -d)"
  log "Installing K8sGPT CLI v${K8SGPT_VERSION} into \$HOME/.local/bin"
  if ! curl -fsSL "https://github.com/k8sgpt-ai/k8sgpt/releases/download/v${K8SGPT_VERSION}/${asset}" -o "${tmp_dir}/${asset}"; then
    warn "Could not download ${asset}. Install k8sgpt manually (for example: brew install k8sgpt)."
    rm -rf "${tmp_dir}"
    return 1
  fi
  if ! tar -xzf "${tmp_dir}/${asset}" -C "${tmp_dir}" k8sgpt; then
    warn "Could not unpack ${asset}. Install k8sgpt manually and re-run."
    rm -rf "${tmp_dir}"
    return 1
  fi
  mkdir -p "${HOME}/.local/bin"
  install -m 0755 "${tmp_dir}/k8sgpt" "${HOME}/.local/bin/k8sgpt"
  rm -rf "${tmp_dir}"
  export PATH="${HOME}/.local/bin:${PATH}"
}

run_k8sgpt() {
  local installed_models
  if ! installed_models="$(curl --silent --show-error --fail "${OLLAMA_HOST%/}/api/tags")"; then
    warn "Skipping K8sGPT analysis: start local Ollama in the Codespace at ${OLLAMA_HOST}."
    return
  fi
  if ! printf '%s' "${installed_models}" |
    python3 -c 'import json,sys; model=sys.argv[1]; data=json.load(sys.stdin); sys.exit(0 if any(item.get("name") == model or item.get("model") == model for item in data.get("models", [])) else 1)' \
      "${K8SGPT_MODEL}"; then
    warn "Skipping K8sGPT analysis: pull the configured model with 'ollama pull ${K8SGPT_MODEL}'."
    return
  fi

  if ! ensure_k8sgpt; then
    warn "K8sGPT is not available. Skipping AI cluster analysis."
    return
  fi

  local config_dir
  config_dir="$(dirname "${K8SGPT_CONFIG_PATH}")"
  mkdir -p "${config_dir}"
  chmod 700 "${config_dir}"
  K8SGPT_CONFIG_PATH="${K8SGPT_CONFIG_PATH}" \
  K8SGPT_MODEL="${K8SGPT_MODEL}" \
  K8SGPT_BASE_URL="${K8SGPT_BASE_URL}" \
  K8SGPT_VERSION="${K8SGPT_VERSION}" \
    python3 - <<'PY'
import json
import os

config = {
    "ai": {
        "providers": [
            {
                "name": "openai",
                "model": os.environ["K8SGPT_MODEL"],
                "password": "ollama",
                "baseurl": os.environ["K8SGPT_BASE_URL"],
                "temperature": 0.7,
                "topp": 0.5,
                "topk": 50,
                "maxtokens": 2048,
            }
        ],
        "defaultprovider": "openai",
    },
    "version": os.environ["K8SGPT_VERSION"],
}

config_path = os.environ["K8SGPT_CONFIG_PATH"]
flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
if hasattr(os, "O_NOFOLLOW"):
    flags |= os.O_NOFOLLOW
descriptor = os.open(config_path, flags, 0o600)
os.fchmod(descriptor, 0o600)
with os.fdopen(descriptor, "w", encoding="utf-8") as config_file:
    json.dump(config, config_file)
PY

  log "Running K8sGPT analysis through local Ollama model ${K8SGPT_MODEL}"

  if k8sgpt --config "${K8SGPT_CONFIG_PATH}" analyze \
    --explain \
    --filter=Pod,Deployment,Service,NetworkPolicy \
    --namespace "${NAMESPACE}" \
    --with-stat 2>&1 | tee "${REPORT_DIR}/k8sgpt-analyze.txt"; then
    log "K8sGPT analysis saved to reports/k8sgpt-analyze.txt"
  else
    warn "K8sGPT analysis failed. Check the local model, cluster access, and reports/k8sgpt-analyze.txt."
  fi
}

install_falco() {
  log "Installing Falco runtime security (lightweight profile, driver: ${FALCO_DRIVER})"
  if helm upgrade --install falco falcosecurity/falco \
    --namespace falco \
    --create-namespace \
    --set "driver.kind=${FALCO_DRIVER}" \
    --set tty=false \
    --set falcosidekick.enabled=false \
    --set collectors.kubernetes.enabled=true \
    --set resources.requests.cpu=50m \
    --set resources.requests.memory=128Mi \
    --set resources.limits.cpu=500m \
    --set resources.limits.memory=256Mi \
    --wait \
    --timeout 5m; then
    log "Falco is running in namespace falco."
  else
    warn "Falco did not become ready. Check: kubectl get pods -n falco && kubectl logs -n falco ds/falco --tail=50"
    warn "Some Docker Desktop or WSL kernels restrict eBPF. Falco is optional for the web demo; the rest of the stack stays up."
  fi
}

install_monitoring() {
  log "Installing Prometheus and Grafana (minimal resource profile)"
  if helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
    --namespace monitoring \
    --create-namespace \
    --version "${PROMETHEUS_CHART_VERSION}" \
    -f "${ROOT_DIR}/k8s/monitoring/values-local.yaml" \
    --wait \
    --timeout 12m; then
    log "Prometheus and Grafana are running in namespace monitoring."
  else
    warn "The monitoring stack did not become ready within 12 minutes. Check: kubectl get pods -n monitoring"
  fi
}

install_consumesafe_dashboard() {
  log "Provisioning the ConsumeSafe Grafana dashboard"
  kubectl create configmap consumesafe-grafana-dashboard \
    --namespace monitoring \
    --from-file="consumesafe-dashboard.json=${ROOT_DIR}/k8s/monitoring/grafana-dashboards/consumesafe.json" \
    --dry-run=client \
    -o yaml |
    kubectl label --local -f - grafana_dashboard=1 -o yaml |
    kubectl apply -f -
}

ensure_kubescape() {
  if command -v kubescape >/dev/null 2>&1; then
    return 0
  fi
  if [ -x "${HOME}/.kubescape/bin/kubescape" ]; then
    export PATH="${PATH}:${HOME}/.kubescape/bin"
    return 0
  fi

  log "Installing Kubescape CLI into \$HOME/.kubescape/bin"
  curl -s https://raw.githubusercontent.com/kubescape/kubescape/master/install.sh | /bin/bash
  export PATH="${PATH}:${HOME}/.kubescape/bin"
  if ! command -v kubescape >/dev/null 2>&1; then
    warn "Kubescape CLI install failed. See https://kubescape.io/docs/install-cli/"
    return 1
  fi
}

run_kubescape_scans() {
  if [ "${RUN_KUBESCAPE_SCANS}" != "true" ]; then
    log "Skipping optional Kubescape NSA/CIS scans. Set RUN_KUBESCAPE_SCANS=true to enable them."
    return
  fi

  log "Running Kubescape posture scans (NSA and CIS)"
  if ! ensure_kubescape; then
    warn "Skipping Kubescape scans."
    return
  fi

  kubescape version || true

  if kubescape scan framework nsa --format pretty-printer --output "${REPORT_DIR}/kubescape-nsa.txt"; then
    log "NSA-CISA scan saved to reports/kubescape-nsa.txt"
  else
    warn "Kubescape NSA scan returned a non-zero status. See reports/kubescape-nsa.txt"
  fi

  if kubescape scan framework "${KUBESCAPE_FRAMEWORK_CIS}" --format pretty-printer --output "${REPORT_DIR}/kubescape-cis.txt"; then
    log "CIS scan saved to reports/kubescape-cis.txt"
  else
    warn "Kubescape CIS scan returned a non-zero status. See reports/kubescape-cis.txt"
  fi
}

print_summary() {
  cat <<EOF

============================================================
 ConsumeSafe local demo is ready
============================================================

Open the web app (keep this terminal running):
  kubectl -n ${NAMESPACE} port-forward svc/${SERVICE_NAME} 8080:80
  Then open http://127.0.0.1:8080

Run these checks from a second terminal:
  curl -s http://127.0.0.1:8080/health
  kubectl get pods,service,networkpolicy -n ${NAMESPACE}
  kubectl get clusterpolicy
  kubectl get pods -n kyverno
  kubectl get pods -n falco
  kubectl get pods -n monitoring
  ./scripts/watch-k8sgpt.sh  # focused local Ollama diagnostics (Ctrl-C to stop)

Prometheus and Grafana:
  kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80
  Then open http://127.0.0.1:3000 (user: admin)
  Dashboard: ConsumeSafe Application

  Password:
    kubectl -n monitoring get secret monitoring-grafana -o jsonpath='{.data.admin-password}' | base64 -d; echo

  kubectl -n monitoring port-forward svc/monitoring-prometheus 9090:9090
  Then open http://127.0.0.1:9090

Scan reports:
  reports/k8sgpt-analyze.txt
  reports/kubescape-nsa.txt and reports/kubescape-cis.txt (only when enabled)

Optional full Kubescape scans (reruns setup):
  RUN_KUBESCAPE_SCANS=true ./scripts/setup-local.sh

Optional signature policy:
  Put your cosign.pub in k8s/security/cosign.pub and re-run the policy step,
  or set image.repository=ghcr.io/<owner>/consumesafe and image.tag=sha-<commit>
  when you deploy a signed image.

Free RAM when you finish the demo:
  ./scripts/teardown-local.sh
EOF
}

require_tools
ensure_cluster
build_and_import_image
add_helm_repos
install_kyverno
apply_kyverno_policies
install_monitoring
install_consumesafe_dashboard
deploy_consumesafe
run_k8sgpt
install_falco
run_kubescape_scans
print_summary
