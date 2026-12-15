### Troubleshooting: Custom Wazuh Registry Detection Rule

**Issue:** Custom rule `100130` was not triggering, even though the original rule `92302` detected the Registry modification.

**Cause:** The Registry path regex did not correctly match the escaped backslashes in the Windows event data.

**Solution:**
- Verified the parent rule (`92302`) was matching.
- Tested `eventType` and `targetObject` conditions separately using `wazuh-logtest`.
- Updated the PCRE2 regex to `(?i)CurrentVersion\\\\Run`.
- Validated the rule using `wazuh-analysisd -t` and retested with the original Sysmon Event ID 13 log.

**Result:** Custom rule `100130` successfully detected Registry Run-key modifications and mapped the activity to MITRE ATT&CK `T1547.001`.