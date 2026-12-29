"""Compare normalized IOS interface excerpts with a JSON port inventory."""
import argparse
import json
from pathlib import Path
import re


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate policy key: {key}")
        result[key] = value
    return result


def expand(value):
    result = set()
    for part in value.split(","):
        if not re.fullmatch(r"\d{1,4}(-\d{1,4})?", part):
            raise ValueError("Invalid VLAN expression")
        ends = list(map(int, part.split("-")))
        if not 1 <= ends[0] <= ends[-1] <= 4094:
            raise ValueError("Invalid VLAN range")
        result.update(range(ends[0], ends[-1] + 1))
    return sorted(result)


def parse(text):
    ports = {}
    current = None
    for line in text.splitlines():
        if line.startswith("interface "):
            _, name = line.split()
            if name == "range":
                raise ValueError("Expand interface ranges first")
            if name in ports:
                raise ValueError("Duplicate interface")
            current = ports[name] = {}
        elif line and not line[0].isspace():
            current = None
        elif current is not None:
            cmd = line.strip()
            if cmd.startswith("no switchport"):
                raise ValueError("Negated switchport settings are ambiguous")
            for prefix, key in [("switchport mode ", "mode"),
                                ("switchport trunk allowed vlan ", "trunk"),
                                ("switchport access vlan ", "access")]:
                if cmd.startswith(prefix):
                    if key in current:
                        raise ValueError("Duplicate setting")
                    value = cmd[len(prefix):]
                    if key == "access" and not value.isdecimal():
                        raise ValueError("Expected a single access VLAN")
                    current[key] = value if key == "mode" else expand(value)
    return ports


def audit(policy, text):
    ports = parse(text)
    if not isinstance(policy, dict) or not policy:
        raise ValueError("Empty or invalid inventory")
    findings = []
    for name, rule in sorted(policy.items()):
        mode, vlans = rule["mode"], rule["vlans"]
        if (mode not in ("access", "trunk") or not isinstance(vlans, list)
                or not vlans or (mode == "access" and len(vlans) != 1)
                or any(type(v) is not int or not 1 <= v <= 4094 for v in vlans)):
            raise ValueError("Invalid policy entry")
        actual = ports.get(name, {})
        expected = {"mode": mode, "vlans": sorted(set(vlans))}
        seen = {"mode": actual.get("mode"), "vlans": actual.get(mode)}
        if seen != expected:
            findings.append({"interface": name, "expected": expected,
                             "actual": seen if name in ports else None})
    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("policy", type=Path)
    parser.add_argument("config", type=Path)
    args = parser.parse_args()
    try:
        result = audit(json.loads(args.policy.read_text(), object_pairs_hook=unique_object), args.config.read_text())
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))
    raise SystemExit(int(bool(result)))
