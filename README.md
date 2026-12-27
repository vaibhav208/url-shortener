# URL Shortener

FastAPI, a Python worker, Redis, PostgreSQL and Nginx.

## Run it (macOS or WSL)

```bash
bash scripts/install-prerequisites.sh
docker compose up --build -d
```

Open http://127.0.0.1:8080

Stop it with `docker compose down`. Add `-v` to also delete the data.

For local use only: the password in `compose.yaml` is a practice value, and title
fetching is not yet protected against requests to private addresses.

## Verify the application

Compose waits for the API readiness endpoint before starting Nginx. After
startup run `python3 scripts/test-compose.py`. The test writes a sample link,
checks its redirect and waits for the worker to count the click.

The sibling config repository deploys this working tree to kind. The manual
ARM64 workflow is staged for future hosted use. It publishes images and writes
dev configuration only when manually dispatched on GitHub. It needs a
CONFIG_REPO_TOKEN secret and registry access. Local testing requires neither.

[Kubernetes deployment and Argo CD learning guide](https://github.com/vaibhav208/ArgoCD-Url-Shortner)
