# ConsumeSafe — AI-Augmented Open-Source DevSecOps Pipeline on Lightweight Kubernetes (k3d)

ConsumeSafe is a small, production-minded web application that helps shoppers in
Tunisia check a product for boycott status in seconds and find a Tunisian
alternative. It ships with a DevSecOps pipeline, a hardened Helm chart,
Kubernetes admission policies, runtime security, AI-assisted troubleshooting,
and local automation that runs on an 8–16 GB laptop.

## Demo

![ConsumeSafe application homepage](docs/screenshots/consumesafe-home.png)

![Product suggestions for a short search query](docs/screenshots/consumesafe-search-recommendations.png)

The app and Kubernetes demo run locally with open-source tools. K8sGPT sends
cluster diagnostics to Ollama Cloud when its local-only `OLLAMA_CLOUD_API_KEY`
is configured. GitHub Actions PR triage has a separate optional credential and
never receives the local K8sGPT key. The web app's search and recommendations
use the local catalog and do not receive an AI key. There is no Node.js build
step.

## What is in the box

| Area | What you get |
| --- | --- |
| App (`app/`) | Flask, vanilla HTML/CSS/JS, local JSON catalog (28 products, 20 mapped Tunisian alternatives), `/api/search`, `/api/suggestions`, `/health`, pytest tests, multi-stage distroless non-root Dockerfile |
| CI/CD (`.github/workflows/devsecops.yml`) | Gitleaks, Semgrep, OWASP Dependency-Check, Docker build, Trivy, Syft, Cosign, GHCR push |
| AI PR triage (`.github/workflows/ai-pr-triage.yml`) | Downloads scan SARIF after CI completes, sends scanner metadata to Ollama Cloud, and comments on the PR |
| Helm chart (`charts/consumesafe/`) | Deployment, Service, ServiceAccount, catalog ConfigMap, liveness/readiness probes, strict security context, low requests/limits, default-deny NetworkPolicy |
| Cluster hardening (`k8s/security/`) | Kyverno policies for privileged pods and Cosign signatures; K8sGPT + Ollama Cloud and optional in-cluster Operator guide |
| Local automation (`scripts/`) | `setup-local.sh`, `teardown-local.sh`, `ai_pr_triage.py` |
| Monitoring (`k8s/monitoring/`) | Low-resource values for kube-prometheus-stack |

## Architecture

```mermaid
flowchart LR
  dev["Git push / Pull request to main"] --> gitleaks

  subgraph actions["GitHub Actions - devsecops.yml"]
    direction TB
    gitleaks["Gitleaks<br/>secret scan"]
    semgrep["Semgrep<br/>Python SAST + SARIF"]
    owasp["OWASP Dependency-Check<br/>SCA gate at CVSS 9+"]
    build["Docker build<br/>app/Dockerfile"]
    trivy["Trivy<br/>image scan + SARIF"]
    syft["Syft<br/>SPDX JSON SBOM"]
    cosign["Cosign sign + push to GHCR<br/>approved main builds only"]
    gitleaks --> semgrep
    gitleaks --> owasp
    build --> trivy
    trivy --> syft --> cosign
  end

  subgraph ai_actions["GitHub Actions - ai-pr-triage.yml"]
    direction TB
    triage["ai_pr_triage.py<br/>SARIF summarizer"]
    ollama_cloud["Ollama Cloud API<br/>separate Actions secret"]
    comment["Pull request comment"]

    ollama_cloud -.->|authenticated chat API| triage
    triage --> comment
  end

  semgrep -.->|SARIF artifact| triage
  trivy -.->|SARIF artifact| triage
  cosign -.->|signed digest| kyverno
  subgraph k3d["k3d cluster - consumesafe-cluster (1 server, 0 agents)"]
    direction TB
    kyverno["Kyverno<br/>block privileged pods<br/>verify Cosign signatures"]
    netpol["NetworkPolicy<br/>default deny · HTTP in · DNS out"]
    app["ConsumeSafe<br/>distroless, non-root, read-only FS<br/>Deployment · Service · ConfigMap"]
    kubescape["Kubescape CLI<br/>NSA-CISA + CIS scans"]
    falco["Falco<br/>runtime threat detection"]
    obs["Prometheus + Grafana<br/>metrics and dashboards"]

    kyverno -->|admission| app
    netpol --> app
    kubescape -.->|posture scan| app
    falco -.->|monitor| app
    obs -.->|scrape| app
  end

  k8sgpt["K8sGPT CLI<br/>WSL host"]
  ollama_k8sgpt["Ollama Cloud API<br/>local K8sGPT key"]
  k8sgpt -->|analyze cluster| k3d
  k8sgpt -->|HTTPS| ollama_k8sgpt
```

