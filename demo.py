"""Simulate two reads around a vendor change and a subsequent skip."""
from unittest.mock import Mock
from pathlib import Path
import yaml
import automation as app

rule = yaml.safe_load(Path("rules.example.yaml").read_text())["rules"][0]
rule["enabled"] = True
session = Mock()
session.get.return_value.json.side_effect = [
    {"vendor": name} for name in ("vendor-a", "vendor-b", "vendor-b")
]
app.process_rule(session, rule)
app.process_rule(session, rule)
session.put.assert_called_once()
assert session.put.call_args.kwargs["json"]["vendor"] == "vendor-b"
assert session.get.call_count == 3
print("Verified 3 reads and 1 update")
