# ConsumeSafe

<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://capsule-render.vercel.app/api?type=waving&height=220&section=header&text=ConsumeSafe&fontSize=68&fontColor=ffffff&color=0:111827,100:2563eb">
  <img alt="ConsumeSafe" width="100%" src="https://capsule-render.vercel.app/api?type=waving&height=220&section=header&text=ConsumeSafe&fontSize=68&fontColor=ffffff&color=0:111827,100:2563eb">
</picture>

<strong>AI-augmented DevSecOps for a secure, transparent product alternative platform.</strong>

<p>
  <a href="https://consumesafe.raed-affes.workers.dev/"><img alt="Live app" src="https://img.shields.io/badge/LIVE_APP-0ea5e9?style=for-the-badge&logo=cloudflare&logoColor=white"></a>
  <a href="#4-application-demo"><img alt="Demo" src="https://img.shields.io/badge/DEMO-2563eb?style=for-the-badge&logo=googlechrome&logoColor=white"></a>
  <a href="#5-local-kubernetes-demo"><img alt="Kubernetes" src="https://img.shields.io/badge/KUBERNETES-326CE5?style=for-the-badge&logo=kubernetes&logoColor=white"></a>
  <a href="#7-cicd-pipeline"><img alt="Security pipeline" src="https://img.shields.io/badge/SECURITY_PIPELINE-111827?style=for-the-badge&logo=githubactions&logoColor=white"></a>
  <a href="#license"><img alt="MIT License" src="https://img.shields.io/badge/LICENSE-MIT-22c55e?style=for-the-badge"></a>
</p>

<sub><strong>Flask · k3d · Helm · Kyverno · Trivy · Syft · Cosign · Ollama</strong></sub>

</div>

ConsumeSafe helps shoppers in Tunisia check a product, understand its boycott status, and find a Tunisian alternative.

**Live app:** <https://consumesafe.raed-affes.workers.dev/>

> [!IMPORTANT]
> The catalog is a demonstration dataset, not legal advice or a live authoritative list. Verify important decisions with the BDS National Committee and official sources.

---

## Guide