On a pull request, the image is built and scanned but not pushed or signed. On a
push to `main` (or a manual run from `main`), the image is pushed to GHCR and
signed by digest only after the Trivy and Syft steps pass.

## Repository layout

```text
.
├── .github/workflows/devsecops.yml     # Security CI and image pipeline
├── .github/workflows/ai-pr-triage.yml  # Ollama Cloud PR triage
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
│   ├── security/k8sgpt-config.md       # CLI setup + optional Operator CR
│   └── monitoring/values-local.yaml    # Minimal kube-prometheus-stack values
├── scripts/
│   ├── setup-local.sh
│   ├── teardown-local.sh
│   └── ai_pr_triage.py
├── README.md
├── LICENSE
└── .gitignore
```

## The application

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

### Design system

- Font: **Host Grotesk** from Google Fonts, body 16 px, display weight 500.
- Display size: `clamp(36px … 48px)` — 48 px at 1440 px wide and 36 px at 390 px
  wide (3.0× body size).
- Palette: ground `#ffffff`, surface `#f7f6f6`, text `#201f20`, secondary
  `#494949`, muted `#606060`, inverse ground `#141314`, inverse text `#fcfcfd`,
  hairline `#e0e0df`, brand `#2e5bff` with `#fcfcfd` label.
- Shape: 8 px soft corners for surfaces and frames, 9999 px pill buttons, 1200 px
  container, 24 px page margin, flat cards, no decorative dividers.
- Spacing: sections use 96 px top / 64 px bottom on desktop and 64 px top /
  48 px bottom on mobile.
- Accessibility: skip link, visible keyboard focus, labelled search input,
  `aria-expanded` mobile menu with Escape/outside-click support, live results
  region, status text in addition to colour, reduced-motion support, and
  WCAG AA contrast on text, buttons, badges, and links.
- Imagery: every illustration is a local, hand-built SVG in `app/static/img/`.
  No remote images are loaded.

### Run the app without Kubernetes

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
```

## Local Kubernetes demo

### Prerequisites

- **OS:** Linux, macOS, or **WSL2** on Windows. Run the scripts inside WSL2, not
  in a native Windows shell.
- **RAM:** 8 GB minimum, 16 GB comfortable. The stack starts one k3d server and
  zero agents, disables Traefik, and uses low resource limits. Alertmanager is
  disabled in the monitoring profile.
- **Tools on PATH:** `docker` (running), `kubectl`, `helm`, `k3d`, `python3`, and
  `curl`. `kubescape` and `k8sgpt` CLIs are downloaded to your home directory by
  the setup script if they are missing.
- **AI diagnostics:** Ollama Cloud is optional. No local Ollama daemon or model
  is installed or started. Set `OLLAMA_CLOUD_API_KEY` in the WSL shell to enable
  K8sGPT analysis; otherwise setup logs a warning and continues without it.

Install hints:

```bash
# k3d
curl -s https://raw.githubusercontent.com/k3d-io/k3d/main/install.sh | bash
# helm: https://helm.sh/docs/intro/install/
# kubectl: https://kubernetes.io/docs/tasks/tools/
```

### One-command setup (without cloud AI)

```bash
./scripts/setup-local.sh
```

To enable cloud-backed K8sGPT diagnostics, use this instead of the command
above. Enter the key without putting it in shell history:

```bash
read -rsp 'Ollama Cloud key for K8sGPT: ' OLLAMA_CLOUD_API_KEY
printf '\n'
export OLLAMA_CLOUD_API_KEY
./scripts/setup-local.sh
unset OLLAMA_CLOUD_API_KEY
```

The script writes K8sGPT's credential to
`~/.config/k8sgpt/consumesafe.yaml` with owner-only permissions. It does not
place the key in the repository, GitHub Actions, or the ConsumeSafe web
container.

The script performs these steps in order:

1. Checks all prerequisites and that the Docker daemon is running.
2. Creates the `consumesafe-cluster` k3d cluster (1 server, 0 agents, Traefik
   disabled) or reuses it if it already exists.
3. Builds `consumesafe:local` from `app/Dockerfile` and imports it into k3d.
4. Installs Kyverno into namespace `kyverno`, then applies the Kyverno policies.
   The signature policy is applied only when `k8s/security/cosign.pub` contains
   your public key; otherwise the script applies only the privileged-pod policy
   and prints a warning. See [Enable the signature policy](#enable-the-signature-policy).
5. Deploys the Helm chart into namespace `consumesafe`. This also applies the
   NetworkPolicy and the read-only catalog ConfigMap.
6. Runs K8sGPT with the OpenAI-compatible Ollama Cloud endpoint when
   `OLLAMA_CLOUD_API_KEY` is set; otherwise it explicitly skips AI analysis.
   Output is saved to `reports/k8sgpt-analyze.txt`.
7. Installs Falco in a lightweight profile (`falcosidekick` disabled, low
   requests/limits, modern eBPF driver in namespace `falco`).
8. Installs Prometheus and Grafana with `k8s/monitoring/values-local.yaml` in
   namespace `monitoring`.
9. Installs the Kubescape CLI if needed and runs the NSA-CISA and CIS framework
   scans, saving reports under `reports/`.

Runtime notes:

- The first run pulls many images, so it can take 15–30 minutes. No local model
  is downloaded.
- K8sGPT sends cluster diagnostic data to Ollama Cloud. Do not enable it for
  clusters whose metadata cannot leave your machine.
- Falco needs eBPF support from the kernel. On some Docker Desktop or WSL2
  kernels it may not become ready. The script warns and continues so the web
  demo still works. Try `FALCO_DRIVER=modern_ebpf ./scripts/setup-local.sh` (the
  default) or run on a native Linux host.
- Override defaults with environment variables: `CLUSTER_NAME`, `APP_IMAGE`,
  `K8SGPT_MODEL`, `K8SGPT_BASE_URL`, `K8SGPT_CONFIG_PATH`,
  `KYVERNO_CHART_VERSION`, `K8SGPT_VERSION`, `FALCO_DRIVER`.

### Open the demo

In one terminal:

```bash
kubectl -n consumesafe port-forward svc/consumesafe 8080:80
```

Then open <http://127.0.0.1:8080>.

Grafana and Prometheus, in separate terminals:

```bash
kubectl -n monitoring port-forward svc/monitoring-grafana 3000:80
kubectl -n monitoring get secret monitoring-grafana -o jsonpath='{.data.admin-password}' | base64 -d; echo
# open http://127.0.0.1:3000 (user: admin, password from above)

