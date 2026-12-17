# K8sGPT + Ollama configuration

K8sGPT explains Kubernetes problems in plain English. This project uses the
local Ollama backend with `llama3.2`, so cluster details never leave the
machine. The CLI path is the default in `scripts/setup-local.sh`; the Operator
path is optional.

## Prerequisites

1. Ollama is running with the lightweight model:

   ```bash
   ollama serve
   ollama pull llama3.2
   ```

   To use another model, export `OLLAMA_MODEL` and use that name in the
   commands below. `mistral` is a supported fallback for machines with more RAM.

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

Register the local Ollama backend:

```bash
k8sgpt auth add --backend ollama --model llama3.2 --baseurl http://localhost:11434
k8sgpt auth list
```

If you chose another model, replace `llama3.2`:

```bash
k8sgpt auth add --backend ollama --model "${OLLAMA_MODEL:-llama3.2}" --baseurl http://localhost:11434
```

Run the analysis against the current kubeconfig context:

```bash
kubectl config use-context k3d-consumesafe-cluster
k8sgpt analyze --explain
```

Useful focused runs:

```bash
k8sgpt analyze --explain --filter=Pod,Service,Deployment,ReplicaSet,NetworkPolicy
k8sgpt analyze --explain --namespace consumesafe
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

The Operator runs inside the cluster. On k3d, `host.k3d.internal` resolves to
the machine that runs Docker and Ollama. If it does not resolve in your setup,
replace it with the IP address of the Ollama host. Ollama must listen on an
interface the cluster can reach (`OLLAMA_HOST=0.0.0.0:11434`).

Apply this custom resource:

```yaml
apiVersion: core.k8sgpt.ai/v1alpha1
kind: K8sGPT
metadata:
  name: k8sgpt-ollama
  namespace: k8sgpt-operator-system
spec:
  ai:
    enabled: true
    backend: ollama
    model: llama3.2
    baseUrl: http://host.k3d.internal:11434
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
