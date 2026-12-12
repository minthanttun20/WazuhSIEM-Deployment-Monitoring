# Troubleshooting

Problems I hit and how I solved them, in the form: symptom, cause, fix.

## Part 1: SIEM deployment (Windows 7)

### 1. Dashboard blank, "Health Check 3000" / API error
**Symptom:** the dashboard could not fetch its token.
**Fix:** restart the services on Ubuntu: `sudo systemctl restart wazuh-manager wazuh-dashboard`.

### 2. FIM alerts not appearing
**Cause:** Wazuh finishes an initial baseline scan before real-time alerts start.
**Fix:** wait for `syscheck: INFO: Ending syscheck scan` in `ossec.log`, then test.

### 3. Manager cannot ping the Windows agent
**Fix:** add an inbound ICMPv4 allow rule in Windows Firewall with Advanced Security.

### 4. "Another instance is locking this process" (manager will not start)
**Cause:** an improper shutdown left stale `.pid` files, and `/var/ossec/var/start-script-lock` had become a **directory** instead of a file, so `rm -f` failed.
```bash
sudo rm -rf /var/ossec/var/start-script-lock
sudo rm -f /var/ossec/var/run/*.pid
sudo systemctl start wazuh-manager
```
![Lock error](../img/locking.png)
**Lesson:** stop the services before powering off the VM.

### 5. Win7 agent will not start (error 3534)
**Cause:** `ossec.log` said `Invalid server address '0.0.0.0'`. The silent MSI install had not set the manager address.
**Fix:** set `<address>10.0.2.8</address>` in `ossec.conf`.

### 6. Empty `client.keys` on Win7
**Cause:** the agent never registered.
**Fix:** `agent-auth.exe -m 10.0.2.8 -A win7-lab`.

### 7. PowerShell 2.0 limits on Win7
`Get-Content -Tail` does not exist. Use `Select-Object -Last N`.

## Part 2: Windows 10 and Atomic Red Team

### 8. `NET START WazuhSvc`: service name invalid (error 2185)
**Cause:** the agent was not installed yet. The service is called `WazuhSvc` (not `wazuh`).
**Fix:** install the agent first, then start the service.

### 9. Agent download returns 403 Forbidden
**Cause:** wrong URL. Installers are under `/4.x/windows/`, not under the version number.
**Fix:** `https://packages.wazuh.com/4.x/windows/wazuh-agent-4.9.2-1.msi`.

### 10. Atomic installer: "This script contains malicious content"
**Cause:** Defender's AMSI scanner detects the installer as an attack tool.
**Fix (isolated lab VM only):** turn Tamper Protection off, then real-time protection off, then re-run `scripts/install_atomic.ps1`.

### 11. `Import-Module` blocked, or `Invoke-AtomicTest` not recognized
**Cause:** the execution policy and the module import only last for one PowerShell window.
**Fix:** in each new window run `Set-ExecutionPolicy Bypass -Scope Process -Force` and then `Import-Module "C:\AtomicRedTeam\invoke-atomicredteam\Invoke-AtomicRedTeam.psd1" -Force`. Check the spelling of `Import-Module` and the space before each parameter.

### 12. Atomic test fails with "not recognized", but says `Exit code: 0`
**Cause:** the test needs a prerequisite (for example the `AtomicTestHarnesses` module) that downloads from the internet, and the VM is blocked. `Exit code: 0` does not prove the test worked.
**Fix:** run `Invoke-AtomicTest <TID> -TestNumbers <number> -GetPrereqs` while outbound traffic is temporarily allowed, then block again. Or run the equivalent command by hand.

### 13. Why the Win10 VM has no internet
**Cause:** by design. The firewall default outbound action is `Block`, with allow rules for the manager (10.0.2.8) and DHCP.
**Fix when a download is needed:** `Set-NetFirewallProfile -Profile Domain,Public,Private -DefaultOutboundAction Allow`, download, then set it back to `Block`.

### 14. Custom rule never fires; a built-in 92xxx rule shows instead
**Cause:** Wazuh reports one rule per event. A built-in rule matched the same event first, so my rule was never checked.
**Diagnose:** copy the alert's `full_log` into `sudo /var/ossec/bin/wazuh-logtest`. Phase 2 shows the decoded fields, Phase 3 shows the rules matched.
**Fix:** add the built-in rule ID to my rule's `<if_sid>` list so my rule sits under it. Worked for the PowerShell rule (100100).

### 15. I edited a rule and nothing changed
**Cause:** the manager was running an older file, or had not been restarted.
**Fix:** check what is deployed, validate, restart, then test:
```bash
sudo grep -n "if_sid" /var/ossec/etc/rules/atomic_lab_rules.xml
sudo /var/ossec/bin/wazuh-analysisd -t
sudo systemctl restart wazuh-manager
```

### 16. Ubuntu black screen after an automatic kernel update
**Symptom:** the Wazuh VM stuck on the splash screen, then black, with CPU soft lockup messages.
**Cause:** an automatic update installed kernel 7.0, and the VirtualBox Guest Additions would not compile for it.
**Fix:** boot the older 6.11 kernel from GRUB (Advanced options), rebuild with `sudo /sbin/rcvboxadd setup`, and hold the kernel packages so it does not happen again:
```bash
sudo apt-mark hold linux-image-generic-hwe-24.04 linux-headers-generic-hwe-24.04
```
**Lesson:** after any kernel update on a VirtualBox guest, confirm Guest Additions still build.