kubectl -n monitoring port-forward svc/monitoring-kube-prometheus-prometheus 9090:9090
# open http://127.0.0.1:9090
```

### Verify the stack

```bash
# Workloads and policies
kubectl get pods,service,networkpolicy -n consumesafe
kubectl get clusterpolicy
kubectl get pods -n kyverno
kubectl get pods -n falco
kubectl get pods -n monitoring

# Rollout and probes
kubectl rollout status deployment/consumesafe -n consumesafe
kubectl describe pod -n consumesafe -l app.kubernetes.io/name=consumesafe

# App health through port-forward
curl -s http://127.0.0.1:8080/health

# Kyverno policy reports (after workloads are admitted)
kubectl get policyreport,clusterpolicyreport -A

# Falco runtime events
kubectl -n falco logs ds/falco --tail=40

# K8sGPT and Kubescape reports from setup
sed -n '1,120p' reports/k8sgpt-analyze.txt
sed -n '1,120p' reports/kubescape-nsa.txt
sed -n '1,80p' reports/kubescape-cis.txt
```

Expected hardening in the rendered pod:

- `runAsNonRoot: true`, user/group `65532` (distroless `nonroot`).
- `readOnlyRootFilesystem: true`, writable `/tmp` only (`emptyDir`).
- `allowPrivilegeEscalation: false`, `privileged: false`, all capabilities dropped.
- `seccompProfile: RuntimeDefault`, service account token not mounted.
- Liveness and readiness probes both call `/health` on port `8080`.
- NetworkPolicy allows only TCP `8080` ingress and DNS (UDP/TCP `53`) egress to
  `kube-dns` in `kube-system`.

### Test the Kyverno privileged-pod policy

This command must be rejected by the `consumesafe-disallow-privileged-pods`
policy:

```bash
kubectl run privileged-demo \
  --image=busybox:1.36 \
  --restart=Never \
  --overrides='{"spec":{"containers":[{"name":"privileged-demo","image":"busybox:1.36","command":["sleep","60"],"securityContext":{"privileged":true}}]}}'
