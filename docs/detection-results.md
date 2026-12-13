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
| 1 | T1059.001 PowerShell encoded command | Manual `-EncodedCommand` | 100100 | **Custom rule fires** (after FN-001 fix) 
| 2 | T1053.005 Scheduled task | Atomic T1053.005-2 | 100120, 100121 | **Custom rule fires** 
| 3 | T1003.001 LSASS dump | Atomic T1003.001-2 (comsvcs.dll) | 100110 | **Custom rule fires**, screenshot and exact time TO FILL 
| 4 | T1547.001 Registry Run key | Atomic T1547.001-1 and 2 | 100130 | Built-in 92302 / 92041 fire. **Custom rule not confirmed** (FN-002, open) | 
| 5 | T1070.001 Clear event logs | `wevtutil cl Application` | 100140, 100141 | **Not tested yet** | 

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
