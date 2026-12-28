#!/usr/bin/env python3
"""Detection validation framework.

Run on the Wazuh manager (Ubuntu) AFTER running your Atomic Red Team tests.

    sudo python3 test_detections.py --since 2026-12-21T05:00:00Z
    sudo python3 test_detections.py --since 2026-12-21T05:00:00Z --markdown

For each technique below, checks whether the expected custom rule fired in
alerts.json since --since, and whether any UNEXPECTED lab rule (1001xx) fired
that isn't in the expected set for that technique (a rough false-positive /
overlap check). Edit TEST_CASES to match your own rule IDs as you add more.
"""
import argparse
import json
from datetime import datetime

ALERTS = "/var/ossec/logs/alerts/alerts.json"

# One entry per technique you test. "expected_rules" = the custom rule IDs that
# should fire if detection works correctly. "mitre" = the ID the rule's own
# <mitre><id> should report, so you can catch a rule firing for the wrong reason.
TEST_CASES = [
    {
        "name": "T1059.001 PowerShell encoded command",
        "expected_rules": {"100100", "100101"},
        "mitre": "T1059.001",
    },
    {
        "name": "T1053.005 Scheduled task",
        "expected_rules": {"100120", "100121"},
        "mitre": "T1053.005",
    },
    {
        "name": "T1003.001 LSASS memory dump",
        "expected_rules": {"100110", "100111"},
        "mitre": "T1003.001",
    },
    {
        "name": "T1547.001 Registry Run key",
        "expected_rules": {"100130"},
        "mitre": "T1547.001",
    },
    {
        "name": "T1070.001 Clear event logs",
        "expected_rules": {"100140", "100141", "100142"},
        "mitre": "T1070.001",
    },
]

ALL_LAB_RULE_PREFIX = "1001"  # covers all your custom rule IDs, 100100-100199


def parse_ts(s: str) -> datetime:
    s = s.replace("Z", "+00:00")
    if len(s) > 5 and s[-5] in "+-" and ":" not in s[-5:]:
        s = s[:-2] + ":" + s[-2:]
    return datetime.fromisoformat(s)


def load_alerts(path, since):
    alerts = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                a = json.loads(line)
                ts = parse_ts(a["timestamp"])
            except (ValueError, KeyError):
                continue
            if ts >= since:
                alerts.append(a)
    return alerts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True, help="UTC ISO time, e.g. 2026-12-21T05:00:00Z")
    ap.add_argument("--file", default=ALERTS)
    ap.add_argument("--markdown", action="store_true")
    args = ap.parse_args()

    since = parse_ts(args.since)
    alerts = load_alerts(args.file, since)

    # index: rule id -> list of alerts
    by_rule = {}
    for a in alerts:
        rid = str(a.get("rule", {}).get("id"))
        by_rule.setdefault(rid, []).append(a)

    results = []
    all_expected = set()
    for case in TEST_CASES:
        all_expected |= case["expected_rules"]
        hits = [by_rule[r][0] for r in case["expected_rules"] if r in by_rule]
        if hits:
            fired_rule = str(hits[0]["rule"]["id"])
            mitre_ids = hits[0]["rule"].get("mitre", {}).get("id", [])
            mitre_ok = case["mitre"] in mitre_ids if mitre_ids else "unknown"
            result = "PASS"
        else:
            fired_rule = None
            mitre_ok = "n/a"
            result = "FAIL"
        results.append({
            "name": case["name"],
            "expected": sorted(case["expected_rules"]),
            "fired_rule": fired_rule,
            "mitre_ok": mitre_ok,
            "result": result,
        })

    # Rough false-positive / overlap check: any lab rule (1001xx) that fired
    # but isn't expected by ANY test case above.
    unexpected = sorted(
        rid for rid in by_rule
        if rid.startswith(ALL_LAB_RULE_PREFIX) and rid not in all_expected
    )

    if args.markdown:
        print("| Detection | Expected rule(s) | Rule fired | MITRE ID correct | Result |")
        print("|---|---|---|---|---|")
        for r in results:
            print(f"| {r['name']} | {', '.join(r['expected'])} | {r['fired_rule'] or '-'} "
                  f"| {r['mitre_ok']} | {r['result']} |")
    else:
        for r in results:
            print(f"{r['result']:5} {r['name']:40} expected={r['expected']} "
                  f"fired={r['fired_rule']} mitre_ok={r['mitre_ok']}")

    passed = sum(1 for r in results if r["result"] == "PASS")
    print(f"\n{passed}/{len(results)} passed")

    if unexpected:
        print("\nUnexpected lab-rule alerts (check for overlap or a rule firing on the wrong test):")
        for rid in unexpected:
            count = len(by_rule[rid])
            desc = by_rule[rid][0]["rule"].get("description", "")
            print(f"  rule {rid} ({count}x): {desc}")
    else:
        print("\nNo unexpected lab-rule alerts in this window.")

    raise SystemExit(0 if passed == len(results) else 1)


if __name__ == "__main__":
    main()