```

Expected result: `Error from server: admission webhook "validate.kyverno.svc-fail" denied the request` with the policy message. Nothing is created. Use a label to clean up only if your cluster uses a different Kyverno configuration: `kubectl delete pod privileged-demo --ignore-not-found`.

### Enable the signature policy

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

### Tear down and free RAM

```bash
./scripts/teardown-local.sh
```

This deletes the `consumesafe-cluster` k3d cluster and all workloads in it. Quit
the Ollama app or process as well if you started it only for the demo. The
`reports/` folder is kept; delete it with `rm -rf reports` if you do not need it.

## CI/CD pipeline

Workflow: `.github/workflows/devsecops.yml`

Triggers: `push` to `main`, `pull_request` to `main`, and `workflow_dispatch`.

| Job or workflow | Tools | Gate behavior |
| --- | --- | --- |
| `secret-scan` | Gitleaks 8.24.3 | Fails on any detected secret in git history; secrets are redacted in logs |
| `sast` | Semgrep (`p/python`, `p/secrets`) | Emits `semgrep.sarif`; fails on ERROR-level findings (Semgrep's highest severity) |
| `sca` | OWASP Dependency-Check 12.1.0 (Docker) | Emits SARIF and HTML; fails at CVSS ≥ 9 |
| `container` | Docker, Trivy, Syft, Cosign, GHCR | Trivy SARIF for HIGH/CRITICAL; gate fails on CRITICAL; Syft creates an SPDX JSON SBOM; on approved `main` builds the image is pushed and signed by digest |
| `ai-pr-triage.yml` | `scripts/ai_pr_triage.py` + Ollama Cloud | Runs after `devsecops.yml` completes for a PR, even if a security gate failed, then posts a PR comment |

Why triage still runs when Semgrep fails: the scanner uploads its SARIF before a
final gate step fails the security workflow. The separate triage workflow starts
when that workflow completes, downloads its SARIF artifacts, and posts a
comment. Security gates remain authoritative and still block a merge.

Artifacts kept for 14 days: `semgrep-sarif`, `trivy-sarif`, `syft-sbom`,
`dependency-check-reports`, and `ai-triage-comment`.

### AI PR triage

`scripts/ai_pr_triage.py` uses only the Python standard library:

1. Reads `semgrep.sarif` and `trivy.sarif` (a missing or invalid file is
   reported in the comment; the other report is still used).
2. Normalizes severities and selects up to 20 highest-priority findings.
3. Sends only scanner metadata and messages (no source code) to
   `POST ${OLLAMA_HOST}/api/chat` with a Bearer token from `OLLAMA_API_KEY` and
   the model in `OLLAMA_MODEL`. In CI, this is Ollama Cloud.
4. Asks for four Markdown sections: what matters most, finding-by-finding
   triage, a false-positive watchlist, and next steps.
5. Writes `triage-comment.md`, which the workflow posts with
   `gh pr comment` using the automatic `GITHUB_TOKEN`.

The comment always starts with a deterministic scan summary table, followed by
the model's assessment. If Ollama Cloud is unavailable, the comment explains
the failure and the scan summary remains usable. The AI workflow checks out the
trusted default branch rather than executing the PR's version of the triage
script before it uses the API key.

#### Optional Ollama Cloud setup for GitHub Actions

Only if you want AI-generated PR triage, add a dedicated `OLLAMA_API_KEY` under
**Settings → Secrets and variables → Actions → Secrets**. Never reuse the
local `OLLAMA_CLOUD_API_KEY` or put a key in the repository or a workflow
variable.

Set these under **Settings → Secrets and variables → Actions → Variables** if
you want to override the defaults:

| Variable | Default | Use |
| --- | --- | --- |
| `OLLAMA_HOST` | `https://ollama.com` | Ollama Cloud API base URL |
| `OLLAMA_MODEL` | `gpt-oss:20b-cloud` | A model available to your Ollama Cloud account |

