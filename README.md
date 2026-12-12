# Wazuh SIEM Lab: Deployment and Detection Engineering

A personal home-lab project showing how I deploy a SIEM, simulate attacks and write my own detection rules.

- **Part 1: SIEM deployment.** A Wazuh server (Ubuntu) monitors a Windows 7 endpoint: file integrity monitoring, failed logons, privilege changes.
- **Part 2: Detection engineering.** Atomic Red Team simulates MITRE ATT&CK techniques on a Windows 10 endpoint with Sysmon. I wrote **custom Wazuh XML rules**, checked whether each attack raised the right alert, and tuned the rules.

> Lab only. All attack simulations ran on isolated, disposable VMs. Nothing here has been run in production.

## What this project demonstrates

- Installing and operating Wazuh (manager, indexer, dashboard) and enrolling Windows agents.
- Collecting Sysmon telemetry and mapping detections to MITRE ATT&CK.
- Writing custom Wazuh rules (XML) and testing them with `wazuh-logtest`.
- Diagnosing why a detection does not fire. The main finding is below.
- Keeping an honest record of what works, what does not and why.

## Lab topology

| Role | OS | IP |
|---|---|---|
| Wazuh manager, indexer, dashboard | Ubuntu 24.04 | 10.0.2.8 |
| Part 1 endpoint (agent `win7-lab`) | Windows 7 SP1 | 10.0.2.12 |
| Part 2 endpoint (agent `DESKTOP-2TEM90S`) | Windows 10 | 10.0.2.15 |

VirtualBox NAT Network (addresses come from DHCP and can change). The Windows 10 VM may only talk to the Wazuh manager (Windows Firewall blocks other outbound traffic). Windows 7 cannot run Atomic Red Team (PowerShell 2.0, no current Sysmon), so it stays the SIEM-basics target. See [docs/architecture.md](./docs/architecture.md).

## Part 1: results (Windows 7)

| Test | Action | Rule ID | Result |
|---|---|---|---|
| Agent registration | Install agent, register, set manager address | | Pass |
| FIM: file added / modified / deleted | Change files in `C:\Wazuh-Test` | 554 / 550 / 553 | Pass |
| Administrators group change | `net localgroup administrators <user> /add` | 60154 | Pass |
| Failed logons | 5 wrong passwords at the lock screen | 60122 | Pass (screenshot in `img/win7-a/`) |
| Agent stop and start | `NET STOP` / `NET START WazuhSvc` | | Pass |

## Part 2: detection results (Windows 10)

| ATT&CK technique | Custom rule | Result |
|---|---|---|
| T1059.001 PowerShell encoded command | 100100, 100101 | **Detected by custom rule** |
| T1053.005 Scheduled task | 100120, 100121 | **Detected by custom rule** |
| T1003.001 LSASS dump (comsvcs) | 100110, 100111 | **Detected by custom rule** (100110); screenshot to add |
| T1547.001 Registry Run key | 100130, 100131 | Built-in rules fire; **custom rule still being debugged** |
| T1070.001 Clear event logs | 100140, 100141 | Not tested yet |

**3 of 5 techniques are detected by my own rules.** The Run key is also caught by Wazuh's built-in ruleset. Evidence and details: [docs/detection-results.md](./docs/detection-results.md). Defender real-time protection was off on the test VM, so every test ran.

### Key finding: built-in rules can hide custom rules

Wazuh reports **one rule per event**. For several tests, a built-in rule (92xxx) matched first and my custom rule never showed up, even though its pattern was correct. I found this with `wazuh-logtest`, which shows the chain of rules an event goes through. The fix is to make the custom rule a child of the built-in rule that matched, using `<if_sid>`. That fixed the PowerShell rule. Details are in [docs/detection-results.md](./docs/detection-results.md).

## Repository layout

```
README.md
docs/
  architecture.md       what the lab is and how data flows
  setup-guide.md        how to build it
  detection-results.md  the five tests, results, tuning notes
  troubleshooting.md    problems I hit and how I solved them
wazuh/
  atomic_lab_rules.xml     custom rules (IDs 100100 to 100141)
  agent_ossec_snippet.xml  agent config to collect Sysmon logs
scripts/
  install_atomic.ps1       installs Atomic Red Team (Windows 10 lab VM)
  verify_detections.py     reports which techniques raised an alert
img/                       screenshots
```

## Limitations

- One test endpoint and five techniques. This proves the method, not full coverage.
- Rules match specific command lines, so an attacker who changes the command can evade them.
- Not tuned on real traffic. False positives were not measured over a baseline period.
- Open items: the Run key custom rule (T1547.001) and the log-clearing test (T1070.001).

## Future improvements

- Finish T1547.001 and T1070.001, then re-run all five from a clean snapshot.
- Repeat the run with Defender on and record what it blocks.
- Add FIM, malware and vulnerability-detection tests on Windows 10.
- Add a Linux endpoint and a Kali attacker VM.
