# Stopped before the full run

OpenAI returned organization_spend_limit_exceeded twice on the first smoke episode. The engine classified the first denial as a temporary rate limit. The runner retried once before it was stopped. No responses or episodes finished. Estimated spend is $0. No further calls are scheduled.

The guard now checks the provider code directly. After the organization has available budget and a new run is authorized, launch from the repository root with the same Python environment.

```bash
systemd-run --user --unit=human-v1-dec22 --working-directory="$PWD/results/human_v1" --setenv=PATH="$PATH" /bin/bash "$PWD/results/human_v1/run.sh"
```
