# Run 1: 2026-12 (exploratory run, several sessions)

All alert times are as shown in the Wazuh dashboard (UTC; Singapore is UTC+8).

- Wazuh version: 4.9.2 (manager on Ubuntu 24.04, agent v4.9.2)
- Monitored endpoint: agent `DESKTOP-2TEM90S` (ID 004), Windows 10 Home, build 10.0.19045.6456
- Sysmon version + config: TO FILL (version), SwiftOnSecurity `sysmonconfig-export.xml` (per setup guide)
- Defender state: real-time protection disabled for the Atomic install (Tamper Protection off), exclusion on `C:\AtomicRedTeam`. TO FILL: confirm state during each test with `(Get-MpComputerStatus).RealTimeProtectionEnabled`
- Snapshot used: TO FILL (`clean-baseline`?)
- Run window (UTC): sessions on 2026-12-06, 2026-12-09 and 2026-12-10. TO FILL: start/end of the final clean run
- Rules file: `wazuh/atomic_lab_rules.xml` (see git history for the version used in each session)

## Outcome per technique

| Technique | Detected | Rule IDs fired | First alert (UTC) |
|---|---|---|---|
| T1059.001 PowerShell encoded command | **Yes, custom rule** (after FN-001 fix) | 100100 (also built-in 92027, 92213) | 2026-12-09 06:06:57 |
| T1053.005 Scheduled task | **Yes, custom rule** | 100121 (2026-12-06), 100120 (2026-12-10) | 2026-12-06 05:24:54 |
| T1547.001 Registry Run key | **Yes, built-in rules only** | 92041, 92302, 92052. Custom 100130 did not fire | 2026-12-06 14:02:15 |
| T1003.001 LSASS dump | **Not confirmed** | none seen | n/a |
| T1070.001 Clear event logs | **Not tested yet** | n/a | n/a |

Custom-rule detections: 2 of 5. Detected by the default ruleset: 3 of 5 (T1547.001 only by built-in rules). Not confirmed or not yet tested: 2 of 5.

Commands used:
- T1059.001: manual `powershell.exe -NoProfile -EncodedCommand <base64>` (Atomic test T1059.001-15 could not run, its prerequisite module needs the internet and the VM is isolated; see troubleshooting #12)
- T1053.005: `Invoke-AtomicTest T1053.005 -TestNumbers 2`
- T1547.001: `Invoke-AtomicTest T1547.001 -TestNumbers 1`
- T1003.001: TO FILL
- T1070.001: TO FILL

## Evidence

Screenshots are in `img/` and shown in [docs/process.md](../docs/process.md):
- `t1059_alert.png`, `t1053_alert.png`, `t1547_alert.png`: TO ADD
- `t1003_alert.png`, `t1070_alert.png`: TO ADD when tested

Sample alert JSON: `tests/events/*.json` (redact hostnames and usernames before publishing).

## Misses and noise

- Not detected by a custom rule:
  - T1547.001: rule 100130 shadowed by built-in rules, still open (FN-002)
  - T1003.001: no LSASS alert seen, cause not yet found (FN-003)
- Unexpected or noisy alerts:
  - Built-in 92213 (level 15) fires alongside each encoded PowerShell run (NOISE-001)
  - Duplicate Sysmon events with identical timestamps (NOISE-002, to check)
- Defender blocked or altered a test? TO FILL (no block was observed for T1059.001, T1053.005 or T1547.001; LSASS unconfirmed)

## Changes made after this run

See [docs/tuning-log.md](../docs/tuning-log.md):
- FN-001: `if_sid` on rule 100100 extended, re-test PASS
- FN-002: Run key rule, parents extended, still failing (open)
- FN-003: LSASS rule now also matches `#24`, not confirmed

## Next run (Run 2)

Re-run all five techniques after fixing the open entries, from a clean snapshot, and compare the table above.