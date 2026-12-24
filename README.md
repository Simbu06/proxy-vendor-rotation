# Proxy Vendor Rotation

![Three requests to read, update and verify a vendor](docs/requests.svg)

**What happens if the same rule runs twice?** The first pass replaces `vendor-a` with `vendor-b` and reads the result back. The next pass reads `vendor-b` and skips the write because it falls outside the target list.

### Decision path

```mermaid
flowchart LR
    A{Enabled?} -->|Yes| B{Vendor targeted?}
    A -->|No| C[Skip]
    B -->|No| C
    B -->|Yes| D[Choose replacement]
    D --> E[PUT then GET]
    E --> F{Matches?}
    F -->|Yes| G[Verified]
    F -->|No| H[Report failure]
```

[The mock session](demo.py) checks that the two passes together issue three reads and one update.

<details>
<summary>View the offline terminal run</summary>

![One update, then a skip — synthetic demo output](docs/snapshot.svg)

[Read the demo output](docs/output.txt)

</details>

## Replay both passes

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
