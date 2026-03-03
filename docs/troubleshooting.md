# Troubleshooting & Issue Resolution

During the deployment, I encountered and resolved several critical issues:

## 1. "Health Check 3000" / API Axios Error

Issue: The Wazuh Dashboard could not fetch the authorization token, resulting in a blank UI.

    Fix: Restarted the core services on the Ubuntu Manager to refresh the API connection: sudo systemctl restart wazuh-manager sudo systemctl restart wazuh-dashboard

## 2. FIM Alerts Not Triggering (Baseline Scan)

Issue: New files in C:\Wazuh-Test didn't show up immediately.

    Reason: Wazuh requires the initial "Baseline Scan" to finish before real-time alerts are sent.

    Resolution: Monitored ossec.log until the line syscheck: INFO: Ending syscheck scan appeared before testing.

## 3. Windows Firewall Blocks

Issue: Manager could not ping the Agent.

    Fix: Added an ICMPv4 allow rule in Windows Advanced Firewall to enable network visibility.

## 4. Service Lock-Out ("Another instance is locking this process")

**Issue:** The `wazuh-manager` service failed to start, with logs reporting that another instance was already locking the process.

![Wazuh Manager status output showing a locking error](../img/locking.png)
_Figure: Initial failure analysis showing the `wazuh-control` process blocked by an existing lock._

### Investigation: Persistent Lock Files

To confirm the cause, I inspected the standard locking directory `/var/ossec/var/run/` and discovered numerous active `.pid` and `.state` files left over from a previous improper shutdown.

### The "Hidden" Obstacle

When attempting to clear the locks, I discovered that `/var/ossec/var/start-script-lock` was unexpectedly a **directory** rather than a file, which caused standard cleanup commands like `rm -f` to fail. This "illegal" filesystem state prevented the standard Wazuh initialization scripts from creating their own lock files.

### Resolution & Verification

I performed a recursive force-removal of the invalid directory and purged all stale PID files to reset the environment state:

```bash
# Force-remove the directory posing as a lock file
sudo rm -rf /var/ossec/var/start-script-lock

# Clear stale process IDs
sudo rm -f /var/ossec/var/run/*.pid

# Restart the manager service
sudo systemctl start wazuh-manager
```
