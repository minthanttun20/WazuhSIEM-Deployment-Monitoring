# Detection Results

Five MITRE ATT&CK techniques were simulated on the Windows 10 lab VM with Atomic Red Team. For each one I checked whether Wazuh raised an alert from **my custom rule** (IDs 100100 and up) and not only from a built-in rule.

- Wazuh 4.9.2, agent `DESKTOP-2TEM90S` (ID 004), Windows 10 build 19045
- Telemetry: Sysmon with the SwiftOnSecurity configuration (Sysmon version: TO FILL)
- Defender real-time protection **off** on the test VM, so every test runs
- Dashboard times are UTC (Singapore is UTC+8)
- The tests were run over several sessions (2026-12-06 to 2026-12-12). A single clean re-run from a snapshot is still to do.

## Summary

| # | Technique | Test used | Custom rule | Result | First seen (UTC) |
|---|---|---|---|---|---|
| 1 | T1059.001 PowerShell encoded command | Manual `-EncodedCommand` | 100100 | **Custom rule fires** (after FN-001 fix) | 2026-12-09 06:06 |
| 2 | T1053.005 Scheduled task | Atomic T1053.005-2 | 100120, 100121 | **Custom rule fires** | 2026-12-06 05:24 |
| 3 | T1003.001 LSASS dump | Atomic T1003.001-2 (comsvcs.dll) | 100110 | **Custom rule fires**, screenshot and exact time TO FILL | 2026-12-12 |
| 4 | T1547.001 Registry Run key | Atomic T1547.001-1 and 2 | 100130 | Built-in 92302 / 92041 fire. **Custom rule not confirmed** (FN-002, open) | |
| 5 | T1070.001 Clear event logs | `wevtutil cl Application` | 100140, 100141 | **Not tested yet** | |

My rules detect 3 of 5. Wazuh's built-in ruleset also alerts on the Run key test, so 4 of 5 raise some alert.

## Evidence

**T1059.001**

![T1059.001 command](../img/testing_alerts/t1059.png)
![T1059.001 alert](../img/testing_alerts/t1059_alert.png)

**T1053.005**

![T1053.005 command](../img/testing_alerts/t1053.png)
![T1053.005 alert](../img/testing_alerts/t1053_alert.png)

**T1003.001, T1547.001, T1070.001:** screenshots TO ADD.

## How to repeat the tests

Run in an elevated PowerShell on the Win10 lab VM, then search the Wazuh dashboard (last 15 minutes) for the rule ID. Remember to run the two setup lines from the setup guide (section 5.3) in each new window.

| Technique | Command | Search in Wazuh | Cleanup |
|---|---|---|---|
| T1059.001 | `$enc=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes('Write-Output "atomic lab encoded command test"')); powershell.exe -NoProfile -EncodedCommand $enc` | `rule.id:100100` | none |
| T1053.005 | `schtasks /create /tn "AtomicLabTest" /tr "cmd.exe /c echo test" /sc once /st 23:59 /f` | `rule.id:(100120 or 100121)` | `schtasks /delete /tn "AtomicLabTest" /f` |
| T1003.001 | `Invoke-AtomicTest T1003.001 -TestNumbers 2` (find the number with `-ShowDetailsBrief`) | `rule.id:(100110 or 100111)` | `Invoke-AtomicTest T1003.001 -TestNumbers 2 -Cleanup` |
| T1547.001 | `Invoke-AtomicTest T1547.001 -TestNumbers 2` | `rule.id:100130` | `... -TestNumbers 2 -Cleanup` |
| T1070.001 | `wevtutil cl Application` | `rule.id:(100140 or 100141)` | none (clears the log) |

Type a real number after `-TestNumbers`, not `<N>`. The LSASS dump file can contain credentials, so use the lab VM only and delete the file afterwards.

Summarise a run on the Ubuntu server:
```bash
sudo python3 scripts/verify_detections.py --since 2026-12-12T08:00:00Z
```
Use the UTC time you noted before the test.

## Tuning log

### FN-001: PowerShell rule hidden by built-in rules (FIXED)
- **Symptom:** the encoded PowerShell test raised built-in rules (92027 / 92057) and not my rule 100100.
- **Investigation:** Wazuh reports one rule per event, and the built-in rules matched the same Sysmon event first. They were parents my rule did not sit under.
- **Fix:** added the built-in rule IDs to the parents of 100100: `<if_sid>61603,92027,92052,92057</if_sid>`.
- **Re-test:** 4 alerts of 100100 on 2026-12-09, 06:06 to 06:08 UTC.

### FN-002: Registry Run key rule not firing (OPEN)
- **Symptom:** the Run key tests raise built-in 92302 (level 6), 92041 (level 10) and 92052, never 100130.
- **Work done:** added 92302 and 92041 as parents (`<if_sid>61614,92302,92041</if_sid>`). The event details look right: `reg.exe` writing `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\RunOnceEx\...`, which my pattern matches.
- **Found:** for part of the debugging the rules file deployed on the manager did not match the repo (rule 100130 was missing its `if_sid` line). It was fixed on 2026-12-12 and the end of the key pattern was changed.
- **Next:** restart the manager, re-run Atomic T1547.001-2, and if it still fails, read the `wazuh-logtest` Phase 3 output for the event to find the rule that stops the chain.
- **Lesson:** after editing a rule, always check the file on the manager (`grep`), validate (`wazuh-analysisd -t`), restart, and only then test.

### FN-003: LSASS dump rule (FIXED, evidence to add)
- **Symptom:** earlier runs showed no custom alert.
- **Change:** the pattern now also accepts the ordinal form of the call (`comsvcs.dll, #24`).
- **Re-test:** after running Atomic T1003.001-2 on 2026-12-12 an alert for 100110 ("LSASS memory dump via comsvcs.dll", level 14) appeared. Screenshot and exact time TO FILL. I did not isolate whether the earlier miss was the pattern or the test not running.

### NOISE-001: built-in 92213 (level 15) beside each PowerShell run
Rule 92213 ("executable file dropped in a folder commonly used by malware") fires next to the encoded PowerShell test. It is a built-in rule, so I left it. A level 0 rule restricted to a specific path could suppress it. Not done yet.

### NOISE-002: duplicate Sysmon events (to check)
Some Sysmon events appear twice with identical timestamps. Possible cause: the Sysmon `<localfile>` block was added twice. Check with:
```powershell
Select-String -Path "C:\Program Files (x86)\ossec-agent\ossec.conf" -Pattern "Sysmon/Operational" | Measure-Object
```
The count should be 1.

### Suppression rules written
- **100112:** ignores known-good processes opening lsass (Defender, system processes).
- **100131:** ignores Run key writes from known updaters (OneDrive, Teams, Edge, Google Update, Dropbox).

These match on the program name only. Malware could be renamed to match, so in production they would also check the full path or the signer. Not yet tested against real traffic.
