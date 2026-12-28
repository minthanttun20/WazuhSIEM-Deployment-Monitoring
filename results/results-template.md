# Run 1: 2026-12-28 (clean validation run)

All alert times are as shown in the Wazuh dashboard (UTC; Singapore is UTC+8).

- Wazuh version: 4.9.2 (manager on Ubuntu 24.04, agent v4.9.2)
- Monitored endpoint: agent `DESKTOP-2TEM90S` (ID 004), Windows 10 Home, build 10.0.19045.6456
- Sysmon version + config: TO FILL (version), SwiftOnSecurity `sysmonconfig-export.xml` (per setup guide)
- Defender state: real-time protection disabled, Tamper Protection off, exclusion on `C:\AtomicRedTeam`.
  Confirmed with `(Get-MpComputerStatus).RealTimeProtectionEnabled` → TO FILL (expected `False`)
- Snapshot used: TO FILL (`clean-baseline`?)
- Run window (UTC): started 2026-12-28T03:51:56Z, all 5 techniques run in one session
- Rules file: `wazuh/atomic_lab_rules.xml`
- Validation tool: `scripts/test_detections.py --since 2026-12-28T03:51:56Z --markdown`

## Outcome per technique (validated with test_detections.py)

| Detection | Expected rule(s) | Rule fired | MITRE ID correct | Result |
|---|---|---|---|---|
| T1059.001 PowerShell encoded command | 100100, 100101 | 100100 | True | **PASS** |
| T1053.005 Scheduled task | 100120, 100121 | 100120 | True | **PASS** |
| T1003.001 LSASS memory dump | 100110, 100111 | 100110 | True | **PASS** |
| T1547.001 Registry Run key | 100130 | 100130 | True | **PASS** |
| T1070.001 Clear event logs | 100140, 100141, 100142 | 100142 | True | **PASS** |

**5 of 5 techniques detected by custom rules, all with correct MITRE technique tags.**
No unexpected lab-rule (1001xx) alerts fired in this window — no overlap or cross-triggering observed.

This is a major improvement over earlier sessions, where only 2 of 5 were confirmed by custom rules
(T1547.001 was shadowed by built-in rules — see FN-002 below — and T1003.001 had not been confirmed).

Commands used:
- T1059.001: manual `powershell.exe -NoProfile -EncodedCommand <base64>` (Atomic test T1059.001-15 could not run; its prerequisite module needs internet access the isolated VM doesn't have — see troubleshooting #12)
- T1053.005: `Invoke-AtomicTest T1053.005 -TestNumbers 2`
- T1003.001: `Invoke-AtomicTest T1003.001 -TestNumbers 2` (comsvcs.dll MiniDump)
- T1547.001: `Invoke-AtomicTest T1547.001 -TestNumbers 2`
- T1070.001: `wevtutil cl Application`

## Evidence

Screenshots are in `img/`:
- `test_detections_pass.png`: terminal output showing 5/5 PASS (this run)
- `t1059_alert.png`, `t1053_alert.png`, `t1003_alert.png`, `t1547_alert.png`, `t1070_alert.png`: TO ADD from the dashboard, filtered to this run's time window

## False-positive baseline check

TO FILL — run `test_detections.py` again over a window where the VM was idle or used normally
(no attack simulation), and record whether any custom rule fired. Example:
```bash
sudo python3 test_detections.py --since <idle start time, UTC>
```
Expected result: 0/5 PASS, since no attack occurred, and ideally no unexpected 1001xx alerts either.
If anything does fire, that is a genuine false positive and should be logged below.



## Next steps

1. Complete the false-positive baseline check above.
2. Capture the remaining dashboard screenshots for this run.
3. Investigate NOISE-002 (duplicate Sysmon events) if still occurring.
4. Optional: extend `test_detections.py` to also validate FIM (rules 554/550/553) and the simulated
   malware scenario (`fake_stealer.ps1`), since those are currently checked manually in the dashboard only.