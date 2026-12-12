#!/usr/bin/env python3
"""Check that each lab technique produced the expected Wazuh alert.

Run on the Wazuh manager (reads /var/ossec/logs/alerts/alerts.json).

    sudo python3 verify_detections.py --since 2026-12-02T10:00:00Z
    sudo python3 verify_detections.py --since 2026-12-02T10:00:00Z --markdown >> results/run-1.md
"""
import argparse
import json
from datetime import datetime, timezone

ALERTS = "/var/ossec/logs/alerts/alerts.json"

# technique -> rule IDs that count as a detection
EXPECTED = {
    "T1059.001": {"100100", "100101"},
    "T1003.001": {"100110", "100111"},
    "T1053.005": {"100120", "100121"},
    "T1547.001": {"100130"},
    "T1070.001": {"100140", "100141"},
}


def parse_ts(s: str) -> datetime:
    # Wazuh timestamps look like 2026-12-02T10:01:02.123+0000
    s = s.replace("Z", "+00:00")
    if len(s) > 5 and s[-5] in "+-" and ":" not in s[-5:]:
        s = s[:-2] + ":" + s[-2:]
    return datetime.fromisoformat(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True, help="UTC ISO time, e.g. 2026-12-02T10:00:00Z")
    ap.add_argument("--file", default=ALERTS)
    ap.add_argument("--markdown", action="store_true")
    args = ap.parse_args()

    since = parse_ts(args.since)
    hits = {t: [] for t in EXPECTED}
    rule_counts = {}

    with open(args.file, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                a = json.loads(line)
                ts = parse_ts(a["timestamp"])
            except (ValueError, KeyError):
                continue
            if ts < since:
                continue
            rid = str(a.get("rule", {}).get("id"))
            if rid.startswith("1001"):
                rule_counts[rid] = rule_counts.get(rid, 0) + 1
            for tech, ids in EXPECTED.items():
                if rid in ids:
                    hits[tech].append((a["timestamp"], rid, a["rule"].get("level")))

    if args.markdown:
        print("| Technique | Detected | Rule IDs fired | First alert |")
        print("|---|---|---|---|")
    for tech in EXPECTED:
        ok = bool(hits[tech])
        ids = sorted({h[1] for h in hits[tech]})
        first = hits[tech][0][0] if ok else "-"
        if args.markdown:
            print(f"| {tech} | {'YES' if ok else 'NO'} | {', '.join(ids) or '-'} | {first} |")
        else:
            print(f"{tech:10} {'DETECTED' if ok else 'MISSED  '} rules={ids} first={first}")

    if not args.markdown:
        print("\nAll lab-rule alert counts (noise check):")
        for rid, n in sorted(rule_counts.items()):
            print(f"  rule {rid}: {n}")

    missed = [t for t in EXPECTED if not hits[t]]
    raise SystemExit(1 if missed else 0)


if __name__ == "__main__":
    main()
