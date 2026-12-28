### Troubleshooting: Custom Wazuh Registry Detection Rule

**Issue:** Custom rule `100130` was not triggering, even though the original rule `92302` detected the Registry modification.

**Cause:** The Registry path regex did not correctly match the escaped backslashes in the Windows event data.

**Solution:**
- Verified the parent rule (`92302`) was matching.
- Tested `eventType` and `targetObject` conditions separately using `wazuh-logtest`.
- Updated the PCRE2 regex to `(?i)CurrentVersion\\\\Run`.
- Validated the rule using `wazuh-analysisd -t` and retested with the original Sysmon Event ID 13 log.

**Result:** Custom rule `100130` successfully detected Registry Run-key modifications and mapped the activity to MITRE ATT&CK `T1547.001`.

---

### Leftoverlock file 
![Leftover Lock File](../img/troubleshoot/leftover_lock_file.png)
![Leftover Lock File Check](../img/troubleshoot/leftover_lock_file1.png)
![Leftover Lock File Check](../img/troubleshoot/leftover_lock_file_solution.png)

```
sudo rm -rf /var/ossec/var/start-script-lock
sudo rm -f /var/ossec/var/run/*.pid
sudo systemctl start wazuh-manager
sudo systemctl status wazuh-manager --no-pager
```