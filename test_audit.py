import json
from pathlib import Path
import unittest
from audit import audit, expand, parse


class Gate(unittest.TestCase):
    policy = json.loads(Path("policy.json").read_text())

    def test_clean(self):
        self.assertEqual(audit(self.policy, Path("candidate.cfg").read_text()), [])

    def test_drift(self):
        rows = audit(self.policy, Path("drift.cfg").read_text())
        self.assertEqual(len(rows), 3)
        self.assertIsNone(rows[-1]["actual"])

    def test_invalid(self):
        for value in ["0", "4095", "30-20", "add 20", "all"]:
            with self.assertRaises(ValueError):
                expand(value)

    def test_duplicates(self):
        with self.assertRaises(ValueError):
            parse("interface A\ninterface A")

    def test_normalization(self):
        self.assertEqual(expand("22,20-22,10"), [10,20,21,22])

    def test_ambiguous_access(self):
        for command in ("switchport access vlan 10-11", "no switchport access vlan"):
            with self.assertRaises(ValueError):
                parse("interface Gi0/1\n " + command)

    def test_duplicate_policy_key(self):
        from audit import unique_object
        with self.assertRaises(ValueError):
            json.loads('{"Gi0/1": {}, "Gi0/1": {}}', object_pairs_hook=unique_object)
