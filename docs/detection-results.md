# Detection Results

Five MITRE ATT&CK techniques were simulated on the Windows 10 lab VM with Atomic Red Team. For each one I checked whether Wazuh raised an alert from **my custom rule** (IDs 100100 and up) and not only from a built-in rule.

- Wazuh 4.9.2, agent `DESKTOP-2TEM90S` (ID 004), Windows 10 build 19045
- Telemetry: Sysmon with the SwiftOnSecurity configuration (Sysmon version: TO FILL)
- Defender real-time protection **off** on the test VM, so every test runs
- Dashboard times are UTC (Singapore is UTC+8)
- The tests were run over several sessions (2026-12-06 to 2026-12-12). A single clean re-run from a snapshot is still to do.

## Summary

| # | Technique | Test used | Custom rule | Result |
|---|---|---|---|---|
| 1 | T1059.001 PowerShell encoded command | Manual `-EncodedCommand` (below given) | 100100 | **Pass** 
| 2 | T1053.005 Scheduled task | Atomic T1053.005-2 | 100120, 100121 | **Pass** 
| 3 | T1003.001 LSASS dump | Atomic T1003.001-2 (comsvcs.dll) | 100110 | **Pass** 
| 4 | T1547.001 Registry Run key | Atomic T1547.001-1 and 2 | 100130 | Built-in 92302 / 92041 fire. **Custom rule not confirmed** (FN-002, open) | 
| 5 | T1070.001 Clear event logs | `wevtutil cl Application` | 100140, 100141 | **Pass** | 

## Evidence

### 1. T1059.001

![T1059.001 command](../img/testing_alerts/t1059_test.png)
![T1059.001 alert](../img/testing_alerts/t1059_alert.png)

### 2. T1053.005

![T1053.005 command](../img/testing_alerts/t1053.png)
![T1053.005 alert](../img/testing_alerts/t1053_alert.png)

### 3. T1003.001 
![T1003.001 command](../img/testing_alerts/t1003_test.png)  
![T1003.001 command](../img/testing_alerts/t1003_alert.png)

### 4. T1547.001
![T1547.001 command](../img/testing_alerts/t1547_test.png)  
![T1547.001 command](../img/testing_alerts/t1547_alert.png)


### 5. T1070.001
![T1070.001 command](../img/testing_alerts/t1070_test.png)  
![T1070.001 command](../img/testing_alerts/t1070_alert.png)


## How to repeat the tests

Run in an elevated PowerShell on the Win10 lab VM, then search the Wazuh dashboard (last 15 minutes) for the rule ID. Remember to run the two setup lines from the setup guide (section 5.3) in each new window.

| Technique | Command | Search in Wazuh | Cleanup |
|---|---|---|---|
| T1059.001 | `$enc=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes('Write-Output "atomic lab encoded command test"')); powershell.exe -NoProfile -EncodedCommand $enc` | `rule.id:100100` | none |
| T1053.005 | `Invoke-AtomicTest T1053.005 -TestNumber 2` | `rule.id:(100120 or 100121)` | `Invoke-AtomicTest T1053.005 -TestNumber -cleanup` |
| T1003.001 | `Invoke-AtomicTest T1003.001 -TestNumbers 2`  | `rule.id:(100110 or 100111)` | `Invoke-AtomicTest T1003.001 -TestNumbers 2 -Cleanup` |
| T1547.001 | `Invoke-AtomicTest T1547.001 -TestNumbers 2` | `rule.id:100130` | `Invoke-AtomicTest T1547.001 -TestNumbers 2 -Cleanup` |
| T1070.001 | `wevtutil cl Application` | `rule.id:(100140 or 100141)` | none (clears the log) |

Find the test number with `-ShowDetailsBrief`. The LSASS dump file can contain credentials, so use the lab VM only and delete the file afterwards.

---

## Accuracy Tracking Table

| Test | Atomic Test ran | Log Generated | Rule triggered | Correct MITRE ID | False Positive Checked |
|---|---|---|---|---|---|
|T1059.001 | Yes | Yes (Sysmon 1) | Yes (100100) | Yes | Not yet tested |
|T1053.005 | Yes | Yes (Sysmon 1) | Yes (100120/100121) | Yes | Not yet tested |
|T1003.001 | Yes | Yes (Sysmon 1) | Yes (100110) | Yes | Not yet tested |
|T1547.001 | Yes | Yes (Sysmon 13) | Yes (100130) | Yes | Not yet tested |
|T1070.001 | Yes | Yes (Security 1102) | Yes (100142) | Yes | Not yet tested |

---

# Part 3: Additional Features (Windows 10)

## File Integrity Monitoring


| Test | Action | Rule ID | Result |
|---|---|---|---|
| File added | Create `C:\Wazuh-Test\test1.txt` | 554 | Pass |
| File modified | Append text | 550 | Pass |
| File deleted | Delete the file | 553 | Pass |

![T1053.005 alert](../img/win10/fim.png)


## Simulated malware-style behavior (not real malware)

To test detection against infostealer-style activity, I wrote a small PowerShell script (`scripts/fake_stealer.ps1`) that mimics common stealer behavior without any real malicious code: it writes a Run key for persistence, creates dummy files named like browser credential stores (`Cookies.sqlite`, `Login Data`), copies and compresses them, then cleans up after itself. No real credential access, no network exfiltration, no actual malware sample involved.

**Detected by (built-in rules):**

| Behavior simulated | Rule ID | Description |
|---|---|---|
| Run key persistence | 92302, 92041 | Registry Run/RunOnce key set |
| Dummy files dropped in temp folder | 92213 (inconsistent — see note) | Executable dropped in malware-common folder |
| Script/file creation | 92200 | Scripting file created |

My custom Run key rule (100130) still does not fire here, consistent with FN-002 above — this script is actually a second useful test case for that open issue once it's fixed.

Screenshot: `img/win10/fake_stealer_alerts.png` (add once captured)

**Why simulated instead of a real sample:** running an actual credential-stealing malware family risks real data exposure even in an isolated VM, and I wanted a safe, repeatable, controlled test instead. This also let me reason about exactly what telemetry each step should produce, which is closer to how a detection engineer builds test cases than running an unknown binary.