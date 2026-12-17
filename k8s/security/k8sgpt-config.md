# K8sGPT + local Ollama in Codespaces

The local Kubernetes setup runs K8sGPT from the Codespace against the active
kubeconfig context. K8sGPT sends diagnostics to the local Ollama API; it does
not send cluster data to Ollama Cloud. GitHub Actions PR triage also uses
Ollama locally, but runs its own Ollama server on the ephemeral Actions runner.

## Install and start Ollama

In the Codespace terminal:

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama serve
```

Keep the Ollama server running. In another terminal, pull and verify the
default model:

```bash
ollama pull llama3.2:3b
curl -s http://127.0.0.1:11434/api/tags
```

The default endpoint is `http://127.0.0.1:11434`. Override it with
`OLLAMA_HOST`; set `K8SGPT_MODEL` to use another model. The setup script
configures K8sGPT's OpenAI-compatible provider at
`http://127.0.0.1:11434/v1` and writes the config to
`~/.config/k8sgpt/consumesafe.yaml` with owner-only permissions.

## Run setup and diagnostics

```bash
./scripts/setup-local.sh
k8sgpt --config "$HOME/.config/k8sgpt/consumesafe.yaml" analyze --explain
```

Setup runs an initial analysis of the `consumesafe` namespace, filtering to
Pods, Deployments, Services, and NetworkPolicies. Analyzer timings are included
in `reports/k8sgpt-analyze.txt`. If Ollama is unavailable or the model is
missing, setup reports the issue and continues the non-AI security checks.

Broader or alternate-scope examples:

```bash
k8sgpt --config "$HOME/.config/k8sgpt/consumesafe.yaml" analyze --explain \
  --filter=Pod,Service,Deployment,ReplicaSet,NetworkPolicy
k8sgpt --config "$HOME/.config/k8sgpt/consumesafe.yaml" analyze --explain \
  --namespace consumesafe
```

## Continuous diagnostics

Run the watcher to analyze the `consumesafe` namespace every five minutes and
write timestamped reports to `reports/`. It uses the same four analyzers as the
setup run:

```bash
./scripts/watch-k8sgpt.sh
```

Stop it with Ctrl-C. Set `K8SGPT_INTERVAL=60` to change the interval, or set
`K8SGPT_NAMESPACE`, `K8SGPT_FILTER`, `K8SGPT_CONFIG_PATH`, and `REPORT_DIR` to
select another namespace, analyzers, config, or output directory. This
host-side watcher runs while the process is active; it is not an in-cluster
K8sGPT Operator.

## Kubescape and Falco

The local setup runs Kubescape's NSA-CISA and CIS framework scans and saves
reports under `reports/kubescape-*.txt`. Falco monitors runtime events; inspect
them with:

```bash
kubectl -n falco logs ds/falco --tail=50
```
