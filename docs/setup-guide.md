# Setup & Configuration Guide

This guide builds a small Wazuh SIEM lab: one Ubuntu server (the Wazuh manager, indexer and dashboard) and one or more Windows endpoints (agents). It is written so a beginner can follow it from scratch.

## 1. Environment Topology

| Role | OS | IP | Notes |
|---|---|---|---|
| Wazuh server (manager + indexer + dashboard) | Ubuntu 24.04 | 10.0.2.8 | 4 GB RAM minimum, 8 GB recommended, 2+ CPUs, 50 GB disk |
| Agent 1 | Windows 7 SP1 | 10.0.2.15 | Agent name `win7-lab` |
| Agent 2 (optional) | Windows 10/11 | 10.0.2.x | Use a different IP and agent name |

Network: VirtualBox **NAT Network** (not plain NAT), so the VMs can reach each other.

To create it: VirtualBox, File, Tools, Network Manager (or Preferences, Network), add a NAT Network, then set each VM's adapter to "NAT Network" and pick it.

Check the IPs on each machine and update this table if they differ:
- Ubuntu: `ip a`
- Windows: `ipconfig`

> Take a VirtualBox snapshot of each VM before big changes so you can roll back.

## 2. Install the Wazuh Server (Ubuntu)

```bash
curl -sO https://packages.wazuh.com/4.9/wazuh-install.sh && sudo bash ./wazuh-install.sh -a
```

- This installs the manager, indexer and dashboard on one machine. It takes several minutes.
- **At the end it prints the dashboard URL, username (`admin`) and a password. Save them.**
- If you lose them, they are stored in `wazuh-install-files.tar` in the folder where you ran the installer:
  ```bash
  sudo tar -O -xvf wazuh-install-files.tar wazuh-install-files/wazuh-passwords.txt
  ```
- Open the dashboard in the Ubuntu browser at `https://localhost` (or `https://10.0.2.8`) and accept the self-signed certificate warning.

If `ufw` is active, allow the agent ports:

```bash
sudo ufw allow 1514/tcp
sudo ufw allow 1515/tcp
```

## 3. Managing the Services

The server has three services. Start order matters: indexer, then manager, then dashboard.

| Action | Commands |
|---|---|
| Check all | `sudo systemctl status wazuh-indexer wazuh-manager wazuh-dashboard --no-pager` |
| Start | `sudo systemctl start wazuh-indexer` then `wazuh-manager` then `wazuh-dashboard` |
| Stop | `sudo systemctl stop wazuh-dashboard` then `wazuh-manager` then `wazuh-indexer` |
| Restart one | `sudo systemctl restart wazuh-manager` |

Always stop the services before shutting down the VM. An improper shutdown can leave stale lock files (see the troubleshooting guide).

### Where to check logs on Ubuntu

| What | Command |
|---|---|
| Live alerts | `sudo tail -f /var/ossec/logs/alerts/alerts.log` |
| Alerts in JSON | `sudo tail -f /var/ossec/logs/alerts/alerts.json` |
| Manager log (errors, agent connections) | `sudo tail -f /var/ossec/logs/ossec.log` |
| Agent list | `sudo /var/ossec/bin/agent_control -l` |
| Details of one agent | `sudo /var/ossec/bin/agent_control -i 002` |
| Dashboard errors | `sudo journalctl -u wazuh-dashboard -n 30 --no-pager` |
| Indexer errors | `sudo journalctl -u wazuh-indexer -n 30 --no-pager` |

## 4. Add a Windows Agent (Windows 10 / 11)

Modern Windows can use the dashboard's one-line installer.

1. In the dashboard, go to **Endpoints**, then **Deploy new agent**.
2. Choose **Windows**, enter the **Wazuh server IP** (`10.0.2.8`) and an agent name.
3. Copy the generated command and run it in **PowerShell as Administrator** on the Windows machine.
4. Start the service: `NET START WazuhSvc`
5. Verify: after a minute the agent shows **Active** under Endpoints.

## 5. Add a Windows 7 Agent