GitHub Actions calls Ollama Cloud directly; it does not install Ollama or pull
a model on the runner. Its `OLLAMA_API_KEY` secret is independent of the local
WSL-only `OLLAMA_CLOUD_API_KEY` used by K8sGPT. Never copy the local key into
GitHub Actions. Ollama lists available cloud models in its
[cloud-model guide](https://ollama.com/blog/cloud-models).

Add the API key with GitHub CLI (it prompts for the secret):

```bash
gh secret set OLLAMA_API_KEY
```

Set a spend limit for the cloud API, and remember that scanner metadata leaves
the GitHub runner when sent for triage. The workflow runs from the trusted
default branch after the security workflow finishes; it does not expose the API
key to PR code.

### Test the PR triage

**Option 1 — test on a real pull request.** Create a branch and add one
deliberately unsafe file. This triggers Semgrep ERROR-level findings and makes
the SAST gate fail, which is expected:

```bash
git switch -c test/ai-triage
cat > app/unsafe_demo.py <<'EOF'
import os
import subprocess


def run_command(command: str) -> None:
    os.system(command)
    subprocess.run(command, shell=True, check=False)
EOF
git add app/unsafe_demo.py
git commit -m "test: trigger SAST findings for AI triage"
git push -u origin test/ai-triage
gh pr create --base main --head test/ai-triage --title "Test AI security triage" --body "Temporary PR to test the Ollama triage comment."
```

Wait for the run. The `sast` job fails, the container job still builds, and
`ai-pr-triage` posts a comment on the PR. Read it with:

```bash
gh pr view --web
```

Then delete the file and push again. The PR should pass once the deliberate
findings are gone. Do not merge the unsafe file.

**Option 2 — run the script locally with real SARIF files.** Download the
artifacts from any workflow run where the scans executed:

```bash
mkdir -p reports
gh run list --workflow devsecops.yml --limit 5
gh run download <run-id> -n semgrep-sarif -D reports
gh run download <run-id> -n trivy-sarif -D reports
# For this optional local PR-triage test, use a separate key, not the K8sGPT key.
read -rsp 'Ollama Cloud key for local PR triage: ' OLLAMA_API_KEY
printf '\n'
export OLLAMA_API_KEY
python scripts/ai_pr_triage.py \
  --semgrep reports/semgrep.sarif \
  --trivy reports/trivy.sarif \
  --output triage-comment.md \
  --host https://ollama.com \
  --model gpt-oss:20b-cloud
cat triage-comment.md
unset OLLAMA_API_KEY
```

If there are no findings, the script writes the summary and skips the model.
To exercise the model without a PR, create a small SARIF file with a synthetic
result, or use the `test/ai-triage` branch flow above.

**Troubleshooting:** if `gh pr comment` fails with a permissions error, check
the repository's Actions permissions and the `issues: write` and
`pull-requests: write` permissions on the AI workflow. The AI workflow runs
from the trusted default branch and can handle fork PR artifacts without
checking out or executing the fork's code.

## Secrets and keys to add manually

The repository contains no secrets. Add these in **Settings → Secrets and
variables → Actions → Secrets** (or with the `gh` commands).

| Secret | Required? | What it is |
| --- | --- | --- |
| `OLLAMA_API_KEY` | Optional | A dedicated Ollama Cloud key only if you want the separate GitHub PR-triage workflow; never use the local K8sGPT key here |
| `COSIGN_PRIVATE_KEY` | **Required for signing on `main`** | Full contents of the password-protected `cosign.key` file |
| `COSIGN_PASSWORD` | **Required for signing on `main`** | Password that protects `cosign.key` |
| `NVD_API_KEY` | Optional (recommended) | Free API key from nvd.nist.gov; speeds up OWASP Dependency-Check and avoids rate limits |

`GITHUB_TOKEN` is created automatically by Actions. It is used for GHCR push
(`packages: write`) and PR comments (`pull-requests: write`, `issues: write`).
You do not need to add it.

Manual steps:

```bash
# 1. Generate a Cosign key pair. Pick a strong password when prompted.
cosign generate-key-pair

# 2. Optional: add a different key only if you want AI PR triage in Actions.
#    Do not use the local OLLAMA_CLOUD_API_KEY here.
gh secret set OLLAMA_API_KEY

# 3. Add the two required repository secrets.
gh secret set COSIGN_PRIVATE_KEY < cosign.key
gh secret set COSIGN_PASSWORD            # paste the password at the hidden prompt

# 4. Optional: speed up OWASP Dependency-Check (free key from https://nvd.nist.gov/developers/request-an-api-key)
gh secret set NVD_API_KEY

# 5. Put only the public key in the repository; it is safe to commit.
cp cosign.pub k8s/security/cosign.pub

# 6. Store cosign.key in a password manager, then remove it from the working tree.
rm cosign.key
```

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

### Optional GitHub variables

```bash
# These variables apply only to GitHub PR triage. OLLAMA_API_KEY is a secret.
gh variable set OLLAMA_MODEL --body "gpt-oss:20b-cloud"
gh variable set OLLAMA_HOST --body "https://ollama.com"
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
  decisions. The Ollama Cloud triage comment and local K8sGPT explanations help
  a human understand the findings. Scanner metadata and, when enabled, cluster
  diagnostics are sent to Ollama Cloud; review its data and account policies.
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
  Ollama Cloud, plus optional cloud-backed K8sGPT cluster diagnostics.
- **Hardened the cluster** with Kyverno policies that block privileged pods and
  verify Cosign signatures, default-deny NetworkPolicies, Falco runtime
  detection, Kubescape NSA/CISA and CIS scans, and K8sGPT plus a resource-capped
  Prometheus/Grafana stack.

## License

Code is released under the MIT License; see [LICENSE](LICENSE). The project is
run as a free, non-commercial community tool. The product catalog is provided
for information only.