| Chapter | Go to |
| --- | --- |
| 1. [Project overview](#1-project-overview) | What ConsumeSafe contains |
| 2. [Architecture](#2-architecture) | How the system is connected |
| 3. [Tools](#3-tools) | Short definitions for each tool |
| 4. [Application demo](#4-application-demo) | Live app and product-search evidence |
| 5. [Local Kubernetes demo](#5-local-kubernetes-demo) | Install and start the complete cluster |
| 6. [End-to-end verification](#6-end-to-end-verification) | 12 steps with screenshots |
| 7. [CI/CD pipeline](#7-cicd-pipeline) | GitHub Actions, scans, signing, and PR triage |
| 8. [Configuration](#8-configuration) | Secrets and optional settings |
| 9. [Project limits](#9-project-limits) | What the project does not prove |

---

## 1. Project overview

ConsumeSafe is a small Flask application with a local product catalog, a
vanilla HTML/CSS/JavaScript interface, and a Kubernetes deployment for a
DevSecOps demonstration.

| Area | Purpose |
| --- | --- |
| `app/` | Flask application, catalog, interface, tests, and container definition |
| `charts/consumesafe/` | Hardened Helm deployment, Service, ConfigMap, NetworkPolicy, and monitoring |
| `.github/workflows/` | Security pipeline and AI-assisted PR triage |
| `k8s/security/` | Kyverno, K8sGPT, Falco, and Kubescape configuration |
| `k8s/monitoring/` | Prometheus, Grafana, and ConsumeSafe dashboards |
| `scripts/` | Local cluster setup, diagnostics, teardown, and triage automation |
| `docs/screenshots/` | Evidence from the application, Kubernetes, security tools, and monitoring |

## 2. Architecture

```mermaid
flowchart LR
  developer["Developer"] --> github["GitHub"]
  github --> ci["Tests + security scans"]
  ci --> container["Build + Trivy + Syft"]
  container --> ghcr["GHCR"]
  ghcr --> helm["Helm"]
  helm --> cluster["k3d / Kubernetes"]
  cluster --> app["ConsumeSafe"]
  cluster --> monitor["Prometheus + Grafana"]
  cluster --> security["Kyverno + Falco"]
  ci --> triage["Ollama PR triage"]
  cluster --> k8sgpt["K8sGPT"]
```

On a pull request, the application is tested and scanned but not published.
On `main`, the approved image is pushed to GHCR and signed with Cosign.

## 3. Tools

| Tool | Purpose |
| --- | --- |
| **Flask** | Runs the web application and JSON API. |
| **GitHub Actions** | Runs tests and security jobs for pushes and pull requests. |
| **Gitleaks** | Searches Git history for secrets. |
| **Semgrep** | Reviews Python code for risky patterns. |
| **OWASP Dependency-Check** | Checks dependencies against known vulnerabilities. |
| **Docker** | Builds the ConsumeSafe container image. |
| **Trivy** | Scans the container for vulnerabilities. |
| **Syft** | Creates an SPDX software bill of materials. |
| **Cosign** | Signs the container image by digest on approved `main` builds. |
| **GHCR** | Stores the signed container image. |
| **k3d** | Runs Kubernetes locally. |
| **Helm** | Installs ConsumeSafe and monitoring resources. |
| **Kyverno** | Blocks unsafe pods and verifies approved signed images. |
| **Prometheus** | Collects application and Kubernetes metrics. |
| **Grafana** | Displays runtime and cluster dashboards. |
| **Falco** | Monitors runtime activity for suspicious behavior. |
| **Kubescape** | Checks cluster posture against security frameworks. |
| **K8sGPT** | Explains selected Kubernetes problems. |
| **Ollama** | Runs a local model for AI-assisted PR triage. |

## 4. Application demo

Open the live deployment:

<https://consumesafe.raed-affes.workers.dev/>

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="ConsumeSafe homepage" src="docs/screenshots/Capture d'écran 2026-12-18 110314.png">
      <sub><b>Homepage and product search</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="ConsumeSafe search results" src="docs/screenshots/Capture d'écran 2026-12-18 110350.png">
      <sub><b>Boycott status and Tunisian alternatives</b></sub>
    </td>
  </tr>
</table>

The interface supports live search, a server-side fallback, health and metrics
endpoints, and a local JSON catalog. No account or analytics tracking is used.

## 5. Local Kubernetes demo

### Prerequisites

- Linux, macOS, or WSL2
- Docker
- `kubectl`
- `helm`
- `k3d`
- Python 3
- `curl`
- 8 GB RAM minimum

### 1. Start Ollama

<details>
<summary><b>Install and verify local Ollama</b></summary>

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama serve
ollama pull llama3.2:3b
curl http://127.0.0.1:11434/api/tags
```

</details>

<table>
  <tr><td width="100%" align="center">
    <img width="100%" alt="Local Ollama running" src="docs/screenshots/ollama-local.png">
    <sub><b>Local Ollama service</b></sub>
  </td></tr>
</table>

### 2. Start the cluster

```bash
./scripts/setup-local.sh
```

The script creates the k3d cluster, builds the local image, applies Kyverno,
installs Prometheus and Grafana, deploys the Helm chart, and runs focused
K8sGPT and optional Kubescape checks.

### 3. Open the application

```bash
kubectl -n consumesafe port-forward svc/consumesafe 8080:80
```

Open <http://127.0.0.1:8080>.

<table>
  <tr><td width="100%" align="center">
    <img width="100%" alt="App port-forward" src="docs/screenshots/port-forward-app.png">
    <sub><b>Application port-forward</b></sub>
  </td></tr>
</table>

### 4. Open monitoring

```bash
kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80
kubectl -n monitoring port-forward svc/monitoring-prometheus 9090:9090
```

<table>
  <tr><td width="100%" align="center">
    <img width="100%" alt="Prometheus port-forward" src="docs/screenshots/port-forward-prometheus.png">
    <sub><b>Prometheus port-forward</b></sub>
  </td></tr>
</table>

## 6. End-to-end verification

### 6.1 Cluster context

Verify that `kubectl` is connected to the intended k3d cluster.

```bash
kubectl config current-context
```

<table><tr><td width="100%" align="center">
<img width="100%" alt="Active Kubernetes context" src="docs/screenshots/01-cluster-context.png">
<sub><b>1 — Cluster context</b></sub>
</td></tr></table>

### 6.2 Application rollout

Check that the pod is ready and its Service and NetworkPolicy exist.

```bash
kubectl get pods,services,networkpolicies -n consumesafe
```

<table><tr><td width="100%" align="center">
<img width="100%" alt="ConsumeSafe rollout" src="docs/screenshots/02-app-rollout.png">
<sub><b>2 — Pod, Service, and NetworkPolicy</b></sub>
</td></tr></table>

### 6.3 Container hardening

Confirm the deployed pod uses a non-root user, read-only root filesystem,
non-privileged execution, dropped capabilities, and RuntimeDefault seccomp.

<table><tr><td width="100%" align="center">
<img width="100%" alt="Container security context" src="docs/screenshots/03-container-hardening.png">
<sub><b>3 — Container hardening</b></sub>
</td></tr></table>

### 6.4 Image and supply chain

Inspect the local distroless image. Review Trivy findings and the Syft SBOM;
the local image is not signed or vulnerability-free.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Distroless image" src="docs/screenshots/04-distroless-image.png">
      <sub><b>4 — Distroless image</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Trivy and Syft output" src="docs/screenshots/trivy-syft-verification-image.png">
      <sub><b>Trivy findings and Syft SBOM</b></sub>
    </td>
  </tr>
</table>

### 6.5 Application endpoints

Test health, search, and metrics:

```bash
curl -fsS http://127.0.0.1:8080/health
curl -fsS 'http://127.0.0.1:8080/api/search?q=carrefour'
curl -fsS http://127.0.0.1:8080/metrics
```

<table><tr><td width="100%" align="center">
<img width="100%" alt="Health search and metrics" src="docs/screenshots/05-app-endpoints.png">
<sub><b>5 — Application endpoints</b></sub>
</td></tr></table>

### 6.6 Prometheus and Grafana

The ConsumeSafe target should report `health: up`. The Grafana dashboard shows
runtime, restarts, CPU, memory, throttling, network, node, and scrape health.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Prometheus ConsumeSafe target" src="docs/screenshots/06-prometheus-target.png">
      <sub><b>6 — Prometheus target</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="ConsumeSafe runtime dashboard" src="docs/screenshots/consumesafe-dashboard-runtime-health.png">
      <sub><b>Runtime dashboard</b></sub>
    </td>
  </tr>
  <tr>
    <td width="100%" colspan="2" align="center">
      <img width="100%" alt="ConsumeSafe cluster and scrape dashboard" src="docs/screenshots/consumesafe-dashboard-cluster-scrape-health.png">
      <sub><b>Cluster and scrape-health dashboard</b></sub>
    </td>
  </tr>
</table>

### 6.7 Network isolation

Check the default-deny policy, allowed application traffic, and DNS egress.

<table><tr><td width="100%" align="center">
<img width="100%" alt="ConsumeSafe NetworkPolicy" src="docs/screenshots/07-network-policy.png">
<sub><b>7 — Network isolation</b></sub>
</td></tr></table>

### 6.8 Kyverno admission

The application should pass policy reports. The privileged-pod server-side
dry run should be denied.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Kyverno policy reports" src="docs/screenshots/08-kyverno-policy.png">
      <sub><b>8 — Policies and reports</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Kyverno privileged pod denied" src="docs/screenshots/12-kyverno-denial.png">
      <sub><b>Privileged pod rejected</b></sub>
    </td>
  </tr>
</table>

### 6.9 Runtime security

Falco should be running. The separate smoke-test pod documents workload
lifecycle, not guaranteed detection of a specific alert.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Falco deployment" src="docs/screenshots/09-falco-runtime.png">
      <sub><b>9 — Falco Helm release and pods</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Falco smoke-test workload" src="docs/screenshots/falco-runtime-smoke-test.png">
      <sub><b>Runtime smoke test</b></sub>
    </td>
  </tr>
</table>

### 6.10 AI-assisted cluster analysis

K8sGPT analyzes the selected app workloads. The watcher capture records timing
evidence and may identify `openai`; it is not proof of the local Ollama backend.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="K8sGPT focused analysis" src="docs/screenshots/10-k8sgpt-analysis.png">
      <sub><b>10 — Focused cluster analysis</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="K8sGPT watcher timings" src="docs/screenshots/k8sgpt-watcher-timings.png">
      <sub><b>Watcher timing evidence</b></sub>
    </td>
  </tr>
</table>

### 6.11 Posture and diagnostics

Review Kubescape summaries and coverage limitations, plus the historical pod
event diagnostic.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Kubescape NSA summary" src="docs/screenshots/kubescape-nsa-summary.png">
      <sub><b>NSA posture summary</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Kubescape coverage and findings" src="docs/screenshots/kubescape-nsa-coverage-and-findings.png">
      <sub><b>Coverage and findings</b></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Kubescape CIS framework lookup" src="docs/screenshots/kubescape-cis-framework-error.png">
      <sub><b>CIS framework lookup result</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Pod event diagnostics" src="docs/screenshots/pod-events-diagnostic.png">
      <sub><b>Historical pod events</b></sub>
    </td>
  </tr>
</table>

### 6.12 Final application and chart checks

Run pytest and Helm lint, then review the chart's resulting hardening settings.

<table><tr><td width="100%" align="center">
<img width="100%" alt="Pytest and Helm validation" src="docs/screenshots/11-tests-and-helm.png">
<sub><b>11 — Tests and Helm validation</b></sub>
</td></tr></table>

## 7. CI/CD pipeline

| Job | Tool | Result |
| --- | --- | --- |
| Tests | pytest | Runs application and triage tests |
| Secret scan | Gitleaks | Scans Git history for leaked secrets |
| SAST | Semgrep | Emits SARIF and fails on ERROR findings |
| SCA | OWASP Dependency-Check | Emits reports and applies a CVSS 9 gate |
| Container | Docker, Trivy, Syft | Builds, scans, and creates an SPDX SBOM |
| Signing | Cosign, GHCR | Signs and publishes approved `main` images |
| AI triage | Ollama | Posts a structured Semgrep/Trivy summary on a PR |

Artifacts are retained for 14 days:
`semgrep-sarif`, `trivy-sarif`, `dependency-check-reports`,
`syft-sbom`, and `ai-triage-comment`.

### CI/CD evidence

The pull-request pipeline combines application tests and security gates before
approval. These captures show the successful validation run, the local Ollama
triage workflow, its downloadable artifact, and the resulting PR comment.

<table>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="Successful DevSecOps pull request pipeline" src="docs/screenshots/Capture d'écran 2026-12-18 105941.png">
      <sub><b>Pull-request pipeline — all jobs passed</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="Successful AI PR triage workflow" src="docs/screenshots/Capture d'écran 2026-12-18 110001.png">
      <sub><b>AI PR triage — Ollama workflow</b></sub>
    </td>
  </tr>
  <tr>
    <td width="50%" align="center">
      <img width="100%" alt="AI triage artifact and workflow warning" src="docs/screenshots/Capture d'écran 2026-12-18 110018.png">
      <sub><b>Triage artifact and runtime warning</b></sub>
    </td>
    <td width="50%" align="center">
      <img width="100%" alt="GitHub Actions bot comment" src="docs/screenshots/Capture d'écran 2026-12-18 110105.png">
      <sub><b>AI-generated PR security summary</b></sub>
    </td>
  </tr>
  <tr>
    <td width="100%" colspan="2" align="center">
      <img width="100%" alt="Detailed AI finding-by-finding triage" src="docs/screenshots/Capture d'écran 2026-12-18 110114.png">
      <sub><b>Finding severity, review guidance, and recommended next steps</b></sub>
    </td>
  </tr>
</table>

## 8. Configuration

Add secrets in **GitHub → Settings → Secrets and variables → Actions**.

| Secret | Required |
| --- | --- |
| `COSIGN_PRIVATE_KEY` | Signing on `main` |
| `COSIGN_PASSWORD` | Signing on `main` |
| `NVD_API_KEY` | Recommended for faster OWASP updates |
| `GITHUB_TOKEN` | Automatically provided |

Generate Cosign keys locally:

```bash
cosign generate-key-pair
gh secret set COSIGN_PRIVATE_KEY < cosign.key
gh secret set COSIGN_PASSWORD
cp cosign.pub k8s/security/cosign.pub
rm cosign.key
```

Set the optional Ollama model variable:

```bash
gh variable set OLLAMA_MODEL --body "llama3.2:3b"
```

## 9. Project limits

- The catalog is a demonstration, not a legal or factual authority.
- K8sGPT and Ollama provide advisory explanations, not automated approval.
- Falco and Kubescape screenshots document captured states, not complete
  coverage of every runtime event or framework.
- The chart uses one replica to remain lightweight.
- Unsigned local images are not matched by the registry signature policy.

## License

Code is released under the MIT License. See [LICENSE](LICENSE).
