# K8sGPT + Ollama Cloud configuration

K8sGPT explains Kubernetes problems in plain English. The CLI path in
`scripts/setup-local.sh` uses the OpenAI-compatible Ollama Cloud API; it does
not install or start a local Ollama daemon. Cluster diagnostic data is sent to
Ollama Cloud when analysis is enabled. The Operator path is optional.

The local CLI credential is `OLLAMA_CLOUD_API_KEY`. Keep it in the WSL shell
and K8sGPT's owner-only config file; it is separate from the optional
`OLLAMA_API_KEY` GitHub Actions secret used for PR triage. The ConsumeSafe web
container does not call an LLM and must not receive either key.

## Prerequisites

1. To enable cloud-backed analysis, provide an Ollama Cloud API key to the
   setup script. The following reads it without echoing or adding it to shell
   history:

   ```bash
   read -rsp 'Ollama Cloud key for K8sGPT: ' OLLAMA_CLOUD_API_KEY
   printf '\n'
   export OLLAMA_CLOUD_API_KEY
   ./scripts/setup-local.sh
   unset OLLAMA_CLOUD_API_KEY
   ```

   The setup script defaults to model `gpt-oss:20b-cloud` and endpoint
   `https://ollama.com/v1`. To override them, set `K8SGPT_MODEL` or
   `K8SGPT_BASE_URL`. If the key is unset, setup explicitly skips K8sGPT
   analysis while continuing the rest of the local stack.

2. Install the K8sGPT CLI (v0.4.x). On Linux x86_64:

   ```bash
   K8SGPT_VERSION=0.4.41
   curl -fsSLO "https://github.com/k8sgpt-ai/k8sgpt/releases/download/v${K8SGPT_VERSION}/k8sgpt_Linux_x86_64.tar.gz"
   tar -xzf k8sgpt_Linux_x86_64.tar.gz k8sgpt
   install -m 0755 k8sgpt "$HOME/.local/bin/k8sgpt"
   export PATH="$HOME/.local/bin:$PATH"
   k8sgpt version
   ```

   Homebrew users can run `brew install k8sgpt`.

## CLI configuration

The setup script writes the provider configuration to
`~/.config/k8sgpt/consumesafe.yaml` with owner-only permissions. It does not
put the API key in the repository or a command-line argument. After setup,
run an analysis against the current kubeconfig context with:

```bash
kubectl config use-context k3d-consumesafe-cluster
k8sgpt --config "$HOME/.config/k8sgpt/consumesafe.yaml" analyze --explain
```

Useful focused runs:

```bash
k8sgpt --config "$HOME/.config/k8sgpt/consumesafe.yaml" analyze --explain --filter=Pod,Service,Deployment,ReplicaSet,NetworkPolicy
k8sgpt --config "$HOME/.config/k8sgpt/consumesafe.yaml" analyze --explain --namespace consumesafe
```

## Optional: K8sGPT Operator

Install the Operator only if you want continuous in-cluster analysis. It adds
another controller and analysis pod, so on an 8 GB machine keep the CLI path
for demos.

```bash
helm repo add k8sgpt https://charts.k8sgpt.ai/
helm repo update
helm install k8sgpt-operator k8sgpt/k8sgpt-operator \
  --namespace k8sgpt-operator-system \
  --create-namespace
```

The Operator runs inside the cluster. Create a Kubernetes Secret from a
hidden prompt; do not put the key directly in the custom resource or a
committed YAML file:

```bash
secret_file="$(mktemp)"
chmod 600 "$secret_file"
trap 'rm -f "$secret_file"' EXIT
read -rsp 'Ollama Cloud key for K8sGPT Operator: ' OLLAMA_CLOUD_API_KEY
printf '\n'
printf '%s' "$OLLAMA_CLOUD_API_KEY" > "$secret_file"
unset OLLAMA_CLOUD_API_KEY
kubectl -n k8sgpt-operator-system create secret generic ollama-cloud \
  --from-file=api-key="$secret_file" \
  --dry-run=client -o yaml | kubectl apply -f -
rm -f "$secret_file"
trap - EXIT
```

Confirm the installed K8sGPT Operator version supports `secret` and
`secretKey` in the `ai` configuration. If it does not, do not place a
credential in the custom resource; continue using the CLI workflow above.

Apply this custom resource:

```yaml
apiVersion: core.k8sgpt.ai/v1alpha1
kind: K8sGPT
metadata:
  name: k8sgpt-cloud
  namespace: k8sgpt-operator-system
spec:
  ai:
    enabled: true
    backend: openai
    model: gpt-oss:20b-cloud
    baseUrl: https://ollama.com/v1
    secret:
      name: ollama-cloud
      key: api-key
  noCache: true
  repository: ghcr.io/k8sgpt-ai/k8sgpt
  version: v0.4.41
  filters:
    - Pod
    - Service
    - Deployment
    - ReplicaSet
    - NetworkPolicy
```

Check the results:

```bash
kubectl get k8sgpt -n k8sgpt-operator-system
kubectl get results -n k8sgpt-operator-system
kubectl logs -n k8sgpt-operator-system deployment/k8sgpt-operator-controller-manager --tail=50
```

The Operator is optional and is not installed by `scripts/setup-local.sh`.
