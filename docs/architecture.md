# Architecture

## Components

| Component | Where | Job |
|---|---|---|
| Wazuh manager | Ubuntu 24.04 (10.0.2.8) | Receives events from agents, decodes them, runs rules, writes alerts |
| Wazuh indexer | Ubuntu | Stores and searches alerts (OpenSearch-based) |
| Wazuh dashboard | Ubuntu | Web interface for searching alerts |
| Agent `win7-lab` | Windows 7 | Part 1: file integrity, Windows logon and account events |
| Agent `DESKTOP-2TEM90S` | Windows 10 | Part 2: Sysmon events, runs Atomic Red Team |

Ports: agents connect to the manager on 1514 (events) and register on 1515. The manager API uses 55000.

## Data flow

```mermaid
flowchart LR
    A[Atomic Red Team test on Win10] --> B[Sysmon / Windows event log]
    B --> C[Wazuh agent]
    C -->|port 1514| D[Manager: decoders]
    D --> E[Manager: rules]
    E --> F[alerts.json]
    F --> G[Indexer]
    G --> H[Dashboard]
```

1. A test (for example an encoded PowerShell command) runs on Windows 10.
2. Sysmon writes an event with the full command line, and the agent forwards it.
3. The manager decodes the event into fields such as `win.eventdata.commandLine`.
4. Rules are checked as a tree. A parent rule recognises the event type (for example "Sysmon process creation"). Child rules look at field values. **The deepest matching rule is the one reported.**
5. The alert is written, indexed and shown in the dashboard.

## Why Sysmon

Default Windows logs do not give full command lines, registry changes or process-access events. The custom rules rely on three Sysmon events:

| Sysmon event | Meaning | Used for |
|---|---|---|
| 1 | Process created | PowerShell, schtasks, wevtutil, comsvcs |
| 10 | Process accessed | LSASS access |
| 13 | Registry value set | Run keys |

I used the SwiftOnSecurity Sysmon configuration.

## Why two Windows machines

Atomic Red Team needs PowerShell 5.1 or newer, and current Sysmon does not support Windows 7. So Windows 7 is used for basic SIEM features (Part 1) and Windows 10 for detection engineering (Part 2).

## Isolation

- The Windows 10 VM has outbound traffic blocked in Windows Firewall, except to the Wazuh manager (and DHCP).
- To download anything (for example a prerequisite module), I temporarily allow outbound traffic, download, then block it again.
- Defender real-time protection is off on this VM so the attack tools can run. That is a lab trade-off and is recorded with the results.
- Attacks never run on the host PC or any production machine.