Windows 7 is end-of-life. The dashboard's one-line command usually fails there (old TLS and PowerShell 2.0), so install manually. Keep this VM isolated, with no internet browsing.

### 5.1 Prepare the Win7 VM
1. Install Windows 7 **SP1**.
2. Put it on the same NAT Network as the server and give it a static IP (for example `10.0.2.15`).
3. Test connectivity both ways with `ping`. If Windows blocks ping, add an inbound ICMPv4 allow rule in Windows Firewall with Advanced Security.

### 5.2 Get the installer onto Win7
Win7's browser cannot open modern HTTPS sites, so serve the installer from the Ubuntu server over plain HTTP.

On Ubuntu (use your server's version number, and never use an agent newer than the server):
```bash
sudo /var/ossec/bin/wazuh-control info          # shows the server version
cd ~
wget https://packages.wazuh.com/4.x/windows/wazuh-agent-4.9.2-1.msi
python3 -m http.server 8000                    # leave running; Ctrl+C when done
```
If `ufw` is active: `sudo ufw allow 8000/tcp`.

On Win7, open Internet Explorer and browse to `http://10.0.2.8:8000/`, then save the `.msi`.

### 5.3 Install and register
In a **PowerShell (Admin)** window on Win7:

```powershell
msiexec.exe /i wazuh-agent-4.9.2-1.msi /q WAZUH_MANAGER="10.0.2.8" WAZUH_AGENT_NAME="win7-lab"
```

On 64-bit Windows 7 the agent installs to `C:\Program Files (x86)\ossec-agent\`. On 32-bit it is `C:\Program Files\ossec-agent\`.

**Do not start the service yet. Check two things first:**

1. **Key registered?**
   ```powershell
   type "C:\Program Files (x86)\ossec-agent\client.keys"
   ```
   If empty, register manually:
   ```powershell
   & "C:\Program Files (x86)\ossec-agent\agent-auth.exe" -m 10.0.2.8 -A win7-lab
   ```
   You should see `Valid key received`.

2. **Manager address set?**
   ```powershell
   Get-Content "C:\Program Files (x86)\ossec-agent\ossec.conf" | Select-String "<address>"
   ```
   It must show `<address>10.0.2.8</address>`. If it shows `0.0.0.0`, edit it:
   ```powershell
   notepad "C:\Program Files (x86)\ossec-agent\ossec.conf"
   ```
   (Open Notepad from the admin PowerShell so it can save.)

### 5.4 Start and verify
```powershell
NET START WazuhSvc
Get-Content "C:\Program Files (x86)\ossec-agent\ossec.log" | Select-Object -Last 15
```
Look for `Connected to the server (10.0.2.8:1514)`. Then check the dashboard or run `sudo /var/ossec/bin/agent_control -l` on Ubuntu. The agent should show **Active**.

### 5.5 Windows 7 notes
- PowerShell 2.0: there is no `Get-Content -Tail`. Use `Select-Object -Last 30`.
- If the installer complains about a signature, install the SHA-2 code signing update (KB4474419) and retry.
- Dashboard timestamps are UTC, so they are 8 hours behind Singapore time.

## 6. Checklist for Adding Any New Machine

1. The machine has its own **unique IP** and a **unique agent name**.
2. Agent version is **the same as or older than** the server.
3. Both machines can ping each other, and ports 1514 and 1515 are reachable.
4. Install the agent, then confirm `client.keys` has a key and `ossec.conf` has the right manager address.
5. Start the service and confirm **Active** in the dashboard.
6. Run a test (see the process guide) and confirm an alert arrives.

## 7. Replacing or Removing an Agent

Replacing Windows 11 with Windows 7 (or any machine swap):

1. Shut down or stop the old agent so two machines are not using the same name or IP.
2. Remove the old agent from the server, either in the dashboard (**Endpoints**, select the agent, delete) or on Ubuntu:
   ```bash
   sudo /var/ossec/bin/manage_agents
   ```
   Choose **R** to remove, then enter the agent ID.
3. Follow Section 4 or 5 to add the new machine.

If you register a new agent with a name that already exists, the server rejects it with a duplicate-name error. Delete the old entry first or choose a new name.
