# Setup Guide

How I built the lab. Written so a beginner can follow it. VMs are VirtualBox on a **NAT Network**. Take a snapshot of each VM before big changes.

## 1. Topology

| Role | OS | IP | Notes |
|---|---|---|---|
| Wazuh server | Ubuntu 24.04 | 10.0.2.8 | 4 GB RAM minimum (8 GB better), 2+ CPUs, 50 GB disk |
| Agent 1 | Windows 7 SP1 | 10.0.2.12 | Agent name `win7-lab` |
| Agent 2 | Windows 10 | 10.0.2.15 | Agent name `DESKTOP-2TEM90S` |

Addresses come from DHCP and can change. Check with `ip a` (Ubuntu) or `ipconfig` (Windows).

## 2. Install the Wazuh server (Ubuntu)

```bash
curl -sO https://packages.wazuh.com/4.9/wazuh-install.sh && sudo bash ./wazuh-install.sh -a
```
This installs manager, indexer and dashboard. At the end it prints the dashboard URL, the `admin` user and a password. **Save them.** Open `https://10.0.2.8` and accept the certificate warning.

If `ufw` is active:
```bash
sudo ufw allow 1514/tcp
sudo ufw allow 1515/tcp
```

### Managing services
Start order: indexer, manager, dashboard. Always stop them before shutting the VM down (an improper shutdown can leave stale lock files, see the troubleshooting guide).
```bash
sudo systemctl status wazuh-indexer wazuh-manager wazuh-dashboard --no-pager
sudo systemctl restart wazuh-manager
sudo /var/ossec/bin/agent_control -l        # list agents
```

## 3. Windows 10 agent

1. Dashboard, **Endpoints**, **Deploy new agent**. Choose Windows, enter `10.0.2.8` and an agent name.
2. Run the generated command in **PowerShell as Administrator**, then `NET START WazuhSvc`.
3. After a minute the agent shows **Active**.

The Windows service name is `WazuhSvc`. Use the same agent version as the server, or older (`sudo /var/ossec/bin/wazuh-control info`).

## 4. Windows 7 agent

The dashboard's one-line command fails on Windows 7 (old TLS, PowerShell 2.0), so install manually.

1. On Ubuntu, serve the installer over plain HTTP:
   ```bash
   cd ~ && wget https://packages.wazuh.com/4.x/windows/wazuh-agent-4.9.2-1.msi
   python3 -m http.server 8000        # Ctrl+C when done; `sudo ufw allow 8000/tcp` if needed
   ```
2. On Win7, open `http://10.0.2.8:8000/` in Internet Explorer and save the `.msi`.
3. In PowerShell (Admin):
   ```powershell
   msiexec.exe /i wazuh-agent-4.9.2-1.msi /q WAZUH_MANAGER="10.0.2.8" WAZUH_AGENT_NAME="win7-lab"
   ```
4. **Before starting the service**, check `C:\Program Files (x86)\ossec-agent\client.keys` is not empty (if it is, run `agent-auth.exe -m 10.0.2.8 -A win7-lab`) and that `ossec.conf` has `<address>10.0.2.8</address>` and not `0.0.0.0`.
5. `NET START WazuhSvc`, then check `ossec.log` for `Connected to the server`.

Windows 7 has PowerShell 2.0: use `Select-Object -Last 15` instead of `-Tail`.

## 5. Windows 10 test endpoint (Part 2)

Do this on the isolated Win10 VM only.

### 5.1 Install Sysmon
The VM needs internet for this step (see 5.4 to open and close it).
```powershell
Invoke-WebRequest https://download.sysinternals.com/files/Sysmon.zip -OutFile $env:TEMP\Sysmon.zip
Expand-Archive $env:TEMP\Sysmon.zip C:\Sysmon -Force
Invoke-WebRequest https://raw.githubusercontent.com/SwiftOnSecurity/sysmon-config/master/sysmonconfig-export.xml -OutFile C:\Sysmon\sysmonconfig-export.xml
C:\Sysmon\Sysmon64.exe -accepteula -i C:\Sysmon\sysmonconfig-export.xml
```

### 5.2 Send Sysmon logs to Wazuh
Paste the two `<localfile>` blocks from [`wazuh/agent_ossec_snippet.xml`](../wazuh/agent_ossec_snippet.xml) into `C:\Program Files (x86)\ossec-agent\ossec.conf`, just before the final `</ossec_config>`. Add them **once only**, or events appear twice. Then:
```powershell
Restart-Service -Name WazuhSvc
```
In the dashboard, search `data.win.system.providerName:Microsoft-Windows-Sysmon` to confirm events arrive.

### 5.3 Install Atomic Red Team
Defender blocks the installer, so on this lab VM only: turn **Tamper Protection** off (Windows Security, Virus & threat protection, Manage settings), then run [`scripts/install_atomic.ps1`](../scripts/install_atomic.ps1) in an elevated PowerShell.

In **every new PowerShell window** you must run:
```powershell
Set-ExecutionPolicy Bypass -Scope Process -Force
Import-Module "C:\AtomicRedTeam\invoke-atomicredteam\Invoke-AtomicRedTeam.psd1" -Force
```
Check with `Invoke-AtomicTest T1053.005 -ShowDetailsBrief`.

### 5.4 Isolate the VM
Block outbound traffic except to the manager and DHCP:
```powershell
Set-NetFirewallProfile -Profile Domain,Public,Private -DefaultOutboundAction Block
New-NetFirewallRule -DisplayName "Allow Wazuh manager" -Direction Outbound -RemoteAddress 10.0.2.8 -Action Allow
New-NetFirewallRule -DisplayName "Allow DHCP" -Direction Outbound -Protocol UDP -RemotePort 67 -Action Allow
```
To download something, set `-DefaultOutboundAction Allow`, download, then set it back to `Block`.

## 6. Deploy the custom rules (Ubuntu)

Get the repo onto the server (`git clone`), then:
```bash
sudo cp wazuh/atomic_lab_rules.xml /var/ossec/etc/rules/
sudo chown wazuh:wazuh /var/ossec/etc/rules/atomic_lab_rules.xml
sudo chmod 660 /var/ossec/etc/rules/atomic_lab_rules.xml
sudo /var/ossec/bin/wazuh-analysisd -t        # must print no errors
sudo systemctl restart wazuh-manager
```
Rules only take effect after the restart. After any edit, confirm the manager has the new file: `sudo grep -n "if_sid" /var/ossec/etc/rules/atomic_lab_rules.xml`.

Test a rule without re-running the attack:
```bash
sudo /var/ossec/bin/wazuh-logtest
```
Paste an alert's `full_log` (from the dashboard's JSON tab) and read Phase 2 (decoded fields) and Phase 3 (rules that matched).

## 7. Checklist for any new machine

1. Unique IP and unique agent name.
2. Agent version is the same as or older than the server.
3. Machines can reach each other on ports 1514 and 1515.
4. `client.keys` has a key and `ossec.conf` has the manager address.
5. Service started, agent **Active** in the dashboard.

To replace an agent, remove the old one first (dashboard Endpoints, or `sudo /var/ossec/bin/manage_agents`, choose `R`). A duplicate name is rejected.
