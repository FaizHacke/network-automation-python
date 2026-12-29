# Offline change gate for Cisco access switches

Review proposed IOS interface blocks against an explicit port inventory before a maintenance window. The tool reads local text only. It emits deterministic JSON and never connects to devices.

## Reproduce with Python 3.10+

```sh
python3 audit.py policy.json candidate.cfg
python3 audit.py policy.json drift.cfg
python3 -m unittest -v
```

Exit 0 means the modeled properties match. Exit 1 means drift. Exit 2 means invalid input or an unreadable file. In drift.cfg the trunk permits an extra VLAN, an access port has moved and a required port is missing. Correct those three differences and rerun the gate.

The policy maps exact interface names to a mode and a VLAN list. Trunk ranges expand before comparison. Missing explicit lists are flagged. Use one canonical block per interface. Incremental allowed-list operations and interface ranges are unsupported and rejected. Unlisted ports and unrelated IOS features are outside scope. Use sanitized lab fixtures and keep real configuration exports out of source control.

For a change review capture the pre-change JSON, compare the proposed export and repeat after the change. If the same port drifts again, check how the export was generated before rolling back to the last reviewed configuration.

## Input boundaries

Use normalized interface blocks with one explicit setting per property. An access VLAN must be a single decimal ID. Repeated interface names, range declarations, negated switchport settings and duplicate policy keys are rejected to prevent ambiguous reports. The parser ignores unrelated IOS commands. It cannot expand inherited templates or calculate effective running state.

For example, changing an access port from VLAN 10 to 20 produces one finding with expected VLANs [10] and observed VLANs [20]. A missing port instead has a null actual value.
