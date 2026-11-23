# WazuhSIEM-Deployment-Monitoring

A hands-on implementation of a Security Operations Center (SOC) using the Wazuh SIEM platform to monitor a **Windows 7 SP1** endpoint.

## Project Overview

This project demonstrates a centralized security monitoring system. I deployed a Wazuh Manager (with indexer and dashboard) on Ubuntu 24.04 to collect, analyze and alert on telemetry from a Windows 7 agent. Windows 7 is end-of-life, so it makes a realistic, unpatched target for detection testing.

## Lab Topology

| Role | OS | IP |
|---|---|---|
| Wazuh Manager / Indexer / Dashboard | Ubuntu 24.04 | 10.0.2.8 |
| Monitored endpoint (agent `win7-lab`, ID 002) | Windows 7 SP1 | 10.0.2.15 |

Network: VirtualBox NAT Network. The Win7 VM is kept isolated with no internet browsing.

## Core Features Tested

- **Authentication security:** failed logon (brute force) attempts on Windows (Event ID 4625).
- **File Integrity Monitoring (FIM):** real-time tracking of file creation, modification and deletion in `C:\Wazuh-Test`.
- **Privilege and account changes:** user creation and Administrators group changes.
- **Endpoint state:** agent connection, disconnection and service restarts.

## Test Results

| # | Test | Action on Win7 | Expected alert | Rule ID | Result |
|---|---|---|---|---|---|
| 1 | Agent registration | Install agent, register with `agent-auth.exe`, set manager address | Agent shows Active | n/a | Pass |
| 2 | FIM: file added | Create `C:\Wazuh-Test\test1.txt` | File added to the system | 554 | Pass |
| 3 | FIM: file modified | Append text to `test1.txt` | Integrity checksum changed | 550 | Pass |
| 4 | FIM: file deleted | Delete `test1.txt` | File deleted | 553 | Pass |
| 5 | Administrators group change | `net localgroup administrators <user> /add` | Administrators Group Changed (level 12) | 60154 | Pass |
| 6 | Brute force | 5 wrong passwords at the lock screen | Logon failure | 60122 | TO CONFIRM |
| 7 | Agent stop/start | `NET STOP WazuhSvc`, wait, `NET START WazuhSvc` | Agent disconnected, then Active | n/a | TO DO |

Screenshots are stored in `img/`.

## What Each Test Showed

- **FIM:** the dashboard's FIM panel showed the add, modify and delete events with their rule IDs, confirming real-time monitoring works on the Win7 agent.
- **Privilege change:** changing the Administrators group produced a level 12 alert from `win7-lab`, which shows the whole pipeline works (Win7 event log, agent, manager rules, dashboard).
- **Brute force:** failed logons raise lower-severity alerts, so the dashboard's "Level 12 or above" filter has to be removed to see them. The MITRE ATT&CK panel mapped events to T1531 (Account Access Removal).

## Project Documentation

- [Installation & Setup Guide](./docs/setup-guide.md)
- [Troubleshooting & Issue Resolution](./docs/troubleshooting.md)
- [Success Process](./docs/process.md)

## Key Issues Solved (summary)

- Manager lock-file error ("Another instance is locking this process").
- Win7 agent would not start (service error 3534): the log showed `Invalid server address '0.0.0.0'` because the silent MSI install left the manager address unset. Fixed by setting `<address>10.0.2.8</address>` in `ossec.conf`.
- Empty `client.keys`: the agent had not registered, so I ran `agent-auth.exe -m 10.0.2.8 -A win7-lab`.
- Win7 uses PowerShell 2.0, so commands like `Get-Content -Tail` do not work; use `Select-Object -Last N`.

## Future Improvements

- Add a Kali Linux VM and run `hydra` and `nmap` against the Win7 agent.
- Enable Vulnerability Detection and SCA (CIS benchmark) and compare Win7 findings with a newer Windows.
- Write custom detection rules in `local_rules.xml`.
- Configure Active Response to block repeated failed logons.
- Add Sysmon and Slack or email alerting.
