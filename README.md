# ConsumeSafe

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://capsule-render.vercel.app/api?type=waving&height=220&section=header&text=ConsumeSafe&fontSize=68&fontColor=ffffff&color=0:111827,100:2563eb">
  <img alt="ConsumeSafe" width="100%" src="https://capsule-render.vercel.app/api?type=waving&height=220&section=header&text=ConsumeSafe&fontSize=68&fontColor=ffffff&color=0:111827,100:2563eb">
</picture>

<strong>AI-augmented DevSecOps for a secure, transparent product alternative platform.</strong>

<p>
  <a href="https://consumesafe.raed-affes.workers.dev/"><img alt="Live app" src="https://img.shields.io/badge/LIVE_APP-0ea5e9?style=for-the-badge&logo=cloudflare&logoColor=white"></a>
  <a href="#-demo"><img alt="Demo" src="https://img.shields.io/badge/DEMO-2563eb?style=for-the-badge&logo=googlechrome&logoColor=white"></a>
  <a href="#-local-kubernetes-demo"><img alt="Kubernetes" src="https://img.shields.io/badge/KUBERNETES-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white"></a>
  <a href="#-cicd-pipeline"><img alt="Security Pipeline" src="https://img.shields.io/badge/SECURITY_PIPELINE-111827?style=for-the-badge&logo=githubactions&logoColor=white"></a>
  <a href="#license"><img alt="MIT License" src="https://img.shields.io/badge/LICENSE-MIT-22c55e?style=for-the-badge"></a>
</p>

<sub><strong>Flask · k3d · Helm · Kyverno · Trivy · Syft · Cosign · Ollama</strong></sub>

</div>

<p align="center">
  <a href="#-demo">Demo</a> ·
  <a href="#-architecture">Architecture</a> ·
  <a href="#-repository-layout">Repository</a> ·
  <a href="#-the-application">Application</a> ·
  <a href="#-local-kubernetes-demo">Local Demo</a> ·
  <a href="#-cicd-pipeline">CI/CD</a> ·
  <a href="#-secrets-and-keys-to-add-manually">Secrets</a>
</p>

---

## 📖 Guide

