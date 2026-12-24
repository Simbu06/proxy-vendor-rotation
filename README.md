# Proxy Vendor Rotation

Rotate selected proxy vendors through a REST API and verify each change with a second read.

![One update, then a skip — synthetic demo output](docs/snapshot.svg)

**One update, then a skip** · [Plain text](docs/output.txt)

The demo changes vendor-a to vendor-b and verifies the response. A second pass skips the site because its vendor is no longer a target. All HTTP calls in the demo use a mock session.

```mermaid
flowchart LR
    A["YAML policy"] --> B["Vendor lookup"] --> C["API update"] --> D["Read back"]
```

## Try it offline

Use Python 3.11 or newer. From the repository root on Linux or macOS, run

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py
```

For connected runs, copy [`.env.example`](.env.example) to `.env` and supply your own settings. Keep credentials and run data out of Git.

## Configure a rotation

1. Set the API base URL and credentials in `.env`. The service must expose `/token`, `/proxyinfo/{websitecode}` and `/update_proxyinfo/{websitecode}`.
2. Copy [rules.example.yaml](rules.example.yaml) to `rules.yaml`. Use a unique integer site code and disjoint target and replacement lists. Review the authentication and validation fields because empty strings are sent when omitted.
3. Enable a test rule. **`python automation.py` can change live vendor assignments.** The script chooses a random replacement from the allowed list.

Check `logs/automation.log` for skipped sites and verification failures. If the read-back fails, inspect the current vendor before retrying.
