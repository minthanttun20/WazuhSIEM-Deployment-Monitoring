# Part 1: SIEM Basics on Windows 7

Tests of core Wazuh features on the Windows 7 SP1 agent `win7-lab`. The built-in ruleset raised all of these alerts. No custom rules are involved in Part 1. Agent setup is in [setup-guide.md](./setup-guide.md#4-windows-7-agent).

Check the agent is connected (Ubuntu):
```bash
sudo /var/ossec/bin/agent_control -l
```
![Wazuh endpoints](../img/endpoints.png)

## Summary

| # | Test | Action on Win7 | Rule ID | Result |
|---|---|---|---|---|
| 1 | Agent registration | Install agent, register, set manager address | | Pass |
| 2 | FIM: file added | Create `C:\Wazuh-Test\test1.txt` | 554 | Pass |
| 3 | FIM: file modified | Append text to `test1.txt` | 550 | Pass |
| 4 | FIM: file deleted | Delete `test1.txt` | 553 | Pass |
| 5 | Administrators group change | `net localgroup administrators <user> /add` | 60154 | Pass |
| 6 | Failed logons | 5 wrong passwords at the lock screen | 60122 | Pass |
| 7 | Agent stop and start | `NET STOP WazuhSvc`, wait, `NET START WazuhSvc` | | Pass |

## File Integrity Monitoring (rules 554, 550, 553)

Real-time monitoring of `C:\Wazuh-Test`. Wait for the first baseline scan to finish (`syscheck: INFO: Ending syscheck scan` in `ossec.log`) before testing, or the first changes are missed.

![Create, update and delete a file](../img/win7-a/FIM.png)
![Wazuh FIM alerts](../img/win7-a/FIM_wazuh.png)
![Wazuh FIM alerts, detail](../img/win7-a/FIM_wazuh1.png)

## Administrators group change (rule 60154)

```
net localgroup administrators <user> /add
```
Raised a level 12 alert, showing the whole pipeline works: Windows event log, agent, manager rules, dashboard.

![Alert in the dashboard](../img/win7-a/admin_changed_monitor.png)
![Alert detail](../img/win7-a/admin_changes1.png)

Cleanup:
```
net localgroup administrators <user> /delete
net user <user> /delete
```

## Failed logons (brute-force pattern)

Five wrong passwords at the lock screen produced authentication-failure alerts. They have a lower severity, so the dashboard filter "level 12 or above" hides them and has to be removed to see them. The MITRE ATT&CK panel mapped these events to T1531 (Account Access Removal).

![Five failed logons](../img/win7-a/Failed_login.png)

## Agent stop and start

TO DO. On Win7 run `NET STOP WazuhSvc`, wait a minute, run `NET START WazuhSvc`, and screenshot the agent going Disconnected and then Active in the dashboard.

## Why Windows 7 is only used for Part 1

Windows 7 has PowerShell 2.0, and Atomic Red Team needs 5.1 or newer. Current Sysmon also does not support it, and the custom rules need Sysmon events. So Windows 7 is the SIEM-basics target, and [Part 2](./detection-results.md) uses Windows 10.