| Chapter | What you will find |
| --- | --- |
| [Demo](#-demo) | The live application and the main user flow. |
| [Architecture](#-architecture) | How the application, cluster, scans, and AI triage connect. |
| [Tools](#-tools-used) | A short, plain-language description of every main tool. |
| [Run locally](#-local-kubernetes-demo) | Start the complete Kubernetes demonstration. |
| [End-to-end walkthrough](#-end-to-end-walkthrough) | Each verification step, with the matching evidence screenshot. |
| [CI/CD](#-cicd-pipeline) | Build, test, scan, sign, and pull-request triage. |
| [Secrets](#-secrets-and-keys-to-add-manually) | Required and optional repository configuration. |

## 🎯 Demo

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="ConsumeSafe application homepage" src="docs/screenshots/Capture d'écran 2026-12-18 110314.png">
      <sub><b>ConsumeSafe homepage</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Product results and Tunisian alternatives" src="docs/screenshots/Capture d'écran 2026-12-18 110350.png">
      <sub><b>Search recommendations</b></sub>
    </td>
  </tr>
</table>

> [!NOTE]
> ConsumeSafe helps shoppers in Tunisia check a product's boycott status and find a Tunisian alternative.

> [!IMPORTANT]
> Boycott status is a demonstration dataset, not legal advice or a live authoritative list. Verify findings with the BDS National Committee and official sources.

The app and Kubernetes demo use open-source tools. K8sGPT and GitHub Actions PR triage each run a local Ollama model in their respective environments. The web app uses its local catalog and sends no product-search data to an LLM. There is no Node.js build step.

## 🧰 Tools used

| Tool | Simple purpose |
| --- | --- |
| **Flask** | Runs the ConsumeSafe web application. |
| **GitHub Actions** | Runs tests and security checks automatically. |
| **Gitleaks** | Searches for accidentally committed passwords or tokens. |
| **Semgrep** | Reviews Python code for risky patterns. |
| **OWASP Dependency-Check** | Checks libraries for known vulnerabilities. |
| **Docker** | Packages the application as a container. |
| **Trivy** | Scans the container for vulnerabilities. |
| **Syft** | Creates a software bill of materials (SBOM). |
| **Cosign** | Signs approved container images. |
| **GHCR** | Stores and distributes container images. |
| **k3d** | Runs a small Kubernetes cluster on a laptop. |
| **Helm** | Installs the application and monitoring components. |
| **Kyverno** | Blocks unsafe Kubernetes configurations. |
| **Prometheus** | Collects application and cluster metrics. |
| **Grafana** | Displays metrics in dashboards. |
| **Falco** | Watches for suspicious runtime activity. |
| **Kubescape** | Measures Kubernetes security posture. |
| **K8sGPT** | Explains Kubernetes problems with AI assistance. |
| **Ollama** | Runs a local AI model for PR triage and cluster explanations. |

## 🧭 Architecture

```mermaid
flowchart LR
  developer["Developer"] --> github["GitHub<br/>Push or pull request"]
  github --> ci["GitHub Actions<br/>Tests and security scans"]
  ci --> image["Container image<br/>Build, scan, sign"]
  image --> registry["GHCR"]
  registry --> cluster["k3d + Kubernetes<br/>Helm deployment"]
  cluster --> app["ConsumeSafe"]
  cluster --> monitor["Prometheus + Grafana"]
  cluster --> runtime["Kyverno + Falco"]
  ci --> triage["Local Ollama<br/>PR comment"]
  cluster --> k8sgpt["K8sGPT"]
  k8sgpt --> triage
```

On a pull request, the image is built and scanned but not pushed or signed. On a
push to `main` (or a manual run from `main`), the image is pushed to GHCR and
signed by digest only after the Trivy and Syft steps pass.

## 🪜 End-to-end walkthrough

### 1. Confirm the Kubernetes context

The cluster context screenshot confirms that commands target the intended k3d
cluster rather than another local or remote cluster.

<table><tr><td width="100%" align="center">
<img width="100%" alt="Active Kubernetes context" src="docs/screenshots/01-cluster-context.png">
<sub><b>01 — Cluster context</b></sub>
</td></tr></table>

### 2. Verify the app rollout

The pod, Service, and NetworkPolicy should show that ConsumeSafe is running in
the `consumesafe` namespace and is ready to receive traffic.

<table><tr><td width="100%" align="center">
<img width="100%" alt="ConsumeSafe app rollout" src="docs/screenshots/02-app-rollout.png">
<sub><b>02 — Pod, Service, and NetworkPolicy</b></sub>
</td></tr></table>

### 3. Inspect container hardening

This step confirms non-root execution, read-only storage, dropped
capabilities, no privilege escalation, and the RuntimeDefault seccomp profile.

<table><tr><td width="100%" align="center">
<img width="100%" alt="Container hardening settings" src="docs/screenshots/03-container-hardening.png">
<sub><b>03 — Deployed security context</b></sub>
</td></tr></table>

### 4. Inspect the distroless image

The local image is built from `app/Dockerfile` and runs as `nonroot:nonroot`.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Distroless image details" src="docs/screenshots/04-distroless-image.png">
      <sub><b>04 — Image runtime user</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Trivy and Syft verification" src="docs/screenshots/trivy-syft-verification-image.png">
      <sub><b>Trivy findings and Syft SBOM</b></sub>
    </td>
  </tr>
</table>

### 5. Exercise the application

The health, search, and metrics endpoints demonstrate that the catalog, API,
and Prometheus metrics are available.

<table><tr><td width="100%" align="center">
<img width="100%" alt="ConsumeSafe endpoint checks" src="docs/screenshots/05-app-endpoints.png">
<sub><b>05 — Health, search, and metrics</b></sub>
</td></tr></table>

### 6. Confirm application monitoring

Prometheus must see the ConsumeSafe target as healthy before Grafana charts
can display the application state.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Prometheus ConsumeSafe target" src="docs/screenshots/06-prometheus-target.png">
      <sub><b>06 — Prometheus target</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="ConsumeSafe Grafana runtime dashboard" src="docs/screenshots/consumesafe-dashboard-runtime-health.png">
      <sub><b>Runtime and workload dashboard</b></sub>
    </td>
  </tr>
</table>

### 7. Verify network isolation

The NetworkPolicy allows application traffic and cluster DNS while denying
other unapproved network paths.

<table><tr><td width="100%" align="center">
<img width="100%" alt="ConsumeSafe NetworkPolicy" src="docs/screenshots/07-network-policy.png">
<sub><b>07 — Network isolation</b></sub>
</td></tr></table>

### 8. Verify admission security

Kyverno policy reports show that the deployment follows the admission rules.
A separate server-side test verifies that a privileged pod is denied.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Kyverno policy readiness" src="docs/screenshots/08-kyverno-policy.png">
      <sub><b>08 — Policy readiness and reports</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Kyverno privileged pod denial" src="docs/screenshots/12-kyverno-denial.png">
      <sub><b>Privileged pod rejected</b></sub>
    </td>
  </tr>
</table>

### 9. Check runtime monitoring

Falco monitors container activity. The smoke-test pod proves the workload
lifecycle; it does not prove that every runtime event produced an alert.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Falco Helm and pods" src="docs/screenshots/09-falco-runtime.png">
      <sub><b>09 — Falco deployment</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Falco smoke-test workload" src="docs/screenshots/falco-runtime-smoke-test.png">
      <sub><b>Runtime smoke test</b></sub>
    </td>
  </tr>
</table>

### 10. Review AI-assisted diagnostics

The focused K8sGPT result checks the selected app workloads. The Ollama terminal
shows the local loopback service used for local diagnostics.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Local Ollama" src="docs/screenshots/ollama-local.png">
      <sub><b>Local Ollama service</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Focused K8sGPT check" src="docs/screenshots/10-k8sgpt-analysis.png">
      <sub><b>10 — Focused cluster analysis</b></sub>
    </td>
  </tr>
</table>

The watcher output records repeated analyzer timings; the capture identifies an
`openai` provider and should not be read as proof of the local Ollama provider.

<table><tr><td width="100%" align="center">
<img width="100%" alt="K8sGPT watcher timings" src="docs/screenshots/k8sgpt-watcher-timings.png">
<sub><b>K8sGPT watcher timing evidence</b></sub>
</td></tr></table>

### 11. Validate Kubernetes posture

Kubescape provides posture evidence, with coverage limitations and framework
availability noted separately.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Kubescape NSA summary" src="docs/screenshots/kubescape-nsa-summary.png">
      <sub><b>NSA summary</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Kubescape coverage and findings" src="docs/screenshots/kubescape-nsa-coverage-and-findings.png">
      <sub><b>Coverage and findings</b></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Kubescape CIS framework error" src="docs/screenshots/kubescape-cis-framework-error.png">
      <sub><b>CIS framework lookup result</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="ConsumeSafe pod event diagnostics" src="docs/screenshots/pod-events-diagnostic.png">
      <sub><b>Historical pod events</b></sub>
    </td>
  </tr>
</table>

### 12. Run application tests

The final validation checks the application, Helm chart, and rendered hardening
settings.

<table><tr><td width="100%" align="center">
<img width="100%" alt="Application tests and Helm lint" src="docs/screenshots/11-tests-and-helm.png">
<sub><b>11 — Pytest and Helm validation</b></sub>
</td></tr></table>

## 📁 Repository layout

```text
.
├── .github/workflows/devsecops.yml     # Security CI and image pipeline
├── .github/workflows/ai-pr-triage.yml  # Local Ollama PR triage
├── app/                                # ConsumeSafe Flask application
│   ├── app.py
│   ├── data/products.json              # Single source of truth for the catalog
│   ├── static/                         # CSS, JS, local SVG illustrations
│   ├── templates/                      # index.html + _macros.html
│   ├── tests/test_app.py
│   ├── tests/test_ai_pr_triage.py
│   ├── Dockerfile
│   ├── .dockerignore
│   ├── requirements.txt
│   └── requirements-dev.txt
├── charts/consumesafe/                 # Hardened Helm chart
│   ├── files/products.json             # Copy used by the ConfigMap
│   ├── templates/
│   ├── Chart.yaml
│   └── values.yaml
├── k8s/
│   ├── security/kyverno-policies.yaml  # Privileged pods + Cosign verification
│   ├── security/k8sgpt-config.md       # Local Ollama CLI setup and watcher
│   └── monitoring/
│       ├── values-local.yaml           # Minimal kube-prometheus-stack values
│       └── grafana-dashboards/         # Provisioned ConsumeSafe Grafana dashboard
├── docs/screenshots/                   # App demo and Kubernetes verification captures
├── scripts/
│   ├── setup-local.sh
│   ├── watch-k8sgpt.sh
│   ├── teardown-local.sh
│   └── ai_pr_triage.py
├── README.md
├── LICENSE
└── .gitignore
```

## 🧩 The application

- **Search API:** `GET /api/search?q=<query>` returns up to six ranked matches.
  Exact phrase matches come first, then prefix and token matches. Accents are
  ignored, punctuation is ignored, and Arabic aliases are supported.
- **Server-side fallback:** `GET /?q=<query>` renders the same results without
  JavaScript. The browser script upgrades the form to a live API search.
- **Result cards:** a boycotted product shows a high-contrast **Boycotted**
  badge, the reason it is listed, and a **Tunisian alternative** with a short
  description. A local product that is not on the list shows a **Safe** badge
  and a short note.
- **Health:** `GET /health` returns `{"status":"ok", ...}` for Kubernetes probes.
- **Catalog:** `app/data/products.json` holds the sample boycott list, reasons,
  source references, and Tunisian alternatives. It is loaded read-only from a
  ConfigMap in Kubernetes. The Helm copy in `charts/consumesafe/files/` is
  refreshed by `setup-local.sh`.
- **Privacy:** no accounts, no cookies, no analytics. The "Product checks run"
  counter is in memory and resets when the pod restarts.

The catalog is a realistic **sample** for demonstration. Boycott status changes.
Verify with the BDS National Committee and official sources before acting.

### Run the app without Kubernetes

<details>
<summary><b>Open setup and local API commands</b></summary>

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r app/requirements-dev.txt
pytest app/tests -q
python app/app.py
```

Open <http://127.0.0.1:8080>. Try `Coca-Cola`, `Carrefour`, `Nescafé`, `Boga`,
`café`, or a product that is not in the catalog.

Useful curl checks:

```bash
curl -s "http://127.0.0.1:8080/api/search?q=carrefour"
curl -s "http://127.0.0.1:8080/api/search?q=boga"
curl -s "http://127.0.0.1:8080/health"
curl -s http://127.0.0.1:8080/metrics
```

</details>

## 🚀 Local Kubernetes demo

### Prerequisites

- **OS:** Linux, macOS, or **WSL2** on Windows. Run the scripts inside WSL2, not
  in a native Windows shell.
- **RAM:** 8 GB minimum, 16 GB comfortable. The stack starts one k3d server and
  zero agents, disables Traefik, and uses low resource limits. Alertmanager is
  disabled in the monitoring profile.
- **Tools on PATH:** `docker` (running), `kubectl`, `helm`, `k3d`, `python3`, and
  `curl`. The setup script downloads K8sGPT if it is missing. Kubescape is
  installed only when full framework scans are enabled.
- **AI diagnostics:** Install Ollama in the Codespace, start its local service,
  and pull `llama3.2:3b` before running K8sGPT. The rest of the demo works
  without AI.
- **Fast setup:** K8sGPT analyzes only app workloads by default. Full Kubescape
  framework scans are opt-in with `RUN_KUBESCAPE_SCANS=true`.

Install hints:

```bash
# k3d
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
# helm: https://helm.sh/docs/intro/install/
# kubectl: https://kubernetes.io/docs/tasks/tools/
```

### Start local Ollama in the Codespace

<details>
<summary><b>Install, start, and verify Ollama</b></summary>

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama serve
```

Keep `ollama serve` running. In another terminal, pull the model and verify the
local API:

```bash
ollama pull llama3.2:3b
curl -s http://127.0.0.1:11434/api/tags
```

</details>

The terminal capture below shows the local Ollama server listening on loopback.
Keep this terminal open while using K8sGPT.

![Local Ollama server running in the terminal](docs/screenshots/ollama-local.png)

Then run the local Kubernetes setup:

<details>
<summary><b>Start the k3d, Helm, monitoring, policy, and runtime stack</b></summary>

```bash
./scripts/setup-local.sh
```

</details>

K8sGPT uses the Codespace's loopback Ollama API. The PR-triage workflow
independently installs Ollama on its ephemeral GitHub Actions runner and pulls
the configured model; it does not need an API key either.

The script performs these steps in order:

1. Checks all prerequisites and that the Docker daemon is running.
2. Creates the `consumesafe-cluster` k3d cluster (1 server, 0 agents, Traefik
   disabled) or reuses it if it already exists.
3. Builds `consumesafe:local` from `app/Dockerfile` and imports it into k3d.
4. Installs Kyverno into namespace `kyverno`, then applies the Kyverno policies.
   The signature policy is applied only when `k8s/security/cosign.pub` contains
   your public key; otherwise the script applies only the privileged-pod policy
   and prints a warning. See [Enable the signature policy](#enable-the-signature-policy).
5. Installs Prometheus and Grafana with the local profile (optional Grafana
   plugin preinstalls are disabled to avoid external startup downloads), then
   deploys the ConsumeSafe Grafana dashboard and Helm chart with its `/metrics`
   ServiceMonitor, NetworkPolicy, and read-only catalog ConfigMap.
6. Runs a focused K8sGPT analysis of Pods, Deployments, Services, and
   NetworkPolicies in the app namespace. It uses local Ollama when the service
   and model are available, reports per-analyzer timings, and saves output to
   `reports/k8sgpt-analyze.txt`.
7. Installs Falco in a lightweight profile (`falcosidekick` disabled, low
   requests/limits, modern eBPF driver in namespace `falco`).
8. Skips the slower Kubescape NSA-CISA and CIS framework scans by default. To
   include them during setup, run `RUN_KUBESCAPE_SCANS=true ./scripts/setup-local.sh`;
   reports are saved under `reports/`.

The default diagnostics focus only on the ConsumeSafe namespace to keep the
local demo responsive. For a broader manual K8sGPT scan, use the commands in
[K8sGPT + local Ollama](k8s/security/k8sgpt-config.md). Kubescape remains
available for full posture scans when needed.

Runtime notes:

- The first run pulls many images, so it can take 15–30 minutes.
- K8sGPT sends cluster diagnostic data to the local Ollama service by default.
  Keep the service bound to loopback unless you intentionally configure another
  endpoint.
- Falco needs eBPF support from the kernel. On some Docker Desktop or WSL2
  kernels it may not become ready. The script warns and continues so the web
  demo still works. Try `FALCO_DRIVER=modern_ebpf ./scripts/setup-local.sh` (the
  default) or run on a native Linux host.
- Override defaults with environment variables: `CLUSTER_NAME`, `APP_IMAGE`,
  `K8SGPT_MODEL`, `K8SGPT_BASE_URL`, `K8SGPT_CONFIG_PATH`,
  `OLLAMA_HOST`, `KYVERNO_CHART_VERSION`, `PROMETHEUS_CHART_VERSION`,
  `K8SGPT_VERSION`, `FALCO_DRIVER`, and `RUN_KUBESCAPE_SCANS`.

### Open the demo

<details>
<summary><b>Open port-forward commands for the app, Grafana, and Prometheus</b></summary>

In one terminal:

```bash
kubectl -n consumesafe port-forward svc/consumesafe 8080:80
```

Leave the command running. It forwards local port `8080` to the app's Kubernetes
Service on port `80`. Open <http://127.0.0.1:8080> in a browser.

![ConsumeSafe service port-forward running](docs/screenshots/port-forward-app.png)

Grafana and Prometheus, in separate terminals:

```bash
kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80
kubectl -n monitoring get secret monitoring-grafana -o jsonpath='{.data.admin-password}' | base64 -d; echo
# open http://127.0.0.1:3000 (user: admin, password from above)

kubectl -n monitoring port-forward svc/monitoring-prometheus 9090:9090
# open http://127.0.0.1:9090
```

Leave each port-forward running in its own terminal. Prometheus exposes its
query UI on port `9090`; Grafana uses port `3000`.

![Prometheus service port-forward running](docs/screenshots/port-forward-prometheus.png)

The `ConsumeSafe Application` dashboard is provisioned automatically from
[`k8s/monitoring/grafana-dashboards/consumesafe.json`](k8s/monitoring/grafana-dashboards/consumesafe.json)
by `scripts/setup-local.sh`. In Grafana, open **Dashboards** →
**ConsumeSafe Application**. Its default time range is the last 15 minutes and
it refreshes every 10 seconds.

The dashboard is intentionally limited to runtime and security posture:
ConsumeSafe pod status and restarts, OOM events, CPU and memory usage versus
limits, CPU throttling, configured NetworkPolicies, node and ready-pod health,
and Prometheus target status. Catalog and product-search metrics have been
removed. Kyverno policy results and Falco events are not included because they
are not currently exposed as Prometheus metrics in this cluster; inspect
Kyverno policy reports and Falco logs for those details.

#### Dashboard screenshots

The screenshots show the workload/runtime panels and the cluster/security
controls. Values are from the captured moment; the screenshots use a manually
selected **Last 6 hours** range, while the saved dashboard default remains
**Last 15 minutes** with 10-second refresh.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="ConsumeSafe dashboard workload and runtime health" src="docs/screenshots/consumesafe-dashboard-runtime-health.png">
      <sub><b>Workload and runtime health</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="ConsumeSafe dashboard cluster controls and Prometheus scrape health" src="docs/screenshots/consumesafe-dashboard-cluster-scrape-health.png">
      <sub><b>Cluster controls and scrape health</b></sub>
    </td>
  </tr>
</table>

To apply or refresh the dashboard ConfigMap without rerunning the setup:

```bash
kubectl create configmap consumesafe-grafana-dashboard \
  --namespace monitoring \
  --from-file=consumesafe-dashboard.json=k8s/monitoring/grafana-dashboards/consumesafe.json \
  --dry-run=client -o yaml |
  kubectl label --local -f - grafana_dashboard=1 -o yaml |
  kubectl apply -f -
```

### Verify the stack

<details>
<summary><b>Open cluster, workload, security, and observability checks</b></summary>

Run each command in its own terminal and capture the output for your own
environment. Add the screenshots under the matching step after the checks pass.

#### A. Confirm the cluster and app rollout

Check that `kubectl` is pointed at the intended k3d cluster:

```bash
kubectl config current-context
```

![Active Kubernetes context](docs/screenshots/01-cluster-context.png)

Confirm the app pod is ready and its Service and NetworkPolicy exist:

```bash
kubectl get pods,services,networkpolicies -n consumesafe
```

`READY 1/1` and `STATUS Running` indicate the app is available. `RESTARTS`
records past container restarts; if that number keeps increasing, inspect the
pod with `kubectl describe pod -n consumesafe -l app.kubernetes.io/name=consumesafe`.

![ConsumeSafe pod, Service, and NetworkPolicy](docs/screenshots/02-app-rollout.png)

#### B. Check the deployed container security context

Verify that Kubernetes runs the application as a non-root user, prevents
privilege escalation, drops Linux capabilities, and applies the default seccomp
profile:

```bash
kubectl get deployment consumesafe -n consumesafe -o jsonpath='runAsNonRoot={.spec.template.spec.securityContext.runAsNonRoot} runAsUser={.spec.template.spec.securityContext.runAsUser} readOnlyRootFilesystem={.spec.template.spec.containers[0].securityContext.readOnlyRootFilesystem} allowPrivilegeEscalation={.spec.template.spec.containers[0].securityContext.allowPrivilegeEscalation} capabilitiesDrop={.spec.template.spec.containers[0].securityContext.capabilities.drop} seccomp={.spec.template.spec.securityContext.seccompProfile.type}{"\n"}'
```

Expected values include `runAsNonRoot=true`, `runAsUser=65532`,
`readOnlyRootFilesystem=true`, and `allowPrivilegeEscalation=false`.

![ConsumeSafe deployment security settings](docs/screenshots/03-container-hardening.png)

#### C. Build and inspect the distroless image

Build the local app image, then check the runtime user and entrypoint:

```bash
docker build --quiet --tag consumesafe:verification ./app
```

```bash
docker image inspect consumesafe:verification --format 'Image={{index .RepoTags 0}} User={{.Config.User}} Entrypoint={{json .Config.Entrypoint}} Cmd={{json .Config.Cmd}}'
```

The image inspection should show `User=nonroot:nonroot`. This local build check
is separate from the CI Trivy scan, Syft SBOM generation, and Cosign signing
described in the [CI/CD pipeline](#cicd-pipeline). The local `consumesafe:verification`
image is not signed.

![Distroless image build and non-root runtime inspection](docs/screenshots/04-distroless-image.png)

An additional local Trivy/Syft run is shown below. At capture time, Trivy
reported **48 HIGH and 0 CRITICAL vulnerabilities** for
`consumesafe:verification`; this is not a clean scan. Review and address the
findings before describing the image as vulnerability-free. The terminal also
shows the chained Syft SPDX JSON SBOM command.

![Trivy image scan findings and Syft SBOM command](docs/screenshots/trivy-syft-verification-image.png)

#### D. Check the app endpoints

Check the health endpoint and verify a sample search returns a local
alternative:

```bash
curl -fsS http://127.0.0.1:8080/health
```

```bash
curl -fsS 'http://127.0.0.1:8080/api/search?q=carrefour' | python3 -c 'import json,sys; d=json.load(sys.stdin); r=d["results"][0]; print(r["name"], r["status"], "alternative:", r["alternative"]["name"])'
```

```bash
curl -fsS http://127.0.0.1:8080/metrics | grep -E '^# (HELP|TYPE) consumesafe_' | head -n 8
```

Health should report `status: ok`. The search example should return Carrefour
and its mapped Tunisian alternative. The metrics endpoint should print
ConsumeSafe metric names.

![Health, search, and metrics endpoint checks](docs/screenshots/05-app-endpoints.png)

#### E. Confirm Prometheus is scraping ConsumeSafe

After starting the Prometheus port-forward above, query its active scrape
targets:

```bash
curl -fsS 'http://127.0.0.1:9090/api/v1/targets?state=active' | python3 -c 'import json,sys; data=json.load(sys.stdin); targets=[t for t in data["data"]["activeTargets"] if t.get("labels",{}).get("job")=="consumesafe"]; print(json.dumps([{"job": t["labels"].get("job"), "health": t["health"], "scrapeUrl": t["scrapeUrl"], "lastError": t.get("lastError", "")} for t in targets], indent=2)); sys.exit(0 if targets and all(t["health"] == "up" for t in targets) else 1)'
```

The ConsumeSafe target should report `health: up`.

![Prometheus reports the ConsumeSafe target as up](docs/screenshots/06-prometheus-target.png)

#### F. Inspect network isolation

Inspect the app's NetworkPolicy. It selects only ConsumeSafe pods, allows
application traffic on TCP `8080`, and permits DNS egress to cluster DNS:

```bash
kubectl describe networkpolicy consumesafe-default-deny -n consumesafe
```

![ConsumeSafe NetworkPolicy ingress and egress rules](docs/screenshots/07-network-policy.png)

#### G. Check Kyverno policy and admission behavior

Check that the privileged-pod policy is ready and that the admitted app
resources have policy reports:

```bash
kubectl get clusterpolicy
```

```bash
kubectl get policyreport -n consumesafe
```

The policy should show `READY=True`; the app reports should show passing
results.

![Kyverno policy readiness and app policy reports](docs/screenshots/08-kyverno-policy.png)

#### H. Verify Falco is running

Check the Helm release and Falco pods:

```bash
helm list -n falco
```

```bash
kubectl get pods -n falco
```

The release should be `deployed` and the Falco pods should be ready. Falco
monitors runtime activity; review recent events with
`kubectl -n falco logs ds/falco --tail=40`.

![Falco Helm release and pod status](docs/screenshots/09-falco-runtime.png)

The smoke-test capture shows a temporary pod being created, run, and deleted.
It does not show a matching Falco alert, so it documents the test workload
lifecycle but does not by itself prove that Falco detected an event.

![Falco runtime smoke-test workload](docs/screenshots/falco-runtime-smoke-test.png)

#### I. Run the focused AI-assisted cluster check

Run K8sGPT against the app namespace only. The analyzer filter keeps this
routine check smaller than a full-cluster scan:

```bash
k8sgpt --config "$HOME/.config/k8sgpt/consumesafe.yaml" analyze --explain --filter=Pod,Deployment,Service,NetworkPolicy --namespace consumesafe --with-stat
```

Review the analyzer timings and findings. `No problems detected` means these
selected analyzers found no issues in the selected namespace; it is not a
replacement for the full Kubescape posture scans.

![Focused K8sGPT analysis and analyzer timings](docs/screenshots/10-k8sgpt-analysis.png)

The watcher capture shows repeated analyzer timings. Its output identifies the
AI provider as `openai`, so this screenshot demonstrates watcher execution and
timings, not use of the local Ollama backend.

![K8sGPT watcher output and analyzer timings](docs/screenshots/k8sgpt-watcher-timings.png)

K8sGPT may also print a Kubernetes 1.33+ deprecation warning for the legacy
Endpoints API. It is informational; check the analysis result and exit status.

#### J. Run application and chart checks

Run the unit tests and validate the Helm chart:

```bash
.venv/bin/python -m pytest app/tests -q
```

```bash
helm lint charts/consumesafe
```

All tests should pass and Helm should report no chart failures. The optional
chart icon recommendation is informational.

![Pytest and Helm chart validation](docs/screenshots/11-tests-and-helm.png)

Expected hardening in the rendered pod:

- `runAsNonRoot: true`, user/group `65532` (distroless `nonroot`).
- `readOnlyRootFilesystem: true`, writable `/tmp` only (`emptyDir`).
- `allowPrivilegeEscalation: false`, `privileged: false`, all capabilities dropped.
- `seccompProfile: RuntimeDefault`, service account token not mounted.
- Liveness and readiness probes both call `/health` on port `8080`.
- NetworkPolicy allows only TCP `8080` ingress and DNS (UDP/TCP `53`) egress to
  `kube-dns` in `kube-system`.

#### K. Safely test the Kyverno privileged-pod policy

This command must be rejected by the `consumesafe-disallow-privileged-pods`
policy. Server-side dry run verifies admission without creating a pod:

```bash
kubectl apply --dry-run=server -f - <<'YAML'
apiVersion: v1
kind: Pod
metadata:
  name: consumesafe-privileged-policy-test
spec:
  containers:
    - name: test
      image: busybox:1.36
      command: ["sleep", "1"]
      securityContext:
        privileged: true
YAML
```

Expected result: the admission webhook denies the Pod with the
`consumesafe-disallow-privileged-pods` policy message. Nothing is created.

![Kyverno denies a privileged pod during server-side dry run](docs/screenshots/12-kyverno-denial.png)

</details>

### Additional scan and diagnostic captures

#### Kubescape NSA/CISA and CIS scan output

The NSA/CISA scan reports findings, but the capture also shows incomplete
coverage: 24 of 26 controls were evaluated, with missing cluster/host data.
Treat the results as a partial scan, not a complete compliance assessment.

![Kubescape NSA/CISA summary](docs/screenshots/kubescape-nsa-summary.png)

The detailed output lists findings by severity and explains the coverage
limitations.

![Kubescape NSA/CISA coverage warning and findings](docs/screenshots/kubescape-nsa-coverage-and-findings.png)

The CIS screenshot records an unsuccessful framework invocation:
`cis-v1.23-t1.0.1` was not found by the installed Kubescape CLI. It is evidence
of the failed command, not a completed CIS scan. Use `kubescape list frameworks`
to select a framework supported by the installed version before rerunning it.

![Kubescape CIS framework lookup error](docs/screenshots/kubescape-cis-framework-error.png)

#### Pod event diagnostics

This historical `kubectl describe` capture includes previous readiness and
liveness probe failures and a catalog ConfigMap mount warning, followed by
later container start events. It is diagnostic evidence, not proof of the
current pod state; check the live rollout and recent events before drawing a
current health conclusion.

![ConsumeSafe pod lifecycle and warning events](docs/screenshots/pod-events-diagnostic.png)

### Enable the signature policy

<details>
<summary><b>Generate keys, configure Kyverno, and verify signed images</b></summary>

The policy in `k8s/security/kyverno-policies.yaml` matches
`ghcr.io/*/consumesafe*`. The local `consumesafe:local` image is imported
directly into k3d, has no registry signature, and is deliberately **not**
matched, so the offline demo still starts without a registry. Signed GHCR
images are enforced.

1. Generate a Cosign key pair (choose a password when prompted):

   ```bash
   cosign generate-key-pair
   ```

2. Put the public key in the repo and keep the private key out of git:

   ```bash
   cp cosign.pub k8s/security/cosign.pub
   ```

   `*.key` is ignored by `.gitignore`. Never commit `cosign.key`.

3. Add the GitHub secrets from the next section, push to `main`, and wait for
   the container job to push and sign the image.

4. Apply the policies again so the placeholder is replaced with your public key:

   ```bash
   ./scripts/setup-local.sh
   # or just apply the Kyverno step manually with your substituted file
   ```

5. Verify the signature and deploy the signed image (make the GHCR package
   public, or add an image pull secret):

   ```bash
   OWNER=<your-github-owner>
   TAG=sha-<first-12-chars-of-commit-sha>

   cosign verify --key k8s/security/cosign.pub "ghcr.io/${OWNER}/consumesafe:${TAG}"

   helm upgrade --install consumesafe charts/consumesafe \
     --namespace consumesafe \
     --set "image.repository=ghcr.io/${OWNER}/consumesafe" \
     --set "image.tag=${TAG}" \
     --set image.pullPolicy=Always
   ```

An unsigned or tampered `ghcr.io/*/consumesafe*` image is rejected at admission.
To pin the exact signed artifact, add `--set image.digest=sha256:<digest>`; the
chart then uses `repository@digest`.

</details>

### Tear down and free RAM

<details>
<summary><b>Remove the local cluster and optional reports</b></summary>

```bash
./scripts/teardown-local.sh
```

This deletes the `consumesafe-cluster` k3d cluster and all workloads in it. Quit
the Ollama app or process as well if you started it only for the demo. The
`reports/` folder is kept; delete it with `rm -rf reports` if you do not need it.

</details>

## 🔐 CI/CD pipeline

Workflow: `.github/workflows/devsecops.yml`

Triggers: `push` to `main`, `pull_request` to `main`, and `workflow_dispatch`.

| Job or workflow | Tools | Gate behavior |
| --- | --- | --- |
| `tests` | pytest | Runs the application and AI-triage unit tests |
| `secret-scan` | Gitleaks 8.24.3 | Fails on any detected secret in git history; secrets are redacted in logs |
| `sast` | Semgrep (`p/python`, `p/secrets`) | Emits `semgrep.sarif`; fails on ERROR-level findings (Semgrep's highest severity) |
| `sca` | OWASP Dependency-Check 13.0.0 (Docker) | Emits CSV and a log; fails at CVSS ≥ 9 |
| `container` | Docker, Trivy, Syft, Cosign, GHCR | Trivy SARIF for HIGH/CRITICAL; gate fails on CRITICAL; Syft creates an SPDX JSON SBOM; on approved `main` builds the image is pushed and signed by digest |
| `ai-pr-triage.yml` | `scripts/ai_pr_triage.py` + local Ollama | Runs after `devsecops.yml` completes for a PR, even if a security gate failed, then posts a PR comment |

Why triage still runs when Semgrep fails: the scanner uploads its SARIF before a
final gate step fails the security workflow. The separate triage workflow starts
when that workflow completes, downloads its SARIF artifacts, and posts a
comment. Security gates remain authoritative and still block a merge.

Artifacts kept for 14 days: `semgrep-sarif`, `trivy-sarif`, `syft-sbom`,
`dependency-check-reports`, and `ai-triage-comment`.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Pytest and Helm validation" src="docs/screenshots/11-tests-and-helm.png">
      <sub><b>Application and chart checks</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Trivy and Syft output" src="docs/screenshots/trivy-syft-verification-image.png">
      <sub><b>Container scan and SBOM</b></sub>
    </td>
  </tr>
</table>

The app exposes catalog/search counters at `/metrics`. After the monitoring
stack is installed, the Helm chart registers a `ServiceMonitor` for Prometheus.

### AI PR triage

`scripts/ai_pr_triage.py` uses only the Python standard library:

1. Reads `semgrep.sarif` and `trivy.sarif` (a missing or invalid file is
   reported in the comment; the other report is still used).
2. Normalizes severities and selects up to 20 highest-priority findings.
3. Sends only scanner metadata and messages (no source code) to the local
   Ollama API on the GitHub Actions runner, using the model in `OLLAMA_MODEL`.
4. Asks for four Markdown sections: what matters most, finding-by-finding
   triage, a false-positive watchlist, and next steps.
5. Writes `triage-comment.md`, which the workflow posts with
   `gh pr comment` using the automatic `GITHUB_TOKEN`.

The comment always starts with a deterministic scan summary table, followed by
technology-specific sections for Semgrep and Trivy. Each section lists its
severity, location, scanner message, and remediation-oriented AI assessment.
If local Ollama is unavailable, the comment explains the failure and the scan
summary remains usable. The AI workflow checks out the trusted default branch
rather than executing the PR's version of the triage script before processing
the PR artifacts.

#### Local Ollama setup for GitHub Actions

The workflow installs Ollama on the ephemeral runner, pulls `llama3.2:3b`, and
calls the loopback API. It requires no LLM API key and does not send scanner
metadata to a hosted model provider. Override the model with the repository
variable `OLLAMA_MODEL`.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Local Ollama server" src="docs/screenshots/ollama-local.png">
      <sub><b>Local Ollama service</b></sub>
    </td>
  </tr>
</table>

### Test the PR triage

<details>
<summary><b>Option 1 — test on a real pull request</b></summary>

Create a disposable branch with a
test-only Semgrep finding. A constant-only `eval("1 + 1")` is a simple example;
confirm the configured Python rule reports it before relying on it for the demo:

```bash
git switch -c test/ai-triage
cat > app/triage_demo.py <<'EOF'
demo_value = eval("1 + 1")
EOF
git add app/triage_demo.py
git commit -m "test: trigger SAST triage demo"
git push -u origin test/ai-triage
gh pr create --base main --head test/ai-triage --title "Test AI security triage" --body "Temporary PR to test the Ollama triage comment."
```

Wait for the run. The `sast` job fails, the container job still builds, and
`ai-pr-triage` posts a comment on the PR. Read it with:

```bash
gh pr view --web
```

Close the demo PR and delete its branch after capturing the comment. Do not
merge the demo file.

</details>

<details>
<summary><b>Option 2 — run the script locally with real SARIF files</b></summary>

Download the
artifacts from any workflow run where the scans executed:

```bash
mkdir -p reports
gh run list --workflow devsecops.yml --limit 5
gh run download <run-id> -n semgrep-sarif -D reports
gh run download <run-id> -n trivy-sarif -D reports
ollama pull llama3.2:3b
python scripts/ai_pr_triage.py \
  --semgrep reports/semgrep.sarif \
  --trivy reports/trivy.sarif \
  --output triage-comment.md \
  --host http://127.0.0.1:11434 \
  --model llama3.2:3b
cat triage-comment.md
```

If there are no findings, the script writes the summary and skips the model.
To exercise the model without a PR, create a small SARIF file with a synthetic
result, or use the `test/ai-triage` branch flow above.

</details>

**Troubleshooting:** if `gh pr comment` fails with a permissions error, check
the repository's Actions permissions and the `issues: write` and
`pull-requests: write` permissions on the AI workflow. The AI workflow runs
from the trusted default branch and can handle fork PR artifacts without
checking out or executing the fork's code.

## 🔑 Secrets and keys to add manually

The repository contains no secrets. Add these in **Settings → Secrets and
variables → Actions → Secrets** (or with the `gh` commands).

| Secret | Required? | What it is |
| --- | --- | --- |
| `COSIGN_PRIVATE_KEY` | **Required for signing on `main`** | Full contents of the password-protected `cosign.key` file |
| `COSIGN_PASSWORD` | **Required for signing on `main`** | Password that protects `cosign.key` |
| `NVD_API_KEY` | Optional (recommended) | Free API key from nvd.nist.gov; speeds up OWASP Dependency-Check and avoids rate limits |

`GITHUB_TOKEN` is created automatically by Actions. It is used for GHCR push
(`packages: write`) and PR comments (`pull-requests: write`, `issues: write`).
You do not need to add it.

<details>
<summary><b>Generate keys and configure repository secrets</b></summary>

Manual steps:

```bash
# 1. Generate a Cosign key pair. Pick a strong password when prompted.
cosign generate-key-pair

# 2. Add the two required repository secrets.
gh secret set COSIGN_PRIVATE_KEY < cosign.key
gh secret set COSIGN_PASSWORD            # paste the password at the hidden prompt

# 3. Optional: speed up OWASP Dependency-Check (free key from https://nvd.nist.gov/developers/request-an-api-key)
gh secret set NVD_API_KEY

# 4. Put only the public key in the repository; it is safe to commit.
cp cosign.pub k8s/security/cosign.pub

# 5. Store cosign.key in a password manager, then remove it from the working tree.
rm cosign.key
```

</details>

After you add `k8s/security/cosign.pub`, commit it. `k8s/security/kyverno-policies.yaml`
keeps the placeholder `REPLACE_WITH_YOUR_COSIGN_PUBLIC_KEY`; `setup-local.sh`
substitutes the public key into a temporary file when it applies the policies.
Do not commit a substituted copy containing a private key; only the public key
belongs in git.

### GitHub Container Registry notes

- On `main`, the workflow pushes `ghcr.io/<owner>/consumesafe:sha-<12-char-sha>`
  and `:latest` using `GITHUB_TOKEN`, then signs the digest with
  `cosign sign --yes --key ... --tlog-upload=false`.
- Make the GHCR package **public** so k3d can pull it without a secret, or
  create an image pull secret and set `imagePullSecrets` in the chart values.
- The first push creates the package. If your organization restricts package
  creation, ask an admin to allow `GITHUB_TOKEN` package writes or pre-create
  the package.
- The `main` branch requires `COSIGN_PRIVATE_KEY` and `COSIGN_PASSWORD` to be
  present. Pull requests do not sign or push, so they work before the secrets
  exist (except for triage comments, which use `GITHUB_TOKEN`).

### Optional GitHub variable

```bash
# This variable selects the local model pulled by the PR-triage workflow.
gh variable set OLLAMA_MODEL --body "llama3.2:3b"
```

## Notes and limits

- **Social links:** footer GitHub, Instagram, and LinkedIn links point to the
  platform home pages until you replace them with your project profiles.
- **Team section:** the site credits Raed Affes and Rabie Ben Letaif.
- **Contact details:** add your real contact or repository links to the footer
  when you have them.
- **Sample catalog:** boycott status and alternatives are a demonstration
  dataset, not legal advice or a live authoritative list.
- **Local image and signatures:** `consumesafe:local` is not signed and is not
  matched by the Kyverno signature policy. The signature policy exists to gate
  registry images. Use the GHCR image flow to demonstrate it end to end.
- **AI is advisory:** Semgrep, Trivy, OWASP, and Kyverno make the blocking
  decisions. Local Ollama triage comments and K8sGPT explanations help a human
  understand the findings. Scan metadata stays on the Actions runner, and
  Kubernetes diagnostics stay in the Codespace.
- **Single replica:** the chart uses one replica to stay lightweight. Do not add
  a PodDisruptionBudget that would block node drains.

## Resume summary

- **Built an end-to-end DevSecOps platform for ConsumeSafe**, a Flask web app
  that checks products against a boycott catalog and suggests Tunisian
  alternatives, packaged as a multi-stage distroless non-root container and
  deployed on a lightweight k3d cluster with one server and zero agents.
- **Engineered a GitHub Actions supply-chain pipeline** with Gitleaks, Semgrep,
  OWASP Dependency-Check, Trivy, Syft SPDX SBOM generation, and Cosign signing
  of approved images, with severity gates that block critical findings before
  release.
- **Added AI-assisted pull-request triage** that turns Semgrep and Trivy SARIF
  results into plain-English remediation steps and false-positive notes using
  local Ollama on the Actions runner, plus K8sGPT cluster diagnostics using
  local Ollama in the Codespace.
- **Hardened the cluster** with Kyverno policies that block privileged pods and
  verify Cosign signatures, default-deny NetworkPolicies, Falco runtime
  detection, Kubescape NSA/CISA and CIS scans, and K8sGPT plus a resource-capped
  Prometheus/Grafana stack.

## License

Code is released under the MIT License; see [LICENSE](LICENSE). The project is
run as a free, non-commercial community tool. The product catalog is provided
for information only.
