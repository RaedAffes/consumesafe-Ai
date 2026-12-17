#!/usr/bin/env bash
# Delete the ConsumeSafe k3d cluster and free RAM after the demo.
set -euo pipefail

CLUSTER_NAME="${CLUSTER_NAME:-consumesafe-cluster}"

if ! command -v k3d >/dev/null 2>&1; then
  printf 'ERROR: k3d is not installed or not on PATH.\n' >&2
  exit 1
fi

if k3d cluster list 2>/dev/null | awk 'NR > 1 { print $1 }' | grep -qx "${CLUSTER_NAME}"; then
  printf 'Deleting k3d cluster %s...\n' "${CLUSTER_NAME}"
  k3d cluster delete "${CLUSTER_NAME}"
  printf '\nCluster %s deleted. All ConsumeSafe Kubernetes resources are gone.\n' "${CLUSTER_NAME}"
else
  printf 'k3d cluster %s does not exist. Nothing to delete.\n' "${CLUSTER_NAME}"
fi

cat <<'EOF'

RAM is now free from the cluster containers.

To free more memory:
  - If Ollama was started only for this demo, quit the Ollama app or stop its process.
  - Quit Docker Desktop if you do not need it.
  - Optional: remove the local image with "docker image rm consumesafe:local".

The reports/ folder stays on disk for your notes. Remove it with "rm -rf reports" if you no longer need it.
EOF
